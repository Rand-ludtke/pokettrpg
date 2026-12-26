/**
 * silkweave-handlers.js — battle behaviour for the Silkweave family (17 spider
 * species + Petalurk's cosmetic formes).
 *
 * The data packs (data/customdex.json and the custom-overrides pack under
 * tauri-app/public/data/custom-overrides/generated/) carry every Silkweave
 * species and move as JSON, which cannot hold event handlers. Source of truth
 * for the specs below: scripts/silkweave/silkweave_data.py (MOVES, ABILITIES).
 * This module supplies the handlers; dist/sync-ps-engine.js wires it in next
 * to the SS2 wiring:
 *
 *   movePatches    handler fields Object.assign'ed onto the normalized custom
 *                  move records (applyCustomMoveEffectPatches), so both the
 *                  global Dex and the per-battle dex propagation see them.
 *                  Data-only moves (Tension Thread, Trifold Shot, Slingspark,
 *                  Ripple Strike, Cover Break, Petal Pincer) need no patch.
 *   abilityPatches full ability entries (text + handlers) merged into
 *                  customAbilityPatches; nums -22101..-22118.
 *   conditions     volatiles the handlers use, registered into
 *                  Dex.data.Conditions (PS rejects unknown volatile ids). A
 *                  condition's runtime id is toID(name), so names match keys.
 *   patchDex(Dex)  edits to official data, run once after species injection:
 *                  Fly/Bounce let Nightcast through, Reflect/Light Screen/
 *                  Safeguard last 7 turns for Tailor, and Petalurk's cosmetic
 *                  formes get the Aliases entries PS needs to resolve them.
 *
 * "Once per entry" state lives in the `silkweaveentry` volatile (noCopy), so it
 * is wiped by switching out (clearVolatile) and is never Baton Passed. Ability
 * state (abilityState) is NOT reset on switch-in in this PS build, and onStart
 * is not a safe reset point (Neutralizing Gas ending re-runs it).
 *
 * Decisions beyond the written spec:
 *   - Alluring Silk: battle-start leads do NOT count, only real switch-ins
 *     while the holder is already in (holder.isStarted). The first foe switch-in
 *     consumes it even if Clear Body & co. block the drop.
 *   - Preload arms on an actual raise of the user's own stats by its own move
 *     (AfterBoost, effect is a Move, positive delta). That covers the spec's two
 *     cases (status self-boosts, move.self.boosts) and also secondary self
 *     boosts such as Power-Up Punch; a boost capped at +6 does not arm. The
 *     charge is spent by the next damaging move used, hit or miss (like Charge).
 *   - Mastermind uses PS's native move.ignorePositiveDefensive (the flag crits
 *     use): positive stages of the defending stat are ignored, negative kept.
 *   - Burrow Guard / False Colony are not consumed by a hit that lands on a
 *     Substitute. Defensive abilities (Burrow Guard, Waterwalker, Air
 *     Reservoir, False Colony) are breakable by Mold Breaker, like Filter.
 *   - Waterwalker reads effectiveWeather(), so Utility Umbrella cancels it
 *     (same rule as Swift Swim). Bell Shelter does the same, per spec.
 *   - Hatch Guard is removed by breaksProtect moves (Feint etc.), which PS's
 *     hard-coded protect list in hitStepBreakProtect would otherwise miss.
 */
'use strict';

const toID = (text) => String(text || '').toLowerCase().replace(/[^a-z0-9]/g, '');

// ── Once-per-entry bookkeeping ──────────────────────────────────────────────
const ENTRY = 'silkweaveentry';
function entryUsed(pokemon, key) {
    const state = pokemon && pokemon.volatiles[ENTRY];
    return !!(state && state[key]);
}
function markEntryUsed(pokemon, key) {
    if (!pokemon.volatiles[ENTRY]) pokemon.addVolatile(ENTRY);
    const state = pokemon.volatiles[ENTRY];
    if (state) state[key] = true;
    return !!state;
}

// PS chainModify fractions (x/4096), as the canonical abilities use them.
const X1_2 = [4915, 4096];
const X1_3 = [5325, 4096];

