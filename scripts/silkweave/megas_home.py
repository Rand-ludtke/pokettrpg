"""HOME sprites for the Silkweave Mega Evolutions: 3D models built from code and rendered with Blender to sit beside the
official HOME art. Rand turned down a round, toy-like set (PR 8), a cluttered one (PR 10) and a realistic one (PR 11):
"I wanted pokemon". What the official megas do, measured from their sprites, and these follow:
  - shade is the same hue about a fifth darker; hardly any cast shadow, gloss or texture (Model.mat)
  - colours meet in hard blocks and bands, never in gradients
  - a few big shapes: long tapering lances on thin joints, one feature grown to half the silhouette
  - flat graphic eyes, angular and angry, with a glint (gaze)
They must still read as spiders.

    pip install bpy pillow          (Blender as a Python module; no Blender install needed)
    python -B scripts/silkweave/megas_home.py <out dir> [look ...] [--size 768] [--samples 64] [--install]

Writes <look>_{front,back}{,_shiny}.png. --install also writes the 192x192 sprites to sprites/home, home-back, home-shiny
and home-back-shiny. Models face -Y with Z up. A colour is a palette key.
"""
import argparse
import math
from pathlib import Path

import bpy
import bmesh  # only importable once bpy is
from mathutils import Matrix, Vector
from PIL import Image

SPRITES = Path(__file__).resolve().parents[2] / 'tauri-app/public/vendor/showdown/sprites'
FOLDERS = {'front': 'home', 'front_shiny': 'home-shiny', 'back': 'home-back', 'back_shiny': 'home-back-shiny'}
COMMON = dict(white='#FFFFFF', black='#17151C')
FLAT = {'glow', 'core', 'white', 'eye', 'pupil', 'black'}   # one flat colour, no shading
CLEAR = {'film': .22, 'aura': .3}                      # opacity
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
SMOOTH = [(math.cos(2 * math.pi * i / 216), math.sin(2 * math.pi * i / 216)) for i in range(216)]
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


def bands(*parts):
    """Hard colour blocks along a part: bands('leg', .5, 'ab', .6, 'dark')."""
    def key(t, _=0):
        for k in range(1, len(parts), 2):
            if t < parts[k]:
                return parts[k - 1]
        return parts[-1]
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
        """HOME's look as a flat shader: the colour, and the same hue a little darker where it turns from the light."""
        if key in self.m:
            return self.m[key]
        rgb = self.linear(key)
        mat = bpy.data.materials.new(key)
        mat.use_nodes = True
        tree = mat.node_tree
        tree.nodes.clear()

        def node(kind, *links, **values):
            x = tree.nodes.new(kind)
            for k, v in values.items():
                setattr(x, k, v)
            for i, v in enumerate(links):
                if hasattr(v, 'links'):
                    tree.links.new(v, x.inputs[i])
                elif v is not None:
                    x.inputs[i].default_value = v
            return x

        def math_(op, *a):
            return node('ShaderNodeMath', *a, operation=op).outputs[0]
        colour = (*rgb, 1)
        if key not in FLAT:
            geo = tree.nodes.new('ShaderNodeNewGeometry')
            view = node('ShaderNodeVectorTransform', geo.outputs['Normal'], vector_type='NORMAL', convert_from='WORLD', convert_to='CAMERA').outputs[0]
            lit = node('ShaderNodeVectorMath', view, Vector((-.42, .68, -.6)).normalized(), operation='DOT_PRODUCT').outputs['Value']
            ao = tree.nodes.new('ShaderNodeAmbientOcclusion')
            ao.samples, ao.inputs['Distance'].default_value = 6, .8
            shade = node('ShaderNodeMapRange', lit, -.45, .55, 0.0, 1.0, interpolation_type='SMOOTHSTEP').outputs[0]
            shade = math_('MULTIPLY', shade, node('ShaderNodeMapRange', ao.outputs['AO'], .25, .85, .45, 1.0).outputs[0])
            rim = node('ShaderNodeMapRange', node('ShaderNodeLayerWeight', .5).outputs['Facing'], .72, 1.0, 1.0, .72).outputs[0]
            shade = math_('MULTIPLY', shade, rim)
            dark = tuple(v * k for v, k in zip(rgb, (.44, .41, .5)))         # about .7 as sRGB, a touch cooler
            mix = node('ShaderNodeMixRGB', shade, (*dark, 1), (*rgb, 1))
            shine = node('ShaderNodeMapRange', lit, .86, 1.0, 0.0, .16 if key in ('steel', 'gem', 'bone', 'gold') else .07).outputs[0]
            colour = node('ShaderNodeMixRGB', shine, mix.outputs[0], (1, 1, 1, 1)).outputs[0]
        out = node('ShaderNodeEmission', colour).outputs[0]
        if key in CLEAR:
            out = node('ShaderNodeMixShader', CLEAR[key], node('ShaderNodeBsdfTransparent').outputs[0], out).outputs[0]
        node('ShaderNodeOutputMaterial', out)
        self.m[key] = mat
        return mat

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

    def leg(self, hip, knee, foot, w, thigh='leg', shin=None, bow=.12):
        """A spider's leg in two clean pieces: a thigh that widens to the knee, and a long lance whose top stands proud of it."""
        hip, knee, foot = Vector(hip), Vector(knee), Vector(foot)
        out = V(foot.x - hip.x, foot.y - hip.y, 0).normalized()
        self.loft([hip, hip.lerp(knee, .5) + V(0, 0, w * .35), knee], [w * .42, w * .5, w * .85], [w * .42, w * .5, w * .8], thigh, ROUND, n=20)
        d = (foot - knee).normalized()
        self.loft([knee - d * w * 1.9 - out * w * .5, knee, knee.lerp(foot, .45) + out * bow * (foot - knee).length, foot],
                  [.01, w * .72, w * 1.0, w * 1.02, w * .86, w * .62, w * .36, .01], [.01, w * .78, w * 1.08, w * 1.02, w * .82, w * .58, w * .33, .01],
                  shin or bands('dark', .13, 'leg', .6, 'dark'), RIDGE, up=out + V(0, 0, .3), n=60)

    def bolt(self, points, r, key, jag=.24, n=6):
        """A jagged line of lightning."""
        p = spline(points, n)
        q = [v if i in (0, n) else v + V(0, 0, jag * (1 if i % 2 else -1)) for i, v in enumerate(p)]
        for a, b in zip(q, q[1:]):
            self.loft([a, b], r, r, key, GEM, up=(.2, .5, .8), n=1)
            self.ball(a, r * .8, key, n=12)


