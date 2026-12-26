/**
 * test-silkweave.js — real battles for the Silkweave family through the engine
 * the server constructs (dist/sync-ps-engine.js SyncPSEngine), seeded PRNG.
 *
 *   node test-silkweave.js          (exit code 1 if any check fails)
 *
 * Measurement: besides HP, boosts and protocol lines, a spy wraps the live
 * battle's runEvent / randomChance and records BasePower, ModifyDamage and
 * accuracy-roll values, so multipliers are read from the real event chain.
 * Species data is checked against scripts/silkweave/silkweave_data.py (via
 * python, when available) and the two generated JSON packs.
 */
'use strict';

const path = require('path');
const { execFileSync } = require('child_process');

// ── Console filter: the engine is chatty. Keep its errors for assertions. ──
const realLog = console.log;
const engineErrors = [];
console.log = (...args) => {
    const first = String(args[0] ?? '');
    if (first.startsWith('[SyncPS') || first.startsWith('[DIAG')) return;
    realLog(...args);
};
console.warn = (...args) => {
    const first = String(args[0] ?? '');
    if (first.startsWith('[SyncPS')) return;
    realLog('[warn]', ...args);
};
console.error = (...args) => { engineErrors.push(args.map(String).join(' ')); };

const { SyncPSEngine } = require('./dist/sync-ps-engine');
const { Dex } = require('pokemon-showdown');

const toID = (text) => String(text || '').toLowerCase().replace(/[^a-z0-9]/g, '');
const REPO = path.resolve(__dirname, '..');

// ── Result bookkeeping ──────────────────────────────────────────────────────
let passed = 0;
let failed = 0;
const failures = [];
function check(name, condition, detail) {
    if (condition) {
        passed++;
        realLog(`  PASS ${name}`);
    } else {
        failed++;
        failures.push(name);
        realLog(`  FAIL ${name}${detail !== undefined ? ` -- ${JSON.stringify(detail)}` : ''}`);
    }
}
function scenario(title, fn) {
    realLog(`\n== ${title}`);
    try {
        fn();
    } catch (err) {
        check(`${title}: ran without throwing`, false, String(err && err.stack || err));
    }
}

// ── Battle harness ──────────────────────────────────────────────────────────
let uid = 0;
function mon(species, opts = {}) {
    const sp = Dex.species.get(species);
    const out = {
        id: `${toID(species)}-${++uid}`,
        name: opts.name || species,
        species,
        level: opts.level ?? 50,
        types: sp.types,
        ability: opts.ability ?? 'Ball Fetch',
        item: opts.item ?? '',
        moves: (opts.moves || ['Splash']).map((m) => ({ id: toID(m), name: m })),
        stats: { ...sp.baseStats },
        evs: { hp: 0, atk: 0, def: 0, spa: 0, spd: 0, spe: 0 },
        ivs: { hp: 31, atk: 31, def: 31, spa: 31, spd: 31, spe: 31 },
        nature: 'Hardy',
        gender: '',
    };
    if (typeof opts.hpFraction === 'number') {
        out.maxHP = 1000;
        out.currentHP = Math.round(opts.hpFraction * 1000);
    }
    return out;
}

const WATCHED_EVENTS = new Set(['BasePower', 'ModifyDamage']);
function installSpy(battle) {
    const rec = { events: [], chances: [] };
    const runEvent = battle.runEvent;
    battle.runEvent = function (eventid, target, source, effect, relayVar, onEffect, fastExit) {
        const out = runEvent.call(this, eventid, target, source, effect, relayVar, onEffect, fastExit);
        if (WATCHED_EVENTS.has(eventid)) {
            rec.events.push({ eventid, attacker: target, defender: source, move: effect && effect.id, input: relayVar, out, turn: this.turn });
        }
        return out;
    };
    const randomChance = battle.randomChance;
    battle.randomChance = function (numerator, denominator) {
        const out = randomChance.call(this, numerator, denominator);
        rec.chances.push({ n: numerator, d: denominator, move: this.activeMove && this.activeMove.id, turn: this.turn });
        return out;
    };
    return rec;
}

function start(p1Team, p2Team, opts = {}) {
    const engine = new SyncPSEngine({ seed: opts.seed ?? 4242, format: opts.format });
    engine.initializeBattle([
        { id: 'p1', name: 'P1', team: p1Team },
        { id: 'p2', name: 'P2', team: p2Team },
    ], { autoTeamPreview: true });
    const battle = engine.battle;
    return { engine, battle, spy: installSpy(battle), startLog: battle.log.slice() };
}

const active = (ctx, side, slot = 0) => ctx.battle[side].active[slot];

function toAction(ctx, side, spec) {
    if (spec && typeof spec === 'object' && spec.switchTo) {
        const idx = ctx.battle[side].pokemon.findIndex((p) => p.species.name === spec.switchTo || p.name === spec.switchTo);
        if (idx < 0) throw new Error(`no ${spec.switchTo} on ${side}`);
        return { type: 'switch', actorPlayerId: side, toIndex: idx };
    }
    if (spec && typeof spec === 'object' && spec.multi) {
        return {
            type: 'multi-choice', actorPlayerId: side,
            choices: spec.multi.map((c, slotIndex) => ({ type: 'move', moveId: toID(c.move), targetLoc: c.target, slotIndex })),
        };
    }
    return { type: 'move', actorPlayerId: side, moveId: toID(spec) };
}

/** One turn; returns the protocol lines it produced. */
function turn(ctx, p1Spec, p2Spec) {
    const from = ctx.battle.log.length;
    const actions = [];
    if (p1Spec !== null) actions.push(toAction(ctx, 'p1', p1Spec));
    if (p2Spec !== null) actions.push(toAction(ctx, 'p2', p2Spec));
    ctx.engine.processTurn(actions);
    return ctx.battle.log.slice(from);
}

const has = (lines, pattern) => lines.some((l) => (pattern instanceof RegExp ? pattern.test(l) : l.includes(pattern)));
const bpOf = (ctx, moveId) => ctx.spy.events.filter((e) => e.eventid === 'BasePower' && e.move === moveId);
const dmgOf = (ctx, moveId) => ctx.spy.events.filter((e) => e.eventid === 'ModifyDamage' && e.move === moveId);
const accOf = (ctx, moveId) => ctx.spy.chances.filter((c) => c.d === 100 && c.move === moveId);
const last = (arr) => arr[arr.length - 1];
const ratio = (rec) => (rec ? rec.out / rec.input : NaN);
// True when a record's output is its input under one PS chainModify(factor),
// with PS's own x/4096 fixed-point rounding (Battle#modify).
const scaled = (rec, factor) => !!rec && rec.input > 0
    && rec.out === (factor === 1 ? rec.input : Math.trunc((rec.input * Math.round(factor * 4096) + 2047) / 4096));
// PS stat formulas, IV 31 / EV 0 / neutral nature.
const hpStat = (base, level) => Math.floor((2 * base + 31) * level / 100) + level + 10;
const otherStat = (base, level) => Math.floor((2 * base + 31) * level / 100) + 5;

// ── Source data ─────────────────────────────────────────────────────────────
const customdex = require('./data/customdex.json');
const extraDex = require(path.join(REPO, 'tauri-app/public/data/custom-overrides/generated/pokedex.extra-pokemon.json'));
const extraMoves = require(path.join(REPO, 'tauri-app/public/data/custom-overrides/generated/moves.extra-pokemon.json'));

function loadPythonSource() {
    const script = [
        'import json, sys',
        "sys.path.insert(0, 'scripts/silkweave')",
        'import silkweave_data as d',
        "print(json.dumps({'species': [{k: s[k] for k in ('id', 'name', 'types', 'stats', 'abilities')} for s in d.SPECIES],"
        + " 'forms': [f['name'] for f in d.PETALURK_FORMS], 'moves': d.MOVES, 'abilities': d.ABILITIES}))",
    ].join('\n');
    for (const exe of ['python', 'python3']) {
        try {
            return JSON.parse(execFileSync(exe, ['-B', '-c', script], { cwd: REPO, encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }));
        } catch {
            // try the next interpreter name
        }
    }
    return null;
}

const STAT_KEYS = ['hp', 'atk', 'def', 'spa', 'spd', 'spe'];
const pySource = loadPythonSource();
const SPECIES = pySource
    ? pySource.species
    : Object.values(extraDex).filter((e) => e.family === 'Silkweave').map((e) => ({
        id: toID(e.name), name: e.name, types: e.types,
        stats: STAT_KEYS.map((k) => e.baseStats[k]), abilities: [e.abilities[0], e.abilities[1], e.abilities.H],
    }));
