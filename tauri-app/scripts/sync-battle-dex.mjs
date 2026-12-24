#!/usr/bin/env node
/**
 * Keeps the app's dex and the battle engine's dex the same.
 *
 *   node scripts/sync-battle-dex.mjs           write the corrections
 *   node scripts/sync-battle-dex.mjs --dump F  only save the app's dex to file F (used by tests)
 *   node scripts/sync-battle-dex.mjs --check   only report; exit 1 if they differ
 *
 * It runs the app's real loading code (src/data/adapter.ts), loads the real engine
 * (pokemonttrpg-backend/dist/sync-ps-engine.js), and writes:
 *   public/data/battle-sync/generated/engine-dex.json      what the engine was missing
 *   public/data/battle-sync/generated/app-move-facts.json  what the app was missing
 *   public/data/battle-sync/generated/ability-versions.json  which Pokemon and abilities are Soulstones 2 versions
 *
 * Who is right: the app for everything a player reads on screen (stats, types,
 * abilities, power, accuracy, PP). The engine for target, priority and never-miss
 * moves, which the fan-game packs do not contain.
 */
import { build } from 'esbuild';
import { createRequire } from 'node:module';
import { fileURLToPath, pathToFileURL } from 'node:url';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const backend = path.resolve(root, '../pokemonttrpg-backend');
const outDir = path.join(root, 'public/data/battle-sync/generated');
const engineFile = path.join(outDir, 'engine-dex.json');
const factsFile = path.join(outDir, 'app-move-facts.json');
const versionsFile = path.join(outDir, 'ability-versions.json');
const check = process.argv.includes('--check');
const dumpTo = process.argv.includes('--dump') ? path.resolve(process.argv[process.argv.indexOf('--dump') + 1]) : null;
const require = createRequire(import.meta.url);
const id = (s) => String(s ?? '').toLowerCase().replace(/[^a-z0-9]/g, '');
const say = console.log;

async function loadAppDex() {
  const tmp = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'dex-')), 'adapter.mjs');
  await build({
    entryPoints: [path.join(root, 'src/data/adapter.ts')], bundle: true, format: 'esm', platform: 'browser', outfile: tmp, logLevel: 'error',
    define: { 'import.meta.env': JSON.stringify({ BASE_URL: '/', DEV: false, PROD: true }) },
    loader: { '.png': 'dataurl', '.svg': 'dataurl', '.json': 'json' },
  });
  const store = new Map();
  globalThis.localStorage = { getItem: (k) => store.get(k) ?? null, setItem: (k, v) => store.set(k, String(v)), removeItem: (k) => store.delete(k) };
  globalThis.window = globalThis;
  globalThis.location ??= new URL('http://localhost/');
  globalThis.addEventListener ??= () => {};
  globalThis.dispatchEvent ??= () => true;
  globalThis.fetch = async (url) => {
    const file = path.join(root, 'public', decodeURIComponent(new URL(String(url), 'http://localhost/').pathname));
    const ok = String(url).startsWith('/') || String(url).startsWith('http://localhost');
    if (!ok || !fs.existsSync(file) || fs.statSync(file).isDirectory()) return new Response('', { status: 404 });
    return new Response(fs.readFileSync(file));
  };
  const adapter = await import(pathToFileURL(tmp).href);
  return adapter.loadShowdownDex();
}