// A hit that will land on the defender's Substitute (Substitute computes the
// damage itself, so ModifyDamage still runs for it).
function hitsSubstitute(target, source, move) {
    return !!(target.volatiles['substitute'] && source !== target
        && !(move.flags && move.flags['bypasssub']) && !move.infiltrates);
}

// "Moves that lower a target's Speed": target-side boosts or any secondary.
function lowersTargetSpeed(move) {
    if (move.boosts && move.boosts.spe < 0 && move.target !== 'self') return true;
    const secondaries = move.secondaries || (move.secondary ? [move.secondary] : []);
    return secondaries.some((s) => s && s.boosts && s.boosts.spe < 0);
}

const protectBreakMessage = (target, move) => (move.id === 'feint'
    ? ['-activate', target, 'move: Feint']
    : ['-activate', target, 'move: ' + move.name, '[broken]']);

// ── Abilities ───────────────────────────────────────────────────────────────
const num = { n: -22101 };
const ability = (id, name, shortDesc, desc, handlers, flags) => [id, {
    name,
    desc,
    shortDesc,
    flags: flags || {},
    isNonstandard: 'Custom',
    rating: 3,
    num: num.n--,
    ...handlers,
}];

// Thread Ambush / Blossom Ambush are twins; each keeps its own entry flag.
const ambushHandlers = {
    onBasePowerPriority: 21,
    onBasePower(basePower, attacker, defender, move) {
        if (move.category === 'Status' || !defender || defender === attacker) return;
        const key = this.effect.id;
        // Later strikes of the move that triggered it keep the boost.
        if (move.silkweaveAmbush === key) return this.chainModify(X1_3);
        if (entryUsed(attacker, key)) return;
        if (!this.queue.willMove(defender)) return;
        markEntryUsed(attacker, key);
        move.silkweaveAmbush = key;
        this.debug(`${this.effect.name} boost`);
        return this.chainModify(X1_3);
    },
};

