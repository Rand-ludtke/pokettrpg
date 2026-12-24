/**
 * fangame-handlers.js: battle effects for fan-game abilities and Wylin moves that
 * the app describes but that did nothing in battle (Insurgence, Uranium, Infinity,
 * Sage, Mariomon, Wylin). Same idea as ss2-ability-handlers.js.
 *
 * Every effect follows the text shown in the app. If you change a text, change the
 * matching line here. An ability that already has its own effect is never replaced.
 *
 * Left out on purpose, because the text cannot be carried out in a battle:
 *   forage (after-battle only), eventide (needs day/night), darkswarm / symphony
 *   (level-20 swarm forms), chaosemeralds (needs a Super form), noability, runaway
 *   outside of trapping, and about 60 abilities whose packs contain no text at all.
 */
'use strict';

// ── building blocks ────────────────────────────────────────────────────────
const SNOW = ['hail', 'snow', 'snowscape'];
const SUN = ['sunnyday', 'desolateland'];
const RAIN = ['raindance', 'primordialsea'];
const third = (mon) => mon.hp <= mon.maxhp / 3;
const half = (mon) => mon.hp <= mon.maxhp / 2;
const power = (test, mult) => ({ onBasePower(_p, pokemon, target, move) { if (test.call(this, move, pokemon, target)) return this.chainModify(mult); } });
const pinch = (type) => power((move, mon) => move.type === type && third(mon), 1.5);
const stat = (name, test, mult) => ({ [`onModify${name}`](_v, pokemon) { if (test.call(this, pokemon)) return this.chainModify(mult); } });
const immuneTo = (types, text) => ({
    onTryHit(target, source, move) {
        if (target !== source && types.includes(move.type)) {
            this.add('-immune', target, `[from] ability: ${text}`);
            return null;
        }
    },
});
const absorb = (types, text, fraction) => ({
    onTryHit(target, source, move) {
        if (target !== source && types.includes(move.type)) {
            if (!this.heal(target.baseMaxhp * fraction)) this.add('-immune', target, `[from] ability: ${text}`);
            return null;
        }
    },
});
const convert = (from, to, mult) => ({
    onModifyTypePriority: -1,
    onModifyType(move, pokemon) {
        if (move.type !== from || move.category === 'Status' || (move.isZ && move.category !== 'Status')) return;
        if (!this.dex.types.get(to).exists) return;
        move.type = to;
        move.typeChangerBoosted = this.effect;
    },
    onBasePowerPriority: 23,
    onBasePower(_p, pokemon, target, move) { if (mult !== 1 && move.typeChangerBoosted === this.effect) return this.chainModify(mult); },
});
/** Something that happens to every opponent next to this Pokemon when it comes in. */
const onEntryFoes = (text, act) => ({
    onStart(pokemon) {
        let shown = false;
        for (const foe of pokemon.adjacentFoes()) {
            if (!shown) { this.add('-ability', pokemon, text); shown = true; }
            if (foe.volatiles['substitute']) this.add('-immune', foe);
            else act.call(this, foe, pokemon);
        }
    },
});
const onEntrySelf = (boosts) => ({ onStart(pokemon) { this.boost(typeof boosts === 'function' ? boosts(pokemon) : boosts, pokemon); } });
const summon = (weather) => ({ onStart(source) { this.field.setWeather(weather); } });
const contactChance = (percent, act) => ({
    onDamagingHit(_d, target, source, move) {
        if (this.checkMoveMakesContact(move, source, target) && this.randomChance(percent, 100)) act.call(this, source, target);
    },
});
const endOfTurn = (act) => ({ onResidualOrder: 28, onResidualSubOrder: 2, onResidual(pokemon) { act.call(this, pokemon); } });
const priority = (test, amount) => ({ onModifyPriority(p, pokemon, target, move) { if (test(move, pokemon)) return p + amount; } });
const stab = (types) => ({
    onModifySTAB(value, source, target, move) { if (types.includes(move.type) && !source.hasType(move.type)) return 1.5; },
});

