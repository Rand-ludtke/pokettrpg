"""Install the painted HOME sprites of the Silkweave Mega Evolutions (owner 2026-12-26: the 3D renders were "way too
cartoony make them in the pokemon style").

My AI's WAI model painted each mega at 1024x1024 on white: <look>_front.png, _back.png, _front_shiny.png and
_back_shiny.png, each shiny being the same picture recoloured. This cuts them out, fits them to the HOME folders' 192x192
and writes sprites/home/<look>.png, home-shiny/, home-back/ and home-back-shiny/.

The megas have their own cutout because wai_export.cutout also clears pale greys, which eats Ogranet's tusks and
Bastilid's leg plates. Here only near-white counts as background: what touches the edge, plus the enclosed gaps in GAPS
(between bow and string, between legs, holes in the net). Other enclosed white is paint (bolt, orb, tusks, highlights).

    python -B scripts/silkweave/megas_painted.py <folder with the paintings>
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from build_silkweave import SPRITES  # noqa: E402
from wai_export import FOLDERS, creature, fit  # noqa: E402

# One point inside each enclosed piece of background, in the painting's own pixels. A repaint needs new points.
GAPS = {
    ('arbaloom-mega', 'front'): [(406, 253), (529, 510), (824, 428), (709, 517), (802, 460), (757, 482)],
    ('arbaloom-mega', 'back'): [(228, 447), (224, 504), (685, 528), (244, 616), (726, 624)],
    ('slingloom-mega', 'front'): [(290, 333), (749, 232), (621, 264), (342, 611), (802, 516)],
    ('slingloom-mega', 'back'): [(402, 260), (625, 262), (290, 334), (320, 389), (719, 383), (774, 489), (293, 498)],
    ('ogranet-mega', 'front'): [(726, 219), (292, 233), (294, 207), (231, 519), (845, 519)],
    ('ogranet-mega', 'back'): [(755, 191), (254, 215), (165, 531)],
    ('bastilid-mega', 'front'): [(183, 506), (816, 507), (880, 611), (140, 610), (634, 699), (380, 700)],
    ('bastilid-mega', 'back'): [(203, 480), (816, 477)],
}
# The shiny Arbaloom's silk came out half purple, half gold: these strings (from, to, half width) are made all gold.
GOLD_SILK = {('arbaloom-mega', 'front'): [((176, 193), (590, 124), 14), ((708, 163), (890, 422), 11)]}


def background(img, gaps):
    a = np.asarray(img).astype(np.int16)
    lo, hi = a.min(-1), a.max(-1)
    white = (lo >= 236) & (hi - lo <= 12)
    mask = Image.fromarray(np.pad(white, 1, constant_values=True).astype(np.uint8) * 255, 'L').copy()
    ImageDraw.floodfill(mask, (0, 0), 128)
    for x, y in gaps:
        if mask.getpixel((x + 1, y + 1)) != 255:
            raise ValueError('no enclosed background at %s: was this repainted?' % ((x, y),))
        ImageDraw.floodfill(mask, (x + 1, y + 1), 128)
    out = np.asarray(mask) == 128
    near = out.copy()
    for shift in (1, -1):
        near |= np.roll(out, shift, 0) | np.roll(out, shift, 1)
    # the pale half-blended pixel between the background and an outline would be a white halo
    return out[1:-1, 1:-1] | (near[1:-1, 1:-1] & (lo > 150) & (hi - lo < 60))


def gold_silk(img, strings):
    a = np.asarray(img).astype(np.float32)
    yy, xx = np.mgrid[:a.shape[0], :a.shape[1]].astype(np.float32)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    for (x0, y0), (x1, y1), half in strings:
        dx, dy = x1 - x0, y1 - y0
        length = (dx * dx + dy * dy) ** 0.5
        along = ((xx - x0) * dx + (yy - y0) * dy) / length
        off = np.abs((xx - x0) * dy - (yy - y0) * dx) / length
        # the silk is a paler purple than the abdomen behind it
        silk = (along >= 0) & (along <= length) & (off <= half) & (b > g + 8) & (g > 98)
        light = np.clip((g - 98) / 140, 0, 1)[..., None]
        gold = np.array([232, 188, 62]) * (1 - light) + np.array([255, 246, 214]) * light
        a = np.where(silk[..., None], gold, a)
    return Image.fromarray(a.astype(np.uint8), 'RGB')


def main(argv):
    folder = Path(argv[1])
    for (look, view), gaps in GAPS.items():
        base = Image.open(folder / ('%s_%s.png' % (look, view))).convert('RGB')
        solid = ~background(base, gaps)
        solid &= creature(solid)
        alpha = Image.fromarray(solid.astype(np.uint8) * 255, 'L')
        shiny = Image.open(folder / ('%s_%s_shiny.png' % (look, view))).convert('RGB')
        shiny = gold_silk(shiny, GOLD_SILK.get((look, view), []))
        for key, img in ((view, base), (view + '_shiny', shiny)):
            img.putalpha(alpha)
            fit(img).save(SPRITES / FOLDERS[key] / ('%s.png' % look), optimize=True)
            print(FOLDERS[key], look)


if __name__ == '__main__':
    main(sys.argv)