const abilityPatches = Object.fromEntries([
    ability('silkcraft', 'Silkcraft',
        'Moves that lower Speed have 1.2x accuracy.',
        "This Pokemon's moves that lower a target's Speed have their accuracy multiplied by 1.2. No effect on Sticky Web or moves without an accuracy check.", {
            onSourceModifyAccuracyPriority: -1,
            onSourceModifyAccuracy(accuracy, target, source, move) {
                if (typeof accuracy !== 'number') return;
                if (!lowersTargetSpeed(move)) return;
                this.debug('Silkcraft accuracy boost');
                return this.chainModify(X1_2);
            },
        }),
    ability('preload', 'Preload',
        'First self-boosting move each entry: next attack 1.3x.',
        'The first move after this Pokemon enters battle that raises its own stats makes its next damaging move 30% stronger. Cannot stack; lost on switching out.', {
            onAfterBoost(boost, target, source, effect) {
                if (!effect || effect.effectType !== 'Move' || source !== target) return;
                if (!Object.values(boost).some((delta) => delta > 0)) return;
                effect.silkweavePreloadRaise = true;
            },
            onBasePowerPriority: 21,
            onBasePower(basePower, pokemon, target, move) {
                if (move.category === 'Status' || !pokemon.volatiles['preloadcharge']) return;
                this.debug('Preload boost');
                return this.chainModify(X1_3);
            },
            onAfterMove(pokemon, target, move) {
                // Spend a charge on the damaging move that used it (hit or miss).
                if (pokemon.volatiles['preloadcharge'] && move.category !== 'Status') {
                    pokemon.removeVolatile('preloadcharge');
                }
                if (!move.silkweavePreloadRaise || entryUsed(pokemon, 'preload')) return;
                markEntryUsed(pokemon, 'preload');
                if (pokemon.addVolatile('preloadcharge')) {
                    this.add('-activate', pokemon, 'ability: Preload');
                }
            },
        }),
    ability('trapwright', 'Trapwright',
        'First contact attacker each entry: loses 1/8 HP and 1 Speed.',
        'The first Pokemon to make contact with this Pokemon after it enters battle loses 1/8 of its maximum HP and has its Speed lowered by 1 stage.', {
            onDamagingHitOrder: 1,
            onDamagingHit(damage, target, source, move) {
                if (!source || source === target) return;
                if (entryUsed(target, 'trapwright')) return;
                if (!this.checkMoveMakesContact(move, source, target, true)) return;
                markEntryUsed(target, 'trapwright');
                this.add('-activate', target, 'ability: Trapwright');
                this.damage(source.baseMaxhp / 8, source, target);
                this.boost({ spe: -1 }, source, target, null, true);
            },
        }),
    ability('elasticlaunch', 'Elastic Launch',
        'Damaging moves 1.2x vs a slower target.',
        "This Pokemon's damaging moves have 1.2x power against a target with a lower current Speed. Ignores priority and Trick Room ordering.", {
            onBasePowerPriority: 21,
            onBasePower(basePower, attacker, defender, move) {
                if (move.category === 'Status' || !defender || defender === attacker) return;
                // getStat includes boosts and Speed modifiers (paralysis, Tailwind,
                // items) but not Trick Room, which only reorders actions.
                if (defender.getStat('spe') < attacker.getStat('spe')) {
                    this.debug('Elastic Launch boost');
                    return this.chainModify(X1_2);
                }
            },
        }),
    // Behaviour lives in patchDex (screen/Safeguard durationCallback wrappers).
    ability('tailor', 'Tailor',
        'Reflect, Light Screen and Safeguard last 7 turns.',
        "Reflect, Light Screen and Safeguard set by this Pokemon last 7 turns instead of 5. Light Clay's 8-turn screens take precedence.", {}),
    ability('alluringsilk', 'Alluring Silk',
        'First foe to switch in each entry: Sp. Atk -1.',
        'The first opposing Pokemon to switch in while this Pokemon is active has its Special Attack lowered by 1 stage. Once per entry; respects stat-drop immunities.', {
            // fieldEvent('SwitchIn') calls onAny handlers with the HOLDER as the
            // event target, once per switch-in batch; the newcomers are the
            // active foes that have not started yet. A holder that has not
            // started itself (battle-start leads, simultaneous replacements) is
            // not "already active", so it does not trigger.
            onAnySwitchInPriority: -1,
            onAnySwitchIn() {
                const holder = this.effectState.target;
                if (!holder || !holder.isActive || !holder.isStarted || holder.fainted) return;
                if (entryUsed(holder, 'alluringsilk')) return;
                const newcomer = this.getAllActive().find((mon) => mon && !mon.fainted && !mon.isStarted && !holder.isAlly(mon));
                if (!newcomer) return;
                markEntryUsed(holder, 'alluringsilk');
                this.add('-ability', holder, 'Alluring Silk');
                this.boost({ spa: -1 }, newcomer, holder, null, true);
            },
        }),
    ability('nighthunter', 'Night Hunter',
        'Damaging moves ignore own accuracy drops and target evasion.',
        "This Pokemon's damaging moves ignore its own negative accuracy stages and the target's evasion stages, keeping their base accuracy.", {
            onModifyMovePriority: -1,
            onModifyMove(move, pokemon) {
                if (move.category === 'Status') return;
                move.ignoreEvasion = true;
                if (pokemon.boosts.accuracy < 0) move.ignoreAccuracy = true;
            },
        }),
    ability('burrowguard', 'Burrow Guard',
        'First physical hit taken each entry: 0.75x damage.',
        'The first physical hit this Pokemon takes after entering battle deals 25% less damage. Only the first strike of a multi-hit move is reduced.', {
            onSourceModifyDamage(damage, source, target, move) {
                if (move.category !== 'Physical' || source === target) return;
                if (entryUsed(target, 'burrowguard') || hitsSubstitute(target, source, move)) return;
                markEntryUsed(target, 'burrowguard');
                this.debug('Burrow Guard weaken');
                return this.chainModify(0.75);
            },
        }, { breakable: 1 }),
    ability('threadambush', 'Thread Ambush',
        'First hit on a target that has not moved: 1.3x.',
        "Once per entry, this Pokemon's first damaging move against a target that has not yet acted this turn has 1.3x power.", ambushHandlers),
    ability('waterwalker', 'Waterwalker',
        'Ground-type damage halved in rain.',
        'While it is raining, this Pokemon takes half damage from Ground-type moves.', {
            onSourceModifyDamage(damage, source, target, move) {
                if (move.type !== 'Ground') return;
                if (!['raindance', 'primordialsea'].includes(target.effectiveWeather())) return;
                this.debug('Waterwalker weaken');
                return this.chainModify(0.5);
            },
        }, { breakable: 1 }),
    ability('airreservoir', 'Air Reservoir',
        'Super-effective special damage taken: 0.75x.',
        'Super-effective special attacks deal 25% less damage to this Pokemon. No effect on physical or neutral special damage.', {
            onSourceModifyDamage(damage, source, target, move) {
                if (move.category !== 'Special') return;
                if (target.getMoveHitData(move).typeMod > 0) {
                    this.debug('Air Reservoir weaken');
                    return this.chainModify(0.75);
                }
            },
        }, { breakable: 1 }),
    ability('mastermind', 'Mastermind',
        'First hit each entry ignores foe defense boosts.',
        "The first successful damaging move this Pokemon uses after entering battle ignores the target's positive Defense and Special Defense stages (not abilities, screens or resistances).", {
            onModifyMove(move, pokemon) {
                if (move.category === 'Status' || entryUsed(pokemon, 'mastermind')) return;
                move.ignorePositiveDefensive = true;
                move.silkweaveMastermind = true;
            },
            onSourceDamagingHit(damage, target, source, move) {
                if (move.silkweaveMastermind) move.silkweaveMastermindHit = true;
            },
            onAfterMove(pokemon, target, move) {
                if (move.silkweaveMastermindHit) markEntryUsed(pokemon, 'mastermind');
            },
        }),
    ability('falsecolony', 'False Colony',
        'First super-effective hit taken each entry: 0.75x.',
        'The first super-effective damaging move this Pokemon takes after entering battle deals 25% less damage. Only the first strike of a multi-hit move is reduced.', {
            onSourceModifyDamage(damage, source, target, move) {
                if (source === target || target.getMoveHitData(move).typeMod <= 0) return;
                if (entryUsed(target, 'falsecolony') || hitsSubstitute(target, source, move)) return;
                markEntryUsed(target, 'falsecolony');
                this.debug('False Colony weaken');
                return this.chainModify(0.75);
            },
        }, { breakable: 1 }),
    ability('blossomambush', 'Blossom Ambush',
        'First hit on a target that has not moved: 1.3x.',
        "Once per entry, this Pokemon's first damaging move against a target that has not yet acted this turn has 1.3x power. (The bible's twin of Thread Ambush.)", ambushHandlers),

    // ── Mega Evolutions ──
    ability('siegeengine', 'Siege Engine',
        "Hit by a foe's attack: next attack 1.5x.",
        "When a foe's attack damages this Pokemon, its ballista winds up and its next damaging move is 50% stronger. Cannot stack; lost on switching out.", {
            onDamagingHit(damage, target, source, move) {
                if (!source || source === target || source.isAlly(target) || !target.hp) return;
                if (target.addVolatile('siegecharge')) this.add('-activate', target, 'ability: Siege Engine');
            },
            onBasePowerPriority: 21,
            onBasePower(basePower, pokemon, target, move) {
                if (move.category === 'Status' || !pokemon.volatiles['siegecharge']) return;
                this.debug('Siege Engine boost');
                return this.chainModify(1.5);
            },
            onAfterMove(pokemon, target, move) {
                // Spent by the next damaging move, hit or miss (like Preload).
                if (move.category !== 'Status') pokemon.removeVolatile('siegecharge');
            },
        }),
    ability('overdraw', 'Overdraw',
        'Damaging moves 1.3x vs a slower target.',
        "This Pokemon's damaging moves have 1.3x power against a target with a lower current Speed. Ignores priority and Trick Room ordering.", {
            onBasePowerPriority: 21,
            onBasePower(basePower, attacker, defender, move) {
                if (move.category === 'Status' || !defender || defender === attacker) return;
                if (defender.getStat('spe') < attacker.getStat('spe')) {
                    this.debug('Overdraw boost');
                    return this.chainModify(X1_3);
                }
            },
        }),
    ability('dragnet', 'Dragnet',
        'Attacks trap the target; 1.2x vs a trapped target.',
        "A target damaged by this Pokemon's attacks cannot switch out while this Pokemon stays in (Ghost types and Shed Shell escape). Its damaging moves have 1.2x power against a trapped target.", {
            onSourceDamagingHit(damage, target, source, move) {
                if (target === source || target.isAlly(source) || !target.hp || !source.isActive) return;
                target.addVolatile('trapped', source, move, 'trapper');
            },
            onBasePowerPriority: 21,
            onBasePower(basePower, attacker, defender, move) {
                if (move.category === 'Status' || !defender || !defender.volatiles['trapped']) return;
                this.debug('Dragnet boost');
                return this.chainModify(X1_2);
            },
        }),
    ability('portcullis', 'Portcullis',
        'Contact hits taken: 0.75x and the attacker loses 1 Speed.',
        'Contact moves deal 25% less damage to this Pokemon, and a Pokemon that hits it with one has its Speed lowered by 1 stage.', {
            onSourceModifyDamage(damage, source, target, move) {
                if (source === target || !this.checkMoveMakesContact(move, source, target)) return;
                this.debug('Portcullis weaken');
                return this.chainModify(0.75);
            },
            onDamagingHit(damage, target, source, move) {
                if (!source || source === target || !this.checkMoveMakesContact(move, source, target, true)) return;
                this.add('-ability', target, 'Portcullis');
                this.boost({ spe: -1 }, source, target, null, true);
            },
        }, { breakable: 1 }),
]);

