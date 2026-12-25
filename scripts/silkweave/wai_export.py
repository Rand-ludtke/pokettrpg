"""Bring My AI's WAI-illustrious Silkweave designs into pokettrpg as its HOME sprite set (owner 2026-12-07: "for images im
fine with a 96x96 version but also make one with the WAI model").

My AI paints each design on a plain white background at 1024x1024 (myai_wai.py queues them; the app keeps them as the
species' 'design' sprite set with its back view and colour-changer shinies). For pokettrpg each view is cut out (the white
background and its pale ground shadow, flood-filled from the edges, so white inside the dark outline stays), trimmed, centred
and fitted to the HOME folders' 192x192 RGBA:
    sprites/home/<id>.png  home-shiny/   (+ sprites/index.json; home-back/ and home-back-shiny/ with --backs)
The app shows this HOME set by default for the family (HOME_ART_SPECIES in adapter.ts); the 96x96 sets stay in the picker. A design without a colour-changer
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
# Back views are exported only with --backs (My AI paints real back views since its T983 fix; run --backs once every
# design's back has been checked).
FRONTS = {k: v for k, v in FOLDERS.items() if not k.startswith('back')}
# Paintings whose white background is closed in by lines that are not body (Loomlet's back: a ring of web all round it;
# Arbaloom's back: the silk it hangs from), so the flood from the edges cannot reach it. Every enclosed white shape in
# these is background. Keyed by the painting, so a repaint is judged afresh; size and colour alone cannot tell these
# from white body parts (Tensilk's white spikes are as small and as white as Arbaloom's gaps between strands).
ENCLOSED_BACKGROUND = {
    '5f1290775b9b4336931b757b54361899.png',   # Loomlet back
    '73e040f1927543d3a8807f68b22136c8.png',   # Arbaloom back
}

# Drawn by hand (arbaloom_home.py), not by My AI: an export must not put the old painting back.
HAND_DRAWN = {'arbaloom'}
# Only the back is drawn by hand (backs_home.py), because the painted one showed the spider's face.
HAND_DRAWN_BACKS = {'triarac', 'slingloom', 'bolaselle', 'ogranet', 'hatchit', 'bastilid', 'skimlet', 'bellubble', 'pipounce', 'portiarch', 'myrmidot',
                    'petalurk', 'petalurk-buttercup', 'petalurk-cherry', 'petalurk-autumn'}


def cutout(raw, enclosed=False):
    """RGBA with the edge-connected white background (and its pale shadow) transparent; with `enclosed`, every enclosed
    white shape too (ENCLOSED_BACKGROUND)."""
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
    outside |= ground(bg & ~outside, outside, low=0.0 if enclosed else 0.6)
    out = np.asarray(img).copy()
    out[..., 3] = np.where(outside, 0, out[..., 3])
    out[..., 3] = np.where(creature(out[..., 3] > 24), out[..., 3], 0)
    return Image.fromarray(out, 'RGBA')


def _components(mask, grid=256):
    """[(area, centre y, label mask at full size)] of the connected shapes in `mask`, labelled on a `grid`-sized copy."""
    import numpy as np
    from PIL import Image, ImageDraw
    h, w = mask.shape
    small = np.asarray(Image.fromarray(mask.astype(np.uint8) * 255, 'L').resize((grid, grid), Image.BOX)) > 127
    lab = Image.fromarray(small.astype(np.uint8) * 255, 'L').copy()
    out = []
    for value in range(1, 250):
        seeds = np.argwhere(np.asarray(lab) == 255)
        if not len(seeds):
            break
        y, x = seeds[0]
        ImageDraw.floodfill(lab, (int(x), int(y)), value)
        part = np.asarray(lab) == value
        ys = np.nonzero(part)[0]
        out.append((int(part.sum()), float(ys.mean()) / grid, part))
    return out, (w, h)


def ground(inside_bg, outside, low=0.6, least=0.002):
    """Pale background enclosed by the legs (the ground shadow between them, which the flood from the edges cannot
    reach): enclosed pale shapes of at least `least` of the picture whose centre is in the lower part of the creature
    (below `low` of its height). White body parts higher up (a pale abdomen, petals on the back) stay."""
    import numpy as np
    from PIL import Image
    body = ~outside
    rows = np.nonzero(body.any(1))[0]
    if not len(rows):
        return np.zeros_like(outside)
    top, bottom = rows[0] / body.shape[0], rows[-1] / body.shape[0]
    parts, (w, h) = _components(inside_bg)
    keep = np.zeros(parts[0][2].shape, bool) if parts else None
    for area, cy, part in parts:
        if area >= least * part.size and cy >= top + low * (bottom - top):
            keep |= part
    if keep is None:
        return np.zeros_like(outside)
    return (np.asarray(Image.fromarray(keep.astype(np.uint8) * 255, 'L').resize((w, h), Image.NEAREST)) > 0) & inside_bg


def creature(solid, grid=256, keep=0.15):
    """The pixels of the creature: the largest connected shape, plus any shape at least `keep` of its size (a lure or
    petal that does not touch the body). Drops what WAI sometimes adds apart from it: a logo or copyright line, a tiny
    second spider, a crab (labelled on a `grid`-sized copy, then scaled back)."""
    import numpy as np
    from PIL import Image, ImageDraw
    h, w = solid.shape
    small = np.asarray(Image.fromarray(solid.astype(np.uint8) * 255, 'L').resize((grid, grid), Image.BOX)) > 40
    lab = Image.fromarray(small.astype(np.uint8) * 255, 'L').copy()
    areas = {}
    for value in range(1, 250):
        seeds = np.argwhere(np.asarray(lab) == 255)
        if not len(seeds):
            break
        y, x = seeds[0]
        ImageDraw.floodfill(lab, (int(x), int(y)), value)
        areas[value] = int((np.asarray(lab) == value).sum())
    if not areas:
        return solid
    big = max(areas.values())
    kept = np.isin(np.asarray(lab), [v for v, a in areas.items() if a >= keep * big])
    # grow the kept shapes a little so their soft edges survive the scale back
    grown = np.asarray(Image.fromarray(kept.astype(np.uint8) * 255, 'L').filter(__import__('PIL.ImageFilter', fromlist=['x']).MaxFilter(5)))
    return np.asarray(Image.fromarray(grown, 'L').resize((w, h), Image.NEAREST)) > 0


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
        if sid in HAND_DRAWN:
            continue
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


def export(world_path, media, check=False, backs=False):
    world = json.loads(Path(world_path).read_text(encoding='utf-8'))
    rows = design_rows(world)
    report = {'painted': sorted(rows), 'missing': [s for s in look_ids() if s not in rows], 'written': 0, 'incomplete': []}
    for sid, row in rows.items():
        views = FOLDERS if backs and sid not in HAND_DRAWN_BACKS else FRONTS
        if views is FOLDERS and (row.get('back_pending') or row.get('back') in (None, row.get('front'))):
            report['incomplete'].append(sid + ' (back not painted yet)')
            continue
        files = {v: row.get(v) for v in views}
        for view in [v for v in views if not v.endswith('_shiny')]:
            if not files[view + '_shiny'] or row.get(view + '_shiny_of') != files[view]:
                files[view + '_shiny'] = None if check else shiny_of(files[view], sid, media)
        if check:
            continue
        cut = {}
        for view in [v for v in views if not v.endswith('_shiny')]:
            cut[view] = cutout((Path(media) / files[view]).read_bytes(), files[view] in ENCLOSED_BACKGROUND)
        for view in [v for v in views if v.endswith('_shiny')]:
            # the shiny is the same picture recoloured: reuse its view's mask (a recoloured backdrop is not "white")
            from PIL import Image
            img = Image.open(Path(media) / files[view]).convert('RGBA')
            base = cut[view[:-len('_shiny')]]
            if img.size != base.size:
                img = img.resize(base.size, Image.LANCZOS)
            img.putalpha(base.getchannel('A'))
            cut[view] = img
        for view, folder in views.items():
            target = SPRITES / folder / ('%s.png' % sid)
            target.parent.mkdir(parents=True, exist_ok=True)
            fit(cut[view]).save(target, optimize=True)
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
    ap.add_argument('--backs', action='store_true', help='also the back views (once My AI paints real ones)')
    a = ap.parse_args(argv[1:])
    print(json.dumps(export(a.world, a.media, a.check, a.backs), indent=1))
    if a.sheet:
        print('sheet rows:', sheet(a.sheet))


if __name__ == '__main__':
    main(sys.argv)
