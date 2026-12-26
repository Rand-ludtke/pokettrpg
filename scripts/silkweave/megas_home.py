"""HOME sprites for the Silkweave Mega Evolutions: 3D models built from code and rendered with Blender, like the official
HOME art. Each Mega blows up the feature its base form is built around: Arbaloom's ballista, Slingloom's slingshot,
Ogranet's net and Bastilid's gate.

    pip install bpy pillow          (Blender as a Python module; no Blender install needed)
    python -B scripts/silkweave/megas_home.py <out dir> [look ...] [--size 768] [--samples 64] [--install]

Writes <look>_{front,back}{,_shiny}.png. --install also writes the 192x192 sprites to sprites/home, home-back, home-shiny
and home-back-shiny. Models face -Y with Z up.
"""
import argparse
import math
from pathlib import Path

import bpy
from mathutils import Matrix, Vector
from PIL import Image

SPRITES = Path(__file__).resolve().parents[2] / 'tauri-app/public/vendor/showdown/sprites'
FOLDERS = {'front': 'home', 'front_shiny': 'home-shiny', 'back': 'home-back', 'back_shiny': 'home-back-shiny'}
COMMON = dict(white='#FFFFFF', black='#1C1A20')
GLOSS = {'eye': .12, 'pupil': .1, 'white': .15, 'goggle': .2, 'gold': .28, 'rim': .35, 'plate': .38}
METAL = {'gold': .55, 'rim': .35, 'plate': .25}
GLOW = {'spark': .45, 'coil': .2}