// ── abilities ──────────────────────────────────────────────────────────────
const abilities = {
    // Boosted moves
    psychocall: pinch('Psychic'),
    spiritcall: pinch('Ghost'),
    shadowcall: pinch('Dark'),
    ironjaw: power((m) => m.flags.bite, 1.5),
    amplifier: power((m) => m.flags.sound, 1.3),
    soundboost: power((m) => m.flags.sound, 1.3),
    acceleration: power((m) => m.priority > 0.1, 1.5),
    battleready: power((m) => m.flags.contact, 1.5),
    thickskull: power((m) => /headbutt|headsmash|headcharge|ironhead|zenheadbutt|skullbash/.test(m.id), 1.5),
    windforce: {
        onSourceModifyAtkPriority: 6,
        onDamagingHit(_d, target, source, move) { if (move.flags.wind) { target.addVolatile('windforceboost'); this.add('-ability', target, 'Wind Force'); } },
        ...power((m, mon) => m.type === 'Flying' && mon.volatiles['windforceboost'], 1.3),
    },
    absolution: power(function (m) { return m.type === 'Ghost' && this.field.isWeather('newmoon'); }, 1.3),
    shadowsynergy: power((m) => ['Dark', 'Psychic'].includes(m.type), 1.3),
    supercell: power(function (m) { return ['Electric', 'Steel'].includes(m.type) && (RAIN.includes(this.field.weather) || this.field.isTerrain('electricterrain')); }, 1.3),
    sleet: { ...summon('hail'), ...power(function (m) { return m.type === 'Ice' && SNOW.includes(this.field.weather); }, 1.3) },
    haroldoftheend: { onBasePowerPriority: 30, onModifyMove(move) { if (move.basePower > 90) move.basePower = 150; } },
    pendulum: {
        onStart(pokemon) { this.effectState.lastMove = ''; this.effectState.chain = 0; },
        onTryMove(pokemon, _t, move) {
            this.effectState.chain = this.effectState.lastMove === move.id ? (this.effectState.chain || 0) + 1 : 0;
            this.effectState.lastMove = move.id;
        },
        onBasePower() { if (this.effectState.chain) return this.chainModify(1 + 0.2 * Math.min(5, this.effectState.chain)); },
    },

    // Changed types
    foundry: convert('Rock', 'Fire', 1.2),
    energizate: convert('Normal', 'Electric', 1.2),
    atomizate: convert('Normal', 'Nuclear', 1.2),
    transmutate: convert('Normal', 'Psychic', 1.2),
    distillation: {
        ...convert('Poison', 'Water', 1),
        onSourceModifyType(move) { if (move.type === 'Poison') move.type = 'Water'; },
        onFoeModifyType(move) { if (move.type === 'Poison') move.type = 'Water'; },
    },
    proteanmaxima: {
        onPrepareHit(source, target, move) {
            if (move.hasBounced || move.flags.futuremove || move.sourceEffect === 'snatch' || move.type === '???') return;
            if (source.getTypes().join() !== move.type && source.setType(move.type)) this.add('-start', source, 'typechange', move.type, '[from] ability: Protean Maxima');
        },
    },
    livingprism: {
        onPrepareHit(source, target, move) {
            if (move.type !== '???' && source.getTypes().join() !== move.type && source.setType(move.type)) this.add('-start', source, 'typechange', move.type, '[from] ability: Living Prism');
        },
        onAfterMoveSecondary(target, source, move) {
            if (!target.hp || move.category === 'Status' || target.hasType(move.type)) return;
            if (target.setType(move.type)) this.add('-start', target, 'typechange', move.type, '[from] ability: Living Prism');
        },
    },
    periodicorbit: endOfTurn(function (pokemon) {
        const cycle = ['Normal', 'Fire', 'Water', 'Electric', 'Grass', 'Ice', 'Fighting', 'Poison', 'Ground', 'Flying', 'Psychic', 'Bug', 'Rock', 'Ghost', 'Dragon', 'Dark', 'Steel', 'Fairy'];
        const next = cycle[(cycle.indexOf(pokemon.getTypes()[0]) + 1) % cycle.length];
        if (pokemon.setType(next)) this.add('-start', pokemon, 'typechange', next, '[from] ability: Periodic Orbit');
    }),
    elementalist: stab(['Fire', 'Water', 'Electric']),
    chlorofury: { ...stat('SpA', function () { return SUN.includes(this.field.weather); }, 1.5), onModifySTAB(v, source, t, move) { if (move.type === 'Fire' && SUN.includes(this.field.weather) && !source.hasType('Fire')) return 1.5; } },

    // Ignoring immunities
    irrelephant: { onModifyMovePriority: -5, onModifyMove(move) { move.ignoreImmunity = true; } },
    perforate: { onModifyMovePriority: -5, onModifyMove(move, pokemon) { if (pokemon.hasType(move.type)) move.ignoreImmunity = true; } },

    // Stats
    adrenaline: stat('Spe', half, 1.5),
    stubborn: stat('Def', half, 1.5),
    iceslick: { ...stat('Spe', function () { return SNOW.includes(this.field.weather); }, 2), onImmunity(type) { if (SNOW.includes(type)) return false; } },
    permafrost: { ...stat('Def', function () { return SNOW.includes(this.field.weather); }, 1.5), onImmunity(type) { if (SNOW.includes(type)) return false; } },
    icecleats: stat('Spe', function (mon) { return SNOW.includes(this.field.weather) || mon.volatiles['icecleats']; }, 2),
    shadowdance: stat('Spe', function () { return this.field.isWeather('newmoon'); }, 2),
    eccentric: { ...stat('SpA', () => true, 1.5), onSourceModifyAccuracyPriority: -1, onSourceModifyAccuracy(acc, t, s, move) { if (move.category === 'Special' && typeof acc === 'number') return this.chainModify(0.8); } },
    purefocus: stat('SpA', () => true, 2),
    sharpcoral: { ...stat('Atk', () => true, 2), ...stat('SpA', () => true, 2), ...stat('Def', () => true, 0.5), ...stat('SpD', () => true, 0.5) },
    feisty: { onModifyAtk(_v, attacker, defender) { if (defender && defender.level > attacker.level) return this.chainModify(1.5); } },
    overshadow: {
        onFoeModifyAtk(_v, foe) { if ((foe.species.heightm || 0) < (this.effectState.target.species.heightm || 0)) return this.chainModify(0.5); },
        onFoeModifySpA(_v, foe) { if ((foe.species.heightm || 0) < (this.effectState.target.species.heightm || 0)) return this.chainModify(0.5); },
    },
    geigersense: {
        onModifyAtk() { if (this.getAllActive().some((mon) => mon.hasType('Nuclear'))) return this.chainModify(1.5); },
        onModifySpA() { if (this.getAllActive().some((mon) => mon.hasType('Nuclear'))) return this.chainModify(1.5); },
    },
    athenian: { onModifyMove(move) { if (move.category === 'Physical') move.overrideOffensiveStat = 'spa'; } },

    // On entry
    psychout: onEntryFoes('Psychout', function (foe, me) { this.boost({ spa: -1 }, foe, me, null, true); }),
    petrify: onEntryFoes('Petrify', function (foe, me) { this.boost({ spe: -1 }, foe, me, null, true); }),
    allure: onEntryFoes('Allure', function (foe, me) { if (foe.gender && me.gender && foe.gender !== me.gender && foe.gender !== 'N' && me.gender !== 'N') this.boost({ evasion: -1 }, foe, me, null, true); }),
    heartbreak: onEntrySelf({ def: -1, spd: -1 }),
    grandentrance: onEntrySelf((mon) => ({ [mon.getBestStat(false, true)]: 1 })),
    lazy: { onStart(pokemon) { this.add('-ability', pokemon, 'Lazy'); pokemon.setStatus('slp', pokemon); } },
    orbitaltide: { onStart(pokemon) { this.field.addPseudoWeather('gravity', pokemon); }, onResidual(pokemon) { this.field.addPseudoWeather('gravity', pokemon); }, onEnd() { this.field.removePseudoWeather('gravity'); } },
    speedswap: {
        onStart(pokemon) {
            const foe = pokemon.adjacentFoes()[0];
            if (!foe) return;
            [pokemon.storedStats.spe, foe.storedStats.spe] = [foe.storedStats.spe, pokemon.storedStats.spe];
            this.add('-ability', pokemon, 'Speed Swap');
        },
    },
    noctem: summon('newmoon'),
    stormweave: { onStart(source) { this.field.setWeather('raindance'); this.field.setTerrain('electricterrain'); } },
    pollution: { ...summon('acidrain'), onImmunity(type) { if (type === 'acidrain') return false; } },
    quickcharge: priority((move, mon) => mon.activeMoveActions < 1, 4),

    // Turn order
    quickfoot: priority((move) => move.category !== 'Status' && move.basePower > 0 && move.basePower < 60, 1),
    unexpected: { onFractionalPriority(p, pokemon, target, move) { if (this.randomChance(1, 6)) { this.add('-activate', pokemon, 'ability: Unexpected'); pokemon.addVolatile('unexpectedhit'); return 0.1; } }, onSourceAccuracy(acc, target, source) { if (source.volatiles['unexpectedhit']) return true; } },
    migraine: { ...priority((move) => move.category !== 'Status', -7), onModifyCritRatio: () => 5 },

    // Healing and draining
    sunbathe: { onWeather(target, source, effect) { if (SUN.includes(effect.id)) this.heal(target.baseMaxhp / 16); } },
    content: endOfTurn(function (pokemon) {
        const last = pokemon.moveThisTurn && this.dex.moves.get(pokemon.moveThisTurn);
        if (!last || last.category === 'Status') this.heal(pokemon.baseMaxhp / 16);
    }),
    rebuild: endOfTurn(function (pokemon) { if (!pokemon.attackedBy.some((hit) => hit.thisTurn && hit.damage > 0)) this.heal(pokemon.baseMaxhp / 8); }),
    scavenger: { onSourceAfterFaint(length, target, source, effect) { if (effect?.effectType === 'Move') this.heal(source.baseMaxhp / 4 * length, source, source); } },
    hubris: { onSourceAfterFaint(length, target, source, effect) { if (effect?.effectType === 'Move') this.boost({ spa: length }, source); } },
    bloodlust: { onAfterMoveSecondarySelf(source, target, move) { if (move.totalDamage) this.heal(Math.max(1, move.totalDamage / 6), source, source); } },
    siphon: { onAfterMoveSecondarySelf(source, target, move) { if (move.flags.contact && !move.drain && move.totalDamage && this.randomChance(3, 10)) this.heal(Math.max(1, move.totalDamage / 2), source, source); } },
    unleafed: absorb(['Grass'], 'Unleafed', 1 / 4),
    vaporization: absorb(['Water'], 'Vaporization', 1 / 4),

    // Being hit
    leadskin: immuneTo(['Nuclear'], 'Lead Skin'),
    disenchant: immuneTo(['Fairy'], 'Disenchant'),
    etherealshroud: immuneTo(['Normal', 'Fighting'], 'Ethereal Shroud'),
    persistent: { onDamagePriority: -40, onDamage(damage, target, source, effect) { if (effect?.effectType === 'Move' && damage < 20) return 0; } },
    crystalline: { onSourceModifyAtkPriority: 6, onSourceModifyAtk(_a, s, t, move) { if (['Ground', 'Water'].includes(move.type)) return this.chainModify(0.5); }, onSourceModifySpA(_a, s, t, move) { if (['Ground', 'Water'].includes(move.type)) return this.chainModify(0.5); } },
    infuriate: { onDamagingHit(_d, target, source, move) { if (move.category === 'Physical') this.boost({ atk: 1 }, target); } },
    reactiveshielding: { onDamagingHit(_d, target, source, move) { this.boost(move.category === 'Physical' ? { def: 1, spd: -1 } : { spd: 1, def: -1 }, target); } },
    conditioning: {
        onStart() { this.effectState.hits = 0; },
        onSourceModifyDamage(_d, source, target, move) { if (this.effectState.hits) return this.chainModify(Math.max(0.25, 1 - 0.25 * this.effectState.hits)); },
        onDamagingHit() { this.effectState.hits = (this.effectState.hits || 0) + 1; this.effectState.turn = this.turn; },
        onResidual() { if (this.effectState.turn !== this.turn) this.effectState.hits = 0; },
    },
    prismguard: { onDamagingHit(damage, target, source, move) { if (move.category === 'Special') this.damage(damage / 4, source, target); } },
    ricochet: {
        onTryHit(target, source, move) {
            if (target === source || move.category === 'Status') return;
            if (!(move.flags.bullet || move.flags.sound || move.flags.slicing || this.checkMoveMakesContact(move, source, target))) return;
            const damage = this.actions.getDamage(source, target, move);
            this.add('-ability', target, 'Ricochet');
            if (typeof damage === 'number') this.damage(damage, source, target);
            return null;
        },
    },
    deepfreeze: contactChance(30, function (source, target) { source.trySetStatus('frz', target); }),
    conundrum: contactChance(30, function (source, target) { source.addVolatile('confusion', target); }),
    venomous: { onSourceDamagingHit(_d, target, source, move) { if (this.checkMoveMakesContact(move, target, source) && !target.volatiles['substitute']) target.trySetStatus('psn', source); } },
    spectraljaws: { onModifyMove(move) { if (move.flags.bite) move.spectralJaws = true; }, onEffectiveness() { }, onSourceDamagingHit(_d, target, source, move) { if (move.flags.bite && !target.fainted && target.runImmunity('Ghost')) this.damage(Math.max(1, target.baseMaxhp / 16 * 2 ** target.runEffectiveness({ ...move, type: 'Ghost' })), target, source); } },
    nightterror: { onFoeCureStatus() { }, onAnyCureStatus() { }, onResidualOrder: 28, onResidual(pokemon) {
        for (const foe of pokemon.adjacentFoes()) {
            const asleep = foe.status === 'slp';
            if (!asleep && this.effectState[`slept-${foe.position}`] === foe.name && !foe.status) foe.trySetStatus('par', pokemon);
            this.effectState[`slept-${foe.position}`] = asleep ? foe.name : '';
        }
    } },
    nightmareheart: {
        onTryHit(target, source, move) { if (target !== source && move.type === 'Dark') { if (!this.heal(target.baseMaxhp / 4)) this.add('-immune', target, '[from] ability: Nightmare Heart'); return null; } },
        onSourceModifyDamage(_d, source, target, move) { if (move.type === 'Fairy') return this.chainModify(1.25); },
        onWeather(target, source, effect) { if (SUN.includes(effect.id)) this.damage(target.baseMaxhp / 8, target, target); else if (SNOW.includes(effect.id)) this.heal(target.baseMaxhp / 8); },
        onImmunity(type) { if (SNOW.includes(type)) return false; },
    },
    supercharged: { onModifyMovePriority: -5, onModifyMove(move) { if (move.type === 'Electric') { move.ignoreImmunity = { ...(move.ignoreImmunity || {}), Electric: true }; move.superchargedGround = true; } }, onBasePower(_p, s, target, move) { if (move.superchargedGround && target.hasType('Ground')) return this.chainModify(0.5); }, onDamagingHit(_d, target, source, move) { if (move.category === 'Special') target.addVolatile('charge'); } },

    // Reacting to others
    braveheart: { onFoeAfterEachBoost(boost, foe) { if (Object.values(boost).some((n) => n > 0)) this.boost({ atk: 1 }, this.effectState.target); } },
    malice: { onFoeDamagePriority: 1, onFoeDamage(damage, target, source, effect) { if (effect && effect.effectType !== 'Move') return Math.floor(damage * 1.5); } },
    teamplayer: { onAllyModifyBoost: undefined, onAllyTryBoost(boost, target, source, effect) { if (this.gameType === 'singles') return; for (const key in boost) if (boost[key] > 0) boost[key] += 1; } },
    simplyevil: { onAnyChangeBoost(boost, target) { if (target.hasType('Poison')) for (const key in boost) boost[key] *= 2; } },
    wokhei: { onAnyAfterSetStatus(status, target, source) { const me = this.effectState.target; if (status.id === 'brn' && source === me && target !== me) this.boost({ atk: 2 }, me); } },
    lernean: { onModifyMove(move) { if (Array.isArray(move.multihit)) move.multihit = move.multihit[1]; } },
    discretion: { onMoveFail: undefined, onSourceTryPrimaryHit: undefined, onAfterMoveSecondarySelf: undefined, onMoveAborted() { }, onUpdate(pokemon) { if (pokemon.moveLastTurnResult === false && pokemon.volatiles['discretionpaid'] === undefined) { const slot = pokemon.lastMove && pokemon.getMoveData(pokemon.lastMove); if (slot && slot.pp < slot.maxpp && this.effectState.refunded !== this.turn) { slot.pp += 1; this.effectState.refunded = this.turn; } } } },
    glitchout: { onUpdate(pokemon) {
        if (pokemon.moveThisTurnResult !== false || this.effectState.turn === this.turn || pokemon.fainted) return;
        this.effectState.turn = this.turn;
        const move = this.sample(['swordsdance', 'mindreader', 'irondefense', 'nastyplot', 'amnesia', 'agility', 'whirlwind', 'stealthrock', 'spikes', 'toxicspikes', 'stickyweb', 'reflect', 'lightscreen']);
        this.add('-ability', pokemon, 'Glitch Out');
        this.actions.useMove(move, pokemon);
    } },
    restlessspirit: { onSetStatus(status, target, source, effect) { if (status.id === 'slp' && effect?.effectType === 'Move' && effect.category === 'Status' && source !== target) { this.add('-immune', target, '[from] ability: Restless Spirit'); return false; } }, onResidualOrder: 29, onResidual(pokemon) { if (pokemon.status === 'slp') { this.add('-ability', pokemon, 'Restless Spirit'); pokemon.faint(); } } },
    illusionist: { onSourceModifyAccuracy: undefined, onModifyAccuracy(acc, target) { if (typeof acc === 'number' && target.illusion) return this.chainModify(0.8); } },
};
abilities.illusionist = { ...abilities.illusionist, copyFrom: 'illusion' };

