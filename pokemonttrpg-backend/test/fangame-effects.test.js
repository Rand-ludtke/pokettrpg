/**
 * Every fan-game ability and move gets used in real battles (no crash, no freeze),
 * and a sample is checked against its text exactly.
 * Run: node test/fangame-effects.test.js
 */
const assert = require('assert');
const log = console.log;
const errors = [];
console.log = console.warn = () => {};
console.error = (...a) => /refused for p/.test(a.join(' ')) || errors.push(a.join(' ').split('\n').slice(0, 3).join(' '));
const { SyncPSEngine } = require('../dist/sync-ps-engine');
const { Dex } = require('pokemon-showdown');
const handlers = require('../dist/data/fangame-handlers');

const mon = (species, o = {}) => ({ id: `${species}-${Math.random()}`, name: species, species, level: 50, ability: 'No Ability', item: '', nature: 'Hardy', moves: ['Tackle'], evs: {}, ivs: {}, maxHP: 100, currentHP: 100, ...o, moves: (o.moves || ['Tackle']).map((m) => ({ name: m })) });
function battle(a, b, rules) {
  const e = new SyncPSEngine({ seed: 7, rules });
  e.initializeBattle([{ id: 'a', name: 'A', team: [].concat(a) }, { id: 'b', name: 'B', team: [].concat(b) }], { seed: 7, autoTeamPreview: true });
  const [A, B] = e.battle.sides;
  const turn = (x = 'move 1', y = 'move 1') => e.submitChoices(new Map([['a', x], ['b', y]].filter(([id]) => !e.isChoiceDone(id))));
  return { e, A, B, turn, a: () => A.active[0], b: () => B.active[0], seen: (t) => e.battle.log.some((l) => l.includes(t)) };
}
const tests = [];
const test = (n, f) => tests.push([n, f]);
const noDamageRoll = (x) => { x.e.battle.randomizer = (d) => d; return x; };
/** damage of a's first move on b, without random spread or crits */
function hit(attacker, defender, prep) {
  const x = noDamageRoll(battle(attacker, defender));
  if (prep) prep(x);
  const move = x.e.battle.dex.getActiveMove(attacker.moves[0].name); move.willCrit = false;
  for (const ev of ['ModifyType', 'ModifyMove']) { x.e.battle.singleEvent(ev, move, null, x.a(), x.b(), move, move); x.e.battle.runEvent(ev, x.a(), x.b(), move, move); }
  return x.e.battle.actions.getDamage(x.a(), x.b(), move);
}
const ratio = (attacker, defender, ability, prep) => hit({ ...attacker, ability }, defender, prep) / hit(attacker, defender, prep);
const near = (x, want, what) => assert(Math.abs(x - want) < 0.06, `${what}: expected x${want}, got x${x.toFixed(2)}`);