# ------------------------------------------------------------------ modelling kit
class Model:
    def __init__(self, colours):
        self.c = {**COMMON, **colours}
        self.m = {}

    def mat(self, key):
        if key not in self.m:
            r, g, b = (int(self.c[key][i:i + 2], 16) / 255 for i in (1, 3, 5))
            lin = [v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4 for v in (r, g, b)]
            mat = bpy.data.materials.new(key)
            mat.use_nodes = True
            n = mat.node_tree.nodes['Principled BSDF']
            n.inputs['Base Color'].default_value = (*lin, 1)
            n.inputs['Roughness'].default_value = GLOSS.get(key, .42)
            n.inputs['Metallic'].default_value = METAL.get(key, 0)
            if key in GLOW:
                n.inputs['Emission Color'].default_value = (*lin, 1)
                n.inputs['Emission Strength'].default_value = GLOW[key]
            self.m[key] = mat
        return self.m[key]

    def mesh(self, verts, faces, keys, index=None, smooth=True):
        """A mesh in world space. keys: material names; index: material number per face."""
        me = bpy.data.meshes.new('m')
        me.from_pydata([tuple(v) for v in verts], [], faces)
        for k in keys:
            me.materials.append(self.mat(k))
        me.polygons.foreach_set('use_smooth', [smooth] * len(me.polygons))
        if index:
            me.polygons.foreach_set('material_index', index)
        me.update()
        ob = bpy.data.objects.new('o', me)
        bpy.context.collection.objects.link(ob)
        return ob

    def ball(self, at, r, key, rot=(0, 0, 0), paint=None, egg=0, n=96):
        """Ellipsoid. paint(x, y, z) on the unit ball returns another material name or None. egg > 0 narrows the front."""
        r = (r, r, r) if isinstance(r, (int, float)) else r
        M = Matrix.Translation(at) @ Matrix.Rotation(rot[2], 4, 'Z') @ Matrix.Rotation(rot[1], 4, 'Y') @ Matrix.Rotation(rot[0], 4, 'X')
        if paint:
            n = 300
        h = n // 2
        unit = [(math.sin(math.pi * i / h) * math.cos(2 * math.pi * j / n), math.sin(math.pi * i / h) * math.sin(2 * math.pi * j / n), math.cos(math.pi * i / h))
                for i in range(h + 1) for j in range(n)]
        verts = [M @ Vector((x * r[0] * (1 + egg * y), y * r[1], z * r[2] * (1 + egg * y))) for x, y, z in unit]
        faces, index, keys = [], [], [key]
        for i in range(h):
            for j in range(n):
                f = (i * n + j, i * n + (j + 1) % n, (i + 1) * n + (j + 1) % n, (i + 1) * n + j)
                faces.append(f[::-1])
                k = None
                if paint:
                    k = paint(*(sum(unit[q][a] for q in f) / 4 for a in range(3)))
                k = k or key
                if k not in keys:
                    keys.append(k)
                index.append(keys.index(k))
        return self.mesh(verts, faces, keys, index)

    def tube(self, pts, radii, key, closed=False, sides=20):
        """Round tube through the points; radii is one number or one per point."""
        pts = [Vector(p) for p in pts]
        radii = [radii] * len(pts) if isinstance(radii, (int, float)) else radii
        cu = bpy.data.curves.new('t', 'CURVE')
        cu.dimensions = '3D'
        cu.bevel_depth = 1
        cu.bevel_resolution = sides // 4
        cu.use_fill_caps = True
        sp = cu.splines.new('POLY')
        sp.points.add(len(pts) - 1)
        for p, q, r in zip(sp.points, pts, radii):
            p.co = (*q, 1)
            p.radius = r
        sp.use_cyclic_u = closed
        sp.use_smooth = True
        cu.materials.append(self.mat(key))
        ob = bpy.data.objects.new('t', cu)
        bpy.context.collection.objects.link(ob)
        return ob

    def segment(self, a, b, ra, rb, key, point=False):
        """One swollen leg segment; a pointed one tapers to a claw."""
        a, b = Vector(a), Vector(b)
        pts, rad = [], []
        for i in range(17):
            t = i / 16
            pts.append(a.lerp(b, t))
            base = ra + (rb - ra) * t
            if point:
                rad.append(max(.012, ra * (1 - t ** 1.7) * (1 + .25 * math.sin(math.pi * min(1, t * 1.6)))))
            else:
                rad.append(base * (.78 + .34 * math.sin(math.pi * (.12 + .76 * t))))
        self.tube(pts, rad, key)
        if not point:
            self.ball(b, rb * .92, key, n=32)
        self.ball(a, ra * .9, key, n=32)

    def leg(self, pts, radii, keys, both=True):
        for s in ((1, -1) if both else (1,)):
            q = [(x * s, y, z) for x, y, z in pts]
            for i in range(len(q) - 1):
                last = i == len(q) - 2
                self.segment(q[i], q[i + 1], radii[i], radii[min(i + 1, len(radii) - 1)], keys[i], last)

    def slab(self, outline, depth, key, M, bevel=.03):
        """A flat outline (x, z) given thickness along y, with rounded edges, placed by the matrix M."""
        n = len(outline)
        verts = [(x, -depth / 2, z) for x, z in outline] + [(x, depth / 2, z) for x, z in outline]
        faces = [tuple(range(n)), tuple(range(2 * n - 1, n - 1, -1))] + [(i, i + n, (i + 1) % n + n, (i + 1) % n) for i in range(n)]
        ob = self.mesh(verts, faces, [key], smooth=False)
        ob.matrix_world = M
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(ob.data)
        bm.free()
        mod = ob.modifiers.new('b', 'BEVEL')
        mod.width = bevel
        mod.segments = 3
        mod.limit_method = 'ANGLE'
        return ob

    def ring(self, at, r, thick, key, normal=(0, 0, 1), squash=1):
        q = Vector((0, 0, 1)).rotation_difference(Vector(normal).normalized())
        self.tube([Vector(at) + q @ Vector((r * math.cos(t), r * squash * math.sin(t), 0)) for t in (2 * math.pi * i / 48 for i in range(48))], thick, key, True, 12)

    def wrap(self, a, b, r, turns, thick, key='silk'):
        """Silk wound round the line from a to b."""
        a, b = Vector(a), Vector(b)
        q = Vector((0, 0, 1)).rotation_difference((b - a).normalized())
        n = turns * 24
        self.tube([a.lerp(b, i / n) + q @ Vector((r * math.cos(2 * math.pi * i / 24), r * math.sin(2 * math.pi * i / 24), 0)) for i in range(n + 1)], thick, key, False, 8)

    def eye(self, at, r, look, iris='eye', slit=False, white=True):
        """An eyeball that looks along `look`."""
        q = Vector((0, -1, 0)).rotation_difference(Vector(look).normalized())

        def paint(x, y, z):
            d = math.hypot(x, z)
            if y > 0:
                return None
            if math.hypot(x + .3, z - .34) < .17:
                return 'white'
            if (d < .3 if not slit else math.hypot(x * 2.4, z) < .5):
                return 'black'
            return iris if d < (.72 if white else 1.1) else None
        self.ball(at, r, 'white' if white else iris, tuple(q.to_euler()), paint)

    def fangs(self, y, z, key='tip', w=.2, h=.55):
        for s in (1, -1):
            self.tube([(s * (w + .07 * math.sin(t * 3)), y - .12 * math.sin(t * 2.6), z - h * t) for t in (i / 12 for i in range(13))],
                      [.14 * (1 - (i / 12) ** 2) + .01 for i in range(13)], key)