// Drop placeholder keys so the engine never calls something that is not a function.
for (const entry of Object.values(abilities)) for (const key of Object.keys(entry)) if (entry[key] === undefined) delete entry[key];

// ── helper conditions ──────────────────────────────────────────────────────
const conditions = {
    windforceboost: { name: 'windforceboost' },
    unexpectedhit: { name: 'unexpectedhit', duration: 1 },
    newmoon: {
        name: 'New Moon', effectType: 'Weather', duration: 5,
        onWeatherModifyDamage(damage, attacker, defender, move) {
            if (move.type === 'Dark') return this.chainModify(1.5);
            if (move.type === 'Fairy') return this.chainModify(0.5);
        },
        onFieldStart(field, source, effect) { this.add('-weather', 'New Moon', ...(effect?.effectType === 'Ability' ? [`[from] ability: ${effect.name}`, `[of] ${source}`] : [])); },
        onFieldResidualOrder: 1,
        onFieldResidual() { this.add('-weather', 'New Moon', '[upkeep]'); this.eachEvent('Weather'); },
        onFieldEnd() { this.add('-weather', 'none'); },
    },
    acidrain: {
        name: 'Acid Rain', effectType: 'Weather', duration: 5,
        onFieldStart(field, source, effect) { this.add('-weather', 'Acid Rain', ...(effect?.effectType === 'Ability' ? [`[from] ability: ${effect.name}`, `[of] ${source}`] : [])); },
        onFieldResidualOrder: 1,
        onFieldResidual() { this.add('-weather', 'Acid Rain', '[upkeep]'); if (this.field.isWeather('acidrain')) this.eachEvent('Weather'); },
        onWeather(target) { if (!target.hasType(['Poison', 'Steel']) && !target.hasItem('safetygoggles')) this.damage(target.baseMaxhp / 16); },
        onFieldEnd() { this.add('-weather', 'none'); },
    },
    // Wylin's "Guard" sets Normal-type spikes: 1/8 of max HP, scaled by type.
    normalspikes: {
        name: 'Normal Spikes',
        onSideStart(side) { this.add('-sidestart', side, 'Normal Spikes'); },
        onSideEnd(side) { this.add('-sideend', side, 'Normal Spikes'); },
        onSwitchIn(pokemon) {
            if (pokemon.hasItem('heavydutyboots') || !pokemon.runImmunity('Normal')) return;
            const typeMod = this.clampIntRange(pokemon.runEffectiveness(this.dex.getActiveMove('tackle')), -6, 6);
            this.damage(pokemon.maxhp * 2 ** typeMod / 8);
        },
    },
};