console.log = console.warn = () => {};
if (!check && !dumpTo) for (const f of [engineFile, factsFile]) fs.rmSync(f, { force: true });
// The app needs this list while it loads, so it comes first.
const pack = (file) => JSON.parse(fs.readFileSync(path.join(root, 'public', file), 'utf8').replace(/^\uFEFF/, ''));
const officialDex = pack('vendor/showdown/data/pokedex.json');
const part1 = pack('data/soulstones-part1/generated/pokedex.soulstones-part1.json');
const fromSoulstones2 = new Set(Object.keys(pack('data/ss2-patch/generated/pokedex.ss2-soulstones.json')).map(id));
// Most Orion Megas are only in the Pokeathlon pack.
for (const [key, mon] of Object.entries(pack('data/pokeathlon/generated/pokedex.pokeathlon.json'))) {
  if (mon?.tags?.includes?.('Soulstones') && !part1[key] && !officialDex[key]) fromSoulstones2.add(id(key));
}
const versions = JSON.stringify({
  abilities: Object.keys(createRequire(import.meta.url)(path.join(backend, 'dist/data/soulstones-abilities.js')).abilities).sort(),
  species: [...fromSoulstones2].sort(),
}) + '\n';
if (check && (!fs.existsSync(versionsFile) || fs.readFileSync(versionsFile, 'utf8').replace(/\r/g, '') !== versions)) {
  say('ability-versions.json is out of date. Run: node scripts/sync-battle-dex.mjs');
  process.exit(1);
}
if (!check && !dumpTo) { fs.mkdirSync(outDir, { recursive: true }); fs.writeFileSync(versionsFile, versions); }
const app = await loadAppDex();
if (dumpTo) {
  fs.writeFileSync(dumpTo, JSON.stringify(app));
  say(`Saved the app dex to ${dumpTo}`);
  process.exit(0);
}
require(path.join(backend, 'dist/sync-ps-engine.js'));
const { Dex } = require(path.join(backend, 'node_modules/pokemon-showdown'));
const engine = Dex.data;
console.log = say;

const patch = { species: {}, moves: {}, items: {}, abilities: {} };
const facts = {};
const pick = (o, keys) => Object.fromEntries(keys.filter((k) => o[k] !== undefined).map((k) => [k, o[k]]));
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const STATS = ['hp', 'atk', 'def', 'spa', 'spd', 'spe'];
// Homebrew test entries that only exist in the test data.
const skip = (key) => /^(testmon|dinomon|missingno)/.test(key);

for (const [key, mon] of Object.entries(app.pokedex)) {
  if (!mon?.baseStats || !mon.types || skip(key)) continue;
  const known = engine.Pokedex[key];
  const wanted = pick(mon, ['num', 'name', 'types', 'baseStats', 'abilities', 'weightkg', 'heightm', 'gender', 'genderRatio', 'baseSpecies', 'forme', 'requiredItem', 'isMega', 'battleOnly', 'changesFrom', 'color']);
  if (!wanted.weightkg) delete wanted.weightkg;
  const differs = !known || id(known.name) !== id(mon.name)
    || STATS.some((s) => known.baseStats?.[s] !== mon.baseStats[s])
    || !same(known.types, mon.types)
    || !same(Object.values(known.abilities ?? {}).map(id), Object.values(mon.abilities ?? {}).map(id))
    || (!!wanted.weightkg && known.weightkg !== wanted.weightkg);
  if (differs) patch.species[key] = wanted;

  // Mega Stones: the engine only Mega Evolves with an item that names the form.
  if (/mega/i.test(mon.forme ?? '') && mon.requiredItem && mon.baseSpecies) {
    const stone = id(mon.requiredItem);
    const item = engine.Items[stone];
    if (!item?.megaStone) {
      patch.items[stone] = { name: app.items[stone]?.name ?? mon.requiredItem, megaStone: mon.name, megaEvolves: engine.Pokedex[id(mon.baseSpecies)]?.baseSpecies ?? mon.baseSpecies, itemUser: [mon.baseSpecies], desc: app.items[stone]?.desc };
    }
  }
}
for (const [key, item] of Object.entries(app.items)) {
  if (!engine.Items[key] && !patch.items[key]) patch.items[key] = pick({ ...item, megaStone: undefined }, ['name', 'desc', 'shortDesc', 'flingPower', 'flingEffect', 'flingStatus']);
}
for (const [key, ability] of Object.entries(app.abilities)) {
  if (!engine.Abilities[key] && ability?.name) patch.abilities[key] = pick(ability, ['name', 'desc', 'shortDesc']);
}
for (const mon of Object.values(app.pokedex)) for (const name of Object.values(mon.abilities ?? {})) {
  const key = id(name);
  if (key && !engine.Abilities[key] && !patch.abilities[key]) patch.abilities[key] = { name };
}