def zigzag(x, y, z, bands, width, teeth=9, amp=.1):
    """Lightning stripes round the body axis (y)."""
    a = math.atan2(z, x) / (2 * math.pi) * teeth * 2
    saw = abs((a % 2) - 1) * 2 - 1
    return any(abs(y - b - amp * saw) < width for b in bands)


# ------------------------------------------------------------------ the models
def arbaloom(m):
    """A spider that is a ballista: bow legs, web string, twisted-silk springs and a bolt on its back."""
    def spots(x, y, z):
        for cx, cy, r in ((.93, -.1, .27), (.72, .55, .2), (.8, -.62, .15)):
            for s in (1, -1):
                if (x - s * cx) ** 2 + (y - cy) ** 2 + (z - .12) ** 2 * .7 < r * r:
                    return 'spot'
        return None
    m.ball((0, 1.15, 1.75), (1.1, 1.5, 1.05), 'ab', (math.radians(10), 0, 0), spots, .1)
    m.ball((0, 2.68, 2.0), (.2, .3, .2), 'tip')
    m.ball((0, -.35, 1.62), (.72, .8, .58), 'leg')                                   # thorax
    m.ball((0, -1.35, 1.5), (.9, .72, .66), 'leg', (math.radians(8), 0, 0))           # head
    m.ball((0, -1.2, 1.86), (.72, .6, .42), 'legd', (math.radians(14), 0, 0))         # helm
    for s in (1, -1):
        m.eye((s * .42, -1.86, 1.52), (.34, .2, .25), (s * .42, -1, .02), slit=True, white=False)
        brow = Matrix.Translation((s * .44, -1.92, 1.73)) @ Matrix.Rotation(s * math.radians(30), 4, 'Z') @ Matrix.Rotation(-s * math.radians(24), 4, 'Y')
        m.slab([(-.42, -.1), (.42, -.1), (.42, .1), (-.42, .1)], .34, 'legd', brow, .08)
        for x, y, z in ((.13, -1.79, 1.98), (.33, -1.7, 2.06), (.52, -1.55, 2.08)):
            m.ball((s * x, y, z), .06, 'black', n=24)
    m.fangs(-1.8, 1.08, w=.24, h=.62)
    k = ['leg', 'leg', 'tip']
    m.leg([(.5, -.7, 1.5), (1.5, -1.35, 1.85), (1.85, -1.75, .9), (2.0, -2.0, 0)], [.24, .22, .17], k)
    m.leg([(.6, -.2, 1.5), (1.75, -.05, 1.9), (2.35, -.05, .9), (2.6, 0, 0)], [.24, .22, .17], k)
    m.leg([(.55, .3, 1.5), (1.65, 1.25, 1.9), (2.2, 1.85, .9), (2.4, 2.15, 0)], [.24, .22, .17], k)
    # the stock: a chitin rail over the back, carrying the bolt
    top = 3.15
    tilt = Matrix.Translation((0, 0, top)) @ Matrix.Rotation(math.radians(-15), 4, 'X')
    at = lambda x, y, z=0: tilt @ Vector((x, y, z))
    rail = [(-.26, -.2), (.26, -.2), (.3, .02), (.13, .1), (-.13, .1), (-.3, .02)]
    m.slab(rail, 3.7, 'tip', tilt @ Matrix.Translation((0, .55, -.1)), .04)
    m.slab([(-.13, -.75), (.13, -.75), (.22, 0), (-.22, 0)], .5, 'tip', tilt @ Matrix.Translation((0, -.75, -.2)), .05)
    for y in (.1, 1.25):
        m.ring(at(0, y, -.12), .33, .07, 'silk', tilt.to_3x3() @ Vector((0, 1, 0)))
    a, b = at(0, 2.2, .2), at(0, -2.9, .2)
    m.tube([a, b], .15, 'silk')
    m.wrap(a, b, .145, 13, .035, 'silkd')
    # the bolt's head: the old lure, sharpened
    head = [at(0, -2.75 - i * .13, .2) for i in range(14)]
    m.tube(head, [.16, .46, .44, .41, .37, .33, .29, .25, .21, .17, .125, .085, .045, .005], 'spot')
    for s in range(4):
        turn = tilt @ Matrix.Translation((0, -2.85, .2)) @ Matrix.Rotation(math.radians(45 + 90 * s), 4, 'Y') @ Matrix.Rotation(math.radians(90), 4, 'Z')
        m.slab([(.55, .1), (-.45, .78), (-.1, .1)], .08, 'ab', turn @ Matrix.Rotation(math.pi, 4, 'Z'), .015)
        vane = tilt @ Matrix.Translation((0, 1.85, .2)) @ Matrix.Rotation(math.radians(45 + 90 * s), 4, 'Y') @ Matrix.Rotation(math.radians(90), 4, 'Z')
        m.slab([(-.35, .1), (.15, .1), (.45, .5), (-.05, .5)], .05, 'ab', vane, .015)
    # torsion springs and the bow
    for s in (1, -1):
        lo, hi = at(s * .62, -1.0, -.55), at(s * .62, -1.0, .5)
        m.tube([lo, hi], .23, 'silk')
        m.wrap(lo, hi, .22, 6, .045, 'silkd')
        for e in (lo, hi):
            d = (hi - lo).normalized()
            m.tube([e - d * .1, e + d * .1], .36, 'tip')
        pts = [at(s * .62, -1.0, 0), at(s * 1.85, -1.75, .1), at(s * 3.1, -1.65, .3), at(s * 3.95, -.7, .75)]
        for i in range(3):
            m.segment(pts[i], pts[i + 1], [.34, .31, .26][i], [.31, .26, .1][i], ['leg', 'leg', 'tip'][i], i == 2)
        for i, f in ((0, .82), (1, .82)):
            p, q = pts[i].lerp(pts[i + 1], f - .12), pts[i].lerp(pts[i + 1], f + .1)
            m.wrap(p, q, .33 - .03 * i, 4, .055)
        m.tube([pts[2].lerp(pts[3], .72), at(0, 2.1, .2)], .08, 'silk')