test('EVs, IVs, nature, gender and Tera type reach the battle', () => {
  const x = battle(mon('Garchomp', { nature: 'Jolly', evs: { spe: 252, atk: 252 }, ivs: { spa: 0 }, gender: 'F', teraType: 'Fire' }), mon('Snorlax'));
  const m = x.a();
  assert.deepStrictEqual([m.storedStats.spe, m.storedStats.atk, m.gender, m.teraType], [169, 182, 'F', 'Fire']);
  assert(m.storedStats.spa < 100);
});
test('fan-made Mega Stones work', () => {
  const x = battle(mon('Poliwrath', { item: 'Poliwrathite' }), mon('Snorlax'));
  assert(x.a() && x.e.getRequest('a').active[0].canMegaEvo, 'no Mega option');
  x.turn('move 1 mega');
  assert.strictEqual(x.a().species.name, 'Poliwrath-Mega');
});
test('every fan-made Mega form can be reached', () => {
  const bad = [];
  for (const [id, item] of Object.entries(Dex.data.Items)) {
    if (!item.megaStone || !item.megaEvolves || Dex.items.get(id).num > 0) continue;
    const base = Dex.species.get(item.megaEvolves);
    if (!base.exists || !Dex.species.get(item.megaStone).exists) { bad.push(`${item.name}: ${item.megaEvolves} -> ${item.megaStone}`); continue; }
    const x = battle(mon(base.name, { item: item.name }), mon('Snorlax'));
    if (!x.e.getRequest('a').active[0].canMegaEvo) bad.push(`${item.name}: ${base.name} gets no option`);
  }
  assert.deepStrictEqual(bad, []);
});
test('Hidden Power keeps the chosen type', () => { const x = battle(mon('Eevee', { moves: ['Hidden Power Fire'] }), mon('Scizor')); x.turn(); assert(x.seen('-supereffective')); });
test('homebrew Pokemon use base stats', () => {
  const x = battle(mon('Zzzhomebrew', { types: ['Fire'], baseStats: { hp: 60, atk: 60, def: 60, spa: 60, spd: 60, spe: 60 }, stats: { hp: 300, atk: 300, def: 300, spa: 300, spd: 300, spe: 300 } }), mon('Snorlax'));
  assert.strictEqual(x.a().species.baseStats.atk, 60);
});
test('homebrew moves keep power and type', () => { const x = battle(mon('Eevee', {}), mon('Snorlax')); const y = battle({ ...mon('Eevee'), moves: [{ name: 'Zzz Blast', type: 'Fire', category: 'Special', power: 90, accuracy: true }] }, mon('Scizor')); y.turn(); assert(y.seen('Zzz Blast') && y.seen('-supereffective')); });
test('boosting abilities', () => {
  const low = (x) => { x.a().hp = 10; };
  near(ratio(mon('Mew', { moves: ['Crunch'] }), mon('Blissey'), 'Iron Jaw'), 1.5, 'Iron Jaw');
  near(ratio(mon('Mew', { moves: ['Hyper Voice'] }), mon('Blissey'), 'Amplifier'), 1.3, 'Amplifier');
  near(ratio(mon('Mew', { moves: ['Quick Attack'] }), mon('Blissey'), 'Acceleration'), 1.5, 'Acceleration');
  near(ratio(mon('Mew', { moves: ['Shadow Ball'] }), mon('Mew'), 'Spiritcall', low), 1.5, 'Spiritcall at low HP');
  near(ratio(mon('Mew', { moves: ['Shadow Ball'] }), mon('Mew'), 'Spiritcall'), 1, 'Spiritcall at full HP');
  near(ratio(mon('Mew', { moves: ['Tackle'] }), mon('Blissey'), 'Battle Ready'), 1.5, 'Battle Ready');
  near(ratio(mon('Mew', { level: 100, moves: ['Hyper Beam'] }), mon('Snorlax'), 'Pure Focus'), 2, 'Pure Focus');
  near(ratio(mon('Mew', { moves: ['Hyper Voice'] }), mon('Blissey'), 'Energizate'), 1.2, 'Energizate');
});
test('entry abilities', () => {
  assert.strictEqual(battle(mon('Mew', { ability: 'Psychout' }), mon('Snorlax')).b().boosts.spa, -1);
  assert.strictEqual(battle(mon('Mew', { ability: 'Petrify' }), mon('Snorlax')).b().boosts.spe, -1);
  assert.strictEqual(battle(mon('Mew', { ability: 'Lazy' }), mon('Snorlax')).a().status, 'slp');
  assert.strictEqual(battle(mon('Mew', { ability: 'Noctem' }), mon('Snorlax')).e.battle.field.weather, 'newmoon');
});
test('immunity and healing abilities', () => {
  const x = battle(mon('Mew', { moves: ['Moonblast'] }), mon('Snorlax', { ability: 'Disenchant', moves: ['Splash'] })); x.turn();
  assert.strictEqual(x.b().hp, x.b().maxhp);
  const y = battle(mon('Mew', { moves: ['Splash'], ability: 'Honey Gather (SS2)' }), mon('Snorlax', { moves: ['Splash'] })); y.a().hp = 50; y.turn();
  assert.strictEqual(y.a().hp, 50 + Math.floor(y.a().maxhp / 16));
});
test('abilities follow the game the Pokemon comes from', () => {
  const name = (species, ability) => battle(mon(species, { ability }), mon('Snorlax')).a().ability;
  assert.strictEqual(name('Koffing-Orion', 'White Smoke'), 'whitesmoke', 'same effect in both games stays shared');
  assert.strictEqual(name('Koffing-Orion', 'Magma Armor'), 'magmaarmorss2');
  assert.strictEqual(name('Torkoal', 'Shell Armor'), 'shellarmor');
  assert.strictEqual(name('Gengar-Orion-Mega', 'Cute Charm'), 'cutecharmss2', 'Megas from the other pack');
  assert.strictEqual(name('Solosis (S1)', 'Overcoat'), 'overcoat', 'Soulstones Part 1 is another game');
  const versions = require('../dist/data/soulstones-abilities').abilities;
  for (const id of Object.keys(versions)) assert(Dex.abilities.get(`${id}ss2`).exists, id);
  const plain = Object.entries(Dex.data.Pokedex).filter(([id, m]) => /orion|temporal/.test(id) && Object.values(m.abilities || {}).some((a) => versions[a.toLowerCase().replace(/[^a-z0-9]/g, '')]));
  assert.deepStrictEqual(plain.map(([id]) => id), []);
});
test('Soulstones versions do what their text says, official ones do not', () => {
  const both = (attacker, defender, side, ability, mult, prep, what = ability) => {
    const base = hit(attacker, defender, prep);
    const run = (ab) => (side === 'a' ? hit({ ...attacker, ability: ab }, defender, prep) : hit(attacker, { ...defender, ability: ab }, prep)) / base;
    near(run(`${ability} (SS2)`), mult, `${what} SS2`);
    near(run(ability), 1, `${what} official`);
  };
  const A = (move, o = {}) => mon('Mew', { moves: [move], ...o }), D = (o = {}) => mon('Snorlax', { moves: ['Splash'], ...o });
  both(A('Tackle'), D(), 'b', 'Shell Armor', 1 / 1.2);
  both(A('Swift'), D(), 'b', 'Battle Armor', 1 / 1.2);
  both(A('Tackle'), D(), 'b', 'Overcoat', 1 / 1.1);
  both(mon('Eevee', { moves: ['Tackle'] }), D(), 'b', 'Cute Charm', 1 / 1.25);
  both(mon('Porygon', { moves: ['Tackle'] }), D(), 'a', 'Rivalry', 1.25);
  both(A('Tackle'), D(), 'b', 'Sand Veil', 1 / 1.5, (x) => x.e.battle.field.setWeather('sandstorm', x.a()));
  both(A('Swift'), D(), 'b', 'Snow Cloak', 1 / 1.5, (x) => x.e.battle.field.setWeather('hail', x.a()));
  both(A('Swift'), D(), 'b', 'Grass Pelt', 1 / 1.5, (x) => x.e.battle.field.setTerrain('grassyterrain', x.a()));
  both(A('Tackle'), D(), 'a', 'Big Pecks', 1.3, (x) => { x.b().hp = 10; });
  both(A('Tackle'), D(), 'a', 'Sand Force', 1.3, (x) => x.e.battle.field.setWeather('sandstorm', x.a()));
  both(A('Tackle'), D(), 'a', 'Stakeout', 1.3);
  near(ratio(A('Thunderbolt'), D(), 'Transistor (SS2)'), 1.5, 'Transistor');
  near(ratio(A('Hyper Voice'), D(), 'Liquid Voice (SS2)'), 1.2, 'Liquid Voice');
  near(ratio(A('Swift'), D(), 'Illuminate (SS2)'), 1.2 * 1, 'Illuminate');
  near(ratio(A('Flamethrower'), D(), 'Serene Grace (SS2)'), 0.9, 'Serene Grace');
  assert(hit(A('Sludge Bomb', { ability: 'Corrosion (SS2)' }), mon('Steelix')) > 0, 'Corrosion hits Steel');
  assert(!hit(A('Sludge Bomb', { ability: 'Corrosion' }), mon('Steelix')), 'official Corrosion does not');
});
test('Soulstones versions during a turn', () => {
  const S = (o) => mon('Snorlax', { moves: ['Splash'], ...o }), M = (moves, o = {}) => mon('Mew', { moves, ...o });
  const go = (a, b, before) => { const x = battle(a, b); if (before) before(x); x.turn(); return x; };
  let x = go(M(['Sludge Bomb']), S({ ability: 'Immunity (SS2)' })); assert.strictEqual(x.b().hp, x.b().maxhp, 'Immunity');
  x = go(M(['Air Slash']), S({ ability: 'Wind Rider (SS2)' }), (y) => { y.b().hp = 100; }); assert.strictEqual(x.b().hp, 100 + Math.floor(x.b().maxhp / 4), 'Wind Rider');
  x = go(M(['Air Slash']), S({ ability: 'Wind Rider' })); assert(x.b().hp < x.b().maxhp, 'official Wind Rider only stops wind moves');
  x = go(M(['Bite']), S({ ability: 'Justified (SS2)' })); assert.deepStrictEqual([x.b().boosts.atk, x.b().boosts.spa], [1, 1]);
  x = go(M(['Ice Beam']), S({ ability: 'Thermal Exchange (SS2)' })); assert.deepStrictEqual([x.b().boosts.atk, x.b().boosts.spa], [1, 1]);
  x = go(M(['Earthquake']), S({ ability: 'Rough Skin (SS2)' })); assert(x.a().hp < x.a().maxhp, 'Rough Skin on any physical move');
  x = go(M(['Earthquake']), S({ ability: 'Rough Skin' })); assert.strictEqual(x.a().hp, x.a().maxhp);
  x = battle(M(['Splash'], { ability: 'Dishearten' }), S({ ability: 'Inner Focus (SS2)' })); assert.strictEqual(x.b().boosts.spa, 0, 'Dishearten blocked');
  x = battle(M(['Splash'], { ability: 'Dishearten' }), S({ ability: 'Inner Focus' })); assert.strictEqual(x.b().boosts.spa, -1);
  x = battle(M(['Splash'], { ability: 'Snow Warning (SS2)' }), S({})); assert.strictEqual(x.e.battle.field.weather, 'hail');
  x = battle(M(['Splash'], { ability: 'Snow Warning' }), S({})); assert.strictEqual(x.e.battle.field.weather, 'snowscape');
  x = battle(M(['Splash'], { ability: 'Damp (SS2)' }), S({})); assert(x.e.battle.field.pseudoWeather.watersport, 'Water Sport');
  x = go(M(['Splash'], { ability: 'Moody (SS2)' }), S({}));
  for (let i = 0; i < 6; i++) { const b = Object.values(x.a().boosts); assert.strictEqual(b.reduce((p, q) => p + q, 0), 2, `Moody ${b}`); x.turn(); }
  x = battle(M(['Splash'], { ability: 'Shadow Tag' }), [S({ ability: 'Run Away (SS2)' }), S({})]); assert(!x.e.getRequest('b').active[0].trapped && !x.e.getRequest('b').active[0].maybeTrapped, 'Run Away');
  x = battle(M(['Splash'], { ability: 'Shadow Tag' }), [S({ ability: 'Run Away' }), S({})]); assert(x.e.getRequest('b').active[0].trapped || x.e.getRequest('b').active[0].maybeTrapped);
  x = go(M(['Tackle']), mon('Mimikyu-Orion', { ability: 'Disguise', types: undefined, moves: ['Splash'] }));
  if (!x.b().hasType('Ghost')) { const lost = x.b().maxhp - x.b().hp; assert.strictEqual(lost, Math.floor(x.b().maxhp / 8), 'Disguise costs 1/8'); x.turn(); assert(x.b().maxhp - x.b().hp > lost, 'Disguise works once'); }
  x = go(M(['Tackle'], { ability: 'Moxie (SS2)', level: 100 }), [S({ level: 1 }), S({ level: 1 }), S({})]); assert.strictEqual(x.a().boosts.atk, 1); x.turn('move 1', 'switch 2'); x.turn(); assert.strictEqual(x.a().boosts.atk, 1, 'Moxie once per switch-in');
  x = go(M(['Splash'], { ability: 'Protean (SS2)' }), S({})); assert.deepStrictEqual(x.a().getTypes(), ['Normal']);
});
test('Wylin moves', () => {
  let x = battle(mon('Mew', { moves: ['Hydrate'] }), mon('Snorlax', { moves: ['Splash'] })); x.a().hp = 20; x.turn();
  assert.strictEqual(x.a().boosts.spe, 2); assert(x.a().hp > 90, 'Hydrate did not heal');
  x = battle(mon('Mew', { moves: ['Slur'] }), mon('Snorlax', { moves: ['Splash'] })); x.turn();
  assert.strictEqual(x.b().boosts.def, -2); assert(x.b().volatiles.confusion);
  x = battle(mon('Mew', { moves: ['Conquer'] }), mon('Snorlax', { moves: ['Splash'] })); x.turn(); assert.strictEqual(x.b().boosts.spe, -1);
  x = battle(mon('Mew', { moves: ['Guard'] }), [mon('Snorlax', { moves: ['Splash'] }), mon('Eevee', { moves: ['Splash'] })]); x.turn();
  assert.strictEqual(x.b().species.name, 'Eevee'); assert(x.b().hp < x.b().maxhp, 'no spikes damage');
  x = battle(mon('Mew', { moves: ['Herd'] }), [mon('Snorlax', { moves: ['Swords Dance'] }), mon('Eevee')]); x.b().boosts.atk = 2; x.turn('move 1', 'move 1');
  assert(x.b().volatiles.trapped, 'Herd did not trap');
  x = battle(mon('Mew', { moves: ['Bust Down'] }), mon('Snorlax', { item: 'Leftovers', moves: ['Splash'] })); x.b().boosts.atk = 3; x.turn();
  assert.strictEqual(x.a().boosts.atk, 3); assert.strictEqual(x.a().item, 'leftovers');
});
test('Sleep Clause works when it is switched on', () => {
  const run = (clauses) => {
    const x = battle(mon('Breloom', { moves: ['Spore'] }), [mon('Snorlax', { moves: ['Splash'] }), mon('Blissey', { moves: ['Splash'] })], { clauses });
    x.turn(); x.turn('move 1', 'switch 2'); if (!x.b().status) x.turn();
    return x.B.pokemon.filter((m) => m.status === 'slp').length;
  };
  assert.strictEqual(run([]), 2); assert.strictEqual(run(['sleep']), 1);
});
test('two-target moves survive any mix of targets', () => {
  for (const move of ['Dragon Darts', 'Twin Gust']) for (const guard of ['Protect', 'Splash', 'Substitute', 'Ally Switch', 'Fly']) for (const foe of ['Gengar', 'Clefable', 'Snorlax']) for (let seed = 1; seed < 6; seed++) {
    const e = new SyncPSEngine({ seed, format: 'gen9doublescustomgame' });
    e.initializeBattle([{ id: 'a', name: 'A', team: [mon('Dragapult', { moves: [move] }), mon('Mew', { moves: [move], ability: 'Skill Link' })] }, { id: 'b', name: 'B', team: [mon(foe, { level: 20, moves: [guard] }), mon('Snorlax', { moves: ['Tackle'], ability: 'Packed Snow' })] }], { seed, autoTeamPreview: true });
    e.battle.field.setWeather('snowscape', e.battle.sides[0].active[0]);
    for (let t = 0; t < 5 && !e.battle.ended; t++) e.submitChoices(new Map(['a', 'b'].filter((id) => !e.isChoiceDone(id)).map((id) => [id, id === 'a' && !e.needsForceSwitch('a') && !e.battle.sides[0].active.some((m) => m.fainted) ? 'move 1 1, move 1 2' : 'default'])));
  }
});
test('every fan-game ability survives real turns', () => {
  const bad = [];
  const kits = [['Crunch', 'Hyper Voice', 'Quick Attack', 'Will-O-Wisp'], ['Surf', 'Thunderbolt', 'Dazzling Gleam', 'Swords Dance']];
  for (const id of Object.keys(Dex.data.Abilities)) {
    const ab = Dex.abilities.get(id);
    if (ab.num > 0 || !ab.exists) continue;
    for (const [i, kit] of kits.entries()) {
      try {
        const x = battle([mon('Mew', { ability: ab.name, moves: kit }), mon('Eevee', { ability: ab.name, moves: kit })], [mon('Snorlax', { moves: kits[1 - i] }), mon('Blissey', { moves: kit })]);
        for (let t = 0; t < 8 && !x.e.battle.ended; t++) x.turn(`move ${(t % 4) + 1}`, `move ${((t + 1) % 4) + 1}`) , x.turn('default', 'default');
      } catch (e) { bad.push(`${ab.name}: ${e.stack.split('\n').slice(0, 3).join(' ')}`); break; }
    }
  }
  assert.deepStrictEqual(bad.slice(0, 12), []);
});
test('every fan-game move survives being used', () => {
  const bad = [];
  for (const id of Object.keys(Dex.data.Moves)) {
    const mv = Dex.moves.get(id);
    if (mv.num > 0 || !mv.exists || mv.isZ || mv.isMax || mv.realMove) continue;
    try {
      const x = battle([mon('Mew', { moves: [mv.name] }), mon('Eevee', { moves: [mv.name] })], [mon('Snorlax', { moves: ['Body Slam'] }), mon('Blissey', { moves: ['Splash'] })]);
      if (x.a().moveSlots.length !== 1) { bad.push(`${mv.name}: not loaded`); continue; }
      for (let t = 0; t < 3 && !x.e.battle.ended; t++) x.turn('default', 'default');
      if (!x.seen(`|${mv.name}|`)) bad.push(`${mv.name}: battle used something else`);
    } catch (e) { bad.push(`${mv.name}: ${e.stack.split('\n').slice(0, 3).join(' ')}`); }
  }
  assert.deepStrictEqual(bad.slice(0, 15), [], `${bad.length} moves`);
});

let failed = 0;
for (const [n, f] of tests) {
  if (process.argv[2] && !n.includes(process.argv[2])) continue;
  try { f(); log(`ok    ${n}`); } catch (e) { failed++; log(`FAIL  ${n}\n      ${e.message.slice(0, 3500)}`); }
}
if (errors.length) log(`engine complaints: ${errors.length}\n  ${[...new Set(errors)].slice(0, 5).join('\n  ')}`);
log(failed ? `${failed} failed` : 'all passed');
process.exit(failed ? 1 : 0);