def gaze(shape, pupil=None, size=.08, glint=None, line=.035, iris='eye', other=None):
    """Paint for a head ball: a flat eye on each side. shape: its outline (distance from the middle, height) on the unit
    ball seen from the front. other(x, y, z) paints the rest of the head."""
    def paint(x, y, z):
        if y < 0:
            p, q = abs(x), z
            inside, near = False, 9
            for (a, b), (c, d) in zip(shape, shape[1:] + shape[:1]):
                if (b > q) != (d > q) and p < (c - a) * (q - b) / (d - b) + a:
                    inside = not inside
                k = max(0, min(1, ((p - a) * (c - a) + (q - b) * (d - b)) / ((c - a) ** 2 + (d - b) ** 2)))
                near = min(near, math.hypot(p - a - k * (c - a), q - b - k * (d - b)))
            if inside:
                if glint and math.hypot(p - glint[0], q - glint[1]) < size * .5:
                    return 'white'
                if pupil and math.hypot((p - pupil[0]) * 1.5, q - pupil[1]) < size:
                    return 'pupil'
                return iris
            if near < line:
                return 'black'
        return other(x, y, z) if other else None
    return paint


def tooth(j, sides=216, teeth=9):
    """A zigzag round a SMOOTH section, -1 to 1."""
    return abs((j / sides * teeth * 2) % 2 - 1) * 2 - 1


# ------------------------------------------------------------------ the models
ANGRY = [(.13, -.02), (.3, .08), (.72, .42), (.74, .2), (.6, .02), (.36, -.1)]