def slingloom(m):
    """A living slingshot: forelegs grown into prongs with coils, strung with lightning."""
    m.ball((0, 1.05, 1.85), (1.12, 1.35, 1.08), 'ab', (math.radians(16), 0, 0), lambda x, y, z: 'mark' if zigzag(x, y, z, (-.4, .1, .58), .08) else None, .08)
    m.ball((0, 2.35, 2.2), (.18, .3, .18), 'tip')
    bolt = [(-.28, 0), (-.02, .62), (-.3, .6), (.18, 1.5), (.1, .86), (.36, .9), (.3, 0)]
    for x, y, z, k, lean, key in ((0, .55, 2.75, 1.1, 0, 'spark'), (.62, .9, 2.55, .85, 34, 'ab'), (-.62, .9, 2.55, .85, -34, 'ab')):
        M = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(lean), 4, 'Y') @ Matrix.Rotation(math.radians(-14), 4, 'X') @ Matrix.Diagonal((k * (-1 if x < 0 else 1), k, k, 1))
        m.slab(bolt, .2, key, M, .03)
    m.ball((0, -.3, 1.5), (.62, .7, .5), 'leg')
    m.ball((0, -1.2, 1.5), (.8, .68, .64), 'leg')
    m.ring((0, -1.22, 1.55), .74, .13, 'goggle', (0, .12, 1), .92)
    for s in (1, -1):
        m.ball((s * .38, -1.62, 1.55), (.42, .3, .4), 'goggle', (0, 0, s * math.radians(22)))
        m.eye((s * .4, -1.74, 1.56), (.34, .25, .33), (s * .42, -1, .04))
        m.tube([(s * (.3 + .16 * t), -1.1 + .35 * t, 2.0 + .75 * t) for t in (i / 10 for i in range(11))], [.17 * (1 - i / 10) + .01 for i in range(11)], 'tip')
    m.fangs(-1.65, 1.08, h=.42)
    k = ['leg', 'leg', 'tip']
    m.leg([(.5, -.45, 1.4), (1.5, -1.05, 1.75), (2.05, -1.75, .85), (2.3, -2.2, 0)], [.21, .2, .16], k)
    m.leg([(.55, .05, 1.4), (1.85, .2, 1.8), (2.6, .3, .9), (2.95, .4, 0)], [.21, .2, .16], k)
    m.leg([(.5, .45, 1.4), (1.65, 1.5, 1.8), (2.3, 2.3, .9), (2.6, 2.75, 0)], [.21, .2, .16], k)
    prong = [(.55, -.6, 1.6), (1.5, -.75, 2.0), (2.05, -.65, 3.15), (2.0, -.55, 4.7)]
    m.leg(prong, [.3, .3, .26], k)
    for s in (1, -1):
        p = [Vector((x * s, y, z)) for x, y, z in prong]
        for i in range(4):
            m.ring(p[1].lerp(p[2], .3 + .2 * i), .36 - .015 * i, .085, 'coil', p[2] - p[1])
        a, b = p[2].lerp(p[3], .7), Vector((s * .35, 1.9, 2.75))
        side = Vector((0, 0, 1))
        pts = [a.lerp(b, i / 8) + side * (0 if i in (0, 8) else (.17 if i % 2 else -.17)) for i in range(9)]
        m.tube(pts, .075, 'spark')
    m.tube([(-.35, 1.9, 2.75), (0, 2.3, 2.7), (.35, 1.9, 2.75)], .09, 'spark')