// ── Wylin moves (text from the Wylin dex) ──────────────────────────────────
const HAZARDS = ['stealthrock', 'spikes', 'toxicspikes', 'stickyweb', 'gmaxsteelsurge', 'normalspikes'];
const moves = {
    hydrate: { target: 'self', flags: { snatch: 1, heal: 1 }, heal: [1, 2], self: { boosts: { spe: 2 } } },
    rockmissile: { priority: 1 },
    slagdart: { priority: 2 },
    brand: { secondaries: [{ chance: 100, boosts: { def: -1 } }, { chance: 10, status: 'brn' }] },
    shadowbite: { flags: { contact: 1, protect: 1, mirror: 1, bite: 1 }, secondary: { chance: 100, boosts: { spe: -1 } } },
    conquer: { flags: { contact: 1, protect: 1, mirror: 1 }, secondary: { chance: 100, boosts: { spe: -1 } } },
    maul: { flags: { contact: 1, protect: 1, mirror: 1 }, secondary: { chance: 100, boosts: { spe: -1 } } },
    inquisit: { secondary: { chance: 100, boosts: { spe: -1 } } },
    unexpected: { boosts: { spe: -1, atk: -1 }, selfSwitch: true, flags: { protect: 1, reflectable: 1, mirror: 1 } },
    swear: { boosts: { spd: -2, atk: 2 }, flags: { protect: 1, reflectable: 1, mirror: 1, sound: 1 } },
    slur: { boosts: { def: -2, spd: -2 }, volatileStatus: 'confusion', flags: { protect: 1, reflectable: 1, mirror: 1, sound: 1 } },
    bury: { category: 'Physical', accuracy: 30, ohko: true, flags: { protect: 1, mirror: 1 } },
    guard: { accuracy: true, priority: -6, forceSwitch: true, flags: { reflectable: 1, mirror: 1 }, onHit(target) { target.side.addSideCondition('normalspikes', target.side.foe.active[0]); } },
    bustdown: {
        onHit(target, source, move) {
            const stolen = {};
            for (const key in target.boosts) if (target.boosts[key] > 0) { stolen[key] = target.boosts[key]; }
            if (Object.keys(stolen).length) {
                this.add('-clearpositiveboost', target, source, 'move: Bust Down');
                target.setBoost(Object.fromEntries(Object.keys(stolen).map((key) => [key, 0])));
                this.boost(stolen, source, source);
            }
            if (!source.item) {
                const item = target.takeItem(source);
                if (item && source.setItem(item)) this.add('-item', source, item, '[from] move: Bust Down', `[of] ${target}`);
                else if (item) target.item = item.id;
            }
            for (const id of HAZARDS) {
                const state = target.side.sideConditions[id];
                const effect = this.dex.conditions.get(id);
                if (state && !target.fainted) this.singleEvent('SwitchIn', effect, state, target);
            }
        },
    },
    herd: {
        onHit(target, source) {
            const mine = { ...source.boosts }, theirs = { ...target.boosts };
            source.setBoost(theirs); target.setBoost(mine);
            this.add('-swapboost', source, target, '[from] move: Herd');
            const [a, b] = [source.status, target.status];
            if (a !== b) { source.cureStatus(); target.cureStatus(); if (b) source.setStatus(b, target, null, true); if (a) target.setStatus(a, source, null, true); }
            for (const id of HAZARDS) {
                const own = source.side.sideConditions[id], other = target.side.sideConditions[id];
                if (!own && !other) continue;
                delete source.side.sideConditions[id]; delete target.side.sideConditions[id];
                const name = this.dex.conditions.get(id).name;
                if (own) { this.add('-sideend', source.side, name, '[silent]'); own.target = target.side; target.side.sideConditions[id] = own; }
                if (other) { this.add('-sideend', target.side, name, '[silent]'); other.target = source.side; source.side.sideConditions[id] = other; }
                for (const side of [source.side, target.side]) if (side.sideConditions[id]) for (let i = 0; i < (side.sideConditions[id].layers || 1); i++) this.add('-sidestart', side, name, '[silent]');
            }
            this.boost({ spe: -3 }, target, source);
            target.addVolatile('trapped', source, this.effect, 'trapper');
        },
    },
    brineblade: { flags: { contact: 1, protect: 1, mirror: 1, slicing: 1 }, onBasePower(_p, source, target) { if (target.hp * 2 <= target.maxhp) return this.chainModify(2); } },
    oasisembrace: { volatileStatus: 'partiallytrapped', onResidual: undefined },
    // Pack moves whose text needs code
    quakingthrust: { onBasePower(_p, source, target) { if (this.queue.willMove(target)) return this.chainModify(1.5); } },
    vengefulpulse: {
        onBasePower(_p, source) { if (['brn', 'psn', 'tox', 'par'].includes(source.status)) return this.chainModify(1.5); },
        onHit(target, source) { if (['brn', 'psn', 'tox', 'par'].includes(source.status) && target.trySetStatus(source.status, source)) source.cureStatus(); },
    },
};
for (const entry of Object.values(moves)) for (const key of Object.keys(entry)) if (entry[key] === undefined) delete entry[key];

