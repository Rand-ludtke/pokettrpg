"""A small Gen 5-style pixel-sprite renderer: shapes in, a 96 x 96 battle sprite out.

Parts (ellipses, polygons, tapered limbs) are drawn on a 4x supersampled label map, reduced to 96 x 96 by a weighted
majority (thin parts weigh more, so legs never vanish), then shaded in pixel-art tones (light from the upper left, a little
hue shift into the shadows), outlined with a dark tint of each part's own colour on the silhouette and a selective inner
line where a part overlaps the one behind it. Eyes get a glint; glass (bubbles, droplets) is translucent with a rim and a
highlight; strands and dots are drawn last at pixel level.

Every part carries a palette key, so a sprite can be redrawn in another palette (Petalurk's flower forms) and its shiny can
be checked part by part after the colour changer recolours it.
"""
from __future__ import annotations

import colorsys
import math

import numpy as np
from PIL import Image, ImageDraw

N = 96          # sprite size
S = 4           # supersampling
EMPTY_WEIGHT = 0.95
THIN_WEIGHT = 2.3
OUTLINE_INK = (22, 18, 28)


def rgb(hexcol):
    h = hexcol.lstrip('#')
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def hexof(c):
    return '#%02x%02x%02x' % tuple(int(max(0, min(255, round(v)))) for v in c[:3])


def mix(a, b, t):
    return tuple(a[i] * (1 - t) + b[i] * t for i in range(3))


def _hsv(c):
    return colorsys.rgb_to_hsv(*(v / 255.0 for v in c))


def _rgb(h, s, v):
    return tuple(x * 255 for x in colorsys.hsv_to_rgb(h % 1.0, max(0, min(1, s)), max(0, min(1, v))))


def tones(hexcol, flat=False):
    """{'light', 'base', 'shade', 'deep'} of a colour. A neutral colour (saturation under 0.15) keeps every tone neutral and a
    coloured one keeps every tone coloured, so all four stay in the colour changer's same group; shadows lean a few degrees
    toward blue-violet, lights toward yellow (classic pixel-art hue shifting, small enough to stay in one hue group)."""
    base = rgb(hexcol)
    h, s, v = _hsv(base)
    neutral = s < 0.15

    def shift(dh, ks, kv, smin=None, smax=None):
        hh = h + dh / 360.0 if not neutral else h
        ss = s * ks
        if neutral:
            ss = min(ss, 0.12)
        else:
            ss = max(ss, 0.17)
        if smax is not None:
            ss = min(ss, smax)
        vv = min(1.0, v * kv)
        return _rgb(hh, ss, vv)
    toward_blue = 1 if (h * 360 < 60 or h * 360 > 240) else -1   # shadows move toward 240 degrees the short way
    out = {'base': base,
           'light': shift(-4 * toward_blue, 0.82, 1.13 if v < 0.88 else 1.06),
           'shade': shift(5 * toward_blue, 1.08, 0.80),
           'deep': shift(9 * toward_blue, 1.12, 0.62)}
    if flat:
        out['light'] = base
    # keep a pale colour's shade out of the colour changer's outline band (value under 0.18)
    for k in ('shade', 'deep'):
        hh, ss, vv = _hsv(out[k])
        if vv < 0.2 and v >= 0.2:
            out[k] = _rgb(hh, ss, 0.2)
    return out