const SILKWEAVE_ABILITIES = ['Silkcraft', 'Preload', 'Trapwright', 'Elastic Launch', 'Tailor', 'Alluring Silk', 'Night Hunter',
    'Burrow Guard', 'Thread Ambush', 'Waterwalker', 'Air Reservoir', 'Mastermind', 'False Colony', 'Blossom Ambush'];
const SILKWEAVE_MOVES = ['tensionthread', 'ballistasnare', 'trifoldshot', 'slingspark', 'lurelasso', 'nightcast', 'hatchguard',
    'veilpierce', 'ripplestrike', 'bellshelter', 'falsesignal', 'coverbreak', 'petalpincer'];

realLog(pySource
    ? `Species source: scripts/silkweave/silkweave_data.py (${SPECIES.length} species)`
    : `Species source: python unavailable, using pokedex.extra-pokemon.json (${SPECIES.length} species)`);

// ════════════════════════════════════════════════════════════════════════════
scenario('Engine shares one dex with every battle', () => {
    const ctx = start([mon('Snorlax')], [mon('Snorlax')]);
    check('battle.dex.data is the patched global Dex.data', ctx.battle.dex.data === Dex.data);
    check('17 Silkweave species in source', SPECIES.length === 17, SPECIES.length);
});

scenario('Data packs agree with the python source', () => {
    let mismatches = [];
    for (const s of SPECIES) {
        for (const [label, db] of [['customdex', customdex.species], ['extra', extraDex]]) {
            const e = db[s.id];
            if (!e) { mismatches.push(`${label}:${s.id} missing`); continue; }
            if (JSON.stringify(STAT_KEYS.map((k) => e.baseStats[k])) !== JSON.stringify(s.stats)) mismatches.push(`${label}:${s.id} stats`);
            if (JSON.stringify(e.types) !== JSON.stringify(s.types)) mismatches.push(`${label}:${s.id} types`);
            if (JSON.stringify([e.abilities[0], e.abilities[1], e.abilities.H]) !== JSON.stringify(s.abilities)) mismatches.push(`${label}:${s.id} abilities`);
        }
    }
    check('species stats/types/abilities identical in source, customdex.json and extra pack', mismatches.length === 0, mismatches);
    const missingMoves = SILKWEAVE_MOVES.filter((id) => !customdex.moves[id] || !extraMoves[id]);
    check('all 13 moves present in both packs', missingMoves.length === 0, missingMoves);
});

scenario('Every Silkweave ability is a full Dex entry', () => {
    let expectedNum = -22101;
    for (const name of SILKWEAVE_ABILITIES) {
        const a = Dex.abilities.get(name);
        check(`${name}: exists, Custom, num ${expectedNum}, has text`,
            a.exists && a.isNonstandard === 'Custom' && a.num === expectedNum && !!a.desc && !!a.shortDesc,
            { exists: a.exists, num: a.num, isNonstandard: a.isNonstandard });
        expectedNum--;
    }
});

// ── Species ─────────────────────────────────────────────────────────────────
for (const s of SPECIES) {
    scenario(`Species ${s.name}`, () => {
        const sp = Dex.species.get(s.name);
        const packNum = extraDex[s.id] && extraDex[s.id].num;
        check(`${s.name}: in engine dex with pack num ${packNum}`, sp.exists && sp.num === packNum && sp.num > 3100, { exists: sp.exists, num: sp.num });
        check(`${s.name}: types ${s.types.join('/')}`, JSON.stringify(sp.types) === JSON.stringify(s.types), sp.types);
        check(`${s.name}: base stats ${s.stats.join(',')}`, JSON.stringify(STAT_KEYS.map((k) => sp.baseStats[k])) === JSON.stringify(s.stats), sp.baseStats);
        check(`${s.name}: abilities ${s.abilities.join(' / ')}`,
            JSON.stringify([sp.abilities[0], sp.abilities[1], sp.abilities.H]) === JSON.stringify(s.abilities) && s.abilities.every((a) => Dex.abilities.get(a).exists),
            sp.abilities);

        const level = 50;
        const ctx = start([mon(s.name, { ability: s.abilities[2], moves: ['Tackle'] })], [mon('Snorlax', { moves: ['Bite'] })]);
        const me = active(ctx, 'p1');
        const statsOk = me.maxhp === hpStat(s.stats[0], level)
            && STAT_KEYS.slice(1).every((k, i) => me.storedStats[k] === otherStat(s.stats[i + 1], level));
        check(`${s.name}: battle stats come from its base stats (not ad-hoc)`, statsOk && me.species.name === s.name, { maxhp: me.maxhp, stored: me.storedStats });
        check(`${s.name}: battles with its hidden ability ${s.abilities[2]}`, me.ability === toID(s.abilities[2]), me.ability);
        const foe = active(ctx, 'p2');
        const lines = turn(ctx, 'Tackle', 'Bite');
        check(`${s.name}: trades hits in a real turn`, has(lines, `|move|p1a: ${s.name}|Tackle`) && foe.hp < foe.maxhp && me.hp < me.maxhp,
            { foeHp: foe.hp, myHp: me.hp });
    });
}

scenario('Petalurk cosmetic formes', () => {
    const base = Dex.species.get('Petalurk');
    for (const forme of ['Petalurk-Cherry', 'Petalurk-Buttercup', 'Petalurk-Autumn']) {
        const sp = Dex.species.get(forme);
        check(`${forme}: resolves as a forme of Petalurk`, sp.exists && sp.name === forme && sp.baseSpecies === 'Petalurk' && sp.num === base.num,
            { exists: sp.exists, name: sp.name, baseSpecies: sp.baseSpecies });
        check(`${forme}: same types, stats and abilities as Petalurk`,
            JSON.stringify([sp.types, sp.baseStats, sp.abilities]) === JSON.stringify([base.types, base.baseStats, base.abilities]));
        const ctx = start([mon(forme, { ability: 'Blossom Ambush', moves: ['Petal Pincer'] })], [mon('Snorlax', { moves: ['Bite'] })]);
        const me = active(ctx, 'p1');
        const foe = active(ctx, 'p2');
        const lines = turn(ctx, 'Petal Pincer', 'Bite');
        // PS shows a cosmetic forme under its base name (like Gastrodon-East);
        // the forme travels in the switch details.
        check(`${forme}: battles as that forme with Petalurk's stats`,
            me.species.name === forme && me.maxhp === hpStat(90, 50) && has(ctx.startLog, `|switch|p1a: Petalurk|${forme}, L50`)
            && has(lines, '|move|p1a: Petalurk|Petal Pincer') && foe.hp < foe.maxhp,
            { species: me.species.name, maxhp: me.maxhp, switchLine: ctx.startLog.find((l) => l.startsWith('|switch|p1a')) });
        check(`${forme}: not ad-hoc registered by the engine`, !Dex.data.Pokedex[toID(forme)] && !engineErrors.some((e) => e.includes(forme)));
    }
});

// ── Moves ───────────────────────────────────────────────────────────────────
scenario('Tension Thread', () => {
    const ctx = start([mon('Tensilk', { moves: ['Tension Thread'] })], [mon('Snorlax')]);
    turn(ctx, 'Tension Thread', 'Splash');
    const b = active(ctx, 'p1').boosts;
    check('Tension Thread: Attack +1 and Speed +1', b.atk === 1 && b.spe === 1, b);
});

