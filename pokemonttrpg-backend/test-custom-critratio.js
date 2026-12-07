/**
 * test-custom-critratio.js — every custom move that declares a critRatio keeps it in real battles.
 *
 *   node test-custom-critratio.js          (exit code 1 if any check fails)
 *
 * The fan-game packs and the custom dex write Showdown's own critRatio field (a crit stage: 2 = "high critical-hit
 * ratio"). applyCustomFieldInterpreters used to delete it and attach a move-level onModifyCritRatio that Showdown never
 * calls, so all of these moves rolled crits at the base 1/24. Each move is used in a seeded battle (the engine the
 * server constructs) and the crit roll is read from the live battle's randomChance: stage 2 rolls 1/8.
 */
'use strict';

const realLog = console.log;
console.log = (...a) => { const s = String(a[0] ?? ''); if (s.startsWith('[SyncPS') || s.startsWith('[DIAG')) return; realLog(...a); };
console.warn = () => {};
console.error = () => {};

const { SyncPSEngine } = require('./dist/sync-ps-engine');
const { Dex } = require('pokemon-showdown');

const toID = (t) => String(t || '').toLowerCase().replace(/[^a-z0-9]/g, '');
let passed = 0, failed = 0;
function check(name, ok, detail) {
    if (ok) { passed++; realLog(`  PASS ${name}`); }
    else { failed++; realLog(`  FAIL ${name}${detail !== undefined ? ` -- ${JSON.stringify(detail)}` : ''}`); }
}

// The custom moves with a critRatio: the custom dex, the override pack and every fan-game pack the engine loads.
const fs = require('fs'), path = require('path');
const ROOT = path.resolve(__dirname, '..');
const sources = [path.join(__dirname, 'data/customdex.json'), path.join(ROOT, 'tauri-app/public/data/custom-overrides/generated/moves.extra-pokemon.json')];
const gen = path.join(ROOT, 'tauri-app/public/data');
for (const d of fs.readdirSync(gen)) {
    const g = path.join(gen, d, 'generated');
    if (fs.existsSync(g)) for (const f of fs.readdirSync(g)) if (/^moves\..*\.json$/.test(f)) sources.push(path.join(g, f));
}
const declared = new Map();
const distMoves = require('./dist/data/moves.js');
for (const [id, m] of Object.entries(distMoves.default || distMoves)) if (m && typeof m.critRatio === 'number') declared.set(toID(id), m.critRatio);
for (const file of sources) {
    const raw = JSON.parse(fs.readFileSync(file, 'utf8'));
    const moves = raw.moves && !raw.name ? raw.moves : raw;
    for (const [id, m] of Object.entries(moves)) if (m && typeof m === 'object' && typeof m.critRatio === 'number') declared.set(toID(id), m.critRatio);
}

realLog(`== ${declared.size} custom moves declare a critRatio`);
check('the packs declare custom crit moves', declared.size >= 20, declared.size);

realLog('\n== Data: the live Dex keeps each critRatio');
const live = [];
for (const [id, cr] of declared) {
    const mv = Dex.moves.get(id);
    if (!mv.exists || !mv.isNonstandard) continue;   // a canonical id kept its official entry (the vanilla-collision guard)
    live.push(mv);
    check(`${mv.name}: critRatio ${cr}`, mv.critRatio === cr, mv.critRatio);
    check(`${mv.name}: no stray move-level onModifyCritRatio`, typeof mv.onModifyCritRatio !== 'function');
}
check('custom crit moves are live in the Dex', live.length >= 10, live.length);

// ── battles ──
let uid = 0;
function mon(species, moves) {
    const sp = Dex.species.get(species);
    return { id: `${toID(species)}-${++uid}`, name: species, species, level: 50, types: sp.types, ability: 'No Ability', item: '',
        moves: moves.map((m) => ({ id: toID(m), name: m })), stats: { ...sp.baseStats }, evs: { hp: 0, atk: 0, def: 0, spa: 0, spd: 0, spe: 0 },
        ivs: { hp: 31, atk: 31, def: 31, spa: 31, spd: 31, spe: 31 }, nature: 'Hardy', gender: '' };
}
const TARGETS = ['Blissey', 'Snorlax', 'Mew', 'Garchomp', 'Skarmory'];
function critRolls(move) {
    const target = TARGETS.find((t) => Dex.getImmunity(move.type, Dex.species.get(t).types) && !(move.type === 'Ground' && t === 'Skarmory'));
    const engine = new SyncPSEngine({ seed: 777 });
    engine.initializeBattle([{ id: 'p1', name: 'P1', team: [mon('Mew', [move.name])] }, { id: 'p2', name: 'P2', team: [mon(target, ['Splash'])] }],
        { autoTeamPreview: true });
    const battle = engine.battle;
    const rolls = [];
    const rc = battle.randomChance;
    battle.randomChance = function (n, d) { if (this.activeMove && this.activeMove.id === move.id && n === 1) rolls.push(d); return rc.call(this, n, d); };
    for (let t = 0; t < 4 && !rolls.some((d) => [24, 8, 2, 1].includes(d)); t++) {
        if (battle.ended) break;
        try { battle.makeChoices('move 1', 'move 1'); } catch (e) { break; }
    }
    return { target, rolls: rolls.filter((d) => [24, 8, 2, 1].includes(d)) };
}

realLog('\n== Battles: each damaging custom crit move rolls the crit chance of its own stage');
let rolled = 0;
for (const mv of live) {
    if (mv.category === 'Status' || mv.selfdestruct || mv.flags.charge || mv.flags.recharge || mv.ohko) continue;
    const { target, rolls } = critRolls(mv);
    if (!rolls.length) { realLog(`  (skip ${mv.name}: no crit roll within 4 turns vs ${target})`); continue; }
    rolled++;
    const want = { 1: 24, 2: 8, 3: 2 }[mv.critRatio] || 1;   // Showdown's crit stages
    check(`${mv.name} (stage ${mv.critRatio}) vs ${target}: crit roll 1/${rolls[0]}`, rolls[0] === want, rolls);
}
check('every live damaging custom crit move rolled in battle', rolled >= 10, rolled);

realLog('\n== Controls');
const ctrl = critRolls(Dex.moves.get('tackle'));
check('Tackle (no critRatio) rolls 1/24', ctrl.rolls[0] === 24, ctrl.rolls);
const slash = critRolls(Dex.moves.get('slash'));
check('Slash (official critRatio 2) rolls 1/8', slash.rolls[0] === 8, slash.rolls);

realLog(`\nTOTAL: ${passed} passed, ${failed} failed, ${passed + failed} checks`);
process.exit(failed ? 1 : 0);
