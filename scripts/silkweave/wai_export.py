"""Bring My AI's WAI-illustrious Silkweave designs into pokettrpg as its HOME sprite set (owner 2026-12-07: "for images im
fine with a 96x96 version but also make one with the WAI model").

My AI paints each design on a plain white background at 1024x1024 (myai_wai.py queues them; the app keeps them as the
species' 'design' sprite set with its back view and colour-changer shinies). For pokettrpg each view is cut out (the white
background and its pale ground shadow, flood-filled from the edges, so white inside the dark outline stays), trimmed, centred
and fitted to the HOME folders' 192x192 RGBA:
    sprites/home/<id>.png  home-shiny/  home-back/  home-back-shiny/   (+ sprites/index.json)
The 96x96 gen5 / animated sets stay the default; HOME is another set in the sprite picker. A design without a colour-changer
shiny yet gets one here from the same colour changer and hue My AI uses (pokemon_battle_sprites.shiny_variant).

    python -B scripts/silkweave/wai_export.py <world json> [--media <Generated Media dir>] [--check]
"""
from __future__ import annotations

import io
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build_silkweave import SPRITES, json_style, look_ids, read_json, write_json  # noqa: E402
from myai_world import myai  # noqa: E402

SIZE = 192
FOLDERS = {'front': 'home', 'front_shiny': 'home-shiny', 'back': 'home-back', 'back_shiny': 'home-back-shiny'}


def cutout(raw):
    """RGBA with the edge-connected white background (and its pale shadow) transparent."""
    import numpy as np
    from PIL import Image, ImageDraw
    img = Image.open(io.BytesIO(raw)).convert('RGBA')
    a = np.asarray(img).astype(np.int16)
    rgb, alpha = a[..., :3], a[..., 3]
    hi, lo = rgb.max(-1), rgb.min(-1)
    bg = ((lo > 200) & (hi - lo < 40)) | ((hi > 165) & (hi - lo < 75) & (rgb[..., 2] >= rgb[..., 0])) | (alpha < 16)
    mask = Image.fromarray(np.pad(bg, 1, constant_values=True).astype(np.uint8) * 255, 'L').copy()   # writable
    ImageDraw.floodfill(mask, (0, 0), 128)
    outside = (np.asarray(mask)[1:-1, 1:-1] == 128)
    out = np.asarray(img).copy()
    out[..., 3] = np.where(outside, 0, out[..., 3])
    return Image.fromarray(out, 'RGBA')


def fit(img, size=SIZE, margin=0.04):
    """Trim to the creature, centre it in a square with a small margin, and scale to `size` (premultiplied, so the edge
    pixels blend into transparency instead of into white)."""
    import numpy as np
    from PIL import Image
    box = img.getchannel('A').point(lambda v: 255 if v > 24 else 0).getbbox()
    if not box:
        raise ValueError('nothing left after the cutout')
    img = img.crop(box)
    side = int(max(img.size) * (1 + 2 * margin))
    sq = Image.new('RGBA', (side, side), (0, 0, 0, 0))
    sq.paste(img, ((side - img.width) // 2, (side - img.height) // 2))
    a = np.asarray(sq).astype(np.float32) / 255.0
    pre = np.dstack([a[..., :3] * a[..., 3:4], a[..., 3:4]])
    small = np.dstack([np.asarray(Image.fromarray((pre[..., c] * 255).astype(np.uint8), 'L').resize((size, size), Image.LANCZOS),
                                  dtype=np.float32) / 255.0 for c in range(4)])
    al = np.clip(small[..., 3:4], 1e-6, 1)
    rgb = np.where(al > 1e-3, small[..., :3] / al, 0)
    out = np.dstack([np.clip(rgb, 0, 1), np.clip(small[..., 3:4], 0, 1)])
    return Image.fromarray((out * 255 + 0.5).astype(np.uint8), 'RGBA')


def design_rows(world):
    """{look id: the 'design' sprite row} for every Silkweave look My AI has painted."""
    store = (world.get('pokemon') or {}).get('custom_sprites') or {}
    out = {}
    for sid in look_ids():
        key = sid.replace('-', '')
        row = next((r for r in store.get(key) or [] if isinstance(r, dict) and r.get('id') == 'design'), None)
        if row:
            out[sid] = row
    return out


def shiny_of(src, sid, media):
    """The colour changer's shiny of a view, with My AI's hue for this species (only when My AI has not made it yet)."""
    myai()
    import pokemon_battle_sprites
    import pokemon_recolour
    name = pokemon_recolour.media_copy('/api/media/' + src, pokemon_battle_sprites.shiny_variant(sid.replace('-', '')), str(media))
    return name.rsplit('/', 1)[-1]


def export(world_path, media, check=False):
    world = json.loads(Path(world_path).read_text(encoding='utf-8'))
    rows = design_rows(world)
    report = {'painted': sorted(rows), 'missing': [s for s in look_ids() if s not in rows], 'written': 0, 'incomplete': []}
    for sid, row in rows.items():
        if row.get('back_pending') or row.get('back') in (None, row.get('front')):
            report['incomplete'].append(sid + ' (back not painted yet)')
            continue
        files = {v: row.get(v) for v in FOLDERS}
        for view in ('front', 'back'):
            if not files[view + '_shiny'] or row.get(view + '_shiny_of') != files[view]:
                files[view + '_shiny'] = None if check else shiny_of(files[view], sid, media)
        if check:
            continue
        for view, folder in FOLDERS.items():
            raw = (Path(media) / files[view]).read_bytes()
            target = SPRITES / folder / ('%s.png' % sid)
            target.parent.mkdir(parents=True, exist_ok=True)
            fit(cutout(raw)).save(target, optimize=True)
            report['written'] += 1
    if not check and report['written']:
        path = SPRITES / 'index.json'
        data = read_json(path)
        for folder in FOLDERS.values():
            have = set(data['folders'].get(folder) or [])
            have.update(sid for sid in look_ids() if (SPRITES / folder / ('%s.png' % sid)).exists())
            data['folders'][folder] = sorted(have)
        write_json(path, data, json_style(path))
    return report


def sheet(out_path):
    """A contact sheet of every exported HOME view (front, shiny, back, back shiny per row) on a mid-grey checker."""
    from PIL import Image
    ids = [s for s in look_ids() if (SPRITES / 'home' / ('%s.png' % s)).exists()]
    cell = SIZE
    img = Image.new('RGBA', (cell * 4, cell * max(1, len(ids))), (150, 150, 160, 255))
    for y, sid in enumerate(ids):
        for x, folder in enumerate(FOLDERS.values()):
            p = SPRITES / folder / ('%s.png' % sid)
            if p.exists():
                img.alpha_composite(Image.open(p).convert('RGBA'), (x * cell, y * cell))
    img.convert('RGB').save(out_path)
    return len(ids)


def main(argv):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('world')
    ap.add_argument('--media', default='O:/My AI/Projects/Generated Media')
    ap.add_argument('--check', action='store_true')
    ap.add_argument('--sheet')
    a = ap.parse_args(argv[1:])
    print(json.dumps(export(a.world, a.media, a.check), indent=1))
    if a.sheet:
        print('sheet rows:', sheet(a.sheet))


if __name__ == '__main__':
    main(sys.argv)