scenario('Ballista Snare', () => {
    const move = Dex.moves.get('ballistasnare');
    check('Ballista Snare data: 120 BP, priority -4, no contact', move.basePower === 120 && move.priority === -4 && !move.flags.contact);

    let ctx = start([mon('Arbaloom', { moves: ['Ballista Snare', 'Splash'] })], [mon('Jolteon', { moves: ['Tackle', 'Growl', 'Pain Split'], item: 'Rocky Helmet' })]);
    let foe = active(ctx, 'p2');
    let lines = turn(ctx, 'Ballista Snare', 'Tackle');
    check('succeeds after the target damaged the user: target hit', has(lines, '|move|p1a: Arbaloom|Ballista Snare|p2a: Jolteon') && foe.hp < foe.maxhp && !has(lines, '|-fail|p1a'));
    check('on success the target loses 1 Speed stage', foe.boosts.spe === -1, foe.boosts);
    check('no contact: Rocky Helmet does not hurt the user', !has(lines, /Rocky Helmet/), lines.filter((l) => /Rocky/.test(l)));

    ctx = start([mon('Arbaloom', { moves: ['Ballista Snare', 'Splash'] })], [mon('Jolteon', { moves: ['Tackle', 'Growl'] })]);
    foe = active(ctx, 'p2');
    lines = turn(ctx, 'Ballista Snare', 'Growl');
    check('fails when the target only used a status move', has(lines, '|-fail|p1a: Arbaloom') && foe.hp === foe.maxhp && foe.boosts.spe === 0);

    ctx = start([mon('Arbaloom', { moves: ['Ballista Snare', 'Splash'] })], [mon('Jolteon', { moves: ['Tackle', 'Growl'] })]);
    foe = active(ctx, 'p2');
    turn(ctx, 'Splash', 'Tackle');
    const hpBefore = foe.hp;
    lines = turn(ctx, 'Ballista Snare', 'Growl');
    check('fails when the damage was on an earlier turn', has(lines, '|-fail|p1a: Arbaloom') && foe.hp === hpBefore);

    ctx = start([mon('Arbaloom', { moves: ['Ballista Snare'] })], [mon('Pichu', { moves: ['Pain Split'] })]);
    const me = active(ctx, 'p1');
    foe = active(ctx, 'p2');
    lines = turn(ctx, 'Ballista Snare', 'Pain Split');
    check('indirect HP loss from the target (Pain Split) does not count', me.hp < me.maxhp && has(lines, '|-fail|p1a: Arbaloom'), { hp: me.hp });

    ctx = start([mon('Arbaloom', { moves: ['Ballista Snare'], level: 5 })], [mon('Machamp', { moves: ['Close Combat'], level: 100 })]);
    lines = turn(ctx, 'Ballista Snare', 'Close Combat');
    check('a user knocked out by the hit never fires', active(ctx, 'p1').fainted && !has(lines, '|move|p1a: Arbaloom|Ballista Snare'));

    // Doubles: damage from a different foe does not count.
    ctx = start(
        [mon('Arbaloom', { moves: ['Ballista Snare', 'Splash'] }), mon('Snorlax', { moves: ['Splash'] })],
        [mon('Jolteon', { moves: ['Tackle', 'Splash'] }), mon('Raichu', { moves: ['Splash'] })],
        { format: 'gen9doublescustomgame' });
    const raichu = active(ctx, 'p2', 1);
    const jolteon = active(ctx, 'p2', 0);
    lines = turn(ctx, { multi: [{ move: 'Ballista Snare', target: 2 }, { move: 'Splash' }] }, { multi: [{ move: 'Tackle', target: 1 }, { move: 'Splash' }] });
    check('doubles: fails against a foe that did not hit the user (other attacker hit it)',
        has(lines, '|move|p2a: Jolteon|Tackle|p1a: Arbaloom') && has(lines, '|-fail|p1a: Arbaloom') && raichu.hp === raichu.maxhp);
    lines = turn(ctx, { multi: [{ move: 'Ballista Snare', target: 1 }, { move: 'Splash' }] }, { multi: [{ move: 'Tackle', target: 1 }, { move: 'Splash' }] });
    check('doubles: succeeds against the foe that hit it', has(lines, '|move|p1a: Arbaloom|Ballista Snare|p2a: Jolteon') && jolteon.hp < jolteon.maxhp && !has(lines, '|-fail|p1a'));
});

scenario('Trifold Shot', () => {
    const move = Dex.moves.get('trifoldshot');
    check('Trifold Shot data: critRatio 2, no contact', move.critRatio === 2 && !move.flags.contact);
    const ctx = start([mon('Triarac', { moves: ['Trifold Shot', 'Iron Head'] })], [mon('Snorlax', { item: 'Rocky Helmet' })]);
    const lines = turn(ctx, 'Trifold Shot', 'Splash');
    turn(ctx, 'Iron Head', 'Splash');
    const crit = (id) => ctx.spy.chances.filter((c) => c.move === id && c.n === 1 && [24, 8, 2, 1].includes(c.d)).map((c) => c.d);
    check('crit roll for Trifold Shot is 1/8 (stage 2)', crit('trifoldshot')[0] === 8, crit('trifoldshot'));
    check('control: Iron Head rolls 1/24 (stage 1)', crit('ironhead')[0] === 24, crit('ironhead'));
    check('no contact: Rocky Helmet stays silent', !has(lines, /Rocky Helmet/));
});

scenario('Slingspark', () => {
    let ctx = start([mon('Slingloom', { moves: ['Slingspark'] })], [mon('Snorlax', { moves: ['Splash', 'Protect'] })]);
    turn(ctx, 'Slingspark', 'Splash');
    check('lowers the user\'s Speed by 1 after a hit', active(ctx, 'p1').boosts.spe === -1 && active(ctx, 'p2').hp < active(ctx, 'p2').maxhp);
    ctx = start([mon('Slingloom', { moves: ['Slingspark'] })], [mon('Snorlax', { moves: ['Protect'] })]);
    turn(ctx, 'Slingspark', 'Protect');
    check('no Speed drop when the hit is blocked', active(ctx, 'p1').boosts.spe === 0);
});

scenario('Lure Lasso', () => {
    let ctx = start([mon('Bolaselle', { moves: ['Lure Lasso', 'Splash'] }), mon('Silkbit')], [mon('Snorlax', { moves: ['Splash'] }), mon('Chansey')]);
    turn(ctx, 'Lure Lasso', 'Splash');
    const snorlax = active(ctx, 'p2');
    check('target is trapped while the user stays in', !!snorlax.volatiles.trapped && ctx.engine.getRequest('p2').active[0].trapped === true);
    const errorsBefore = engineErrors.length;
    turn(ctx, 'Splash', { switchTo: 'Chansey' });
    check('trapped target cannot switch (engine choice rejected)', active(ctx, 'p2').species.name === 'Snorlax'
        && engineErrors.slice(errorsBefore).some((e) => e.includes('Choice failed for p2')));
    turn(ctx, { switchTo: 'Silkbit' }, 'Splash');
    check('trap ends when the user switches out', !snorlax.volatiles.trapped && !ctx.engine.getRequest('p2').active[0].trapped);
    turn(ctx, 'Splash', { switchTo: 'Chansey' });
    check('freed target switches out normally', active(ctx, 'p2').species.name === 'Chansey');

    ctx = start([mon('Bolaselle', { moves: ['Lure Lasso'] })], [mon('Gengar', { moves: ['Splash'] }), mon('Chansey')]);
    turn(ctx, 'Lure Lasso', 'Splash');
    check('Ghost type is hit but escapes the trap', active(ctx, 'p2').hp < active(ctx, 'p2').maxhp && !active(ctx, 'p2').volatiles.trapped
        && !ctx.engine.getRequest('p2').active[0].trapped);
    turn(ctx, 'Lure Lasso', { switchTo: 'Chansey' });
    check('Ghost type switches out freely', active(ctx, 'p2').species.name === 'Chansey');

    ctx = start([mon('Bolaselle', { moves: ['Lure Lasso'] })], [mon('Snorlax', { item: 'Shed Shell', moves: ['Splash'] }), mon('Chansey')]);
    turn(ctx, 'Lure Lasso', 'Splash');
    check('Shed Shell holder is not trapped', !ctx.engine.getRequest('p2').active[0].trapped);
    turn(ctx, 'Lure Lasso', { switchTo: 'Chansey' });
    check('Shed Shell holder switches out', active(ctx, 'p2').species.name === 'Chansey');

    ctx = start([mon('Bolaselle', { moves: ['Lure Lasso'] })], [mon('Snorlax', { moves: ['Protect'] })]);
    turn(ctx, 'Lure Lasso', 'Protect');
    check('no trap through Protect', !active(ctx, 'p2').volatiles.trapped);
});

scenario('Nightcast', () => {
    check('Nightcast data: no contact, 100% Speed -1', !Dex.moves.get('nightcast').flags.contact && Dex.moves.get('nightcast').secondary.boosts.spe === -1);
    for (const twoTurn of ['Fly', 'Bounce']) {
        let ctx = start([mon('Ogranet', { moves: ['Nightcast', 'Tackle'] })], [mon('Aerodactyl', { moves: [twoTurn], item: 'Rocky Helmet' })]);
        const aero = active(ctx, 'p2');
        let lines = turn(ctx, 'Nightcast', twoTurn);
        check(`hits a target mid-${twoTurn}`, !!aero.volatiles[toID(twoTurn)] && aero.hp < aero.maxhp && !has(lines, '|-miss|'), { hp: aero.hp, lines: lines.filter((l) => /miss|damage/.test(l)) });
        check(`lowers the ${twoTurn} user's Speed`, aero.boosts.spe === -1);
        if (twoTurn === 'Fly') check('no contact: Rocky Helmet stays silent', !has(lines, /Rocky Helmet/));
        ctx = start([mon('Ogranet', { moves: ['Nightcast', 'Tackle'] })], [mon('Aerodactyl', { moves: [twoTurn] })]);
        lines = turn(ctx, 'Tackle', twoTurn);
        check(`control: Tackle misses a target mid-${twoTurn}`, has(lines, '|-miss|p1a: Ogranet'));
    }
    const ctx = start([mon('Ogranet', { moves: ['Nightcast'] })], [mon('Aerodactyl', { moves: ['Dig'] })]);
    const lines = turn(ctx, 'Nightcast', 'Dig');
    check('still misses a target underground (Dig)', has(lines, '|-miss|p1a: Ogranet') && active(ctx, 'p2').hp === active(ctx, 'p2').maxhp);
});