def arbaloom(m):
    """The spider is the siege engine: two legs grown into a great recurve bow, silk for its string, and a bolt as long as
    the spider lying over its back, drawn and aimed."""
    def back(t, j):
        a = abs((j / 216 - .25 + .5) % 1 - .5) * 2                         # 0 along the top, 1 below
        if a < .5 and (abs((t * 5.2) % 1 - .5) < .3 * (1 - a / .5)) and .1 < t < .86:
            return 'spot'
        return 'spot' if t > .86 else 'ab'
    m.loft([(0, .5, 3.0), (0, 1.7, 3.15), (0, 3.4, 2.9), (0, 5.6, 3.7)], [.4, 1.15, 1.55, 1.5, 1.1, .6, .01], [.4, 1.05, 1.4, 1.35, 1.0, .55, .01], back, SMOOTH, n=260)
    m.loft([(0, 1.0, 3.0), (0, 0, 3.15), (0, -1.1, 2.9)], [.5, .95, .8, .5], [.45, .8, .7, .45], 'leg', RIDGE)
    # head
    m.place = Matrix.Translation((0, -1.1, 2.75)) @ Matrix.Rotation(math.radians(20), 4, 'Z') @ Matrix.Scale(1.42, 4) @ Matrix.Translation((0, 1.1, -2.35))
    wedge = lambda x, y, z: (x * (1 - .38 * max(-y, 0) ** 2), y * 1.05, z * (1 - .3 * max(-y, 0)) - .16 * max(-y, 0))
    m.ball((0, -1.55, 2.2), (.9, 1.0, .72), 'leg', (4, 0, 0), gaze(ANGRY, (.42, .08), .1, (.36, .1)), wedge, n=560)
    m.loft([(0, -.5, 2.75), (0, -1.3, 2.93), (0, -2.1, 2.62), (0, -2.75, 2.12)], [.5, .74, .46, .01], [.2, .24, .2, .01], 'dark', RIDGE)
    m.both(lambda: m.loft([(.4, -1.2, 2.75), (.95, -.75, 3.15), (1.35, .35, 3.85)], [.26, .28, .01], [.2, .2, .01], 'dark', RIDGE))
    m.both(lambda: m.loft([(.25, -2.0, 1.85), (.55, -2.7, 1.7), (.16, -3.2, 1.15)], [.2, .23, .01], [.2, .2, .01], bands('dark', .5, 'bone'), RIDGE, up=(1, 0, 0)))
    m.place = Matrix()
    shin = bands('dark', .13, 'leg', .56, 'ab', .64, 'dark')
    m.both(lambda: m.leg((.55, -.6, 2.95), (2.5, -1.9, 4.0), (3.7, -3.6, 0), .4, shin=shin))
    m.both(lambda: m.leg((.7, .05, 3.0), (3.2, .35, 4.2), (5.0, .5, 0), .4, shin=shin))
    m.both(lambda: m.leg((.55, .6, 3.0), (2.6, 2.5, 4.1), (4.0, 4.4, 0), .4, shin=shin))
    # the ballista, built level with its pivot at the origin, then raised to aim over the head
    m.loft([(0, .5, 3.0), (0, .1, 4.4), (0, -.4, 6.1)], [.85, .5, .7], [.85, .5, .7], 'dark', RIDGE, up=(0, 1, 0))
    m.place = Matrix.Translation((0, -.3, 6.4)) @ Matrix.Rotation(math.radians(-14), 4, 'X')
    limb = [(.1, -.9, -.35), (1.9, -1.75, -.5), (3.7, -1.7, .4), (4.8, -.9, 2.1), (4.6, .3, 4.5)]
    nock = V(0, 4.0, .8)
    curve = spline(limb, 60)
    m.both(lambda: m.loft(limb, [.75, .84, .9, .86, .7, .46, .01], [.6, .68, .72, .66, .5, .32, .01], bands('leg', .5, 'ab', .56, 'dark'), RIDGE, up=(0, -1, .55), n=70))
    for t, size, key in ((.6, 1.3, 'dark'),):                             # a sweeping blade on each arm
        a, d = curve[int(t * 60)], (curve[int(t * 60) + 3] - curve[int(t * 60)]).normalized()
        o = V(.8, -.45, -.6)
        o = (o - d * o.dot(d)).normalized()
        m.both(lambda: m.loft([a + o * .2 - d * .3, a + o * 1.0 * size + d * .3 * size, a + o * 1.35 * size + d * 1.9 * size], [.62 * size, .46 * size, .01], [.16, .13, .01], key, BLADE, up=(0, 1, .4), n=24))
    m.both(lambda: m.tube([curve[57], nock], .085, 'silk', 2))
    m.loft([(0, 3.2, .3), (0, .8, .1), (0, -1.0, -.1), (0, -2.6, .1)], [.26, .4, .66, .3], [.24, .34, .5, .2], 'dark', RIDGE)
    tail, neck, point = nock, V(0, -2.5, .8), V(0, -7.0, .8)
    m.loft([tail, neck], .3, .3, bands('silk', .3, 'gem', .36, 'silk', .62, 'gem', .68, 'silk'), ROUND, n=60)
    m.loft([neck + V(0, .1, 0), neck.lerp(point, .2), neck.lerp(point, .5), point], [.35, 1.25, .92, .01], [.3, 1.05, .75, .01], lambda t, j: 'gem' if j in (0, 1) else 'spot', GEM, n=40)
    for a in (0, 180):
        o = V(math.cos(math.radians(a)), 0, 0)
        m.loft([neck.lerp(point, .24) + o * .7, neck.lerp(point, .05) + o * 1.45, neck + o * 1.55 + V(0, 1.7, 0)], [.5, .4, .01], [.14, .12, .01], 'gem', BLADE, up=(0, 0, -o.x), n=18)
    for a in (90, 210, 330):
        o = V(math.cos(math.radians(a)), 0, math.sin(math.radians(a)))
        m.loft([tail + o * .15 + V(0, -1.9, 0), tail + o * .95 + V(0, -.7, 0), tail + o * 1.5 + V(0, 1.2, 0)], [.5, .55, .01], [.08, .07, .01], 'ab', BLADE, up=(o.z, 0, -o.x), n=18)
    m.place = Matrix()


