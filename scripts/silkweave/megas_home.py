"""HOME sprites for the Silkweave Mega Evolutions: 3D models built from code and rendered with Blender, in the look of the
official HOME art, but rougher: Rand found smooth, evenly coloured surfaces cartoony, so chitin, metal and silk are weathered
(Model.weather) and the legs are jointed and bristled. They must still read as spiders. What the official megas share, and
these follow: one feature grown to half the silhouette, a reared or braced pose, creased armour and blades instead of balls and
tubes, small hard eyes, few colours.

    pip install bpy pillow          (Blender as a Python module; no Blender install needed)
    python -B scripts/silkweave/megas_home.py <out dir> [look ...] [--size 768] [--samples 64] [--install]

Writes <look>_{front,back}{,_shiny}.png. --install also writes the 192x192 sprites to sprites/home, home-back, home-shiny
and home-back-shiny. Models face -Y with Z up. A colour is a palette key, or 'a|b|0.4' for a mix of two.
"""
import argparse
import math
import random
from pathlib import Path

import bpy
import bmesh  # only importable once bpy is
from mathutils import Matrix, Vector
from PIL import Image

SPRITES = Path(__file__).resolve().parents[2] / 'tauri-app/public/vendor/showdown/sprites'
FOLDERS = {'front': 'home', 'front_shiny': 'home-shiny', 'back': 'home-back', 'back_shiny': 'home-back-shiny'}
COMMON = dict(white='#FFFFFF', black='#17151C')
GLOW = {'glow': 1.0, 'core': 1.5, 'eye': .5}           # light of its own
SHINE = {'eye': .08, 'black': .15, 'gem': .2, 'steel': .34, 'gold': .32, 'plate': .4, 'pale': .3, 'dark': .33, 'bone': .4}   # roughness; the rest is .46
METAL = {'steel': .75, 'pale': .6, 'gold': .85, 'plate': .55}
SMOOTH = {'eye', 'black', 'glow', 'core', 'film'}      # no surface texture
POLISHED = {'gem', 'spark'}                              # texture without relief
CLEAR = {'film': .12}                                   # opacity
ROUND = [(math.cos(2 * math.pi * i / 28), math.sin(2 * math.pi * i / 28)) for i in range(28)]
BLADE = [(1, 0), (.25, .5), (-.8, .28), (-1, 0), (-.8, -.28), (.25, -.5)]      # sharp edge towards +side


def swell(corners, bulge, cuts=5):
    """A section with curved sides: bulge is how far each side swells, as a share of its length."""
    out = []
    for i, (x, y) in enumerate(corners):
        u, w = corners[(i + 1) % len(corners)]
        for k in range(cuts):
            t = k / cuts
            b = bulge[i] * math.sin(math.pi * t)
            out.append((x + (u - x) * t + (w - y) * b, y + (w - y) * t - (u - x) * b))
    return out


RIDGE = swell([(1, -.12), (0, 1), (-1, -.12), (0, -.85)], [.17, .17, .2, .2])       # armour: a keel on top, an edge on each side
GEM = [(1, 0), (0, 1), (-1, 0), (0, -1)]


def V(*p):
    return Vector(p)


def spline(points, n):
    """n + 1 points along a smooth curve through the points."""
    p = [Vector(q) for q in points]
    if len(p) == 2:
        return [p[0].lerp(p[1], i / n) for i in range(n + 1)]
    p = [p[0] * 2 - p[1]] + p + [p[-1] * 2 - p[-2]]
    out = []
    for i in range(n + 1):
        u = i / n * (len(p) - 3)
        k = min(int(u), len(p) - 4)
        t = u - k
        a, b, c, d = p[k:k + 4]
        out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out


def along(values, t):
    """A value from a list spread evenly over 0..1."""
    if isinstance(values, (int, float)):
        return values
    u = min(max(t, 0), 1) * (len(values) - 1)
    k = min(int(u), len(values) - 2)
    return values[k] + (values[k + 1] - values[k]) * (u - k)


def fade(a, b, start=0, end=1, steps=14):
    """Colour along a part: a until start, b from end, mixed between."""
    def key(t, _=0):
        w = min(max((t - start) / max(end - start, 1e-6), 0), 1)
        w = round(w * steps) / steps
        return a if w <= 0 else b if w >= 1 else f'{a}|{b}|{w:.3f}'
    return key