def ogranet(m):
    """The great net: enormous eyes, and a casting net spread wide behind it by four legs."""
    def marks(x, y, z):
        for cx, cy, r in ((0, -.35, .2), (.5, .02, .19), (-.5, .02, .19), (0, .38, .19), (.8, -.45, .16), (-.8, -.45, .16), (.42, .68, .15), (-.42, .68, .15)):
            if z > -.1 and abs(x - cx) + abs(y - cy) < r:
                return 'mark'
        return None
    m.ball((0, 1.25, 1.85), (.95, 1.5, .92), 'ab', (math.radians(20), 0, 0), marks, -.06)
    m.ball((0, 2.7, 2.35), (.17, .3, .17), 'tip')
    m.ball((0, -.25, 1.5), (.62, .75, .52), 'leg')
    m.ball((0, -1.2, 1.6), (1.02, .74, .78), 'leg')
    for s in (1, -1):
        m.ball((s * .5, -1.62, 1.66), (.55, .34, .55), 'legd', (0, 0, s * math.radians(20)))
        m.eye((s * .51, -1.72, 1.67), (.49, .34, .49), (s * .34, -1, .03))
        m.eye((s * .17, -1.62, 2.3), (.12, .1, .12), (s * .2, -1, .4), white=False)
        m.tube([(s * (.55 + .5 * t - .1 * t * t), -1.0 + .15 * t, 2.1 + .95 * t) for t in (i / 12 for i in range(13))], [.24 * (1 - i / 12) + .012 for i in range(13)], 'leg')
        M = Matrix.Translation((s * .54, -1.82, 2.1)) @ Matrix.Rotation(-s * math.radians(20), 4, 'Y') @ Matrix.Rotation(s * math.radians(20), 4, 'Z')
        m.slab([(-.5, -.09), (.5, -.09), (.5, .09), (-.5, .09)], .42, 'legd', M, .08)
    m.fangs(-1.7, 1.02, w=.24, h=.72)
    k = ['leg', 'leg', 'tip']
    m.leg([(.5, -.6, 1.4), (1.45, -1.35, 1.7), (1.85, -1.95, .8), (2.05, -2.3, 0)], [.2, .19, .15], k)
    m.leg([(.55, .1, 1.4), (1.75, .15, 1.8), (2.35, .15, .85), (2.65, .1, 0)], [.2, .19, .15], k)
    top, low, y0 = Vector((3.0, 1.9, 4.9)), Vector((2.75, 2.1, .55)), 0
    m.leg([(.55, -.35, 1.65), (1.75, .15, 2.55), (2.5, 1.0, 3.6), tuple(top)], [.2, .19, .16], k)
    m.leg([(.5, .5, 1.45), (1.55, 1.35, 1.95), (2.2, 1.85, 1.2), tuple(low)], [.2, .19, .15], k)
    n = 9

    def at(u, v):
        a = Vector((-top.x, top.y, top.z)).lerp(top, u)
        b = Vector((-low.x, low.y, low.z)).lerp(low, u)
        p = a.lerp(b, v)
        su, sv = math.sin(math.pi * u), math.sin(math.pi * v)
        p.y += 1.5 * su ** .8 * sv ** .8
        p.z += .75 * su * (2 * v - 1)
        p.x *= 1 - .16 * sv
        return p
    for i in range(n + 1):
        thick = .085 if i in (0, n) else .038
        m.tube([at(i / n, t / 32) for t in range(33)], thick, 'silk', sides=12)
        m.tube([at(t / 32, i / n) for t in range(33)], thick, 'silk', sides=12)


