/**
 * soulstones-abilities.js: official abilities that work differently in Pokemon Soulstones 2.
 *
 * Soulstones 2 Pokemon get "<Ability> (SS2)", everyone else keeps the official ability.
 * This is the same naming the moves use ("Swift (SS2)"). Abilities whose Soulstones text
 * only says the same thing in other words are not listed and stay shared.
 *
 * Each entry starts as a copy of the official ability: `drop` removes official effects,
 * the rest is added or replaced. Effects follow the text in
 * tauri-app/public/data/ss2-patch/generated/abilities.custom.ss2-soulstones.json.
 * After adding or removing an entry run: node tauri-app/scripts/sync-battle-dex.mjs
 */
'use strict';

const SUFFIX = 'ss2';
const HAIL = ['hail', 'snowscape'];
const noDamageFrom = (weather) => ({ onImmunity(type) { if (type === weather) return false; } });
const boostStat = (stat, mult, test) => ({
    [`onModify${stat}`](value, holder, other, move) { if (!test || test.call(this, holder, other, move)) return this.chainModify(mult); },
});
const boostPower = (mult, test) => ({
    onBasePower(power, user, target, move) { if (test.call(this, user, target, move)) return this.chainModify(mult); },
});
const sharesType = (a, b) => !!a && !!b && a.getTypes().some((type) => type !== '???' && b.hasType(type));
/** Soulstones says "physical move" here where the official game says "contact". */
const touched = (battle, move, source, target) => move.category === 'Physical' && !source.hasAbility('longreach')
    && (!move.flags['contact'] || battle.checkMoveMakesContact(move, source, target));
const thorns = { onDamagingHit(_damage, target, source, move) { if (touched(this, move, source, target)) this.damage(source.baseMaxhp / 8, source, target); } };
/** The official ability blocks Intimidate; here it blocks Dishearten (Sp. Atk) too. */
const blocksDishearten = (name) => ({
    onTryBoostPriority: 1,
    onTryBoost(boost, target, _source, effect) {
        const stat = effect?.name === 'Intimidate' ? 'atk' : effect?.name === 'Dishearten' ? 'spa' : null;
        if (!stat || !boost[stat]) return;
        delete boost[stat];
        this.add('-fail', target, 'unboost', stat === 'atk' ? 'Attack' : 'Special Attack', `[from] ability: ${name}`, `[of] ${target}`);
    },
});
const halfStatusDamage = (...ids) => ({ onDamage(damage, _target, _source, effect) { if (effect && ids.includes(effect.id)) return damage / 2; } });
const noFrostbite = (name) => ({
    onUpdate(pokemon) {
        if (!['frz', 'frb', 'frostbite', ...(name === 'Thermal Exchange' ? ['brn'] : [])].includes(pokemon.status)) return;
        this.add('-activate', pokemon, `ability: ${name}`);
        pokemon.cureStatus();
    },
    onSetStatus(status, target, _source, effect) {
        if (!['frz', 'frb', 'frostbite', ...(name === 'Thermal Exchange' ? ['brn'] : [])].includes(status.id)) return;
        if (effect?.status) this.add('-immune', target, `[from] ability: ${name}`);
        return false;
    },
});
const KEEPS_OWN_TYPE = ['judgment', 'multiattack', 'naturalgift', 'revelationdance', 'technoblast', 'terrainpulse', 'weatherball'];
const firstTurnOut = (_user, target) => !!target && target.activeTurns <= 1;