def slingloom(m):
    """Reared up like a living slingshot: colossal forked forelegs, a ball of lightning drawn between them, and a mane of
    thunderbolts."""
    def stripes(t, j):
        k = t + .022 * tooth(j)
        return 'dark' if any(a < k < b for a, b in ((.2, .31), (.42, .54), (.65, .76), (.87, 2))) else 'ab'
    m.loft([(0, .6, 2.9), (0, 1.8, 2.35), (0, 3.4, 2.2), (0, 5.3, 3.1)], [.4, 1.2, 1.55, 1.45, 1.05, .55, .01], [.4, 1.1, 1.4, 1.35, .95, .5, .01], stripes, SMOOTH, n=300)
    shape = [(-.4, 0), (-.62, 1.5), (-.16, 1.32), (-.44, 2.7), (-.1, 2.5), (.22, 4.6), (.42, 2.05), (.08, 2.2), (.56, .9), (.2, 1.04), (.4, 0)]
    for turn, size, y, z, lean in ((0, 1.45, 1.5, 3.2, 22), (34, 1.45, 1.4, 3.0, 24), (68, 1.25, 1.5, 2.7, 28), (20, .85, 2.9, 2.9, 55), (58, .8, 2.9, 2.6, 55)):
        def one():
            M = Matrix.Translation((0, y, z)) @ Matrix.Rotation(math.radians(turn), 4, 'Y') @ Matrix.Rotation(math.radians(-lean), 4, 'X') @ Matrix.Translation((0, 0, .35)) @ Matrix.Diagonal((size, size, size, 1))
            m.slab(shape, .1, 'spark', M, .12, 0)
        m.both(one) if turn else one()
    m.loft([(0, 1.0, 2.75), (0, .2, 3.1), (0, -.4, 4.2)], [.5, .95, .55], [.5, .85, .5], 'leg', RIDGE, up=(0, -1, .3))
    m.loft([(0, -.3, 2.5), (0, -.85, 3.2), (0, -.85, 4.1)], [.12, .55, .3], [.1, .24, .14], 'dark', RIDGE, up=(0, -1, .2))      # breastplate
    # head: a mask, a crest and swept ears
    m.place = Matrix.Translation((0, -.75, 4.45)) @ Matrix.Scale(1.36, 4) @ Matrix.Translation((0, .75, -3.75))
    wedge = lambda x, y, z: (x * (1 - .38 * max(-y, 0) ** 2), y * 1.05, z * (1 - .26 * max(-y, 0)) - .16 * max(-y, 0))
    mask = lambda x, y, z: 'dark' if y < .25 and -.26 + .3 * abs(x) < z < .5 + .2 * abs(x) else None
    m.ball((0, -1.0, 3.8), (.88, .98, .7), 'leg', (6, 0, 0), gaze(ANGRY, None, .1, (.4, .1), other=mask), wedge, n=560)
    m.loft([(0, -.2, 4.6), (0, -1.0, 4.55), (0, -1.8, 4.1), (0, -2.3, 3.65)], [.02, .34, .26, .01], [.3, .22, .16, .01], 'spark', RIDGE)
    m.both(lambda: m.loft([(.42, -.85, 4.2), (.85, -.6, 4.75), (.95, .0, 5.45)], [.26, .28, .01], [.16, .15, .01], 'dark', RIDGE, up=(1, 0, 0)))
    m.both(lambda: m.loft([(.24, -1.7, 3.45), (.46, -2.15, 3.2), (.14, -2.45, 2.65)], [.18, .18, .01], [.17, .16, .01], bands('dark', .5, 'bone'), RIDGE, up=(1, 0, 0)))
    m.place = Matrix.Translation((0, 0, .75))
    # slingshot arms
    m.both(lambda: m.loft([(.45, -.1, 3.0), (1.4, -.35, 2.75), (2.2, -.65, 2.95)], [.34, .4, .6], [.34, .4, .6], 'leg', ROUND, n=20))
    arm = [(1.75, -.5, 2.2), (2.75, -.85, 3.2), (3.15, -1.0, 4.8), (2.65, -1.1, 6.5), (1.65, -1.15, 7.8)]
    m.both(lambda: m.loft(arm, [.01, .5, .72, .78, .74, .6, .38, .01], [.01, .5, .7, .72, .66, .5, .3, .01], bands('dark', .1, 'leg', .54, 'dark'), RIDGE, up=(1, 0, .2), n=70))
    m.both(lambda: m.loft([(3.05, -1.0, 5.0), (4.0, -.95, 5.9), (4.05, -.9, 7.6)], [.5, .44, .01], [.38, .3, .01], 'spark', RIDGE, up=(1, 0, 0)))      # the fork
    q = spline(arm, 120)
    for t in (.33, .42, .51):                                             # coils
        a, b = q[int(t * 120) - 2], q[int(t * 120) + 3]
        m.both(lambda: m.loft([a, a.lerp(b, .5), b], [.78, .96, .78], [.74, .9, .74], 'coil', ROUND, up=(1, 0, .2), n=10))
    orb = V(0, -1.35, 6.5)                                                # the shot
    m.ball(orb, .68, 'core', n=60)
    m.ball(orb, .98, 'aura', n=60)
    m.both(lambda: m.bolt([(1.75, -1.15, 7.65), (1.1, -1.3, 7.2), (.45, -1.35, 6.8)], .13, 'glow'))
    m.both(lambda: m.bolt([(2.75, -1.1, 6.1), (1.6, -1.3, 6.0), (.45, -1.35, 6.3)], .13, 'glow'))
    m.place = Matrix()
    shin = bands('dark', .13, 'leg', .56, 'ab', .64, 'dark')
    m.both(lambda: m.leg((.55, .0, 2.9), (2.2, -1.3, 3.4), (3.2, -2.9, 0), .38, shin=shin))
    m.both(lambda: m.leg((.65, .5, 2.85), (3.0, .8, 3.6), (4.6, 1.0, 0), .38, shin=shin))
    m.both(lambda: m.leg((.55, .95, 2.8), (2.5, 2.7, 3.5), (3.8, 4.4, 0), .38, shin=shin))