def bastilid(m):
    """A walking gatehouse: a domed keep ringed with battlements, tower shields on the forelegs."""
    def web(x, y, z):
        a = math.atan2(x, -y)
        d = math.degrees(math.acos(max(-1, min(1, z))))
        k = abs(((a / (math.pi / 4)) + .5) % 1 - .5) * math.pi / 4      # angle to the nearest of 8 ribs
        if z < 0:
            return None
        if d < 24 * (1 - 1.5 * k) and k * d < 5.4:
            return 'gold'
        if k * math.sin(math.radians(d)) < .03:
            return 'gold'
        sag = 1 - .16 * math.sin(math.pi * k / (math.pi / 4))        # silk sags between the ribs
        for ring in (42, 66):
            if abs(d - ring * sag) < 2.1:
                return 'gold'
        return None
    m.ball((0, .55, 1.95), (2.05, 2.05, 1.95), 'plate', (math.radians(12), 0, 0), web)
    M = Matrix.Translation((0, .55, 1.95)) @ Matrix.Rotation(math.radians(12), 4, 'X')
    n = Vector(M.to_3x3() @ Vector((0, 0, 1)))
    # curtain wall and merlons
    wall = 72
    R, T, H = 2.3, .2, .62
    vs, fs = [], []
    for i in range(wall):
        t = 2 * math.pi * i / wall
        for r, z in ((R - T, -.42), (R + T, -.42), (R + T, H - .42), (R - T, H - .42)):
            vs.append(M @ Vector((r * math.sin(t), -r * math.cos(t), z)))
        for j in range(4):
            a, b = i * 4, (i + 1) % wall * 4
            fs.append((a + j, a + (j + 1) % 4, b + (j + 1) % 4, b + j))
    ob = m.mesh(vs, fs, ['rim'], smooth=False)
    mod = ob.modifiers.new('b', 'BEVEL')
    mod.width, mod.segments, mod.limit_method = .04, 3, 'ANGLE'
    for i in range(14):
        t = 2 * math.pi * (i + .5) / 14
        block = M @ Matrix.Rotation(t, 4, 'Z') @ Matrix.Translation((0, -R, H - .42))
        m.slab([(-.27, -.05), (.27, -.05), (.27, .42), (-.27, .42)], .4, 'rim', block, .04)
        m.ball(M @ Vector(((R + T) * math.sin(t), -(R + T) * math.cos(t), -.1)), .085, 'gold', n=24)
    m.ball((0, .5, 1.55), (1.9, 2.0, .75), 'dark')
    m.ball((0, 2.45, 1.4), (.26, .45, .26), 'tip')
    # head under a visor
    m.ball((0, -2.3, 1.2), (.95, .8, .72), 'dark')
    m.ball((0, -2.27, 1.45), (1.1, .96, .68), 'rim', (math.radians(-8), 0, 0), lambda x, y, z: 'gold' if (abs(x) < .09 or abs(z + .04) < .1) and z > -.14 else None)
    for s in (1, -1):
        m.eye((s * .43, -2.94, 1.08), (.27, .18, .23), (s * .4, -1, -.02), white=False)
        m.ball((s * .16, -3.04, .86), .08, 'eye', n=24)
    m.fangs(-2.85, .72, w=.24, h=.5)
    k = ['dark', 'dark', 'tip']
    m.leg([(1.0, -.3, 1.3), (2.75, -.75, 1.75), (3.3, -1.0, .8), (3.5, -1.1, 0)], [.3, .3, .24], k)
    m.leg([(1.0, .6, 1.3), (2.9, .9, 1.75), (3.5, 1.2, .8), (3.75, 1.35, 0)], [.3, .3, .24], k)
    m.leg([(.9, 1.4, 1.3), (2.2, 2.7, 1.7), (2.65, 3.3, .8), (2.85, 3.6, 0)], [.3, .3, .24], k)
    # tower shields on the first pair
    T1 = [(-.68, .95), (-.68, 1.2), (-.4, 1.2), (-.4, .95), (-.14, .95), (-.14, 1.2), (.14, 1.2), (.14, .95), (.4, .95), (.4, 1.2), (.68, 1.2), (.68, .95), (.68, -.6), (0, -1.12), (-.68, -.6)]
    for s in (1, -1):
        for a, b, last in (((s * .8, -1.2, 1.3), (s * 2.0, -2.0, 1.75), False), ((s * 2.0, -2.0, 1.75), (s * 1.95, -2.75, 1.2), False)):
            m.segment(a, b, .3, .28, 'dark')
        S = Matrix.Translation((s * 1.98, -3.05, 1.16)) @ Matrix.Rotation(s * math.radians(16), 4, 'Z') @ Matrix.Rotation(math.radians(6), 4, 'X')
        m.slab(T1, .24, 'rim', S, .05)
        m.slab([(-.5, .78), (.5, .78), (.5, -.5), (0, -.86), (-.5, -.5)], .32, 'plate', S, .03)
        for x in (-.25, 0, .25):
            m.tube([S @ Vector((x, -.18, .78)), S @ Vector((x, -.18, -.68 if x else -.84))], .045, 'gold')
        for z in (.5, .12, -.26):
            m.tube([S @ Vector((-.5, -.18, z)), S @ Vector((.5, -.18, z))], .045, 'gold')