const certain = /\b(never miss(es)?|hits without fail|certain to hit|always hits( and\b|\.|$))/i;
// Official moves are right on both sides already.
const official = JSON.parse(fs.readFileSync(path.join(root, 'public/vendor/showdown/data/moves.json'), 'utf8'));
const isOfficial = (key, move) => !!official[key] && official[key].type === move.type && !['Custom', 'CAP'].includes(official[key].isNonstandard);
const NEEDS_NO_AIM = new Set(['self', 'allySide', 'allyTeam', 'allies', 'adjacentAlly', 'adjacentAllyOrSelf', 'foeSide', 'all']);
for (const [key, move] of Object.entries(app.moves)) {
  if (!move?.name || !move.type || !Dex.types.get(move.type).exists) continue;
  const known = engine.Moves[key];
  if (!known) {
    patch.moves[key] = pick(move, ['num', 'name', 'type', 'basePower', 'category', 'accuracy', 'pp', 'priority', 'target', 'flags', 'secondary', 'secondaries', 'drain', 'recoil', 'multihit', 'boosts', 'self', 'status', 'heal', 'critRatio', 'weather', 'terrain', 'desc', 'shortDesc']);
    if (/user faints/i.test(move.desc ?? '')) patch.moves[key].selfdestruct = 'always';
    if (!move.target) facts[key] = { target: 'normal' };
    if (/^Hidden Power /.test(move.name)) patch.moves[key].realMove = 'Hidden Power';
    continue;
  }
  if (isOfficial(key, move)) continue;
  const fix = {};
  if (id(known.name) !== id(move.name)) fix.name = move.name;
  if (known.type !== move.type) fix.type = move.type;
  if ((move.basePower ?? 0) !== (known.basePower ?? 0)) fix.basePower = move.basePower ?? 0;
  // A one-hit KO is an attack for the engine, whatever the pack calls it.
  if (known.ohko && known.category !== move.category) (facts[key] ??= {}).category = known.category;
  else if (move.category && known.category !== move.category) fix.category = move.category;
  if (move.pp && known.pp !== move.pp) fix.pp = move.pp;
  if (/user faints/i.test(move.desc ?? '') && !known.selfdestruct && !known.onHit) fix.selfdestruct = 'always';
  if (known.isZ && !move.isZ && known.isNonstandard !== 'Custom') Object.assign(fix, { isZ: false, isNonstandard: 'Custom' }); // a fan move named like a Z-move

  const factsHere = facts[key] ?? {};
  const target = known.target ?? move.target ?? 'normal';
  if (!known.target) fix.target = target;
  if (move.target !== target) factsHere.target = target;
  const priority = known.priority ?? 0;
  if ((move.priority ?? 0) !== priority) factsHere.priority = priority;
  const accuracy = NEEDS_NO_AIM.has(target) || certain.test(move.desc ?? '') ? true : move.accuracy ?? known.accuracy ?? true;
  if (move.accuracy !== accuracy) factsHere.accuracy = accuracy;
  if (known.accuracy !== accuracy) fix.accuracy = accuracy;

  if (Object.keys(fix).length) patch.moves[key] = fix;
  if (Object.keys(factsHere).length) facts[key] = factsHere;
}

const count = (o) => Object.keys(o).length;
const total = Object.values(patch).reduce((n, group) => n + count(group), 0) + count(facts);
if (check) {
  if (total) {
    for (const [group, entries] of Object.entries({ ...patch, 'app move facts': facts })) if (count(entries)) say(`${group}: ${count(entries)}  ${JSON.stringify(Object.entries(entries).slice(0, 4))}`);
    say(`App and battle engine differ in ${total} places. Run: node scripts/sync-battle-dex.mjs`);
    process.exit(1);
  }
  say(`App and battle engine agree: ${count(app.pokedex)} Pokemon, ${count(app.moves)} moves, ${count(app.abilities)} abilities, ${count(app.items)} items.`);
} else {
  fs.mkdirSync(outDir, { recursive: true });
  const sorted = (o) => Object.fromEntries(Object.entries(o).sort(([a], [b]) => (a < b ? -1 : 1)));
  fs.writeFileSync(engineFile, JSON.stringify(Object.fromEntries(Object.entries(patch).map(([k, v]) => [k, sorted(v)])), null, 1) + '\n');
  fs.writeFileSync(factsFile, JSON.stringify(sorted(facts), null, 1) + '\n');
  say(`Wrote ${count(patch.species)} Pokemon, ${count(patch.moves)} moves, ${count(patch.items)} items, ${count(patch.abilities)} abilities for the engine and ${count(facts)} move facts for the app.`);
}
process.exit(0);