const abilities = {
    battlearmor: boostStat('SpD', 1.2),
    shellarmor: boostStat('Def', 1.2),
    overcoat: { ...boostStat('Def', 1.1), ...boostStat('SpD', 1.1) },
    grasspelt: boostStat('SpD', 1.5, function () { return this.field.isTerrain('grassyterrain'); }),
    cutecharm: {
        drop: ['onDamagingHit'],
        ...boostStat('Def', 1.25, (holder, attacker) => attacker !== holder && sharesType(attacker, holder)),
        ...boostStat('SpD', 1.25, (holder, attacker) => attacker !== holder && sharesType(attacker, holder)),
    },
    sandveil: { drop: ['onModifyAccuracy', 'onModifyAccuracyPriority'], ...boostStat('Def', 1.5, function () { return this.field.isWeather('sandstorm'); }) },
    snowcloak: { drop: ['onModifyAccuracy', 'onModifyAccuracyPriority'], ...boostStat('SpD', 1.5, function () { return this.field.isWeather(HAIL); }) },

    bigpecks: { drop: ['onTryBoost'], ...boostPower(1.3, (_user, target) => !!target && target.hp < target.maxhp / 2) },
    rivalry: boostPower(1.25, (user, target) => sharesType(user, target)),
    sandforce: boostPower(1.3, function () { return this.field.isWeather('sandstorm'); }),
    stakeout: { drop: ['onModifyAtk', 'onModifyAtkPriority', 'onModifySpA', 'onModifySpAPriority'], ...boostPower(1.3, firstTurnOut) },
    steadfast: { drop: ['onFlinch'], ...boostPower(1.3, function (_user, target) { return !!target && !!this.queue.willMove(target); }) },
    transistor: {
        ...boostStat('Atk', 1.5, (_user, _target, move) => move?.type === 'Electric'),
        ...boostStat('SpA', 1.5, (_user, _target, move) => move?.type === 'Electric'),
    },
    liquidvoice: boostPower(1.2, (_user, _target, move) => !!move.flags['sound']),
    merciless: { onModifyCritRatio(_ratio, _source, target) { if (target?.status) return 5; } },
    flareboost: halfStatusDamage('brn'),
    toxicboost: halfStatusDamage('psn', 'tox'),
    illuminate: {
        drop: ['onTryBoost', 'onModifyMove'],
        onModifyTypePriority: -1,
        onModifyType(move, pokemon) {
            if (move.type !== 'Normal' || KEEPS_OWN_TYPE.includes(move.id) || (move.isZ && move.category !== 'Status')) return;
            if (move.name === 'Tera Blast' && pokemon.terastallized) return;
            move.type = 'Light';
            move.typeChangerBoosted = this.effect;
        },
        onBasePowerPriority: 23,
        onBasePower(_power, _user, _target, move) { if (move.typeChangerBoosted === this.effect) return this.chainModify([4915, 4096]); },
    },
    serenegrace: {
        onModifyMove(move) {
            let original = 0;
            for (const effect of [...(move.secondaries || []), ...(move.self?.chance ? [move.self] : [])]) {
                if (!effect.chance || effect.chance >= 100) continue;
                original = Math.max(original, effect.chance);
                effect.chance *= 2;
            }
            move.sereneGraceCut = original;
        },
        onBasePower(_power, _user, _target, move) { if (move.sereneGraceCut) return this.chainModify((100 - move.sereneGraceCut) / 100); },
    },
    corrosion: {
        onModifyMove(move) {
            if (move.type !== 'Poison' || move.category === 'Status') return;
            if (move.ignoreImmunity !== true) move.ignoreImmunity = { ...(move.ignoreImmunity || {}), Poison: true };
            const before = move.onEffectiveness;
            move.onEffectiveness = function (typeMod, target, type, activeMove) {
                if (type === 'Steel' || type === 'Poison') return 0;
                return before ? before.call(this, typeMod, target, type, activeMove) : undefined;
            };
        },
    },
    quickdraw: {
        onFractionalPriority(_priority, pokemon) {
            if (!this.randomChance(3, 10)) return;
            this.add('-activate', pokemon, 'ability: Quick Draw');
            return 0.1;
        },
    },
    protean: {
        onPrepareHit(source, _target, move) {
            if (move.hasBounced || move.flags['futuremove'] || move.sourceEffect === 'snatch' || move.callsMove) return;
            const type = move.type;
            if (type && type !== '???' && source.getTypes().join() !== type && source.setType(type)) {
                this.add('-start', source, 'typechange', type, '[from] ability: Protean');
            }
        },
    },

    flamebody: {
        onDamagingHit(_damage, target, source, move) {
            if (touched(this, move, source, target) && this.randomChance(3, 10)) source.trySetStatus('brn', target);
        },
    },
    roughskin: thorns,
    ironbarbs: thorns,
    justified: { onDamagingHit(_damage, _target, _source, move) { if (move.type === 'Dark') this.boost({ atk: 1, spa: 1 }); } },
    thermalexchange: {
        ...noFrostbite('Thermal Exchange'),
        onDamagingHit(_damage, _target, _source, move) { if (move.type === 'Fire' || move.type === 'Ice') this.boost({ atk: 1, spa: 1 }); },
    },
    immunity: {
        onTryHit(target, source, move) {
            if (target === source || move.type !== 'Poison') return;
            this.add('-immune', target, '[from] ability: Immunity');
            return null;
        },
    },
    windrider: {
        drop: ['onStart', 'onSideConditionStart'],
        onTryHit(target, source, move) {
            if (target === source || move.type !== 'Flying') return;
            if (!this.heal(target.baseMaxhp / 4)) this.add('-immune', target, '[from] ability: Wind Rider');
            return null;
        },
    },
    // The official version only knows the official Mimikyu, and needs its "Busted" form.
    disguise: {
        drop: ['onUpdate'],
        onDamagePriority: 1,
        onDamage(_damage, target, _source, effect) {
            if (target.m.disguiseUsed || !(effect?.effectType === 'Move' || effect?.id === 'confused' || effect?.id === 'confusion')) return;
            this.add('-activate', target, 'ability: Disguise');
            target.m.disguiseUsed = true;
            this.effectState.payFor = true;
            return 0;
        },
        onUpdate(pokemon) {
            if (!this.effectState.payFor) return;
            this.effectState.payFor = false;
            this.damage(pokemon.baseMaxhp / 8, pokemon, pokemon, this.effect);
        },
        onCriticalHit(target, _source, move) {
            if (!target || target.m.disguiseUsed || (target.volatiles['substitute'] && !move.flags['bypasssub'] && !move.infiltrates)) return;
            if (target.runImmunity(move.type)) return false;
        },
        onEffectiveness(_typeMod, target, _type, move) {
            if (!target || move.category === 'Status' || target.m.disguiseUsed) return;
            if (target.volatiles['substitute'] && !move.flags['bypasssub'] && !move.infiltrates) return;
            if (target.runImmunity(move.type)) return 0;
        },
    },

    innerfocus: blocksDishearten('Inner Focus'),
    oblivious: blocksDishearten('Oblivious'),
    owntempo: blocksDishearten('Own Tempo'),
    scrappy: blocksDishearten('Scrappy'),
    rattled: {
        onAfterBoost(boost, _target, _source, effect) {
            if ((effect?.name === 'Intimidate' && boost.atk) || (effect?.name === 'Dishearten' && boost.spa)) this.boost({ spe: 1 });
        },
    },
    magmaarmor: noFrostbite('Magma Armor'),

    moxie: {
        onSourceAfterFaint(_count, _target, source, effect) {
            if (effect?.effectType !== 'Move' || this.effectState.usedOn === source.previouslySwitchedIn) return;
            this.effectState.usedOn = source.previouslySwitchedIn;
            this.boost({ atk: 1 }, source);
        },
    },
    moody: {
        onResidual(pokemon) {
            const last = this.effectState.since === pokemon.previouslySwitchedIn ? this.effectState.last : null;
            const choices = ['atk', 'def', 'spa', 'spd', 'spe'].filter((stat) => pokemon.boosts[stat] < 6 || stat === last?.stat);
            if (last) this.boost({ [last.stat]: -last.amount }, pokemon, pokemon);
            const stat = choices.length ? this.sample(choices) : null;
            this.effectState.since = pokemon.previouslySwitchedIn;
            this.effectState.last = null;
            if (!stat) return;
            const before = pokemon.boosts[stat];
            this.boost({ [stat]: 2 }, pokemon, pokemon);
            if (pokemon.boosts[stat] > before) this.effectState.last = { stat, amount: pokemon.boosts[stat] - before };
        },
    },
    healer: {
        onResidual(pokemon) {
            for (const ally of pokemon.adjacentAllies()) {
                if (!ally.status || !this.randomChance(1, 2)) continue;
                this.add('-activate', pokemon, 'ability: Healer');
                ally.cureStatus();
            }
        },
    },
    honeygather: { onResidualOrder: 28, onResidualSubOrder: 2, onResidual(pokemon) { this.heal(pokemon.baseMaxhp / 16); } },
    icebody: { onWeather(target, _source, effect) { if (HAIL.includes(effect.id)) this.heal(target.baseMaxhp / 8); } },
    raindish: {
        onWeather(target, _source, effect) {
            if (!target.hasItem('utilityumbrella') && ['raindance', 'primordialsea'].includes(effect.id)) this.heal(target.baseMaxhp / 8);
        },
    },
    ripen: {
        // Half of the damage is already gone through the Berry itself; 95% has to be in total.
        onSourceModifyDamage(_damage, _source, target) {
            if (!target.abilityState.berryWeaken) return;
            target.abilityState.berryWeaken = false;
            return this.chainModify(0.1);
        },
    },

    damp: { onStart() { this.field.addPseudoWeather('watersport'); } },
    sandstream: noDamageFrom('sandstorm'),
    sandspit: noDamageFrom('sandstorm'),
    slushrush: noDamageFrom('hail'),
    snowwarning: { ...noDamageFrom('hail'), onStart() { this.field.setWeather('hail'); } },
    runaway: {
        onTrapPokemonPriority: -10, onTrapPokemon(pokemon) { pokemon.trapped = pokemon.maybeTrapped = false; },
        onMaybeTrapPokemonPriority: -10, onMaybeTrapPokemon(pokemon) { pokemon.maybeTrapped = false; },
    },
};