const hasEffect = (a) => !!a && Object.values(a).some((v) => typeof v === 'function');

/** Attach everything. Abilities that already do something are left alone. */
function install(dex) {
    let added = 0;
    for (const [id, { copyFrom, ...handlers }] of Object.entries(abilities)) {
        const current = dex.data.Abilities[id];
        if (!current || hasEffect(current)) continue;
        dex.data.Abilities[id] = { ...(copyFrom ? dex.data.Abilities[copyFrom] : {}), ...current, ...handlers };
        added++;
    }
    for (const [id, condition] of Object.entries(conditions)) dex.data.Conditions[id] ??= condition;
    // Some packs only say "basePowerCallback: true" where the original game has code.
    // Showdown called that as a function, and the turn crashed for both players.
    for (const move of Object.values(dex.data.Moves)) {
        for (const key of ['basePowerCallback', 'damageCallback', 'beforeTurnCallback', 'beforeMoveCallback', 'priorityChargeCallback']) {
            if (move && key in move && typeof move[key] !== 'function') delete move[key];
        }
    }
    const M = dex.data.Moves;
    const borrow = (to, from, keys) => { if (M[to] && M[from]) for (const key of keys) if (M[from][key]) M[to][key] = M[from][key]; };
    borrow('mindtrap', 'pursuit', ['basePowerCallback', 'beforeTurnCallback', 'onModifyMove', 'onTryHit', 'condition']);
    borrow('rebootandretry', 'stompingtantrum', ['basePowerCallback']);
    borrow('bloomsday', 'eruption', ['basePowerCallback']);
    for (const [id, patch] of Object.entries(moves)) if (dex.data.Moves[id]) Object.assign(dex.data.Moves[id], patch);
    for (const [id, weather] of [['newmoon', 'newmoon'], ['acidrain', 'acidrain']]) {
        const move = dex.data.Moves[id];
        if (move && !move.weather) Object.assign(move, { weather, target: 'all', category: 'Status', basePower: 0, accuracy: true });
    }
    return added;
}

module.exports = { install, abilities, conditions, moves };