def ogranet(m):
    """The net-casting ogre spider: two towering forelegs hold a great net open over its horned head, ready to throw; six
    long legs brace it, and its abdomen wears an ogre's face."""
    def face(t, j):
        a = abs((j / 216 - .25 + .5) % 1 - .5)                            # 0 along the top, .25 at the sides
        if .025 < a < .2 and .64 - 1.0 * a < t < .7 - .3 * a:
            return 'mark'                                                 # eyes, slanting down to the middle
        if a < .2 and .755 - .25 * a < t + .018 * tooth(j, teeth=11) < .85 - .6 * a:
            return 'mark'                                                 # a jagged grin
        return 'dark' if t > .9 or t < .07 else 'wood'
    m.loft([(0, 1.0, 2.9), (0, 2.2, 3.35), (0, 3.9, 3.7), (0, 5.9, 4.5)], [.4, 1.25, 1.65, 1.65, 1.3, .7, .01], [.4, 1.1, 1.45, 1.45, 1.15, .65, .01], face, SMOOTH, n=300)
    m.loft([(0, 1.3, 2.9), (0, .1, 3.05), (0, -1.1, 2.8)], [.5, 1.0, .85, .55], [.45, .82, .72, .5], 'leg', RIDGE)
    # head
    m.place = Matrix.Translation((0, -1.1, 2.7)) @ Matrix.Rotation(math.radians(8), 4, 'Z') @ Matrix.Scale(1.4, 4) @ Matrix.Translation((0, 1.1, -2.3))
    skull = lambda x, y, z: (x * (1 - .22 * max(-y, 0) ** 2 + .06 * max(-z, 0)), y, z * (1 - .16 * max(-y, 0)) - .06 * max(-y, 0))
    eye = [(.1, -.06), (.28, .06), (.74, .42), (.82, .16), (.68, -.12), (.4, -.2)]
    m.ball((0, -1.6, 2.2), (1.0, .95, .78), 'leg', (4, 0, 0), gaze(eye, (.46, .03), .13, (.4, .08)), skull, n=560)
    m.loft([(-1.05, -1.75, 3.0), (-.45, -2.42, 2.72), (0, -2.66, 2.42), (.45, -2.42, 2.72), (1.05, -1.75, 3.0)], [.05, .22, .26, .22, .05], [.08, .16, .16, .16, .08], 'dark', RIDGE, up=(0, -.4, 1), n=40)
    m.loft([(0, -.7, 2.95), (0, -1.4, 3.1), (0, -2.2, 2.85), (0, -2.65, 2.4)], [.5, .62, .4, .1], [.12, .16, .14, .05], 'dark', RIDGE)
    m.both(lambda: m.loft([(.5, -1.5, 2.9), (1.3, -1.45, 3.35), (1.85, -1.75, 4.3), (1.5, -2.35, 5.5)], [.34, .36, .27, .01], [.34, .36, .27, .01], bands('dark', .26, 'bone'), ROUND, n=70))
    m.both(lambda: m.loft([(.34, -2.15, 1.75), (.62, -2.72, 1.62), (.3, -3.05, .85)], [.24, .26, .01], [.24, .24, .01], bands('dark', .4, 'bone'), RIDGE, up=(1, 0, 0)))
    m.place = Matrix()
    # the forelegs and their net
    m.both(lambda: m.loft([(.7, -.6, 3.1), (1.9, -.55, 3.7), (3.1, -.6, 4.3)], [.32, .38, .62], [.32, .38, .62], 'leg', ROUND, n=20))
    fore = [(2.6, -.45, 3.5), (3.5, -.7, 4.7), (4.6, -1.0, 6.7), (4.2, -1.9, 9.4)]
    m.both(lambda: m.loft(fore, [.01, .5, .66, .66, .54, .34, .01], [.01, .5, .66, .62, .5, .3, .01], bands('dark', .12, 'leg', .56, 'bone', .62, 'dark'), RIDGE, up=(1, 0, 0), n=70))
    q = spline(fore, 60)

    def net(u, v):
        """u runs from one leg to the other, v from the lower edge to the upper."""
        p = q[13].lerp(q[13], 0) if v <= 0 else q[min(56, int(13 + 43 * v))]
        w = 2 * u - 1
        deep = 1 - w * w
        return V(p.x * w, p.y + 1.4 * deep * math.sin(math.pi * (.15 + .7 * v)), p.z - deep * (1.5 * v - .3))
    m.surface(net, 40, 24, 'film', .01)
    for i in range(9):
        m.tube([net(i / 8, t / 14) for t in range(15)], .06, 'silk', 28)
    for i in range(6):
        pts = [net((k + t / 4) / 8, max(0, i / 5 - .05 * math.sin(math.pi * t / 4))) for k in range(8) for t in range(4)]
        m.tube(pts + [net(1, i / 5)], .11 if i in (0, 5) else .06, 'silk', 96)
    shin = bands('dark', .13, 'leg', .56, 'bone', .62, 'dark')
    m.both(lambda: m.leg((.6, -.3, 2.95), (2.6, -1.8, 3.7), (3.9, -3.5, 0), .38, shin=shin))
    m.both(lambda: m.leg((.75, .3, 2.95), (3.3, .7, 4.0), (5.2, 1.1, 0), .38, shin=shin))
    m.both(lambda: m.leg((.6, .8, 2.95), (2.7, 2.9, 3.9), (4.2, 4.9, 0), .38, shin=shin))