// ── Moves ───────────────────────────────────────────────────────────────────
const movePatches = {
    // Trifold Shot needs no patch: its critRatio 2 is a plain data field, which the
    // engine keeps since the custom-move crit fix (test-custom-critratio.js).
    ballistasnare: {
        // Avalanche's "hit by this target this turn" test, used as a gate.
        onTry(source, target) {
            const damagedByTarget = !!target && source.attackedBy.some(
                (entry) => entry.source === target && entry.damage > 0 && entry.thisTurn);
            if (damagedByTarget) return;
            this.debug('Ballista Snare: target did not damage the user this turn');
            return false;
        },
    },
    lurelasso: {
        // Spirit Shackle's trap, verbatim.
        secondary: {
            chance: 100,
            onHit(target, source, move) {
                if (source.isActive) target.addVolatile('trapped', source, move, 'trapper');
            },
        },
    },
    hatchguard: {
        onPrepareHit(pokemon) {
            return !!this.queue.willAct() && this.runEvent('StallMove', pokemon);
        },
        onHit(pokemon) {
            pokemon.addVolatile('stall');
        },
        // Protect's condition (status moves are blocked too), plus King's
        // Shield's contact Attack drop.
        condition: {
            duration: 1,
            onStart(target) {
                this.add('-singleturn', target, 'Protect');
            },
            onTryHitPriority: 3,
            onTryHit(target, source, move) {
                if (move.breaksProtect) {
                    if (target.removeVolatile('hatchguard')) this.add(...protectBreakMessage(target, move));
                    return;
                }
                if (!move.flags['protect']) {
                    if (['gmaxoneblow', 'gmaxrapidflow'].includes(move.id)) return;
                    if (move.isZ || move.isMax) target.getMoveHitData(move).zBrokeProtect = true;
                    return;
                }
                if (move.smartTarget) {
                    move.smartTarget = false;
                } else {
                    this.add('-activate', target, 'move: Protect');
                }
                const lockedmove = source.getVolatile('lockedmove');
                if (lockedmove && source.volatiles['lockedmove'].duration === 2) {
                    delete source.volatiles['lockedmove'];
                }
                if (this.checkMoveMakesContact(move, source, target)) {
                    this.boost({ atk: -1 }, source, target, this.dex.getActiveMove('hatchguard'));
                }
                return this.NOT_FAIL;
            },
            onHit(target, source, move) {
                if (move.isZOrMaxPowered && this.checkMoveMakesContact(move, source, target)) {
                    this.boost({ atk: -1 }, source, target, this.dex.getActiveMove('hatchguard'));
                }
            },
        },
    },
    veilpierce: {
        // Infiltrator's mechanism: skips Reflect, Light Screen, Aurora Veil
        // (and Substitute, which the bypasssub flag also covers). Protect
        // checks flags.protect, which the move keeps.
        onModifyMove(move) {
            move.infiltrates = true;
        },
    },
    bellshelter: {
        onHit(pokemon) {
            const rain = ['raindance', 'primordialsea'].includes(pokemon.effectiveWeather());
            const healed = !!this.heal(this.modify(pokemon.maxhp, 1, rain ? 2 : 3), pokemon, pokemon);
            const boosted = !!this.boost({ spd: 1 }, pokemon, pokemon);
            return healed || boosted;
        },
    },
    falsesignal: {
        basePowerCallback(pokemon, target, move) {
            if (target && target.moveThisTurn && target.moveThisTurnResult === true
                && this.dex.moves.get(target.moveThisTurn).category === 'Status') {
                this.debug('False Signal: target used a status move this turn');
                return 120;
            }
            return move.basePower;
        },
    },
};