class Sprite:
    def __init__(self, palette):
        self.palette = dict(palette)
        self.parts = []
        self.strands = []
        self.dots = []
        self.glass = []

    # ------------------------------------------------------------------ shapes
    def _mask(self, fn):
        img = Image.new('L', (N * S, N * S), 0)
        fn(ImageDraw.Draw(img))
        return np.asarray(img) > 127

    def _add(self, key, mask, z, kind, **kw):
        self.parts.append(dict(key=key, mask=mask, z=z, kind=kind, **kw))
        return self

    def ellipse(self, key, cx, cy, rx, ry, z=0, kind='round', rot=0.0, thin=False, inner=True, gloss=False):
        if rot:
            pts = []
            a = math.radians(rot)
            for i in range(48):
                t = 2 * math.pi * i / 48
                x, y = rx * math.cos(t), ry * math.sin(t)
                pts.append(((cx + x * math.cos(a) - y * math.sin(a)) * S, (cy + x * math.sin(a) + y * math.cos(a)) * S))
            mask = self._mask(lambda d: d.polygon(pts, fill=255))
        else:
            mask = self._mask(lambda d: d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], fill=255))
        return self._add(key, mask, z, kind, center=(cx, cy), radii=(rx, ry), rot=rot, thin=thin, inner=inner, gloss=gloss)

    def poly(self, key, pts, z=0, kind='flat', thin=False, inner=True, center=None, radii=None):
        scaled = [(x * S, y * S) for x, y in pts]
        mask = self._mask(lambda d: d.polygon(scaled, fill=255))
        if center is None:
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            center = ((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2)
            radii = ((max(xs) - min(xs)) / 2 or 1, (max(ys) - min(ys)) / 2 or 1)
        return self._add(key, mask, z, kind, center=center, radii=radii, rot=0, thin=thin, inner=inner, gloss=False)

    def limb(self, key, pts, w0, w1=None, z=0, kind='limb', inner=True, tip=None, tip_r=None):
        """A tapered polyline (segment widths from w0 to w1) with round joints; `tip` adds a round paw of another key."""
        w1 = w0 if w1 is None else w1
        n = len(pts) - 1

        def draw(d):
            for i in range(n):
                wa = w0 + (w1 - w0) * i / max(1, n)
                wb = w0 + (w1 - w0) * (i + 1) / max(1, n)
                (x0, y0), (x1, y1) = pts[i], pts[i + 1]
                dx, dy = x1 - x0, y1 - y0
                L = math.hypot(dx, dy) or 1
                nx, ny = -dy / L, dx / L
                quad = [((x0 + nx * wa / 2) * S, (y0 + ny * wa / 2) * S), ((x1 + nx * wb / 2) * S, (y1 + ny * wb / 2) * S),
                        ((x1 - nx * wb / 2) * S, (y1 - ny * wb / 2) * S), ((x0 - nx * wa / 2) * S, (y0 - ny * wa / 2) * S)]
                d.polygon(quad, fill=255)
                for (x, y), w in (((x0, y0), wa), ((x1, y1), wb)):
                    r = w / 2 * S
                    d.ellipse([x * S - r, y * S - r, x * S + r, y * S + r], fill=255)
        mask = self._mask(draw)
        self._add(key, mask, z, kind, center=pts[0], radii=(1, 1), rot=0, thin=max(w0, w1) < 3.2, inner=inner, gloss=False,
                  axis=pts)
        if tip:
            x, y = pts[-1]
            r = tip_r or max(w0, w1) * 0.9
            self.ellipse(tip, x, y, r, r * 0.85, z=z + 0.01, kind='round', thin=r < 1.8)
        return self

    def glassball(self, key, cx, cy, r, z=99, alpha=150, rim=None, ry=None):
        """A translucent sphere drawn over everything under it (bubble, droplet)."""
        ry = ry or r
        mask = self._mask(lambda d: d.ellipse([(cx - r) * S, (cy - ry) * S, (cx + r) * S, (cy + ry) * S], fill=255))
        self.glass.append(dict(key=key, mask=mask, center=(cx, cy), radii=(r, ry), alpha=alpha, rim=rim, z=z))
        return self

    def strand(self, key, pts, alpha=255):
        """A 1-pixel thread through the points (drawn after the outline, never outlined)."""
        self.strands.append((key, pts, alpha))
        return self

    def dot(self, key, x, y, w=1, h=1):
        self.dots.append((key, int(round(x)), int(round(y)), w, h))
        return self

    # ------------------------------------------------------------------ render
    def colour(self, key):
        return self.palette[key]

    def render(self):
        """(RGBA image, label map 96x96 of part indexes + 1, keys by label) of the sprite."""
        parts = self.parts
        order = sorted(range(len(parts)), key=lambda i: (parts[i]['z'], i))
        zrank = np.zeros(len(parts) + 1)
        big = np.zeros((N * S, N * S), np.int32)
        for rank, i in enumerate(order):
            big[parts[i]['mask']] = i + 1
            zrank[i + 1] = rank + 1
        blocks = big.reshape(N, S, N, S).transpose(0, 2, 1, 3).reshape(N, N, S * S)
        best = np.zeros((N, N), np.int32)
        score = (blocks == 0).sum(-1) * EMPTY_WEIGHT
        for i in order:
            cnt = (blocks == i + 1).sum(-1).astype(float)
            if not cnt.any():
                continue
            sc = cnt * (THIN_WEIGHT if parts[i]['thin'] else 1.0) + zrank[i + 1] * 1e-4
            take = (cnt > 0) & (sc > score)
            best[take] = i + 1
            score = np.where(take, sc, score)
        lab = best
        img = np.zeros((N, N, 4), float)
        yy, xx = np.mgrid[0:N, 0:N]
        filled = lab > 0

        def shifted(m, dy, dx):
            out = np.zeros_like(m)
            ys = slice(max(0, dy), N + min(0, dy))
            yd = slice(max(0, -dy), N + min(0, -dy))
            xs = slice(max(0, dx), N + min(0, dx))
            xd = slice(max(0, -dx), N + min(0, -dx))
            out[ys, xs] = m[yd, xd]
            return out   # out[y, x] = m[y - dy, x - dx]

        for i, p in enumerate(parts):
            m = lab == i + 1
            if not m.any():
                continue
            t = tones(self.colour(p['key']), flat=p['kind'] == 'mark')
            col = np.zeros((N, N), int) + 1   # 0 light, 1 base, 2 shade, 3 deep
            kind = p['kind']
            if kind == 'round':
                cx, cy = p['center']
                rx, ry = p['radii']
                a = math.radians(p.get('rot') or 0)
                dx, dy = xx + 0.5 - cx, yy + 0.5 - cy
                ux = (dx * math.cos(a) + dy * math.sin(a)) / max(rx, 0.5)
                uy = (-dx * math.sin(a) + dy * math.cos(a)) / max(ry, 0.5)
                # light direction rotated into the part's frame, so a tilted part is still lit from the upper left
                lx, ly = -0.55, -0.83
                lxr, lyr = lx * math.cos(a) + ly * math.sin(a), -lx * math.sin(a) + ly * math.cos(a)
                dot = ux * lxr + uy * lyr
                col = np.where(dot > 0.42, 0, col)
                col = np.where(dot < -0.32, 2, col)
                col = np.where(dot < -0.74, 3, col)
            elif kind in ('flat', 'limb'):
                up_out = m & ~shifted(m, 1, 0)        # pixel above not in the part
                down_out = m & ~shifted(m, -1, 0)
                right_out = m & ~shifted(m, 0, -1)
                col = np.where(up_out, 0, col)
                col = np.where(down_out | (right_out & (kind == 'flat')), 2, col)
            for k, name in enumerate(('light', 'base', 'shade', 'deep')):
                sel = m & (col == k)
                img[sel, :3] = t[name]
                img[sel, 3] = 255
            if kind == 'eye':
                img[m, :3] = t['base']
            if p.get('gloss') or kind == 'eye':
                ys, xs = np.nonzero(m)
                x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
                w, h = x1 - x0 + 1, y1 - y0 + 1
                gx, gy = x0 + max(1, int(w * 0.28)), y0 + max(1, int(h * 0.25))
                glint = rgb(self.palette.get('glint', '#ffffff'))
                size = 2 if min(w, h) >= 6 else 1
                for oy in range(size):
                    for ox in range(size):
                        if m[min(N - 1, gy + oy), min(N - 1, gx + ox)]:
                            img[gy + oy, gx + ox, :3] = glint
                if kind == 'eye' and min(w, h) >= 5:   # a second small glint, lower right: the big cute eye
                    sx, sy = x0 + int(w * 0.68), y0 + int(h * 0.68)
                    if m[sy, sx]:
                        img[sy, sx, :3] = mix(t['base'], glint, 0.55)
        # outline: the silhouette in a dark tint of each part's own colour; an inner line where a part overlaps one behind it
        nb = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        out = img.copy()
        for i, p in enumerate(parts):
            m = lab == i + 1
            if not m.any():
                continue
            t = tones(self.colour(p['key']))
            edge = np.zeros_like(m)
            inner = np.zeros_like(m)
            for dy, dx in nb:
                other = shifted(lab, dy, dx)   # label of the neighbour at (y - dy, x - dx)
                edge |= m & (other == 0)
                if p['inner'] and p['kind'] not in ('eye', 'mark'):
                    inner |= m & (other > 0) & (other != i + 1) & (zrank[other] < zrank[i + 1])
            if p['kind'] in ('eye', 'mark'):
                edge &= False
            ink = mix(t['deep'], OUTLINE_INK, 0.62)
            out[edge, :3] = ink
            out[inner & ~edge, :3] = mix(t['deep'], OUTLINE_INK, 0.25)
        img = out
        # glass: translucent body, an opaque rim and a highlight arc; parts with a higher z than the glass stay in front of it
        pre = img.copy()
        lab0 = lab.copy()
        for g in self.glass:
            gm = g['mask'].reshape(N, S, N, S).sum(axis=(1, 3)) >= (S * S) / 2
            t = tones(self.colour(g['key']))
            rim = gm & ~(shifted(gm, 1, 0) & shifted(gm, -1, 0) & shifted(gm, 0, 1) & shifted(gm, 0, -1))
            a = g['alpha'] / 255.0
            under = img[gm]
            base = np.array(t['base'], float)
            blended = np.where(under[:, 3:4] > 0, under[:, :3] * (1 - a) + base * a, base)
            img[gm, :3] = blended
            img[gm, 3] = np.where(under[:, 3] > 0, 255, g['alpha'])
            rimcol = rgb(self.colour(g['rim'])) if g.get('rim') else t['shade']
            img[rim, :3] = rimcol
            img[rim, 3] = 255
            cx, cy = g['center']
            rx, ry = g['radii']
            for k in range(-3, 4):   # highlight arc, upper left
                ang = math.radians(225 + k * 9)
                hx, hy = int(cx + math.cos(ang) * rx * 0.68), int(cy + math.sin(ang) * ry * 0.68)
                if 0 <= hx < N and 0 <= hy < N and gm[hy, hx]:
                    img[hy, hx, :3] = mix(t['light'], (255, 255, 255), 0.7)
                    img[hy, hx, 3] = 255
            front = np.isin(lab0, [i + 1 for i, p in enumerate(parts) if p['z'] > g['z']])
            img[front] = pre[front]
            lab = np.where(gm & (lab == 0), -1, lab)
        # strands and dots
        for key, pts, alpha in self.strands:
            c = rgb(self.colour(key))
            for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
                steps = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
                for s in range(steps + 1):
                    x = int(round(x0 + (x1 - x0) * s / steps))
                    y = int(round(y0 + (y1 - y0) * s / steps))
                    if 0 <= x < N and 0 <= y < N:
                        if img[y, x, 3] == 0:
                            img[y, x, :3] = c
                            img[y, x, 3] = alpha
                        elif alpha == 255:
                            img[y, x, :3] = mix(img[y, x, :3], c, 0.75)
        for key, x, y, w, h in self.dots:
            c = rgb(self.colour(key))
            for oy in range(h):
                for ox in range(w):
                    if 0 <= x + ox < N and 0 <= y + oy < N:
                        img[y + oy, x + ox, :3] = c
                        img[y + oy, x + ox, 3] = 255
        im = Image.fromarray(np.clip(np.round(img), 0, 255).astype(np.uint8), 'RGBA')
        keys = {i + 1: p['key'] for i, p in enumerate(parts)}
        return im, lab, keys


def mirror_pts(pts, cx=48.0):
    return [(2 * cx - x, y) for x, y in pts]