scenario('Hatch Guard', () => {
    check('Hatch Guard data: priority +4 stalling move', Dex.moves.get('hatchguard').priority === 4 && Dex.moves.get('hatchguard').stallingMove === true);
    const fresh = (foeMoves, seed) => start([mon('Bastilid', { moves: ['Hatch Guard', 'Splash'] })], [mon('Jolteon', { moves: foeMoves })], { seed });

    let ctx = fresh(['Tackle']);
    let lines = turn(ctx, 'Hatch Guard', 'Tackle');
    check('blocks a contact move', has(lines, '|-activate|p1a: Bastilid|move: Protect') && active(ctx, 'p1').hp === active(ctx, 'p1').maxhp);
    check('contact attacker loses 1 Attack stage', active(ctx, 'p2').boosts.atk === -1);

    ctx = fresh(['Water Gun']);
    lines = turn(ctx, 'Hatch Guard', 'Water Gun');
    check('blocks a non-contact move without an Attack drop', has(lines, 'move: Protect') && active(ctx, 'p1').hp === active(ctx, 'p1').maxhp && active(ctx, 'p2').boosts.atk === 0);

    // Bastilid is Steel (immune to Toxic), so the status case uses Hatchit.
    ctx = start([mon('Hatchit', { moves: ['Hatch Guard'] })], [mon('Jolteon', { moves: ['Toxic'] })]);
    lines = turn(ctx, 'Hatch Guard', 'Toxic');
    check('blocks status moves (Protect, not King\'s Shield)', has(lines, '|-activate|p1a: Hatchit|move: Protect') && !active(ctx, 'p1').status);
    ctx = start([mon('Hatchit', { moves: ["King's Shield"] })], [mon('Jolteon', { moves: ['Toxic'] })]);
    turn(ctx, "King's Shield", 'Toxic');
    check("control: King's Shield lets Toxic through", active(ctx, 'p1').status === 'tox', active(ctx, 'p1').status);

    ctx = fresh(['Feint']);
    lines = turn(ctx, 'Hatch Guard', 'Feint');
    check('Feint breaks through and lifts the guard', has(lines, '|-activate|p1a: Bastilid|move: Feint') && active(ctx, 'p1').hp < active(ctx, 'p1').maxhp
        && !active(ctx, 'p1').volatiles.hatchguard);

    let fails = 0;
    let holds = 0;
    for (let seed = 1; seed <= 30; seed++) {
        ctx = fresh(['Tackle'], seed);
        turn(ctx, 'Hatch Guard', 'Tackle');
        lines = turn(ctx, 'Hatch Guard', 'Tackle');
        if (has(lines, '|-fail|p1a: Bastilid')) fails++;
        else if (has(lines, '|-activate|p1a: Bastilid|move: Protect')) holds++;
    }
    check('consecutive use: second guard often fails (stall counter)', fails > holds && holds > 0 && fails + holds === 30, { fails, holds });

    let alwaysHolds = true;
    for (let seed = 1; seed <= 10; seed++) {
        ctx = fresh(['Tackle'], seed);
        turn(ctx, 'Hatch Guard', 'Tackle');
        turn(ctx, 'Splash', 'Tackle');
        lines = turn(ctx, 'Hatch Guard', 'Tackle');
        if (!has(lines, '|-activate|p1a: Bastilid|move: Protect')) alwaysHolds = false;
    }
    check('a turn off resets the stall counter (10/10 hold)', alwaysHolds);
});

scenario('Veil Pierce', () => {
    const foe = (moves) => mon('Hippowdon', { moves, ability: 'Ball Fetch' });
    let ctx = start([mon('Pursnare', { moves: ['Veil Pierce', 'Shadow Punch', 'Splash'] })], [foe(['Substitute', 'Splash'])]);
    turn(ctx, 'Splash', 'Substitute');
    const hippo = active(ctx, 'p2');
    const hpBehindSub = hippo.hp;
    turn(ctx, 'Veil Pierce', 'Splash');
    check('ignores Substitute: real HP damage, doll intact', hippo.hp < hpBehindSub && !!hippo.volatiles.substitute);
    const hpAfterPierce = hippo.hp;
    turn(ctx, 'Shadow Punch', 'Splash');
    check('control: Shadow Punch hits the Substitute instead', hippo.hp === hpAfterPierce);

    ctx = start([mon('Pursnare', { moves: ['Veil Pierce', 'Shadow Punch', 'Splash'] })], [foe(['Reflect', 'Splash'])]);
    turn(ctx, 'Splash', 'Reflect');
    turn(ctx, 'Veil Pierce', 'Splash');
    turn(ctx, 'Shadow Punch', 'Splash');
    check('ignores Reflect (damage modifier 1.0)', scaled(last(dmgOf(ctx, 'veilpierce')), 1), last(dmgOf(ctx, 'veilpierce')) && ratio(last(dmgOf(ctx, 'veilpierce'))));
    check('control: Reflect halves Shadow Punch', scaled(last(dmgOf(ctx, 'shadowpunch')), 0.5), ratio(last(dmgOf(ctx, 'shadowpunch'))));

    ctx = start([mon('Pursnare', { moves: ['Veil Pierce', 'Shadow Punch', 'Splash'] })], [foe(['Snowscape', 'Aurora Veil', 'Splash'])]);
    turn(ctx, 'Splash', 'Snowscape');
    turn(ctx, 'Splash', 'Aurora Veil');
    check('Aurora Veil is up', !!ctx.battle.p2.sideConditions.auroraveil);
    turn(ctx, 'Veil Pierce', 'Splash');
    turn(ctx, 'Shadow Punch', 'Splash');
    check('ignores Aurora Veil (damage modifier 1.0)', scaled(last(dmgOf(ctx, 'veilpierce')), 1), ratio(last(dmgOf(ctx, 'veilpierce'))));
    check('control: Aurora Veil halves Shadow Punch', scaled(last(dmgOf(ctx, 'shadowpunch')), 0.5), ratio(last(dmgOf(ctx, 'shadowpunch'))));

    ctx = start([mon('Pursnare', { moves: ['Veil Pierce'] })], [foe(['Protect'])]);
    const lines = turn(ctx, 'Veil Pierce', 'Protect');
    check('does NOT go through Protect', has(lines, '|-activate|p2a: Hippowdon|move: Protect') && active(ctx, 'p2').hp === active(ctx, 'p2').maxhp);
});

function secondaryRate(user, moveName, stat, trials) {
    let drops = 0;
    let hits = 0;
    for (let seed = 1; seed <= trials; seed++) {
        const ctx = start([mon(user, { moves: [moveName] })], [mon('Snorlax', { level: 70 })], { seed });
        turn(ctx, moveName, 'Splash');
        const foe = active(ctx, 'p2');
        if (foe.hp < foe.maxhp) hits++;
        if (foe.boosts[stat] === -1) drops++;
    }
    return { drops, hits };
}

scenario('Ripple Strike', () => {
    const move = Dex.moves.get('ripplestrike');
    check('Ripple Strike data: 30% Speed -1, contact', move.secondary.chance === 30 && move.secondary.boosts.spe === -1 && !!move.flags.contact);
    const { drops, hits } = secondaryRate('Skimlet', 'Ripple Strike', 'spe', 40);
    check('Speed drop lands on some hits but not all (40 seeded battles)', hits === 40 && drops >= 4 && drops <= 24, { drops, hits });
});

scenario('Petal Pincer', () => {
    const move = Dex.moves.get('petalpincer');
    check('Petal Pincer data: 30% Attack -1, contact', move.secondary.chance === 30 && move.secondary.boosts.atk === -1 && !!move.flags.contact);
    const { drops, hits } = secondaryRate('Petalurk', 'Petal Pincer', 'atk', 40);
    check('Attack drop lands on some hits but not all (40 seeded battles)', hits === 40 && drops >= 4 && drops <= 24, { drops, hits });
});