const officialOf = Object.fromEntries(Object.keys(abilities).map((id) => [id + SUFFIX, id]));

function install(dex, Pokemon) {
    let added = 0;
    for (const [id, { drop = [], ...handlers }] of Object.entries(abilities)) {
        const official = dex.data.Abilities[id];
        if (!official) continue;
        const copy = { ...official };
        for (const key of drop) delete copy[key];
        dex.data.Abilities[id + SUFFIX] = { ...copy, ...handlers, name: `${official.name} (SS2)`, isNonstandard: 'Custom' };
        added++;
    }
    // Moves and items ask "does it have Corrosion?": the Soulstones version counts as well.
    if (!Pokemon.prototype.hasAbility.knowsSoulstones) {
        const original = Pokemon.prototype.hasAbility;
        Pokemon.prototype.hasAbility = function (wanted) {
            if (original.call(this, wanted)) return true;
            const official = officialOf[this.ability];
            if (!official) return false;
            const ids = (Array.isArray(wanted) ? wanted : [wanted]).map((name) => String(name).toLowerCase().replace(/[^a-z0-9]/g, ''));
            return ids.includes(official) && !this.ignoringAbility();
        };
        Pokemon.prototype.hasAbility.knowsSoulstones = true;
    }
    return added;
}

module.exports = { install, abilities, SUFFIX };