# ------------------------------------------------------------------ modelling kit
class Model:
    def __init__(self, colours):
        self.c = {**COMMON, **colours}
        self.m = {}
        self.side = 1
        self.place = Matrix()

    def grow(self, about, k, move=(0, 0, 0)):
        """Scale what is built next about a point, and move it."""
        self.place = Matrix.Translation(Vector(about) + Vector(move)) @ Matrix.Scale(k, 4) @ Matrix.Translation(-Vector(about))

    def both(self, build):
        for self.side in (1, -1):
            build()
        self.side = 1

    def linear(self, key):
        h = self.c[key]
        v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        return [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v]

    def mat(self, key):
        if key in self.m:
            return self.m[key]
        base = key.split('|')[0]
        rgb = self.linear(base)
        if '|' in key:
            _, b, w = key.split('|')
            rgb = [x + (y - x) * float(w) for x, y in zip(rgb, self.linear(b))]
        mat = bpy.data.materials.new(key)
        mat.use_nodes = True
        tree = mat.node_tree
        n = tree.nodes['Principled BSDF']
        n.inputs['Base Color'].default_value = (*rgb, 1)
        n.inputs['Roughness'].default_value = SHINE.get(base, .46)
        n.inputs['Specular IOR Level'].default_value = .5
        n.inputs['Metallic'].default_value = METAL.get(base, 0)
        if base in GLOW:
            n.inputs['Emission Color'].default_value = (*rgb, 1)
            n.inputs['Emission Strength'].default_value = GLOW[base]
        n.inputs['Alpha'].default_value = CLEAR.get(base, 1)
        if base not in SMOOTH:
            self.weather(tree, n, rgb, base)
        self.m[key] = mat
        return mat

    def weather(self, tree, bsdf, rgb, base):
        """What keeps a surface from looking like plastic: mottled colour, dark creases, worn edges and a pitted relief."""
        def node(kind, **values):
            x = tree.nodes.new(kind)
            for k, v in values.items():
                x.inputs[k.replace('_', ' ')].default_value = v
            return x

        def mix(mode, fac, a, b):
            x = tree.nodes.new('ShaderNodeMixRGB')
            x.blend_type = mode
            for sock, v in zip(x.inputs, (fac, a, b)):
                if hasattr(v, 'links'):
                    tree.links.new(v, sock)
                else:
                    sock.default_value = v
            return x.outputs[0]

        def ramp(value, lo, hi):
            x = node('ShaderNodeMapRange', From_Min=lo, From_Max=hi)
            tree.links.new(value, x.inputs[0])
            return x.outputs[0]
        where = tree.nodes.new('ShaderNodeNewGeometry')
        blotch, fine, pits = node('ShaderNodeTexNoise', Scale=1.6, Detail=5.0), node('ShaderNodeTexNoise', Scale=11.0, Detail=3.0), node('ShaderNodeTexVoronoi', Scale=9.0)
        for t in (blotch, fine, pits):
            tree.links.new(where.outputs['Position'], t.inputs['Vector'])
        deep = tuple(v * k for v, k in zip(rgb, (.42, .34, .4))) + (1,)
        light = tuple(min(1, v * 1.25 + .05) for v in rgb) + (1,)
        c = mix('MIX', ramp(blotch.outputs[0], .47, .72), (*rgb, 1), deep)
        c = mix('MIX', ramp(fine.outputs[0], .58, .8), c, deep)
        ao = node('ShaderNodeAmbientOcclusion', Distance=1.1)
        ao.samples = 8
        c = mix('MIX', ramp(ao.outputs['AO'], .78, .2), c, tuple(v * .22 for v in rgb) + (1,))
        c = mix('MIX', ramp(where.outputs['Pointiness'], .515, .6), c, light)
        tree.links.new(c, bsdf.inputs['Base Color'])
        if base in POLISHED:
            return
        metal = base in METAL
        bump = node('ShaderNodeBump', Strength=.2 if metal else .3, Distance=.04)
        tree.links.new((fine if metal else pits).outputs[0], bump.inputs['Height'])
        tree.links.new(bump.outputs[0], bsdf.inputs['Normal'])

    def mesh(self, verts, faces, keys, crease=34, bevel=0, thick=0):
        """keys: one colour, or one per face."""
        me = bpy.data.meshes.new('m')
        verts = [self.place @ V(v[0] * self.side, v[1], v[2]) for v in verts]
        me.from_pydata([tuple(v) for v in verts], [], faces)
        names = [keys] if isinstance(keys, str) else sorted(set(keys))
        for k in names:
            me.materials.append(self.mat(k))
        if not isinstance(keys, str):
            me.polygons.foreach_set('material_index', [names.index(k) for k in keys])
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
        me.set_sharp_from_angle(angle=math.radians(crease))
        ob = bpy.data.objects.new('o', me)
        bpy.context.collection.objects.link(ob)
        if thick:
            mod = ob.modifiers.new('s', 'SOLIDIFY')
            mod.thickness, mod.offset = thick, 0
        if bevel:
            mod = ob.modifiers.new('b', 'BEVEL')
            mod.width, mod.segments, mod.limit_method = bevel, 2, 'ANGLE'
            mod.angle_limit = math.radians(crease)
        return ob

    def ball(self, at, r, key, rot=(0, 0, 0), paint=None, shape=None, n=80, crease=50):
        """Ellipsoid. paint(x, y, z) on the unit ball gives a colour or None; shape(x, y, z) moves unit points."""
        r = (r, r, r) if isinstance(r, (int, float)) else r
        M = Matrix.Translation(at)
        for a, axis in ((2, 'Z'), (1, 'Y'), (0, 'X')):
            M = M @ Matrix.Rotation(math.radians(rot[a]), 4, axis)
        n = max(n, 320) if paint else n
        h = n // 2
        unit = [(math.sin(math.pi * i / h) * math.cos(2 * math.pi * j / n), math.sin(math.pi * i / h) * math.sin(2 * math.pi * j / n), math.cos(math.pi * i / h))
                for i in range(h + 1) for j in range(n)]
        pts = [shape(*u) if shape else u for u in unit]
        verts = [M @ V(x * r[0], y * r[1], z * r[2]) for x, y, z in pts]
        faces, keys = [], []
        for i in range(h):
            for j in range(n):
                f = (i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
                faces.append(f)
                c = [sum(unit[q][a] for q in f) / 4 for a in range(3)]
                keys.append((paint(*c) if paint else None) or key)
        return self.mesh(verts, faces, keys, crease)

    def loft(self, points, wide, tall, key, section=ROUND, up=(0, 0, 1), n=40, twist=0, crease=34, bevel=0, rings=0):
        """A section swept along a curve: horns, blades, armour, limbs. key: a colour or key(t, section edge)."""
        p = spline(points, n)
        up = Vector(up)
        k = len(section)
        verts, faces, keys = [], [], []
        for i, q in enumerate(p):
            t = i / n
            d = (p[min(i + 1, n)] - p[max(i - 1, 0)]).normalized()
            a = d.cross(up).normalized()
            b = a.cross(d)
            ring = 1 + (.09 * (1 - t * rings % 1) if rings else 0)          # growth rings: each a small step
            w, h, c, s = max(along(wide, t) * ring, .004), max(along(tall, t) * ring, .004), math.cos(twist * t), math.sin(twist * t)
            for x, y in section:
                x, y = x * c - y * s, x * s + y * c
                verts.append(q + a * x * w + b * y * h)
            if i:
                for j in range(k):
                    faces.append(((i - 1) * k + j, (i - 1) * k + (j + 1) % k, i * k + (j + 1) % k, i * k + j))
                    keys.append(key if isinstance(key, str) else key((i - .5) / n, j))
        for start, t in ((0, 0), (n * k, 1)):
            faces.append(tuple(range(start, start + k)))
            keys.append(key if isinstance(key, str) else key(t, 0))
        return self.mesh(verts, faces, keys, crease, bevel)

    def spike(self, a, b, r, key, bend=(0, 0, 0), section=ROUND):
        a, b = Vector(a), Vector(b)
        self.loft([a, a.lerp(b, .5) + Vector(bend), b], [r, r * .62, .005], [r, r * .62, .005], key, section, up=(.13, .3, .9), n=16)

    def tube(self, points, r, key, n=40):
        self.loft(points, r, r, key, ROUND[::2], up=(.21, .37, .9), n=n)

    def surface(self, f, nu, nv, key, thick=.08, crease=34, bevel=0):
        """f(u, v) for u, v in 0..1. key: a colour or key(u, v)."""
        verts = [f(i / nu, j / nv) for i in range(nu + 1) for j in range(nv + 1)]
        faces, keys = [], []
        for i in range(nu):
            for j in range(nv):
                faces.append((i * (nv + 1) + j, (i + 1) * (nv + 1) + j, (i + 1) * (nv + 1) + j + 1, i * (nv + 1) + j + 1))
                keys.append(key if isinstance(key, str) else key((i + .5) / nu, (j + .5) / nv))
        return self.mesh(verts, faces, keys, crease, bevel, thick)

    def slab(self, outline, depth, key, M, ridge=0, bevel=.03, edge=None):
        """A flat outline (x, z) with thickness along y, placed by M. ridge raises its middle line into a keel."""
        k = len(outline)
        cx, cz = sum(x for x, _ in outline) / k, sum(z for _, z in outline) / k
        verts = [M @ V(x, y, z) for y in (-depth / 2, depth / 2) for x, z in outline]
        faces = [(i, i + k, (i + 1) % k + k, (i + 1) % k) for i in range(k)]
        if ridge:
            verts += [M @ V(cx, -depth / 2 - ridge, cz), M @ V(cx, depth / 2 + ridge, cz)]
            faces += [(i, (i + 1) % k, 2 * k) for i in range(k)] + [(i + k, (i + 1) % k + k, 2 * k + 1) for i in range(k)]
        else:
            faces += [tuple(range(k)), tuple(range(k, 2 * k))]
        return self.mesh(verts, faces, [edge or key] * k + [key] * (len(faces) - k), 20, bevel)

    def limb(self, points, wide, keys, claw=1.0, up=(0, 0, 1), spur=True, bend=.18, bristles=True):
        """An armoured leg: overlapping keeled plates, ending in a curved blade. One point more than widths."""
        p = [Vector(q) for q in points]
        for i in range(len(p) - 1):
            a, b, w = p[i], p[i + 1], wide[i]
            d = (b - a).normalized()
            if i == len(p) - 2:                                         # the blade it stands on
                mid = a.lerp(b, .45) + V(b.x - a.x, b.y - a.y, 0).normalized() * bend * (b - a).length
                self.loft([a - d * w * .3, mid, b], [w * .85 * claw, w * .78 * claw, w * .42 * claw, .01], [w * .85, w * .75, w * .36, .01], keys[i], RIDGE, up=V(d.x, d.y, 0) + V(0, 0, .3))
            else:
                self.loft([a, a.lerp(b, .5) + V(0, 0, w * .2), b], [w * .7, w * .9, w * .84, w * .72, w * .78, w * .62], [w * .72, w * 1.0, w * .94, w * .76, w * .84, w * .62], keys[i], RIDGE, up=up)
                if bristles:
                    side = d.cross(V(0, 0, 1)).normalized()
                    for k in range(14):                                 # the hairs a spider feels with
                        o = (V(0, 0, 1) * (1 if k % 3 else -1) + side * (1 if k % 2 else -1) * .8).normalized()
                        q = a.lerp(b, .12 + .058 * k) + V(0, 0, w * .16)
                        self.spike(q + o * w * .55, q + o * w * 1.55 + d * w * .7, w * .075, 'dark')
            if i:
                self.ball(a, w * .74, 'joint', n=32)
                if spur:
                    o = (d - (p[i] - p[i - 1]).normalized()) * -1
                    o = o.normalized() if o.length > .1 else V(0, 0, 1)
                    self.spike(a + o * w * .4, a + o * w * 2.3, w * .5, 'joint')

    def orbs(self, at, r, rot, shape, spots, key='eye'):
        """A spider's cluster of eyes, set in dark sockets on a head ball. spots: (degrees out, degrees up, size, slit?)."""
        M = Matrix.Translation(at) @ Matrix.Rotation(math.radians(rot[0]), 4, 'X')
        for out, high, size, slit in spots:
            a, e = math.radians(out), math.radians(high)
            u = V(math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))
            x, y, z = shape(*u)
            p = M @ V(x * r[0], y * r[1], z * r[2])
            look = (V(u.x * .7, u.y, u.z * .6)).normalized()
            side = look.cross(V(0, 0, 1)).normalized()

            def pupil(x, y, z):
                q = V(x, y, z)
                if q.dot(look) > .3 and abs(q.dot(side)) < .2 * (1 - abs(z)):
                    return 'black'
                edge = 1 - q.dot(look)                                  # the iris darkens outwards and towards the brow
                return f'{key}|black|{min(.8, round((max(0, edge - .12) * 1.5 + max(0, z) * .6) * 10) / 10):.2f}'

            def one():
                self.ball(p - look * size * .42, size * 1.3, 'black', n=40)
                self.ball(p, size, key if slit else 'black', paint=pupil if slit else None, n=40)
                if slit:                                                # a heavy lid
                    self.loft([p - V(1, 0, 0) * size * 1.25 + V(0, -size * .55, size * .12), p + V(0, -size * .8, size * .58), p + V(1, 0, 0) * size * 1.35 + V(0, -size * .1, size * 1.15)],
                              [size * .3, size * .62, size * .3], [size * .22, size * .36, size * .22], 'dark', RIDGE, up=(0, -.5, 1), n=18)
            self.both(one)

    def bolt(self, points, r, key, jag=.16, seed=1, n=9):
        """A jagged line of lightning."""
        rnd = random.Random(seed)
        p = spline(points, n)
        q = [v if i in (0, n) else v + V(*(rnd.uniform(-1, 1) for _ in range(3))) * .35 * jag + V(0, 0, jag * (1 if i % 2 else -1)) for i, v in enumerate(p)]
        for a, b in zip(q, q[1:]):
            self.loft([a, b], r, r, key, GEM, up=(.2, .5, .8), n=1)
            self.ball(a, r * .8, key, n=12)


