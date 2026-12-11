/**
 * Move the Wylin sprites out of wylin-customs.generated.json into PNG files.
 *
 * The pack used to carry every sprite as a base64 data URL (53 MB, with front/gen5 and shiny/gen5-shiny stored twice),
 * and the Dex, the PC species box and battles all wait for it, so the app showed "Loading Pokédex data..." for
 * about 40 seconds on the web. Each sprite becomes tauri-app/public/data/more-pokemon/sprites/wylin/<key>[-<slot>].png
 * and the pack keeps its path (resolved against the public base by the adapter). Safe to run again: entries that are
 * already paths are left alone.
 *
 * Usage: node scripts/split-wylin-sprites.mjs
 */
import { mkdirSync, readFileSync, writeFileSync } from 'fs';
import { join, resolve } from 'path';

const ROOT = resolve(import.meta.dirname, '..');
const PUBLIC = join(ROOT, 'tauri-app', 'public');
const JSON_PATH = join(PUBLIC, 'data', 'more-pokemon', 'generated', 'wylin-customs.generated.json');
export const SPRITE_DIR = 'data/more-pokemon/sprites/wylin';

/** The file name for a slot: front and gen5 share <key>.png, shiny and gen5-shiny share <key>-shiny.png. */
export function spriteFile(key, slot) {
  if (slot === 'front' || slot === 'gen5') return `${key}.png`;
  if (slot === 'shiny' || slot === 'gen5-shiny') return `${key}-shiny.png`;
  return `${key}-${slot}.png`;
}

const json = JSON.parse(readFileSync(JSON_PATH, 'utf8'));
mkdirSync(join(PUBLIC, SPRITE_DIR), { recursive: true });
let written = 0;
for (const [key, slots] of Object.entries(json.sprites || {})) {
  for (const [slot, value] of Object.entries(slots || {})) {
    const m = /^data:image\/png;base64,(.*)$/s.exec(String(value || ''));
    if (!m) continue;
    const rel = `${SPRITE_DIR}/${spriteFile(key, slot)}`;
    writeFileSync(join(PUBLIC, rel), Buffer.from(m[1], 'base64'));
    slots[slot] = rel;
    written++;
  }
}
writeFileSync(JSON_PATH, JSON.stringify(json));
console.log(`Moved ${written} sprite slots into ${SPRITE_DIR}/`);