def bastilid(m):
    """A fortress on legs: two gate-sized shields, a knight's helm between them, and a domed keep crowned with spires."""
    M = Matrix.Translation((0, 1.0, 3.0)) @ Matrix.Rotation(math.radians(9), 4, 'X')
    ribs = 8

    def dome(row):
        """One row of plates, flared at its lower edge so it overlaps the next."""
        def f(u, v):
            a, d = 2 * math.pi * u, math.radians((4 + 45 * row) + 48 * v)
            k = abs(((u * ribs + .5) % 1) - .5) * 2                       # 0 on a rib, 1 between ribs
            r = 2.5 * (1.05 - .09 * k) * (1 + .1 * v)
            return M @ V(r * math.sin(d) * math.sin(a), -r * math.sin(d) * math.cos(a), r * math.cos(d) * 1.05)
        return f
    for row in range(2):
        m.surface(dome(row), 160, 36, lambda u, v: 'gold' if v > .87 else 'plate', .06, crease=24)
    m.ball((0, .95, 2.6), (2.35, 2.45, .9), 'dark')
    for i in range(ribs):                                                 # spires on the ribs
        a = 2 * math.pi * i / ribs
        if i in (0,):
            continue
        d = math.radians(58)
        o = M.to_3x3() @ V(math.sin(d) * math.sin(a), -math.sin(d) * math.cos(a), math.cos(d))
        p, u = M @ V(0, 0, 0) + o * 2.55, (o + V(0, .1, .6)).normalized()
        size = 2.4 if i % 2 else 1.7
        m.loft([p - o * .2, p + o * .35 + u * .4 * size, p + u * 1.15 * size + o * .35], [.44, .32, .01], [.44, .32, .01], 'steel', RIDGE, up=(.1, .2, 1), n=18)
    # the keep: a crowned tower
    top, up = M @ V(0, 0, 2.5), M.to_3x3() @ V(0, 0, 1)
    hexa = [(math.cos(math.pi * i / 4 + .39), math.sin(math.pi * i / 4 + .39)) for i in range(8)]
    m.loft([top - up * .2, top + up * .5, top + up * 1.1], [1.0, .7, .95], [1.0, .7, .95], 'steel', hexa, up=(0, 1, 0), n=20)
    m.loft([top + up * 1.05, top + up * 1.25], 1.04, 1.04, 'gold', hexa, up=(0, 1, 0), n=2)
    for i in range(6):
        a = math.pi * i / 3 + .52
        o = V(math.cos(a), math.sin(a), 0)
        p = top + up * 1.15 + o * .8
        m.loft([p, p + up * .7 + o * .16, p + up * 1.5 + o * .3], [.4, .33, .01], [.2, .17, .01], 'steel', RIDGE, up=o, n=14)
    m.loft([top + up * .9, top + up * 1.7, top + up * 3.3], [.4, .36, .01], [.4, .36, .01], 'gold', GEM, up=(0, 1, 0), n=14)
    # helm
    m.place = Matrix.Translation((0, -1.9, 2.45)) @ Matrix.Rotation(math.radians(6), 4, 'Z') @ Matrix.Scale(1.45, 4) @ Matrix.Translation((0, 1.4, -2.0))
    beak = lambda x, y, z: (x * (1 - .45 * max(-y, 0) ** 2), y * (1 + .3 * max(-y, 0) ** 2 * (1 - abs(x))), z * (1 - .2 * max(-y, 0)) - .15 * max(-y, 0) ** 2)
    slit = lambda x, y, z: 'black' if y < .1 and -.24 + .28 * abs(x) < z < .28 + .4 * abs(x) else None
    m.ball((0, -1.9, 2.0), (.95, 1.0, .85), 'steel', (4, 0, 0), gaze([(.14, -.06), (.72, .42), (.74, .14), (.42, -.08)], None, .08, None, .02, other=slit), beak, n=560)
    m.loft([(0, -.9, 2.95), (0, -1.9, 3.05), (0, -2.75, 2.55), (0, -3.35, 1.9)], [.12, .24, .17, .01], [.3, .36, .2, .01], 'gold', RIDGE)
    m.both(lambda: m.loft([(.65, -1.7, 2.5), (1.3, -1.55, 2.9), (1.55, -1.7, 3.95)], [.28, .27, .01], [.28, .27, .01], 'gold', RIDGE))
    m.both(lambda: m.loft([(.9, -1.5, 1.9), (.95, -2.1, 1.5), (.5, -2.9, .85)], [.1, .13, .01], [.44, .44, .01], 'dark', RIDGE, up=(0, -.4, 1), n=16))
    m.place = Matrix()
    # legs
    shin = bands('dark', .13, 'steel', .6, 'gold', .66, 'dark')
    m.both(lambda: m.leg((1.4, .2, 2.7), (3.5, -.3, 3.7), (5.0, -.8, 0), .56, 'dark', shin, .08))
    m.both(lambda: m.leg((1.4, 1.2, 2.7), (3.5, 1.9, 3.7), (5.0, 2.6, 0), .56, 'dark', shin, .08))
    m.both(lambda: m.leg((1.0, 2.0, 2.7), (2.4, 3.6, 3.6), (3.4, 5.2, 0), .56, 'dark', shin, .08))
    m.both(lambda: m.loft([(1.2, -.6, 2.7), (2.4, -1.4, 3.2), (3.2, -2.7, 2.8)], [.36, .42, .5], [.36, .42, .5], 'dark', ROUND, n=20))
    # gate shields: keeled, hung from the first pair of legs
    S = Matrix.Translation((3.35, -3.0, 2.6)) @ Matrix.Rotation(math.radians(16), 4, 'Z') @ Matrix.Rotation(math.radians(-6), 4, 'X') @ Matrix.Rotation(math.radians(9), 4, 'Y') @ Matrix.Scale(1.32, 4)
    outline = [(-1.2, 1.25), (-.62, 1.0), (0, 1.75), (.62, 1.0), (1.2, 1.25), (1.12, -.3), (.62, -1.35), (0, -2.2), (-.62, -1.35), (-1.12, -.3)]

    def plate(grow, out, thick, key):
        """The outline folded along its middle."""
        n = len(outline)
        pts = [(x * grow, z * grow - .05 * (1 - grow)) for x, z in outline]
        fold = lambda x: -.62 * (1 - abs(x) / 1.25)
        verts = [S @ V(x, fold(x) - out, z) for x, z in pts] + [S @ V(x, fold(x) - out + thick, z) for x, z in pts]
        faces = [(2, 3, 4, 5, 6, 7), (2, 7, 8, 9, 0, 1), tuple(n + i for i in (2, 3, 4, 5, 6, 7)), tuple(n + i for i in (2, 7, 8, 9, 0, 1))]
        faces += [(i, (i + 1) % n, (i + 1) % n + n, i + n) for i in range(n)]
        m.both(lambda: m.mesh(verts, faces, key, 10))
    plate(1, 0, .22, 'steel')
    plate(.86, .1, .12, 'gold')
    plate(.76, .17, .1, 'plate')
    at = lambda x, z, o=.2: S @ V(x, -.62 * (1 - abs(x) / 1.25) - o, z)
    for x, z in ((0, 1.1), (0, -1.45), (.78, .55), (-.78, .55), (.6, -.6), (-.6, -.6)):                     # a gold web, its knot the gem
        m.both(lambda: m.loft([at(0, 0), at(x * .5, z * .5), at(x, z)], [.15, .1, .02], [.09, .07, .02], 'gold', GEM, up=(0, 1, .1), n=12))
    m.both(lambda: m.loft([at(0, 0, .15), at(0, 0, .32), at(0, 0, .6)], [.42, .36, .02], [.55, .46, .02], 'gem', GEM, up=(0, 0, 1), n=8))