scenario('Bell Shelter', () => {
    const shelter = (opts, foe) => start([mon('Bellubble', { moves: ['Bell Shelter', 'Amnesia'], ...opts })], [foe || mon('Snorlax')]);
    let ctx = shelter({ hpFraction: 0.4 });
    let me = active(ctx, 'p1');
    let before = me.hp;
    turn(ctx, 'Bell Shelter', 'Splash');
    check('heals 1/3 of max HP', Math.abs((me.hp - before) - me.maxhp / 3) <= 1, { healed: me.hp - before, maxhp: me.maxhp });
    check('raises Sp. Def by 1', me.boosts.spd === 1);

    ctx = shelter({ hpFraction: 0.3 }, mon('Politoed', { ability: 'Drizzle' }));
    me = active(ctx, 'p1');
    before = me.hp;
    turn(ctx, 'Bell Shelter', 'Splash');
    check('heals 1/2 in rain', ctx.battle.field.weather === 'raindance' && Math.abs((me.hp - before) - me.maxhp / 2) <= 1, { healed: me.hp - before, maxhp: me.maxhp });

    ctx = shelter({ hpFraction: 0.3, item: 'Utility Umbrella' }, mon('Politoed', { ability: 'Drizzle' }));
    me = active(ctx, 'p1');
    before = me.hp;
    turn(ctx, 'Bell Shelter', 'Splash');
    check('Utility Umbrella holder heals only 1/3 in rain', Math.abs((me.hp - before) - me.maxhp / 3) <= 1, { healed: me.hp - before });

    ctx = shelter({});
    me = active(ctx, 'p1');
    let lines = turn(ctx, 'Bell Shelter', 'Splash');
    check('full HP: still succeeds through the Sp. Def raise', me.boosts.spd === 1 && !has(lines, '|-fail|p1a'));

    ctx = shelter({});
    me = active(ctx, 'p1');
    for (let i = 0; i < 3; i++) turn(ctx, 'Amnesia', 'Splash');
    lines = turn(ctx, 'Bell Shelter', 'Splash');
    check('full HP and +6 Sp. Def: fails', me.boosts.spd === 6 && has(lines, '|-fail|p1a: Bellubble'), lines);

    ctx = shelter({ hpFraction: 0.5 });
    me = active(ctx, 'p1');
    for (let i = 0; i < 3; i++) turn(ctx, 'Amnesia', 'Splash');
    before = me.hp;
    lines = turn(ctx, 'Bell Shelter', 'Splash');
    check('+6 Sp. Def but hurt: heals, does not fail', me.hp > before && !has(lines, '|-fail|p1a'));
});

scenario('False Signal', () => {
    const run = (foeSpecies, foeMove) => {
        const ctx = start([mon('Portiarch', { ability: 'Anticipation', moves: ['False Signal'] })], [mon(foeSpecies, { moves: [foeMove] })]);
        turn(ctx, 'False Signal', foeMove);
        return last(bpOf(ctx, 'falsesignal'));
    };
    check('120 BP when the target used a status move first', run('Jolteon', 'Growl').input === 120);
    check('80 BP when the target used an attack first', run('Jolteon', 'Tackle').input === 80);
    check('80 BP when the target has not moved yet', run('Snorlax', 'Growl').input === 80);
    check('80 BP when the target\'s status move failed', run('Jolteon', 'Sleep Talk').input === 80);
});

scenario('Cover Break', () => {
    const ctx = start([mon('Myrmidot', { moves: ['Cover Break'] }), mon('Silkbit')], [mon('Snorlax')]);
    turn(ctx, 'Cover Break', 'Splash');
    check('hits, then asks for a switch', active(ctx, 'p2').hp < active(ctx, 'p2').maxhp && ctx.engine.needsForceSwitch('p1'));
    const res = ctx.engine.forceSwitch('p1', 1);
    check('user switches out like U-turn', res.success && active(ctx, 'p1').species.name === 'Silkbit');
});

// ── Abilities ───────────────────────────────────────────────────────────────
scenario('Silkcraft', () => {
    const moves = ['String Shot', 'Electroweb', 'Hammer Arm', 'Stone Edge', 'Sticky Web'];
    const run = (ability) => {
        const ctx = start([mon('Silkbit', { ability, moves, level: 100 })], [mon('Snorlax', { level: 100 })]);
        for (const m of moves) turn(ctx, m, 'Splash');
        return (id) => accOf(ctx, id).map((c) => c.n);
    };
    const silk = run('Silkcraft');
    const base = run('Run Away');
    check('String Shot (target Speed drop): 95 -> 114', silk('stringshot')[0] === 114 && base('stringshot')[0] === 95, [silk('stringshot'), base('stringshot')]);
    check('Electroweb (secondary Speed drop): 95 -> 114', silk('electroweb')[0] === 114 && base('electroweb')[0] === 95, [silk('electroweb'), base('electroweb')]);
    check('Hammer Arm (lowers the USER\'s Speed): unchanged', silk('hammerarm')[0] === 90 && base('hammerarm')[0] === 90, silk('hammerarm'));
    check('Stone Edge (no Speed drop): unchanged', silk('stoneedge')[0] === 80, silk('stoneedge'));
    check('Sticky Web (no accuracy check): no roll at all', silk('stickyweb').length === 0, silk('stickyweb'));
});

scenario('Preload', () => {
    const P = (extra) => start([mon('Tensilk', { ability: 'Preload', moves: ['Tension Thread', 'Tackle', 'Growl', 'Curse', 'Power-Up Punch'] }), mon('Silkbit')],
        [mon('Snorlax', { level: 100, ...extra })]);
    let ctx = P();
    const tensilk = active(ctx, 'p1');
    turn(ctx, 'Growl', 'Splash');
    check('a move that raises nothing does not arm', !tensilk.volatiles.preloadcharge);
    let lines = turn(ctx, 'Tension Thread', 'Splash');
    check('first self-raise arms it', !!tensilk.volatiles.preloadcharge && has(lines, '|-activate|p1a: Tensilk|ability: Preload'));
    turn(ctx, 'Tackle', 'Splash');
    check('next damaging move: 40 -> 52 BP (x1.3)', last(bpOf(ctx, 'tackle')).out === 52, last(bpOf(ctx, 'tackle')));
    check('charge is spent by that move', !tensilk.volatiles.preloadcharge);
    turn(ctx, 'Tackle', 'Splash');
    check('the move after is back to 40', last(bpOf(ctx, 'tackle')).out === 40);
    turn(ctx, 'Tension Thread', 'Splash');
    turn(ctx, 'Tackle', 'Splash');
    check('once per entry: a second raise does not re-arm', !tensilk.volatiles.preloadcharge && last(bpOf(ctx, 'tackle')).out === 40);

    ctx = P();
    turn(ctx, 'Tension Thread', 'Splash');
    turn(ctx, { switchTo: 'Silkbit' }, 'Splash');
    turn(ctx, { switchTo: 'Tensilk' }, 'Splash');
    turn(ctx, 'Tackle', 'Splash');
    check('charge is lost on switching out', last(bpOf(ctx, 'tackle')).out === 40);
    turn(ctx, 'Tension Thread', 'Splash');
    turn(ctx, 'Tackle', 'Splash');
    check('a new entry can arm again', last(bpOf(ctx, 'tackle')).out === 52);

    ctx = P();
    turn(ctx, 'Curse', 'Splash');
    check('move.self boosts (non-Ghost Curse) arm it', !!active(ctx, 'p1').volatiles.preloadcharge);
    turn(ctx, 'Growl', 'Splash');
    turn(ctx, 'Tackle', 'Splash');
    check('a status move in between does not spend it', last(bpOf(ctx, 'tackle')).out === 52);

    ctx = P();
    turn(ctx, 'Power-Up Punch', 'Splash');
    turn(ctx, 'Tackle', 'Splash');
    check('Power-Up Punch arms for the NEXT move only', last(bpOf(ctx, 'poweruppunch')).out === 40 && last(bpOf(ctx, 'tackle')).out === 52,
        [last(bpOf(ctx, 'poweruppunch')).out, last(bpOf(ctx, 'tackle')).out]);
});