def zigzag(x, y, z, bands, width, teeth=8, amp=.12):
    a = math.atan2(z, x) / (2 * math.pi) * teeth * 2
    saw = abs((a % 2) - 1) * 2 - 1
    return any(abs(y - b - amp * saw) < width for b in bands)


# ------------------------------------------------------------------ the models
def arbaloom(m):
    """The spider is the siege engine: two legs grown into a great recurve bow, silk for its string, and a bolt as long as
    the spider lying over its back, drawn and aimed."""
    def green(x, y, z):
        if z < -.4 + .06 * math.sin(9 * y):
            return 'spot|dark|0.4'
        if z > .1 and abs(x) < .16 + .2 * max(0, -y) and y < .75:
            return 'dark'
        for cy, cz, r in ((-.25, .3, .24), (.35, .2, .19), (.75, .15, .13)):
            if (y - cy) ** 2 + (z - cz) ** 2 < r * r and abs(x) > .3:
                return 'spot'
        return None
    m.ball((0, 2.5, 2.2), (1.5, 2.1, 1.35), 'ab', (2, 0, 0), green, lambda x, y, z: (x * (1 - .28 * max(y, 0) ** 2), y * (1.12 if y > 0 else 1), z * (1 - .25 * max(y, 0) ** 2)))
    m.spike((0, 4.6, 2.25), (0, 6.1, 2.7), .38, 'dark', (0, 0, -.12))
    for i, y in enumerate((1.7, 2.6, 3.5)):
        m.both(lambda: m.spike((1.0, y, 2.95 - .08 * i), (2.15 - .2 * i, y + .8, 3.75 - .12 * i), .27, 'dark', (.1, -.1, .05)))
    m.loft([(0, 1.0, 2.55), (0, 0, 2.6), (0, -1.1, 2.4)], [.6, 1.05, .9, .6], [.5, .85, .75, .5], 'leg', RIDGE)
    # head: a low wedge under a horned helm
    m.grow((0, -.8, 2.3), 1.38, (0, -.25, -.05))
    m.place = m.place @ Matrix.Translation((0, -.8, 0)) @ Matrix.Rotation(math.radians(20), 4, 'Z') @ Matrix.Translation((0, .8, 0))       # turned to the viewer
    wedge = lambda x, y, z: (x * (1 - .3 * max(-y, 0) ** 2), y, z * (1 - .25 * max(-y, 0)) - .1 * max(-y, 0))
    m.ball((0, -1.55, 2.05), (.88, .98, .7), 'leg', (6, 0, 0), None, wedge)
    m.orbs((0, -1.55, 2.05), (.88, .98, .7), (6, 0, 0), wedge, [(27, 9, .19, True), (52, 17, .13, False), (12, 25, .09, False), (70, 6, .08, False)])
    m.loft([(0, -.6, 2.72), (0, -1.4, 2.78), (0, -2.25, 2.5), (0, -2.85, 2.2)], [.62, .85, .5, .03], [.22, .24, .17, .03], 'dark', RIDGE)
    m.loft([(0, -1.0, 2.9), (0, -1.6, 3.0), (0, -2.3, 2.8)], [.22, .24, .01], [.12, .16, .01], 'gem', RIDGE)
    m.both(lambda: m.loft([(.5, -1.15, 2.6), (1.1, -1.2, 2.85), (1.6, -.7, 3.4)], [.3, .26, .01], [.24, .18, .01], fade('dark', 'gem', .5, 1), RIDGE))
    m.both(lambda: m.loft([(.3, -1.75, 1.75), (.46, -2.35, 1.6), (.5, -2.75, 1.3), (.2, -3.0, .8)], [.26, .28, .22, .01], [.22, .22, .17, .01], fade('dark', 'bone', .4, .9), RIDGE, up=(1, 0, 0)))
    m.place = Matrix()
    walk = ['leg', fade('leg', 'dark', .55, .95), 'dark']
    m.both(lambda: m.limb([(.6, -.65, 2.4), (2.3, -1.9, 3.0), (3.2, -2.5, 1.7), (3.3, -2.95, 0)], [.42, .38, .36], walk))
    m.both(lambda: m.limb([(.7, 0, 2.4), (2.8, .35, 3.2), (4.0, .5, 1.8), (4.5, .55, 0)], [.42, .38, .36], walk))
    m.both(lambda: m.limb([(.6, .6, 2.4), (2.2, 2.2, 3.1), (3.2, 3.2, 1.7), (3.6, 3.8, 0)], [.42, .38, .36], walk))
    # the ballista, built level with its pivot at the origin, then raised to aim over the head
    m.loft([(0, .5, 2.8), (0, -.3, 5.1)], [1.25, .85], [1.15, .8], 'dark', RIDGE, up=(0, 1, 0))
    m.place = Matrix.Translation((0, -.3, 5.3)) @ Matrix.Rotation(math.radians(-15), 4, 'X')
    limb = [(.2, -.9, -.4), (1.9, -1.75, -.5), (3.6, -1.7, .35), (4.7, -.9, 1.9), (4.6, .2, 3.9)]
    nock = V(0, 3.9, .8)
    curve = spline(limb, 60)
    m.both(lambda: m.loft(limb, [.5, .7, .62, .72, .6, .5, .34, .02], [.5, .56, .48, .54, .44, .34, .24, .02], fade('leg', 'dark', .4, .7), RIDGE, up=(0, -1, .55), n=60))
    m.both(lambda: m.loft([p + V(0, -.32, .18) for p in curve[4:46:4]], [.1, .24, .2, .02], [.18, .24, .2, .02], 'ab', RIDGE, up=(0, -1, .55), n=40))      # inlay on the belly of the bow
    for t, size in ((.3, 1.2), (.5, 1.6), (.7, 1.35)):                    # blades along the bow's outer edge
        a, d = curve[int(t * 60)], (curve[int(t * 60) + 3] - curve[int(t * 60)]).normalized()
        o = V(.8, -.5, -.6)
        o = (o - d * o.dot(d)).normalized()
        m.both(lambda: m.loft([a + o * .3 - d * .1, a + o * .75 * size + d * .3 * size, a + o * 1.05 * size + d * 1.25 * size], [.5, .32, .01], [.2, .16, .01], fade('dark', 'bone', .35, 1), BLADE, up=(0, 1, .4), n=20))
    for t in (.15, .6):                                                   # silk lashings
        a, b = curve[int(t * 60)], curve[int(t * 60) + 3]
        w = .74 if t < .3 else .62
        for k in range(4):                                                # wound, strand by strand
            e, f = curve[int(t * 60) - 2 + 2 * k], curve[int(t * 60) - 1 + 2 * k]
            m.both(lambda: m.loft([e, e.lerp(f, .5), f + (f - e) * .3], [w * .93, w, w * .93], [w * .72, w * .8, w * .72], 'silk', RIDGE, up=(0, -1, .55), n=4))
    m.both(lambda: m.tube([curve[57], nock], .1, 'glow', 2))
    m.loft([(0, 3.3, .2), (0, 1.0, .0), (0, -1.0, -.2), (0, -2.5, .1)], [.34, .5, .85, .4], [.3, .42, .6, .25], 'dark', RIDGE)
    tail, neck, point = nock, V(0, -2.6, .8), V(0, -7.0, .8)
    m.loft([tail, neck], .42, .42, lambda t, j: 'silk' if j < len(GEM) // 2 else 'glow', GEM, n=90, twist=13, crease=60)
    m.loft([neck + V(0, .5, 0), neck, neck.lerp(point, .2), neck.lerp(point, .62), point], [.3, .6, 1.1, .62, .02], [.3, .6, 1.05, .58, .02], lambda t, j: fade('spot', 'gem', .15, .6)(t) if t < .66 else fade('gem', 'bone', .66, .95)(t), GEM, n=60)
    for a in range(4):                                                    # dark ribs along its edges
        o = V(math.cos(a * math.pi / 2), 0, math.sin(a * math.pi / 2))
        m.loft([neck + o * .55, neck.lerp(point, .24) + o * 1.08, neck.lerp(point, .62) + o * .6, neck.lerp(point, .93) + o * .1], [.09, .12, .08, .01], [.09, .12, .08, .01], 'dark', GEM, up=(.3, .2, .9), n=24)
    for a in (0, 180, 90, 270):
        c, z = math.cos(math.radians(a)), math.sin(math.radians(a))
        o = V(c, 0, z * .75)
        m.loft([neck.lerp(point, .24) + o * .6, neck + o * 1.4 + V(0, .1, 0), neck + o * 1.7 + V(0, 1.7, 0)], [.42, .36, .01], [.16, .13, .01], fade('spot', 'gem'), BLADE, up=(z, 0, -c), n=16)
    for a in (45, 135, 225, 315):
        o = V(math.cos(math.radians(a)), 0, math.sin(math.radians(a)))
        m.loft([tail + o * .15 + V(0, -1.7, 0), tail + o * .8 + V(0, -.7, 0), tail + o * 1.25 + V(0, .9, 0)], [.42, .5, .01], [.08, .07, .01], fade('spot', 'ab', .2, .8), BLADE, up=(o.z, 0, -o.x), n=16)
    m.place = Matrix()


def slingloom(m):
    """Reared up like a living slingshot: colossal forked forelegs, a ball of lightning drawn between them, and a mane of
    thunderbolts."""
    def stripes(x, y, z):
        return 'dark' if zigzag(x, y, z, (-.42, .12, .6), .1) else 'ab|leg|0.6' if z < -.35 else None
    m.ball((0, 1.55, 1.75), (1.3, 1.65, 1.2), 'ab', (-14, 0, 0), stripes, lambda x, y, z: (x * (1 - .25 * max(y, 0) ** 2), y, z * (1 - .2 * max(y, 0) ** 2)))
    m.spike((0, 3.0, 1.35), (0, 4.2, .95), .34, 'dark')
    # the mane: flat, forked thunderbolts, fanned out
    shape = [(-.34, 0), (-.5, 1.25), (-.14, 1.12), (-.42, 2.3), (-.1, 2.16), (.12, 3.7), (.36, 1.75), (.1, 1.88), (.5, .8), (.2, .92), (.36, 0)]
    for turn, size, y, z in ((0, 1.5, 1.35, 2.55), (32, 1.5, 1.25, 2.45), (66, 1.25, 1.35, 2.15), (16, 1.05, 2.2, 2.3), (50, 1.0, 2.2, 2.0)):
        def one():
            M = Matrix.Translation((0, y, z)) @ Matrix.Rotation(math.radians(turn), 4, 'Y') @ Matrix.Rotation(math.radians(-34 - (y > 2) * 22), 4, 'X') @ Matrix.Translation((0, 0, .35)) @ Matrix.Diagonal((size, size, size, 1))
            m.slab(shape, .1, 'spark', M, .13, .02)
        m.both(one) if turn else one()
    m.loft([(0, 1.0, 1.95), (0, .25, 2.5), (0, -.35, 3.4)], [.6, .92, .62], [.6, .82, .55], fade('leg', 'leg'), RIDGE, up=(0, -1, .3))
    for i in range(3):                                                    # chest plates
        z = 2.15 + .42 * i
        m.loft([(-.62 + .04 * i, -.32 - .16 * i, z + .16), (0, -.72 - .1 * i, z - .12), (.62 - .04 * i, -.32 - .16 * i, z + .16)], [.05, .24, .05], [.05, .14, .05], 'dark', RIDGE, up=(0, -1, .2), n=20)
    # head: visor and swept ears
    m.grow((0, -.5, 3.5), 1.22)
    wedge = lambda x, y, z: (x * (1 - .34 * max(-y, 0) ** 2), y * 1.05, z * (1 - .2 * max(-y, 0)) - .12 * max(-y, 0))
    m.ball((0, -.95, 3.75), (.86, .95, .66), 'leg', (8, 0, 0), lambda x, y, z: 'dark' if y < .1 and abs(z - .14 - .35 * abs(x)) < .3 else None, wedge)
    m.orbs((0, -.95, 3.75), (.86, .95, .66), (8, 0, 0), wedge, [(25, 8, .2, True), (50, 19, .13, False), (68, 24, .09, False), (15, -10, .08, False)])
    m.loft([(0, -.3, 4.42), (0, -1.1, 4.42), (0, -1.95, 4.0), (0, -2.3, 3.65)], [.3, .42, .26, .02], [.2, .2, .15, .02], 'spark', RIDGE)
    m.both(lambda: m.loft([(.5, -.8, 4.15), (1.0, -.4, 4.75), (1.15, .5, 5.6)], [.3, .28, .01], [.16, .12, .01], fade('dark', 'spark', .55, .95), RIDGE, up=(1, 0, 0)))
    m.both(lambda: m.loft([(.32, -1.6, 3.4), (.5, -2.05, 3.1), (.2, -2.3, 2.6)], [.2, .17, .01], [.17, .14, .01], 'dark', RIDGE, up=(1, 0, 0)))
    m.place = Matrix()
    # slingshot arms
    m.both(lambda: m.limb([(.5, -.1, 3.05), (1.9, -.55, 2.75), (2.75, -.9, 4.0)], [.42, .5], ['leg', 'leg'], spur=False))
    arm = [(2.05, -.6, 2.7), (2.85, -.9, 3.7), (3.0, -1.0, 5.1), (2.45, -1.1, 6.6), (1.75, -1.15, 7.5)]
    m.both(lambda: m.ball((1.98, -.58, 2.75), .52, 'joint', n=40))
    m.both(lambda: m.loft(arm, [.42, .5, .46, .5, .46, .34, .02], [.42, .56, .5, .52, .42, .3, .02], fade('leg', 'dark', .42, .62), RIDGE, up=(1, 0, .2), n=60))
    m.both(lambda: m.loft([(3.0, -1.0, 5.0), (3.75, -.95, 5.9), (3.85, -.9, 7.1)], [.42, .36, .01], [.34, .26, .01], fade('dark', 'spark', .5, .95), RIDGE, up=(1, 0, 0)))     # the fork
    q = spline(arm, 120)
    for k in range(9):                                                    # a wound coil
        a, b = q[34 + 4 * k], q[37 + 4 * k]
        m.both(lambda: m.loft([a, a.lerp(b, .5), b], [.5, .6, .5], [.54, .64, .54], 'coil', ROUND, up=(1, 0, .2), n=6))
    m.both(lambda: m.loft([(1.95, -.5, 2.6), (2.7, .1, 2.1), (3.4, .9, 2.2)], [.34, .24, .01], [.2, .15, .01], 'dark', RIDGE))
    # the shot
    orb = V(0, -1.35, 6.15)
    m.ball(orb, .62, 'core', n=60)
    m.ball(orb, .82, 'film', n=60)
    for i, (rx, rz) in enumerate(((20, 15), (-35, 80), (75, -20))):
        M = Matrix.Translation(orb) @ Matrix.Rotation(math.radians(rz), 4, 'Z') @ Matrix.Rotation(math.radians(rx), 4, 'X')
        m.bolt([M @ V(.95 * math.cos(a), .95 * math.sin(a), 0) for a in (i + .5 * k for k in range(9))], .05, 'glow', .12, i, 12)
    m.both(lambda: m.bolt([(1.85, -1.15, 7.3), (.95, -1.25, 6.7), tuple(orb)], .085, 'glow', .2, 4, 7))
    m.both(lambda: m.bolt([(2.75, -1.1, 5.7), (1.6, -1.25, 5.75), tuple(orb)], .085, 'glow', .2, 7, 7))
    walk = ['leg', fade('leg', 'dark', .5, .9), 'dark']
    m.both(lambda: m.limb([(.55, .1, 2.2), (1.75, -1.0, 2.35), (2.45, -1.75, 1.35), (2.6, -2.25, 0)], [.32, .3, .27], walk))
    m.both(lambda: m.limb([(.6, .5, 2.1), (2.3, .65, 2.5), (3.25, .85, 1.45), (3.65, .9, 0)], [.32, .3, .27], walk))
    m.both(lambda: m.limb([(.55, .9, 2.0), (1.8, 2.2, 2.4), (2.6, 3.0, 1.35), (2.95, 3.5, 0)], [.32, .3, .27], walk))


def ogranet(m):
    """The net-casting ogre spider grown monstrous: two towering forelegs hold a great net open over its horned head, ready
    to throw; six long legs brace it, and its studded abdomen is raised behind."""
    def marks(x, y, z):
        if z < -.45 + .06 * math.sin(9 * y):
            return 'under'
        for cy, w in ((-.55, .3), (-.12, .4), (.32, .32), (.68, .2)):                             # a row of ogre-face diamonds
            d = abs(x) / w + abs(y - cy) / .2
            if d < 1:
                return 'dark' if d > .62 or abs(x) < .05 else 'mark'
        return None
    body, turn = V(0, 2.95, 3.0), Matrix.Rotation(math.radians(20), 4, 'X')
    pear = lambda x, y, z: (x * (1 - .34 * max(y, 0) ** 2 - .1 * max(-y, 0) ** 2), y, z * (1 - .3 * max(y, 0) ** 2) + .1 * max(-y, 0))
    m.ball(body, (1.45, 2.35, 1.3), 'wood', (20, 0, 0), marks, pear)
    for y, out in ((-.45, 48), (-.1, 62), (.25, 50), (.55, 58), (-.28, 24), (.08, 22), (.42, 20)):         # studs down the back
        k = math.sqrt(1 - y * y)
        u = V(math.sin(math.radians(out)) * k, y, math.cos(math.radians(out)) * k)
        p = turn @ V(*(c * g for c, g in zip(pear(*u), (1.45, 2.35, 1.3))))
        o = (turn @ V(u.x / 1.45, u.y / 2.35 + .25, u.z / 1.3)).normalized()
        m.both(lambda: m.loft([body + p - o * .12, body + p + o * .3, body + p + o * .85 + V(0, .3, 0)], [.24, .15, .01], [.24, .15, .01], fade('dark', 'bone', .45, 1), n=14, rings=4))
    m.spike(body + turn @ V(0, 2.2, 0), body + turn @ V(0, 3.35, .35), .3, 'dark', (0, 0, -.1))
    m.loft([(0, 1.35, 2.45), (0, .8, 2.35), (0, 0, 2.5), (0, -1.0, 2.35)], [.3, .7, 1.05, .8], [.3, .55, .72, .6], 'leg', RIDGE)
    m.loft([(0, 1.1, 2.85), (0, .2, 3.2), (0, -.8, 3.0)], [.3, .62, .4], [.12, .2, .15], 'dark', RIDGE)
    # head: two huge night eyes under a horned brow
    skull = lambda x, y, z: (x * (1 - .12 * max(-y, 0) ** 2), y, z * (1 - .15 * max(-y, 0)))
    at, size = (0, -1.6, 2.3), (1.02, .95, .8)
    m.ball(at, size, 'leg', (4, 0, 0), None, skull)
    m.orbs(at, size, (4, 0, 0), skull, [(27, 4, .33, True), (62, 12, .15, False), (72, -8, .1, False), (9, -17, .09, False)])
    m.both(lambda: m.loft([(.02, -2.62, 2.5), (.45, -2.6, 2.86), (.98, -2.1, 3.12), (1.45, -1.3, 3.2)], [.16, .26, .24, .01], [.12, .2, .18, .01], 'dark', RIDGE, up=(0, -.6, 1), n=24))      # brow
    m.both(lambda: m.loft([(.5, -1.55, 2.95), (1.15, -1.6, 3.4), (1.6, -1.95, 4.15), (1.35, -2.6, 4.95)], [.32, .29, .2, .01], [.32, .29, .2, .01], fade('dark', 'bone', .4, .95), ROUND, n=70, rings=11))
    m.both(lambda: m.spike((.3, -2.0, 3.0), (.42, -2.3, 3.75), .15, 'dark', (0, .1, .05)))
    m.both(lambda: m.loft([(.3, -2.2, 1.95), (.42, -2.6, 1.72), (.44, -2.72, 1.35)], [.28, .33, .24], [.28, .3, .24], 'leg', RIDGE, up=(1, 0, 0), n=16))        # jaws and fangs
    m.both(lambda: m.loft([(.44, -2.7, 1.45), (.46, -2.95, 1.0), (.16, -2.85, .5)], [.2, .16, .01], [.2, .16, .01], fade('dark', 'bone', .3, .9), ROUND, up=(1, 0, 0), n=20))
    m.both(lambda: m.limb([(.7, -1.8, 1.95), (1.2, -2.7, 2.0), (1.15, -3.2, 1.3), (.95, -3.5, .75)], [.17, .15, .14], ['leg', 'leg', 'dark']))                  # feelers
    # the forelegs and their net
    walk = ['leg', fade('leg', 'dark', .5, .95), 'dark']
    fore = [(.75, -.6, 2.6), (2.7, -.5, 3.6), (4.35, -.9, 5.5), (4.1, -1.7, 8.0)]
    m.both(lambda: m.limb(fore, [.42, .38, .34], ['leg', fade('leg', 'dark', .6, 1), 'dark'], bend=.12))
    lo, mid, hi = V(2.35, -.45, 3.75), V(4.1, -.85, 5.4), V(4.1, -1.65, 7.7)

    def net(u, v):
        """u runs from one leg to the other, v from the lower edge to the upper."""
        p = lo.lerp(mid, v * 2) if v < .5 else mid.lerp(hi, v * 2 - 1)
        w = 2 * u - 1
        deep = 1 - w * w
        return V(p.x * w, p.y + 1.5 * deep * math.sin(math.pi * (.15 + .7 * v)), p.z - deep * (1.5 * v - .35))
    m.surface(net, 40, 24, 'film', .01)
    for i in range(12):
        m.tube([net(i / 11, t / 14) for t in range(15)], .045, 'silk', 28)
    for i in range(8):
        pts = []
        for k in range(11):
            for t in range(4):
                pts.append(net((k + t / 4) / 11, max(0, i / 7 - .035 * math.sin(math.pi * t / 4))))
        m.tube(pts + [net(1, i / 7)], .1 if i in (0, 7) else .045, 'silk', 132)
    for i in range(1, 11):                                                # barbs along the throwing edge
        a = net(i / 11, 1)
        m.spike(a, a + V(0, -.25, .55), .11, 'bone', section=GEM)
    m.both(lambda: m.limb([(.7, -.25, 2.35), (2.4, -1.35, 3.0), (3.5, -2.2, 1.6), (3.75, -2.85, 0)], [.34, .3, .27], walk))
    m.both(lambda: m.limb([(.8, .3, 2.35), (2.9, .9, 3.2), (4.3, 1.4, 1.7), (4.8, 1.6, 0)], [.34, .3, .27], walk))
    m.both(lambda: m.limb([(.6, .8, 2.3), (2.3, 2.9, 3.1), (3.5, 4.3, 1.6), (3.9, 5.0, 0)], [.34, .3, .27], walk))


def bastilid(m):
    """A fortress on legs: two gate-sized shields, a knight's helm between them, and a keep of gold-ribbed plates crowned
    with spires."""
    M = Matrix.Translation((0, .9, 2.6)) @ Matrix.Rotation(math.radians(9), 4, 'X')
    ribs = 8

    def dome(row):
        """One row of plates, flared at its lower edge so it overlaps the next."""
        def f(u, v):
            a, d = 2 * math.pi * u, math.radians((8 + 29 * row) + 32 * v)
            k = abs(((u * ribs + .5) % 1) - .5) * 2                       # 0 on a rib, 1 between ribs
            r = 2.4 * (1.05 - .1 * k) * (1 + .09 * v)
            return M @ V(r * math.sin(d) * math.sin(a), -r * math.sin(d) * math.cos(a), r * math.cos(d))
        return f
    for row in range(3):
        m.surface(dome(row), 160, 24, lambda u, v: 'gold' if v > .84 else 'plate', .06, crease=24)
        for i in range(ribs):                                             # gold ribs
            f = dome(row)
            m.loft([f(i / ribs, v / 6) * 1.0 for v in range(7)], [.1, .15], [.12, .16], 'gold', GEM, up=(.1, .2, 1), n=12)
    m.ball((0, .8, 2.3), (2.2, 2.3, .95), 'dark')
    for i in range(ribs):                                                 # spires on the ribs
        a = 2 * math.pi * i / ribs
        for d, size in ((66, 2.3),) if i % 2 else ((38, 1.4),):
            o = M.to_3x3() @ V(math.sin(math.radians(d)) * math.sin(a), -math.sin(math.radians(d)) * math.cos(a), math.cos(math.radians(d)))
            p = M @ V(0, 0, 0) + o * 2.42
            u = (o + V(0, .1, .55)).normalized()
            m.loft([p - o * .15, p + o * .25 + u * .3 * size, p + u * 1.15 * size + o * .3], [.4, .27, .01], [.4, .27, .01], fade('steel', 'pale', .3, 1), GEM, up=(.1, .2, 1), n=14)
            m.loft([p - o * .05, p + o * .14], .46, .46, 'gold', GEM, up=(.1, .2, 1), n=2)
    # the keep: a crowned tower
    top = M @ V(0, 0, 2.4)
    up = (M.to_3x3() @ V(0, 0, 1))
    hexa = [(math.cos(math.pi * i / 4 + .39), math.sin(math.pi * i / 4 + .39)) for i in range(8)]
    m.loft([top - up * .3, top + up * .3, top + up * .75, top + up * 1.0], [.95, .72, .72, 1.02], [.95, .72, .72, 1.02], 'steel', hexa, up=(0, 1, 0), n=24)
    m.loft([top + up * .98, top + up * 1.12], 1.06, 1.06, 'gold', hexa, up=(0, 1, 0), n=2)
    for i in range(8):
        a = math.pi * i / 4
        o = V(math.cos(a), math.sin(a), 0)
        p = top + up * 1.05 + o * .86
        m.loft([p, p + up * .5 + o * .12, p + up * (1.15 if i % 2 else .85) + o * .28], [.3, .26, .01], [.17, .14, .01], fade('steel', 'pale', .3, 1), RIDGE, up=o, n=12)
    m.loft([top + up * .9, top + up * 1.5, top + up * 2.7], [.4, .3, .01], [.4, .3, .01], fade('gold', 'gold'), GEM, up=(0, 1, 0), n=14)
    # helm
    m.grow((0, -1.5, 2.0), 1.28, (0, -.75, .1))

    def visor(t, j):
        """Sides 0 and 1 of the section run edge to keel to edge, 2 and 3 are the jaw."""
        side, k = divmod(j, 60)
        h = (k + .5) / 60
        h = 1 - h if side in (1, 2) else h
        if side < 2:
            slit = h - (.5 - .3 * (t - .3))
            if .3 < t < .84 and abs(slit) < .13 * (1 - ((t - .57) / .3) ** 2):
                return 'eye' if .46 < t < .74 and abs(slit) < .075 * (1 - ((t - .6) / .15) ** 2) else 'black'
            return 'gold' if h > .93 else None
        return 'black' if .5 < t < .9 and int(t * 26) % 2 and .3 < h < .8 else None
    helm = swell([(1, -.12), (0, 1), (-1, -.12), (0, -.95)], [.2, .2, .16, .16], 60)
    m.loft([(0, -1.05, 2.25), (0, -1.9, 2.2), (0, -2.75, 1.98), (0, -3.6, 1.5)], [.75, 1.02, .95, .62, .04], [.8, 1.08, 1.0, .66, .05], lambda t, j: visor(t, j) or 'steel', helm, n=260)
    m.both(lambda: m.loft([(.95, -1.3, 2.2), (1.05, -2.0, 1.75), (.62, -2.75, 1.05)], [.12, .16, .01], [.5, .5, .01], fade('steel', 'pale', .3, 1), RIDGE, up=(0, -.4, 1), n=16))     # cheek guards
    m.loft([(0, -1.0, 3.0), (0, -2.1, 3.18), (0, -3.1, 2.75), (0, -3.65, 2.3)], [.2, .28, .2, .01], [.3, .42, .22, .01], 'gold', RIDGE)
    m.both(lambda: m.loft([(.75, -1.9, 2.6), (1.45, -1.9, 3.0), (1.7, -2.15, 3.95)], [.32, .27, .01], [.32, .27, .01], fade('gold', 'gold'), GEM))
    m.place = Matrix()
    # legs
    walk = ['dark', 'steel', fade('steel', 'pale', .1, .8)]
    m.both(lambda: m.limb([(1.3, .1, 2.0), (3.0, -.35, 2.5), (3.8, -.6, 1.4), (4.05, -.75, 0)], [.56, .6, .56], walk, bristles=False))
    m.both(lambda: m.limb([(1.3, 1.0, 2.0), (3.1, 1.5, 2.5), (3.95, 1.9, 1.4), (4.25, 2.05, 0)], [.56, .6, .56], walk, bristles=False))
    m.both(lambda: m.limb([(1.0, 1.8, 2.0), (2.1, 3.2, 2.4), (2.75, 4.0, 1.3), (2.95, 4.35, 0)], [.56, .6, .56], walk, bristles=False))
    m.both(lambda: m.limb([(1.0, -.7, 2.0), (2.1, -1.7, 2.4), (2.2, -2.75, 2.2)], [.5, .5], ['dark', 'dark'], spur=False, bend=0, bristles=False))
    # gate shields: keeled, crenellated, hung from the first pair of legs
    S = Matrix.Translation((3.0, -3.0, 2.25)) @ Matrix.Rotation(math.radians(16), 4, 'Z') @ Matrix.Rotation(math.radians(-6), 4, 'X') @ Matrix.Rotation(math.radians(10), 4, 'Y') @ Matrix.Scale(1.12, 4)

    def half(z):                                                          # half width of the shield at height z
        return 1.2 - .06 * z if z > -.4 else max(0, 1.224 * (1 - ((-.4 - z) / 1.75) ** 1.6))

    def shield(grow, out):
        def f(u, v):
            z = 1.6 - v * 3.75
            x = (u * 2 - 1) * half(z) * grow
            return S @ V(x, -.62 * (1 - abs(x) / 1.25) - out, z * grow)
        return f
    m.both(lambda: m.surface(shield(1, -.02), 24, 40, 'steel', .22, 16))
    m.both(lambda: m.surface(shield(1.0, .13), 24, 40, 'gold', .1, 16))
    m.both(lambda: m.surface(shield(.84, .24), 24, 40, 'plate', .14, 16))
    face = lambda x, z, o=.36: S @ V(x, -.62 * (1 - abs(x) / 1.25) - o, z)
    for x, z in ((0, 1.25), (0, -1.75), (.95, .95), (-.95, .95), (.8, -.75), (-.8, -.75)):        # a gold web, its knot the gem
        m.both(lambda: m.loft([face(0, .1), face(x * .5, .1 + (z - .1) * .5), face(x, z)], [.13, .09, .02], [.1, .08, .02], 'gold', GEM, up=(0, 1, .1), n=12))
    for size in (.45, .8):
        loop = [face(math.sin(a) * size * .95, .1 + math.cos(a) * size * (1.15 if math.cos(a) > 0 else 1.5)) for a in (math.pi * i / 3 for i in range(7))]
        for a, b in zip(loop, loop[1:]):
            m.both(lambda: m.loft([a, a.lerp(b, .5).lerp(face(0, .1), .12), b], .055, .06, 'gold', GEM, up=(0, 1, .1), n=8))
    m.both(lambda: m.loft([face(0, .1, .3), face(0, .1, .45), face(0, .1, .72)], [.42, .36, .02], [.52, .44, .02], 'eye', GEM, up=(0, 0, 1), n=8))
    for x, h in ((-.92, .5), (-.32, .85), (.32, .85), (.92, .5)):
        def merlon():
            y = -.62 * (1 - abs(x) / 1.25) - .08
            m.loft([S @ V(x, y, 1.4), S @ V(x, y, 1.75), S @ V(x * 1.1, y, 1.75 + h)], [.3, .3, .02], [.22, .22, .02], fade('steel', 'pale', .3, 1), GEM, up=(0, 1, 0), n=12)
        m.both(merlon)


# look: (model, normal colours, shiny colours, front camera turn, front height, back turn, back height) - angles in degrees
LOOKS = {
    'arbaloom-mega': (arbaloom, dict(ab='#8DA83C', spot='#1F5A34', leg='#C27430', dark='#35242A', joint='#35242A', bone='#D9C8A0', eye='#FFB01A', silk='#E4E4D4', gem='#3C9A4E', glow='#C8FF8A'),
                      dict(ab='#6C46A6', spot='#3A2070', leg='#B53A2C', dark='#2A1E2A', joint='#2A1E2A', bone='#D9C8A0', eye='#FFE07A', silk='#E8DCB8', gem='#E0A832', glow='#FFE27A'), -50, 10, 36, 18),
    'slingloom-mega': (slingloom, dict(ab='#D9A52A', spark='#F2C62E', leg='#C2622A', dark='#28262F', joint='#28262F', coil='#2F86B8', eye='#4AD8FF', glow='#7FE4FF', core='#D8F8FF', film='#5CCBFF'),
                       dict(ab='#2FA892', spark='#4CD8BE', leg='#2F8A52', dark='#28262F', joint='#28262F', coil='#7A50B8', eye='#D08AFF', glow='#C98AFF', core='#F4E4FF', film='#B070FF'), -30, 8, 32, 14),
    'ogranet-mega': (ogranet, dict(wood='#7A4C2C', under='#4A2E22', mark='#A39A88', leg='#B4452E', dark='#2A2228', joint='#2A2228', bone='#D8C6A0', eye='#FF7A14', silk='#EEF1F2', film='#DCE8F4'),
                     dict(wood='#2F6A42', under='#1E4030', mark='#A39A88', leg='#4A9A3C', dark='#28232E', joint='#28232E', bone='#D8C6A0', eye='#B45CFF', silk='#EEF1F2', film='#DCE8F4'), -32, 10, 32, 18),
    'bastilid-mega': (bastilid, dict(plate='#3F6478', steel='#8E9CA6', pale='#CBD6DC', gold='#CF9A34', dark='#2C333A', joint='#2C333A', eye='#FF5A26'),
                      dict(plate='#5E5090', steel='#9A94AE', pale='#D6D0E2', gold='#CF9A34', dark='#2E2A38', joint='#2E2A38', eye='#3AC4FF'), -20, 12, 28, 18),
}


# ------------------------------------------------------------------ rendering
def render(look, shiny, views, out, size, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    build, normal, other, *angles = LOOKS[look]
    build(Model(other if shiny else normal))
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.cycles.transparent_max_bounces = 12
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.view_settings.view_transform = 'Standard'
    world = sc.world = bpy.data.worlds.new('w')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (.8, .88, 1, 1)
    world.node_tree.nodes['Background'].inputs[1].default_value = .4
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
    cam.data.type = 'ORTHO'
    sc.collection.objects.link(cam)
    sc.camera = cam
    lamps = []
    for power, soft, way in ((4.4, .1, (-.55, -.5, .85)), (.6, .8, (.9, -.5, .1)), (2.6, .3, (.5, .9, .5))):   # key, fill, rim: camera space
        o = bpy.data.objects.new('l', bpy.data.lights.new('l', 'SUN'))
        o.data.energy, o.data.angle = power, soft
        sc.collection.objects.link(o)
        lamps.append((o, way))
    bpy.context.view_layer.update()
    points = [ob.matrix_world @ Vector(c) for ob in sc.objects if ob.type == 'MESH' for c in ob.bound_box]
    for view in views:
        turn, high = (angles[0], angles[1]) if view == 'front' else (180 - angles[2], angles[3])
        spin = Matrix.Rotation(math.radians(-turn), 4, 'Z')
        way = spin @ V(0, -math.cos(math.radians(high)), math.sin(math.radians(high)))
        cam.rotation_euler = (-way).to_track_quat('-Z', 'Y').to_euler()
        # frame the model: the camera looks at the middle of what it sees
        R = cam.rotation_euler.to_matrix()
        xs, ys = [R.col[0].dot(p) for p in points], [R.col[1].dot(p) for p in points]
        cam.location = R.col[0] * (min(xs) + max(xs)) / 2 + R.col[1] * (min(ys) + max(ys)) / 2 + way * 40
        cam.data.ortho_scale = max(max(xs) - min(xs), max(ys) - min(ys)) * 1.03
        for o, w in lamps:
            o.rotation_euler = (spin @ -Vector(w)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = str(out / f'{look}_{view}{"_shiny" if shiny else ""}.png')
        bpy.ops.render.render(write_still=True)


def fit(path):
    im = Image.open(path).convert('RGBA')
    im = im.crop(im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox())
    side = int(max(im.size) * 1.04)
    sq = Image.new('RGBA', (side, side))
    sq.paste(im, ((side - im.width) // 2, (side - im.height) // 2))
    return sq.convert('RGBa').resize((192, 192), Image.LANCZOS).convert('RGBA')


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('out', type=Path)
    ap.add_argument('looks', nargs='*', default=[])
    ap.add_argument('--size', type=int, default=768)
    ap.add_argument('--samples', type=int, default=64)
    ap.add_argument('--no-shiny', action='store_true')
    ap.add_argument('--install', action='store_true')
    o = ap.parse_args()
    o.out.mkdir(parents=True, exist_ok=True)
    for name in o.looks or LOOKS:
        for is_shiny in (False,) if o.no_shiny else (False, True):
            render(name, is_shiny, ('front', 'back'), o.out, o.size, o.samples)
        if o.install:
            for tail, folder in FOLDERS.items():
                fit(o.out / f'{name}_{tail}.png').save(SPRITES / folder / f'{name}.png')
