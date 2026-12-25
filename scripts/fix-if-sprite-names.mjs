#!/usr/bin/env node
/**
 * Give the Infinite Fusion custom sprites their correct National Dex file names.
 *
 * Infinite Fusion numbers Pokemon its own way after #251 (its 319 is Chimchar, National 390).
 * The old sync_ifdex_sprites.py renamed the files from IF numbers to National numbers in place and was
 * run many times. The two number ranges overlap, so every extra run moved files that were already right,
 * and clashes got extra letters. A file name alone can't tell which files that happened to.
 *
 * This tool never guesses from the current name. It identifies each picture by its MD5 against a list of
 * original IF names, then works out the one correct name. It is safe to run again: a second run finds
 * nothing to do. Every move is written to a manifest first, and `undo` puts the old names back.
 *
 *   node scripts/fix-if-sprite-names.mjs plan  --dir <sprites> --originals <tsv> --backup <dir>
 *   node scripts/fix-if-sprite-names.mjs apply --dir <sprites> --originals <tsv> --backup <dir>
 *   node scripts/fix-if-sprite-names.mjs undo  --dir <sprites> --backup <dir>
 *
 * <tsv> has one `originalName<TAB>md5` per line, e.g. `319a<TAB>0fbae2…` or `1.280<TAB>…`.
 * --backup must be on the same drive and outside <sprites>; duplicates and unidentified files that hold a
 * name another sprite needs are moved there, never deleted.
 */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';
import { fileURLToPath, pathToFileURL } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const DATA = path.join(HERE, '..', 'tauri-app', 'public', 'data');
const NAME_RE = /^(\d+(?:\.\d+)*)([a-z]*)$/i;

/** 0 → a, 25 → z, 26 → aa */
export function letters(i) {
  let s = '';
  for (let v = i; v >= 0; v = Math.floor(v / 26) - 1) s = String.fromCharCode(97 + (v % 26)) + s;
  return s;
}

export function makeConverter(ifToNat, natToIf) {
  const nat = (id) => Number(ifToNat[id] ?? id);
  return (original) => {
    const m = NAME_RE.exec(original);
    if (!m) return null;
    const ids = m[1].split('.').map(Number);
    // Castform (Sunny), Ultra Necrozma etc. share a National number with the normal form.
    // The normal form keeps its own letters; the others take the next free ones.
    const isForm = ids.some((id) => Number(natToIf[nat(id)] ?? id) !== id);
    return { stem: ids.map(nat).join('.'), suffix: m[2].toLowerCase(), isForm };
  };
}

/**
 * files: [{name (no extension), md5}], originals: [[originalName, md5]]
 * Returns { moves: [{from, to}], park: [{from, why}], unknown: [name], correct }
 */
export function planNames(files, originals, convert) {
  const byHash = new Map();
  for (const [name, md5] of originals) {
    if (!byHash.has(md5)) byHash.set(md5, new Set());
    byHash.get(md5).add(name);
  }
  const held = new Map(); // md5 -> local names
  const unknown = [];
  for (const f of files) {
    if (!byHash.has(f.md5)) { unknown.push(f.name); continue; }
    if (!held.has(f.md5)) held.set(f.md5, []);
    held.get(f.md5).push(f.name);
  }

  // Every original name we hold a picture for, with the normal forms first.
  const wanted = [];
  for (const [md5, names] of held) {
    for (const original of byHash.get(md5)) {
      const c = convert(original);
      if (c) wanted.push({ md5, original, ...c, held: names });
    }
  }
  const order = new Intl.Collator('en', { numeric: true });
  wanted.sort((a, b) => a.isForm - b.isForm || order.compare(a.original, b.original));

  const taken = new Map(); // target name -> md5
  for (const w of wanted) if (!w.isForm) taken.set(w.stem + w.suffix, w.md5);
  for (const w of wanted) {
    w.target = w.stem + w.suffix;
    if (!w.isForm) continue;
    for (let i = 0; taken.has(w.target); i++) w.target = w.stem + letters(i);
    taken.set(w.target, w.md5);
  }

  const targetsOf = new Map();
  for (const w of wanted) {
    if (!targetsOf.has(w.md5)) targetsOf.set(w.md5, []);
    targetsOf.get(w.md5).push(w.target);
  }
  const moves = [], park = [], copies = [];
  let correct = 0;
  for (const [md5, names] of held) {
    const targets = new Set(targetsOf.get(md5) || []);
    const spare = [];
    for (const n of names) { if (targets.delete(n)) correct++; else spare.push(n); }
    for (const to of targets) {
      if (spare.length) moves.push({ from: spare.shift(), to });
      else copies.push({ md5, to }); // the pack itself reuses this picture under several names
    }
    for (const from of spare) park.push({ from, why: 'duplicate' });
  }
  const still = [];
  for (const n of unknown) (taken.has(n) ? park.push({ from: n, why: 'unidentified' }) : still.push(n));
  return { moves, copies, park, unknown: still, correct };
}