scenario('Trapwright', () => {
    let ctx = start([mon('Arbaloom', { ability: 'Trapwright' }), mon('Silkbit')], [mon('Jolteon', { moves: ['Water Gun', 'Tackle', 'Double Kick', 'Splash'] })]);
    const jolt = active(ctx, 'p2');
    turn(ctx, 'Splash', 'Water Gun');
    check('a non-contact hit does not trigger', jolt.hp === jolt.maxhp && jolt.boosts.spe === 0);
    let lines = turn(ctx, 'Splash', 'Tackle');
    const eighth = Math.floor(jolt.maxhp / 8);
    check('first contact hit: attacker loses 1/8 max HP', jolt.maxhp - jolt.hp === eighth && has(lines, '|-activate|p1a: Arbaloom|ability: Trapwright'), { lost: jolt.maxhp - jolt.hp, eighth });
    check('first contact hit: attacker loses 1 Speed stage', jolt.boosts.spe === -1);
    turn(ctx, 'Splash', 'Tackle');
    check('second contact hit in the same entry: nothing', jolt.maxhp - jolt.hp === eighth && jolt.boosts.spe === -1);
    turn(ctx, { switchTo: 'Silkbit' }, 'Splash');
    turn(ctx, { switchTo: 'Arbaloom' }, 'Splash');
    turn(ctx, 'Splash', 'Tackle');
    check('resets after switching out and back in', jolt.maxhp - jolt.hp === 2 * eighth && jolt.boosts.spe === -2, { lost: jolt.maxhp - jolt.hp });

    ctx = start([mon('Arbaloom', { ability: 'Trapwright' })], [mon('Jolteon', { moves: ['Double Kick'] })]);
    const jolt2 = active(ctx, 'p2');
    lines = turn(ctx, 'Splash', 'Double Kick');
    check('multi-hit contact: triggers once', lines.filter((l) => l.startsWith('|-activate|') && l.includes('ability: Trapwright')).length === 1
        && jolt2.maxhp - jolt2.hp === Math.floor(jolt2.maxhp / 8) && jolt2.boosts.spe === -1);
});

scenario('Elastic Launch', () => {
    const user = () => mon('Slingloom', { ability: 'Elastic Launch', moves: ['Tackle', 'Glare', 'Splash'] });
    let ctx = start([user()], [mon('Snorlax', { moves: ['Splash', 'Trick Room', 'Tackle'] })]);
    turn(ctx, 'Tackle', 'Splash');
    check('slower target: 40 -> 48 BP (x1.2)', last(bpOf(ctx, 'tackle')).out === 48);
    turn(ctx, 'Splash', 'Trick Room');
    const lines = turn(ctx, 'Tackle', 'Tackle');
    const order = [lines.findIndex((l) => l.startsWith('|move|p2a')), lines.findIndex((l) => l.startsWith('|move|p1a'))];
    check('under Trick Room the slower foe moves first...', !!ctx.battle.field.pseudoWeather.trickroom && order[0] >= 0 && order[0] < order[1], order);
    check('...and the boost still applies (stat Speed, not turn order)', last(bpOf(ctx, 'tackle').filter((e) => e.attacker.side.id === 'p1')).out === 48);

    ctx = start([user()], [mon('Regieleki')]);
    turn(ctx, 'Tackle', 'Splash');
    check('faster target: no boost', last(bpOf(ctx, 'tackle')).out === 40);

    ctx = start([user()], [mon('Slingloom', { ability: 'Volt Absorb' })]);
    turn(ctx, 'Tackle', 'Splash');
    check('equal Speed: no boost', last(bpOf(ctx, 'tackle').filter((e) => e.attacker.side.id === 'p1')).out === 40);

    ctx = start([user()], [mon('Ninjask')]);
    turn(ctx, 'Tackle', 'Splash');
    const before = last(bpOf(ctx, 'tackle')).out;
    turn(ctx, 'Glare', 'Splash');
    turn(ctx, 'Tackle', 'Splash');
    check('faster target paralyzed below the user: boost (modified Speed)', before === 40 && active(ctx, 'p2').status === 'par'
        && last(bpOf(ctx, 'tackle')).out === 48, [before, last(bpOf(ctx, 'tackle')).out]);
});

scenario('Tailor', () => {
    const endTurn = (ctx, cond) => {
        for (let t = 0; t < 12; t++) {
            const lines = turn(ctx, 'Splash', 'Splash');
            if (has(lines, new RegExp(`\\|-sideend\\|p1: P1\\|(move: )?${cond}`))) return ctx.battle.turn - 1;
        }
        return -1;
    };
    const loom = (ability, item) => start([mon('Loomlet', { ability, item, moves: ['Reflect', 'Light Screen', 'Safeguard', 'Splash'] })], [mon('Snorlax', { moves: ['Splash', 'Reflect'] })]);
    let ctx = loom('Tailor');
    turn(ctx, 'Reflect', 'Splash');
    check('Reflect lasts 7 turns', ctx.battle.p1.sideConditions.reflect.duration === 6 && endTurn(ctx, 'Reflect') === 7, ctx.battle.p1.sideConditions.reflect);
    ctx = loom('Tailor');
    turn(ctx, 'Light Screen', 'Splash');
    check('Light Screen lasts 7 turns', endTurn(ctx, 'Light Screen') === 7);
    ctx = loom('Tailor');
    turn(ctx, 'Safeguard', 'Splash');
    check('Safeguard lasts 7 turns', endTurn(ctx, 'Safeguard') === 7);
    ctx = loom('Tailor', 'Light Clay');
    turn(ctx, 'Reflect', 'Splash');
    check('Light Clay\'s 8 turns take precedence', endTurn(ctx, 'Reflect') === 8);
    ctx = loom('Swarm');
    turn(ctx, 'Reflect', 'Splash');
    check('control: without Tailor Reflect lasts 5', endTurn(ctx, 'Reflect') === 5);
    ctx = loom('Tailor');
    turn(ctx, 'Splash', 'Reflect');
    check('a foe\'s Reflect is not extended', ctx.battle.p2.sideConditions.reflect.duration === 4, ctx.battle.p2.sideConditions.reflect.duration);
});

scenario('Alluring Silk', () => {
    const foes = () => [mon('Snorlax'), mon('Chansey'), mon('Metagross', { ability: 'Clear Body' })];
    let ctx = start([mon('Bolaselle', { ability: 'Alluring Silk' }), mon('Silkbit')], foes());
    check('battle-start lead is NOT affected (decision: only real switch-ins)', active(ctx, 'p2').boosts.spa === 0 && !has(ctx.startLog, 'Alluring Silk'));
    let lines = turn(ctx, 'Splash', { switchTo: 'Chansey' });
    check('first foe to switch in loses 1 Sp. Atk', active(ctx, 'p2').species.name === 'Chansey' && active(ctx, 'p2').boosts.spa === -1
        && has(lines, '|-ability|p1a: Bolaselle|Alluring Silk'));
    lines = turn(ctx, 'Splash', { switchTo: 'Snorlax' });
    check('second foe switch-in in the same entry: nothing', active(ctx, 'p2').boosts.spa === 0 && !has(lines, 'Alluring Silk'));
    turn(ctx, { switchTo: 'Silkbit' }, 'Splash');
    lines = turn(ctx, { switchTo: 'Bolaselle' }, 'Splash');
    check('holder switching in on a foe already out: nothing', active(ctx, 'p2').boosts.spa === 0 && !has(lines, 'Alluring Silk'));
    turn(ctx, 'Splash', { switchTo: 'Chansey' });
    check('new entry: triggers again', active(ctx, 'p2').species.name === 'Chansey' && active(ctx, 'p2').boosts.spa === -1);

    ctx = start([mon('Bolaselle', { ability: 'Alluring Silk' })], foes());
    lines = turn(ctx, 'Splash', { switchTo: 'Metagross' });
    check('Clear Body blocks the drop', active(ctx, 'p2').boosts.spa === 0 && has(lines, /\|-fail\|p2a: Metagross\|unboost/));
    turn(ctx, 'Splash', { switchTo: 'Chansey' });
    check('the blocked switch-in still used it up', active(ctx, 'p2').boosts.spa === 0);
});

scenario('Night Hunter', () => {
    const run = (ability, setup) => {
        const ctx = start([mon('Ogranet', { ability, moves: ['Stone Edge', 'Hypnosis', 'Hone Claws', 'Splash'], level: 100 })],
            [mon('Snorlax', { moves: ['Sand Attack', 'Double Team', 'Splash'], level: 100 })]);
        for (const [m1, m2] of setup) turn(ctx, m1, m2);
        return ctx;
    };
    const drops = [['Splash', 'Sand Attack'], ['Splash', 'Double Team']];
    let ctx = run('Night Hunter', drops);
    const og = active(ctx, 'p1');
    turn(ctx, 'Stone Edge', 'Splash');
    check('setup: user at -1 accuracy, target at +1 evasion', og.boosts.accuracy === -1 && active(ctx, 'p2').boosts.evasion === 1);
    check('damaging move keeps base accuracy 80', last(accOf(ctx, 'stoneedge')).n === 80, last(accOf(ctx, 'stoneedge')));
    turn(ctx, 'Hypnosis', 'Splash');
    check('status move is NOT helped (60 -> 36)', last(accOf(ctx, 'hypnosis')).n === 36, last(accOf(ctx, 'hypnosis')));
    ctx = run('Frisk', drops);
    turn(ctx, 'Stone Edge', 'Splash');
    check('control without Night Hunter: 80 -> 48', last(accOf(ctx, 'stoneedge')).n === 48, last(accOf(ctx, 'stoneedge')));
    ctx = run('Night Hunter', [['Hone Claws', 'Splash']]);
    turn(ctx, 'Stone Edge', 'Splash');
    check('positive accuracy still applies (80 -> 106)', last(accOf(ctx, 'stoneedge')).n === 106, last(accOf(ctx, 'stoneedge')));
});