# look: (model, normal colours, shiny colours, front camera turn, front height, back turn, back height) - angles in degrees
LOOKS = {
    'arbaloom-mega': (arbaloom, dict(ab='#B4DC4A', spot='#2E8048', leg='#F39A35', dark='#4E3A44', bone='#F3EEE0', eye='#FFE838', pupil='#2A1A20', silk='#F6F8F2', gem='#58D06C'),
                      dict(ab='#9A62DC', spot='#5A349E', leg='#E8483C', dark='#3E3040', bone='#F3EEE0', eye='#FFE838', pupil='#2A1A20', silk='#FFF4D2', gem='#FFCB45'), -50, 10, 36, 18),
    'slingloom-mega': (slingloom, dict(ab='#FFCB2E', spark='#FFE04A', leg='#F5822F', dark='#3C3946', bone='#F3EEE0', coil='#3BB4EE', eye='#6FE6FF', pupil='#112233', glow='#8DEBFF', core='#EEFCFF', aura='#7FDDFF'),
                       dict(ab='#38DDBE', spark='#6CF2DA', leg='#38C070', dark='#3C3946', bone='#F3EEE0', coil='#A06CF2', eye='#DDA0FF', pupil='#112233', glow='#DDAEFF', core='#FAF0FF', aura='#C792FF'), -30, 8, 32, 14),
    'ogranet-mega': (ogranet, dict(wood='#A2643A', mark='#F0DDB4', leg='#E8573C', dark='#433A46', bone='#F6EFDC', eye='#FFD43A', pupil='#2A1A20', silk='#FAFCFF', film='#E6F0FA'),
                     dict(wood='#36885A', mark='#D8F0C8', leg='#5CCB54', dark='#3E3A48', bone='#F6EFDC', eye='#C986FF', pupil='#2A1A20', silk='#FAFCFF', film='#E6F0FA'), -32, 10, 32, 20),
    'bastilid-mega': (bastilid, dict(plate='#4585A6', steel='#C3D0DA', gold='#F6C445', dark='#454F5C', eye='#FF5A36', gem='#FF6A40', pupil='#111111'),
                      dict(plate='#7D69BE', steel='#CFC8E2', gold='#F6C445', dark='#484356', eye='#48CCFF', gem='#48CCFF', pupil='#111111'), -20, 12, 28, 18),
}


# ------------------------------------------------------------------ rendering
def render(look, shiny, views, out, size, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    build, normal, other, *angles = LOOKS[look]
    build(Model(other if shiny else normal))
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = False
    sc.cycles.max_bounces = 1
    sc.cycles.transparent_max_bounces = 12
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = size
    sc.view_settings.view_transform = 'Standard'
    cam = bpy.data.objects.new('c', bpy.data.cameras.new('c'))
    cam.data.type = 'ORTHO'
    sc.collection.objects.link(cam)
    sc.camera = cam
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