async function hashDir(dir) {
  const names = fs.readdirSync(dir, { withFileTypes: true })
    .filter((e) => e.isFile() && /\.png$/i.test(e.name) && NAME_RE.test(e.name.slice(0, -4)))
    .map((e) => e.name.slice(0, -4));
  const out = [];
  let i = 0;
  await Promise.all(Array.from({ length: 32 }, async () => {
    while (i < names.length) {
      const name = names[i++];
      const md5 = crypto.createHash('md5').update(await fs.promises.readFile(path.join(dir, `${name}.png`))).digest('hex');
      out.push({ name, md5 });
    }
  }));
  return out;
}

function runMoves(list) {
  for (const [from, to] of list) {
    if (fs.existsSync(to)) throw new Error(`refusing to overwrite ${to}`);
    fs.renameSync(from, to);
  }
}

function undo(dir, backup) {
  const file = path.join(backup, 'manifest.json');
  const m = JSON.parse(fs.readFileSync(file, 'utf8'));
  for (const c of m.copies) fs.rmSync(path.join(dir, `${c.to}.png`), { force: true });
  const at = (from, to) => (fs.existsSync(to) ? to : path.join(backup, 'staging', `${from}.png`));
  const stage = [], back = [];
  for (const { from, to } of m.moves) {
    const tmp = path.join(backup, 'staging', `${from}.png`);
    if (!fs.existsSync(tmp)) stage.push([at(from, path.join(dir, `${to}.png`)), tmp]);
    back.push([tmp, path.join(dir, `${from}.png`)]);
  }
  runMoves(stage);
  runMoves(back);
  for (const { from, why } of m.park) runMoves([[path.join(backup, why, `${from}.png`), path.join(dir, `${from}.png`)]]);
  fs.renameSync(file, path.join(backup, `manifest.undone-${Date.now()}.json`));
  console.log(`restored ${m.moves.length + m.park.length} file names`);
}

async function main() {
  const [cmd, ...rest] = process.argv.slice(2);
  const opt = {};
  for (let i = 0; i < rest.length; i += 2) opt[rest[i].replace(/^--/, '')] = path.resolve(rest[i + 1]);
  if (!['plan', 'apply', 'undo'].includes(cmd) || !opt.dir || !opt.backup) {
    console.error('usage: plan|apply|undo --dir <sprites> --originals <tsv> --backup <dir>');
    process.exit(2);
  }
  if (cmd === 'undo') return undo(opt.dir, opt.backup);

  const json = (f) => JSON.parse(fs.readFileSync(path.join(DATA, f), 'utf8'));
  const convert = makeConverter(json('ifdex-to-national.json'), json('national-to-ifdex.json'));
  const originals = fs.readFileSync(opt.originals, 'utf8').split(/\r?\n/).filter(Boolean).map((l) => l.split('\t'));
  const files = await hashDir(opt.dir);
  const p = planNames(files, originals, convert);
  console.log({ files: files.length, alreadyCorrect: p.correct, rename: p.moves.length, copy: p.copies.length, park: p.park.length, unidentified: p.unknown.length });
  console.log('examples:', p.moves.slice(0, 8).map((m) => `${m.from} -> ${m.to}`).join(', '));
  if (cmd === 'plan' || !(p.moves.length + p.park.length + p.copies.length)) return;

  const manifest = path.join(opt.backup, 'manifest.json');
  if (fs.existsSync(manifest)) throw new Error(`${manifest} exists; use a new --backup folder`);
  for (const d of ['staging', 'duplicate', 'unidentified']) fs.mkdirSync(path.join(opt.backup, d), { recursive: true });
  fs.writeFileSync(manifest, JSON.stringify({ dir: opt.dir, created: new Date().toISOString(), ...p }));

  const inDir = (n) => path.join(opt.dir, `${n}.png`), tmp = (n) => path.join(opt.backup, 'staging', `${n}.png`);
  runMoves(p.park.map((x) => [inDir(x.from), path.join(opt.backup, x.why, `${x.from}.png`)]));
  runMoves(p.moves.map((m) => [inDir(m.from), tmp(m.from)]));
  runMoves(p.moves.map((m) => [tmp(m.from), inDir(m.to)]));
  if (p.copies.length) {
    const now = new Map((await hashDir(opt.dir)).map((f) => [f.md5, f.name]));
    for (const c of p.copies) fs.copyFileSync(inDir(now.get(c.md5)), inDir(c.to), fs.constants.COPYFILE_EXCL);
  }
  console.log(`done; undo with: node scripts/fix-if-sprite-names.mjs undo --dir "${opt.dir}" --backup "${opt.backup}"`);
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) await main();