function damageAbilityRun(holder, holderOpts, attacker, attackerMoves, plan, extra = {}) {
    const ctx = start([mon(holder, holderOpts), mon('Silkbit')], [mon(attacker, { moves: attackerMoves, ...extra.attackerOpts })], extra);
    for (const step of plan) turn(ctx, step[0], step[1]);
    return ctx;
}

scenario('Burrow Guard', () => {
    let ctx = damageAbilityRun('Hatchit', { ability: 'Burrow Guard', level: 100 }, 'Snorlax', ['Water Gun', 'Tackle', 'Splash'],
        [['Splash', 'Water Gun'], ['Splash', 'Tackle'], ['Splash', 'Tackle']]);
    check('special hit: not reduced, not consumed', scaled(dmgOf(ctx, 'watergun')[0], 1));
    check('first physical hit: x0.75', scaled(dmgOf(ctx, 'tackle')[0], 0.75), ratio(dmgOf(ctx, 'tackle')[0]));
    check('second physical hit: x1', scaled(dmgOf(ctx, 'tackle')[1], 1), ratio(dmgOf(ctx, 'tackle')[1]));
    turn(ctx, { switchTo: 'Silkbit' }, 'Splash');
    turn(ctx, { switchTo: 'Hatchit' }, 'Splash');
    turn(ctx, 'Splash', 'Tackle');
    check('resets after switching back in', scaled(last(dmgOf(ctx, 'tackle')), 0.75), ratio(last(dmgOf(ctx, 'tackle'))));
    ctx = damageAbilityRun('Hatchit', { ability: 'Burrow Guard', level: 100 }, 'Snorlax', ['Double Kick'], [['Splash', 'Double Kick']]);
    const hits = dmgOf(ctx, 'doublekick');
    check('multi-hit: only the first strike is reduced', hits.length === 2 && scaled(hits[0], 0.75) && scaled(hits[1], 1), hits.map((h) => [h.input, h.out]));
    ctx = damageAbilityRun('Hatchit', { ability: 'Burrow Guard', level: 100 }, 'Excadrill', ['Tackle'], [['Splash', 'Tackle']], { attackerOpts: { ability: 'Mold Breaker' } });
    check('Mold Breaker ignores it', scaled(dmgOf(ctx, 'tackle')[0], 1));
});

scenario('Thread Ambush and Blossom Ambush', () => {
    let ctx = start([mon('Pursnare', { ability: 'Thread Ambush', moves: ['Tackle', 'Quick Attack', 'Splash'] }), mon('Silkbit')], [mon('Snorlax')]);
    turn(ctx, 'Tackle', 'Splash');
    check('Thread Ambush: first hit on a target yet to act, 40 -> 52', last(bpOf(ctx, 'tackle')).out === 52);
    turn(ctx, 'Tackle', 'Splash');
    check('Thread Ambush: once per entry', last(bpOf(ctx, 'tackle')).out === 40);
    turn(ctx, { switchTo: 'Silkbit' }, 'Splash');
    turn(ctx, { switchTo: 'Pursnare' }, 'Splash');
    turn(ctx, 'Tackle', 'Splash');
    check('Thread Ambush: resets on a new entry', last(bpOf(ctx, 'tackle')).out === 52);

    ctx = start([mon('Pursnare', { ability: 'Thread Ambush', moves: ['Tackle', 'Quick Attack'] })], [mon('Regieleki')]);
    turn(ctx, 'Tackle', 'Splash');
    check('Thread Ambush: target already acted -> no boost', last(bpOf(ctx, 'tackle')).out === 40);
    turn(ctx, 'Quick Attack', 'Splash');
    check('Thread Ambush: not spent by that, priority hit later gets it', last(bpOf(ctx, 'quickattack')).out === 52);

    ctx = start([mon('Petalurk', { ability: 'Blossom Ambush', moves: ['Tackle'] })], [mon('Snorlax')]);
    turn(ctx, 'Tackle', 'Splash');
    turn(ctx, 'Tackle', 'Splash');
    const bps = bpOf(ctx, 'tackle').map((e) => e.out);
    check('Blossom Ambush: 52 then 40', bps[0] === 52 && bps[1] === 40, bps);
    ctx = start([mon('Petalurk', { ability: 'Blossom Ambush', moves: ['Tackle'] })], [mon('Regieleki')]);
    turn(ctx, 'Tackle', 'Splash');
    check('Blossom Ambush: no boost on a target that already acted', last(bpOf(ctx, 'tackle')).out === 40);
});

scenario('Waterwalker', () => {
    const run = (attackerOpts, move, holderOpts = {}) => damageAbilityRun('Skimlet', { ability: 'Waterwalker', level: 100, ...holderOpts },
        attackerOpts.species || 'Politoed', ['Earthquake', 'Water Gun', 'Rain Dance'], [['Splash', move]], { attackerOpts });
    let ctx = run({ ability: 'Drizzle' }, 'Earthquake');
    check('Ground move in rain: x0.5', scaled(dmgOf(ctx, 'earthquake')[0], 0.5), ratio(dmgOf(ctx, 'earthquake')[0]));
    ctx = run({ ability: 'Drizzle' }, 'Water Gun');
    check('non-Ground move in rain: x1', scaled(dmgOf(ctx, 'watergun')[0], 1));
    ctx = run({ ability: 'Damp' }, 'Earthquake');
    check('Ground move without rain: x1', scaled(dmgOf(ctx, 'earthquake')[0], 1));
    ctx = run({ ability: 'Drizzle' }, 'Earthquake', { item: 'Utility Umbrella' });
    check('Utility Umbrella holder: x1 in rain', scaled(dmgOf(ctx, 'earthquake')[0], 1));
    ctx = damageAbilityRun('Skimlet', { ability: 'Waterwalker', level: 100 }, 'Excadrill', ['Earthquake', 'Rain Dance'],
        [['Splash', 'Rain Dance'], ['Splash', 'Earthquake']], { attackerOpts: { ability: 'Mold Breaker' } });
    check('Mold Breaker ignores it', ctx.battle.field.weather === 'raindance' && scaled(dmgOf(ctx, 'earthquake')[0], 1));
});

scenario('Air Reservoir', () => {
    const ctx = damageAbilityRun('Bellubble', { ability: 'Air Reservoir', level: 100 }, 'Jolteon', ['Thunderbolt', 'Thunder Punch', 'Hyper Voice'],
        [['Splash', 'Thunderbolt'], ['Splash', 'Thunder Punch'], ['Splash', 'Hyper Voice'], ['Splash', 'Thunderbolt']]);
    const tb = dmgOf(ctx, 'thunderbolt');
    check('super-effective special: x0.75', scaled(tb[0], 0.75), ratio(tb[0]));
    check('not once per entry: still x0.75 later', scaled(tb[1], 0.75), ratio(tb[1]));
    check('super-effective PHYSICAL: x1', scaled(dmgOf(ctx, 'thunderpunch')[0], 1));
    check('neutral special: x1', scaled(dmgOf(ctx, 'hypervoice')[0], 1));
});

scenario('Mastermind', () => {
    const NEG = '|debug|Negating (sp)def boost/penalty.';
    const setup = (foeMoves) => start([mon('Portiarch', { ability: 'Mastermind', moves: ['Psychic', 'Screech', 'Tackle', 'Splash'], level: 100 }), mon('Silkbit')],
        [mon('Snorlax', { moves: foeMoves, level: 100 })]);
    let ctx = setup(['Amnesia', 'Splash', 'Protect']);
    turn(ctx, 'Splash', 'Amnesia');
    const snor = active(ctx, 'p2');
    let hp0 = snor.hp;
    let lines = turn(ctx, 'Psychic', 'Splash');
    const firstHit = hp0 - snor.hp;
    check('first damaging move ignores +2 Sp. Def', snor.boosts.spd === 2 && has(lines, NEG) && !has(lines, '|-crit|'), lines.filter((l) => l.includes('debug|Neg') || l.includes('crit')));
    hp0 = snor.hp;
    lines = turn(ctx, 'Psychic', 'Splash');
    const secondHit = hp0 - snor.hp;
    check('second move respects the boost', !has(lines, NEG) && firstHit > 1.5 * secondHit, { firstHit, secondHit });
    turn(ctx, { switchTo: 'Silkbit' }, 'Splash');
    turn(ctx, { switchTo: 'Portiarch' }, 'Splash');
    lines = turn(ctx, 'Psychic', 'Splash');
    check('resets on a new entry', has(lines, NEG) && !has(lines, '|-crit|'));

    ctx = setup(['Amnesia', 'Protect', 'Splash']);
    turn(ctx, 'Splash', 'Amnesia');
    lines = turn(ctx, 'Psychic', 'Protect');
    check('a blocked move does not use it up...', has(lines, 'move: Protect') && !has(lines, NEG));
    lines = turn(ctx, 'Psychic', 'Splash');
    check('...the next successful hit does', has(lines, NEG) && !has(lines, '|-crit|'));

    ctx = setup(['Splash']);
    turn(ctx, 'Screech', 'Splash');
    lines = turn(ctx, 'Tackle', 'Splash');
    check('negative Defense stages are NOT ignored', active(ctx, 'p2').boosts.def === -2 && !has(lines, NEG));
});