# look: (model, normal colours, shiny colours, front camera turn, front height, back turn, back height) - angles in degrees
LOOKS = {
    'arbaloom-mega': (arbaloom, dict(ab='#B7D44A', spot='#3F6A38', leg='#E39A38', legd='#B06A24', tip='#4A3228', eye='#FFE14A', silk='#F6F8EE', silkd='#B9C4B0'),
                      dict(ab='#7E48C4', spot='#331862', leg='#E8502C', legd='#A62E1C', tip='#3C1C24', eye='#FFF0A0', silk='#FFDC6E', silkd='#C08A24'), 31, 29, 32, 30),
    'slingloom-mega': (slingloom, dict(ab='#FFC21E', mark='#37302F', leg='#EE7426', tip='#3F3836', coil='#46CDF2', eye='#38BFEA', goggle='#2E2A2E', spark='#FFE23A'),
                       dict(ab='#22E3B4', mark='#37302F', leg='#3AD884', tip='#3F3836', coil='#B878FF', eye='#B070FF', goggle='#2E2A2E', spark='#9CFFE8'), 28, 12, 26, 18),
    'ogranet-mega': (ogranet, dict(ab='#A8622A', mark='#837970', leg='#E4603A', legd='#A83E22', tip='#463C3A', eye='#FFAA22', silk='#E6ECF0'),
                     dict(ab='#2F9C46', mark='#837970', leg='#44D652', legd='#259034', tip='#463C3A', eye='#B45CFF', silk='#E6ECF0'), 24, 10, 24, 14),
    'bastilid-mega': (bastilid, dict(plate='#56788A', rim='#98A8B0', gold='#F0BC44', dark='#4C5258', tip='#9CB8C2', eye='#FF7A2A'),
                      dict(plate='#6E6894', rim='#A8A2B8', gold='#F0BC44', dark='#4C4A54', tip='#B2A8CC', eye='#48C0FF'), 24, 24, 24, 32),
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
    sc.cycles.max_bounces = 5
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.view_settings.view_transform = 'Standard'
    world = sc.world = bpy.data.worlds.new('w')
    world.use_nodes = True
    world.node_tree.nodes['Background'].inputs[0].default_value = (.86, .92, 1, 1)
    world.node_tree.nodes['Background'].inputs[1].default_value = .42
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 10.5
    sc.collection.objects.link(cam)
    sc.camera = cam
    lights = [('SUN', 2.9, .35, (-.55, -.5, .75)), ('SUN', .7, .8, (.9, -.5, .2)), ('SUN', 1.1, .4, (.3, .9, .5))]   # key, fill, rim: camera space
    lamps = []
    for kind, power, soft, way in lights:
        o = bpy.data.objects.new('l', bpy.data.lights.new('l', kind))
        o.data.energy, o.data.angle = power, soft
        sc.collection.objects.link(o)
        lamps.append((o, way))
    for view in views:
        turn, high = (angles[0], angles[1]) if view == 'front' else (180 - angles[2], angles[3])
        spin = Matrix.Rotation(math.radians(-turn), 4, 'Z')
        way = spin @ Vector((0, -math.cos(math.radians(high)), math.sin(math.radians(high))))
        cam.location = Vector((0, .2, 2)) + way * 30
        cam.rotation_euler = (-way).to_track_quat('-Z', 'Y').to_euler()
        for o, w in lamps:
            o.rotation_euler = (spin @ -Vector(w)).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = str(out / f'{look}_{view}{"_shiny" if shiny else ""}.png')
        bpy.ops.render.render(write_still=True)


def fit(path):
    im = Image.open(path).convert('RGBA')
    box = im.getchannel('A').point(lambda v: 255 if v > 8 else 0).getbbox()
    assert box[0] > 0 and box[1] > 0 and box[2] < im.width and box[3] < im.height, f'{path} is cut off'
    im = im.crop(box)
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