// ── Volatiles ───────────────────────────────────────────────────────────────
const conditions = {
    silkweaveentry: { name: 'Silkweave Entry', noCopy: true },
    preloadcharge: { name: 'Preload Charge', noCopy: true },
    siegecharge: { name: 'Siege Charge', noCopy: true },
};

// ── Official-data patches ───────────────────────────────────────────────────
const PATCHED = '__silkweavePatched';

function patchDex(Dex) {
    const moves = Dex.data.Moves;

    // Nightcast reaches a target in the air during Fly or Bounce.
    for (const id of ['fly', 'bounce']) {
        const cond = moves[id] && moves[id].condition;
        if (!cond || typeof cond.onInvulnerability !== 'function' || cond.onInvulnerability[PATCHED]) continue;
        const original = cond.onInvulnerability;
        const wrapped = function (target, source, move) {
            if (move && move.id === 'nightcast') return;
            return original.call(this, target, source, move);
        };
        wrapped[PATCHED] = true;
        cond.onInvulnerability = wrapped;
    }

    // Tailor: 7-turn Reflect / Light Screen / Safeguard. Only a plain 5-turn
    // result is extended, so Light Clay's 8 and Persistent's 7 stand.
    for (const id of ['reflect', 'lightscreen', 'safeguard']) {
        const cond = moves[id] && moves[id].condition;
        if (!cond || (cond.durationCallback && cond.durationCallback[PATCHED])) continue;
        const original = cond.durationCallback;
        const wrapped = function (target, source, effect) {
            const base = original ? original.call(this, target, source, effect) : cond.duration;
            if (base === 5 && source && typeof source.hasAbility === 'function' && source.hasAbility('tailor')) {
                this.add('-activate', source, 'ability: Tailor');
                return 7;
            }
            return base;
        };
        wrapped[PATCHED] = true;
        cond.durationCallback = wrapped;
    }

    // PS resolves cosmetic formes only through Aliases (dex-species getByID);
    // the data packs list cosmeticFormes but no aliases, so "Petalurk-Cherry"
    // would not exist and the engine would ad-hoc register it with fake stats.
    for (const entry of Object.values(Dex.data.Pokedex)) {
        if (!entry || entry.family !== 'Silkweave' || !Array.isArray(entry.cosmeticFormes)) continue;
        for (const forme of entry.cosmeticFormes) {
            const formeId = toID(forme);
            if (!formeId || Dex.data.Pokedex[formeId] || Dex.data.Aliases[formeId]) continue;
            Dex.data.Aliases[formeId] = entry.name;
        }
    }

    if (Dex.conditions && Dex.conditions.conditionCache) Dex.conditions.conditionCache = new Map();
    if (Dex.species && Dex.species.speciesCache) Dex.species.speciesCache = new Map();
}

// The family's Mega Stones cannot be knocked off, stolen or swapped away from the
// Pokemon that uses them, like the official ones. Run after the items are loaded.
function patchItems(Dex) {
    for (const id of ['arbaloomite', 'slingloomite', 'ogranetite', 'bastilidite']) {
        const item = Dex.data.Items[id];
        if (!item) continue;
        item.onTakeItem = (held, source) => held.megaEvolves !== source.baseSpecies.baseSpecies;
    }
}

module.exports = { movePatches, abilityPatches, conditions, patchDex, patchItems };