scenario('False Colony', () => {
    let ctx = damageAbilityRun('Myrmidot', { ability: 'False Colony', level: 100 }, 'Snorlax', ['Tackle', 'Flamethrower', 'Fire Punch', 'Splash'],
        [['Splash', 'Tackle'], ['Splash', 'Flamethrower'], ['Splash', 'Fire Punch']]);
    check('neutral hit: x1, not consumed', scaled(dmgOf(ctx, 'tackle')[0], 1));
    check('first super-effective hit: x0.75', scaled(dmgOf(ctx, 'flamethrower')[0], 0.75), ratio(dmgOf(ctx, 'flamethrower')[0]));
    check('second super-effective hit: x1', scaled(dmgOf(ctx, 'firepunch')[0], 1), ratio(dmgOf(ctx, 'firepunch')[0]));
    turn(ctx, { switchTo: 'Silkbit' }, 'Splash');
    turn(ctx, { switchTo: 'Myrmidot' }, 'Splash');
    turn(ctx, 'Splash', 'Flamethrower');
    check('resets on a new entry', scaled(last(dmgOf(ctx, 'flamethrower')), 0.75));
    ctx = damageAbilityRun('Myrmidot', { ability: 'False Colony', level: 100 }, 'Snorlax', ['Rock Blast'], [['Splash', 'Rock Blast']], { seed: 7 });
    const hits = dmgOf(ctx, 'rockblast');
    check('multi-hit: only the first strike is reduced', hits.length >= 2 && scaled(hits[0], 0.75) && hits.slice(1).every((h) => scaled(h, 1)), hits.map((h) => [h.input, h.out]));
});

// ── Mega Evolutions ─────────────────────────────────────────────────────────
const MEGAS = [['Arbaloom', 'Arbaloomite', 'Siege Engine', 'Ballista Snare'], ['Slingloom', 'Slingloomite', 'Overdraw', 'Slingspark'],
    ['Ogranet', 'Ogranetite', 'Dragnet', 'Nightcast'], ['Bastilid', 'Bastilidite', 'Portcullis', 'Iron Head']];
function megaTurn(ctx, p1Move, p2Spec) {
    const from = ctx.battle.log.length;
    ctx.engine.processTurn([{ ...toAction(ctx, 'p1', p1Move), mega: true }, toAction(ctx, 'p2', p2Spec)]);
    return ctx.battle.log.slice(from);
}
const megaStart = (i, moves, foe) => start([mon(MEGAS[i][0], { item: MEGAS[i][1], moves, level: 100 }), mon('Silkbit')], [foe, mon('Blissey', { level: 100 })]);
const wall = (moves, opts = {}) => mon('Snorlax', { moves, level: 100, ...opts });

scenario('Mega Evolution', () => {
    MEGAS.forEach(([name, stone, ability, move], i) => {
        const ctx = megaStart(i, [move, 'Splash'], wall(['Splash', 'Knock Off']));
        const lines = megaTurn(ctx, 'Splash', 'Splash');
        const me = active(ctx, 'p1');
        const want = { ...Dex.species.get(name + '-Mega').baseStats };
        check(`${name} Mega Evolves with ${stone}`, me.species.name === `${name}-Mega` && has(lines, '|-mega|'), lines);
        check(`${name}-Mega has ${ability} and its own stats`, me.ability === toID(ability) && want.atk + want.spa + want.def > 250
            && me.species.baseStats.def === want.def && me.maxhp === me.baseMaxhp, [me.ability, me.species.baseStats]);
        turn(ctx, 'Splash', 'Knock Off');
        check(`${stone} cannot be knocked off`, me.item === toID(stone));
        turn(ctx, { switchTo: 'Silkbit' }, 'Splash');
        check(`${name} stays Mega after switching out`, ctx.battle.p1.pokemon.some((p) => p.species.name === `${name}-Mega`));
    });
    const ctx = start([mon('Arbaloom', { moves: ['Splash'] })], [mon('Snorlax')]);
    check('no stone, no Mega Evolution', !active(ctx, 'p1').canMegaEvo);
});

scenario('Siege Engine', () => {
    const ctx = megaStart(0, ['Crunch', 'Ballista Snare', 'Splash'], mon('Steelix', { level: 100, moves: ['Tackle', 'Splash'] }));
    megaTurn(ctx, 'Splash', 'Splash');
    turn(ctx, 'Crunch', 'Splash');
    check('not hit yet: x1', scaled(bpOf(ctx, 'crunch')[0], 1));
    turn(ctx, 'Splash', 'Tackle');
    turn(ctx, 'Crunch', 'Splash');
    check('after a hit: x1.5', scaled(last(bpOf(ctx, 'crunch')), 1.5));
    turn(ctx, 'Crunch', 'Splash');
    check('spent after one attack', scaled(last(bpOf(ctx, 'crunch')), 1));
    turn(ctx, 'Ballista Snare', 'Tackle');
    check('Ballista Snare answers the hit at x1.5', scaled(last(bpOf(ctx, 'ballistasnare')), 1.5));
});

scenario('Overdraw', () => {
    const ctx = megaStart(1, ['Slingspark', 'Splash'], wall(['Splash']));
    megaTurn(ctx, 'Slingspark', 'Splash');
    check('slower target: x1.3', scaled(bpOf(ctx, 'slingspark')[0], 1.3));
    const fast = megaStart(1, ['Slingspark', 'Splash'], mon('Electrode', { level: 100, moves: ['Agility', 'Splash'] }));
    megaTurn(fast, 'Splash', 'Agility');
    turn(fast, 'Slingspark', 'Splash');
    check('faster target: x1', scaled(last(bpOf(fast, 'slingspark')), 1));
});

scenario('Dragnet', () => {
    let ctx = megaStart(2, ['Nightcast', 'Splash'], wall(['Splash']));
    megaTurn(ctx, 'Nightcast', 'Splash');
    check('first hit x1 and it traps', scaled(bpOf(ctx, 'nightcast')[0], 1) && !!active(ctx, 'p2').volatiles.trapped && active(ctx, 'p2').trapped);
    turn(ctx, 'Nightcast', 'Splash');
    check('trapped target: x1.2', scaled(last(bpOf(ctx, 'nightcast')), 1.2));
    turn(ctx, { switchTo: 'Silkbit' }, 'Splash');
    check('released when Ogranet leaves', !active(ctx, 'p2').volatiles.trapped);
    ctx = megaStart(2, ['Nightcast', 'Splash'], mon('Dusknoir', { level: 100, moves: ['Splash'] }));
    megaTurn(ctx, 'Nightcast', 'Splash');
    check('Ghost types are not trapped', !active(ctx, 'p2').trapped);
});

scenario('Portcullis', () => {
    const ctx = megaStart(3, ['Splash'], wall(['Tackle', 'Earthquake', 'Splash']));
    megaTurn(ctx, 'Splash', 'Splash');
    turn(ctx, 'Splash', 'Tackle');
    check('contact hit: x0.75, attacker loses 1 Speed', scaled(dmgOf(ctx, 'tackle')[0], 0.75) && active(ctx, 'p2').boosts.spe === -1);
    turn(ctx, 'Splash', 'Earthquake');
    check('no contact: x1, no Speed drop', scaled(dmgOf(ctx, 'earthquake')[0], 1) && active(ctx, 'p2').boosts.spe === -1);
});

// ════════════════════════════════════════════════════════════════════════════
realLog(`\nTOTAL: ${passed} passed, ${failed} failed, ${passed + failed} checks`);
if (failed) {
    realLog('Failed checks:');
    for (const f of failures) realLog(`  - ${f}`);
    process.exit(1);
}
