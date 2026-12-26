"""HOME art for the Silkweave Mega Evolutions, drawn as vectors with Arbaloom's kit (arbaloom_home.py). Each one blows up
the feature its base form is built around: Arbaloom's ballista, Slingloom's slingshot, Ogranet's net and Bastilid's gate.

    python -B scripts/silkweave/megas_home.py <out dir>      writes <look>_{front,back}{,_shiny}.svg

Render each SVG at 1024x1080 on a transparent background (any browser), then wai_export.fit() makes the 192x192 PNG for
sprites/home, home-back, home-shiny and home-back-shiny.
"""
import math
import sys
from pathlib import Path

from arbaloom_home import CX, Art, NORMAL, SHINY
from backs_home import blob, diamond, tone

VIEW = '-200 -120 1424 1502'
SILK = '#F4FAF0'
W = 10


def flip(q):
    return (2 * CX - q[0], q[1])


class Mega(Art):
    def __init__(self, c, palette=NORMAL):
        super().__init__(dict(palette, line=c.get('line', palette['line']), silk=c.get('silk', palette['silk']), silkd=c.get('silkd', palette['silkd'])))
        self.c = c

    def svg(self):
        return super().svg().replace('viewBox="0 0 1024 1080"', f'viewBox="{VIEW}"')

    # ---- parts
    def solid(self, path, colour, sh=(16, 16), hl=None, extra='', w=W, soft=''):
        self.shape(path, colour, tone(colour, -.28), tone(colour, .35), sh, hl, w, extra, soft)

    def limb(self, pts, ws, colours, both=True, far=False):
        """A leg on both sides: one colour per segment, last one ending in a point."""
        for m in ((False, True) if both else (False,)):
            q = [flip(p) if m else p for p in pts]
            for i in range(len(q) - 1):
                base = tone(colours[i], -.24) if far else colours[i]
                last = i == len(q) - 2
                self.seg(q[i], q[i + 1], ws[i] * .82, ws[i], 4 if last else ws[i + 1] * .8, base, tone(base, -.3), tone(base, .35), W)

    def lash(self, a, b, r, n=4, w=13):
        """Silk wound round a limb between a and b."""
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        nx, ny = -(b[1] - a[1]) / L, (b[0] - a[0]) / L
        for i in range(n):
            t = i / max(1, n - 1)
            x, y = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t
            self.silk((x - nx * r, y - ny * r), (x + nx * r, y + ny * r), w)

    def ball(self, cx, cy, rx, ry, colour, marks='', w=W):
        """A round body, lit from the top left."""
        path = f'M{cx - rx},{cy} A{rx},{ry} 0 1 1 {cx + rx},{cy} A{rx},{ry} 0 1 1 {cx - rx},{cy}Z'
        self.n += 1
        g = f'g{self.n}'
        dark = tone(colour, -.55)
        self.d.append(f'<radialGradient id="{g}" gradientUnits="userSpaceOnUse" cx="{cx - rx * .35}" cy="{cy - ry * .42}" r="{ry * 1.6}"><stop offset=".45" stop-color="{dark}" stop-opacity="0"/><stop offset="1" stop-color="{dark}" stop-opacity=".8"/></radialGradient>')
        shine = blob(cx - rx * .42, cy - ry * .56, rx * .26, ry * .15, '#ffffff', -34, 'opacity=".34"') + blob(cx - rx * .5, cy - ry * .62, rx * .1, ry * .055, '#ffffff', -36, 'opacity=".9"')
        self.solid(path, colour, (rx * .14, ry * .12), None, marks, w, f'<rect x="-400" y="-300" width="1900" height="1900" fill="url(#{g})"/>' + shine)

    def eye(self, x, y, r, iris, ring='#ffffff'):
        ln = self.p['line']
        self.add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{ring}" stroke="{ln}" stroke-width="{W}"/><circle cx="{x}" cy="{y}" r="{r * .78}" fill="{tone(iris, -.35)}"/>'
                 f'<circle cx="{x}" cy="{y + r * .1}" r="{r * .66}" fill="{iris}"/><circle cx="{x}" cy="{y}" r="{r * .36}" fill="#1b1414"/>'
                 f'<circle cx="{x - r * .3}" cy="{y - r * .32}" r="{r * .2}" fill="#fff"/><circle cx="{x + r * .26}" cy="{y + r * .32}" r="{r * .1}" fill="#fff" opacity=".8"/>')

    def bolt_of_light(self, pts, w=16):
        d = 'M' + ' L'.join(f'{x},{y}' for x, y in pts)
        c = self.c['spark']
        self.add(f'<path d="{d}" fill="none" stroke="{tone(c, -.4)}" stroke-width="{w + 10}" stroke-linejoin="round" stroke-linecap="round"/><path d="{d}" fill="none" stroke="{c}" stroke-width="{w}" stroke-linejoin="round" stroke-linecap="round"/>'
                 f'<path d="{d}" fill="none" stroke="#fff" stroke-width="{w * .35}" stroke-linejoin="round" stroke-linecap="round"/>')


# ------------------------------------------------------------------ Mega Arbaloom: the loaded ballista
ARB = [dict(ab='#C4D866', spot='#425B37', leg='#DB9A42', tip='#3B2A22', eye='#FFE36B', head='#C4D866'),
       dict(ab='#7A48B8', spot='#2C1450', leg='#E2502E', tip='#33181F', eye='#FFF0A0', head='#9A62DC')]


def arb_frame(a, y):
    """Trestle legs: four thick braces spread like a siege engine's carriage."""
    c = a.c
    a.limb([(420, y), (190, y - 110), (74, y + 170), (6, y + 430)], [40, 42, 34], [c['leg'], c['leg'], c['tip']], far=True)
    a.limb([(440, y + 40), (300, y + 20), (226, y + 250), (180, y + 480)], [42, 44, 36], [c['leg'], c['leg'], c['tip']])


BOW = [(420, 0), (268, -78), (92, -128), (-66, -250), (-104, -420)]


def arb_bow(a, y):
    """The first pair of legs is the ballista's bow; twisted silk at the shoulders drives it."""
    c = a.c
    pts = [(x, y + k) for x, k in BOW]
    a.limb(pts, [50, 54, 46, 32], [c['leg'], c['leg'], c['leg'], c['tip']])
    for m in (lambda q: q, flip):
        a.lash(m((196, y - 99)), m((142, y - 113)), 48, 4)
        a.lash(m((-24, y - 218)), m((-44, y - 234)), 34, 2)
    return pts[-1]


def arb_springs(a, y):
    """Torsion springs: upright silk skeins held in chitin caps."""
    c = a.c
    for m in (-1, 1):
        x = CX + m * 176
        a.solid(f'M{x - 44},{y - 92} H{x + 44} V{y + 92} H{x - 44}Z', a.p['silk'], (14, 0), None,
                ''.join(f'<path d="M{x - 60},{y - 120 + k * 34} L{x + 60},{y - 74 + k * 34}" stroke="{a.p["silkd"]}" stroke-width="8"/>' for k in range(8)))
        for e in (-1, 1):
            yy = y + e * 98
            a.solid(f'M{x - 62},{yy - 24} H{x + 62} L{x + 54},{yy + 24} H{x - 54}Z', c['tip'], (6, 8), w=9)


def arb_bolt(a, top, nock):
    """The bolt: a silk-wrapped shaft with the old lure sharpened into its head."""
    c = a.c
    s = 27
    a.solid(f'M{CX - s},{top + 150} H{CX + s} V{nock} H{CX - s}Z', a.p['silk'], (12, 0), None,
            ''.join(f'<path d="M{CX - 50},{y} L{CX + 50},{y - 34}" stroke="{a.p["silkd"]}" stroke-width="8"/>' for y in range(int(top + 170), int(nock + 30), 46)))
    a.solid(f'M{CX},{top} L{CX + 100},{top + 196} L{CX + 34},{top + 168} L{CX},{top + 214} L{CX - 34},{top + 168} L{CX - 100},{top + 196}Z', c['spot'], (12, 6), None,
            f'<path d="M{CX},{top} V{top + 230}" stroke="{c["ab"]}" stroke-width="14"/><path d="M{CX},{top + 4} L{CX - 100},{top + 200}" stroke="{c["ab"]}" stroke-width="26"/>')


def arb_string(a, tip, nock):
    for m in (tip, flip(tip)):
        a.silk((m[0] + (12 if m[0] < CX else -12), m[1] + 40), (CX, nock), 15)


def arb_vanes(a, y):
    for m in (-1, 1):
        a.solid(f'M{CX + m * 20},{y - 70} L{CX + m * 84},{y - 10} L{CX + m * 84},{y + 74} L{CX + m * 20},{y + 30}Z', a.c['ab'], (8, 8), w=9)


def arb_spots(cx, cy, c):
    return ''.join(blob(cx + m * 178, cy + k, 36, 50, c['spot'], m * -10) for m in (-1, 1) for k in (-60, 80))


def arbaloom_front(c, p):
    a = Mega(c, p)
    arb_frame(a, 700)
    a.ball(CX, 390, 226, 268, c['ab'], arb_spots(CX, 390, c))
    arb_bolt(a, -90, 640)
    tip = arb_bow(a, 650)
    arb_springs(a, 610)
    nock = 1000
    arb_string(a, tip, nock)
    a.limb([(436, 770), (322, 770), (356, 900), (486, 984)], [34, 34, 26], [c['leg'], c['leg'], c['tip']])   # drawing the string
    arb_vanes(a, nock - 26)
    a.solid(f'M{CX - 24},850 H{CX + 24} V{nock + 26} H{CX - 24}Z', a.p['silk'], (10, 0), w=9)
    # head: a wedge-shaped helm with a sight ridge
    for m in (-1, 1):
        a.solid(f'M{CX + m * 58},806 C{CX + m * 74},866 {CX + m * 54},910 {CX + m * 14},932 C{CX + m * 28},886 {CX + m * 16},856 {CX + m * 8},820Z', c['tip'], (6, 6), w=9)
    ex = f'<path d="M{CX - 190},700 L{CX},790 L{CX + 190},700 L{CX + 190},640 L{CX},734 L{CX - 190},640Z" fill="{tone(c["leg"], -.35)}" opacity=".6"/>'
    a.solid(f'M{CX},566 C{CX + 84},572 {CX + 146},612 {CX + 186},588 C{CX + 178},680 {CX + 136},784 {CX + 62},838 L{CX},860 L{CX - 62},838 C{CX - 136},784 {CX - 178},680 {CX - 186},588 C{CX - 146},612 {CX - 84},572 {CX},566Z', c['leg'], (18, 18), None, ex)
    a.solid(f'M{CX},548 L{CX + 30},640 L{CX},720 L{CX - 30},640Z', c['tip'], (8, 6), w=9)
    ln = a.p['line']
    for m in (-1, 1):
        a.add(f'<path d="M{CX + m * 26},776 Q{CX + m * 80},790 {CX + m * 146},706 Q{CX + m * 84},722 {CX + m * 26},748Z" fill="{c["eye"]}" stroke="{ln}" stroke-width="9" stroke-linejoin="round"/>'
              f'<ellipse cx="{CX + m * 76}" cy="753" rx="12" ry="18" fill="{ln}"/><path d="M{CX + m * 14},748 L{CX + m * 160},686" stroke="{ln}" stroke-width="19" stroke-linecap="round"/>')
        for x, y, r in ((56, 660, 12), (92, 654, 11), (126, 646, 10)):
            a.add(f'<circle cx="{CX + m * x}" cy="{y}" r="{r}" fill="{ln}"/><circle cx="{CX + m * x - 3}" cy="{y - 4}" r="4" fill="#fff"/>')
    return a.svg()


def arbaloom_back(c, p):
    a = Mega(c, p)
    tip = arb_bow(a, 440)
    a.solid(f'M{CX},270 C{CX + 90},270 {CX + 146},316 {CX + 150},400 L{CX + 110},500 L{CX - 110},500 L{CX - 150},400 C{CX - 146},316 {CX - 90},270 {CX},270Z', c['leg'], (16, 16))
    arb_springs(a, 420)
    arb_frame(a, 660)
    a.ball(CX, 690, 262, 300, c['ab'], arb_spots(CX, 690, c))
    nock = 1010
    arb_bolt(a, -90, nock)
    a.lash((CX, 560), (CX, 640), 46, 4)
    arb_string(a, tip, nock)
    arb_vanes(a, nock - 40)
    a.solid(f'M{CX - 44},{nock - 8} Q{CX},{nock - 26} {CX + 44},{nock - 8} L{CX + 20},{nock + 56} Q{CX},{nock + 68} {CX - 20},{nock + 56}Z', c['tip'], (6, 6), w=9)
    return a.svg()


# ------------------------------------------------------------------ Mega Slingloom: the living slingshot
SLI = [dict(ab='#FFC52E', mark='#3C3230', leg='#E8732C', tip='#3F3836', coil='#58D7F4', eye='#58D7F4', spark='#FFF07A', line='#2c1c14'),
       dict(ab='#2EEBBE', mark='#3C3230', leg='#3ED98A', tip='#3F3836', coil='#C58CFF', eye='#C58CFF', spark='#B8FFF0', line='#14282a')]


def sli_fork(a, y):
    """Front legs grown into the two prongs of a slingshot, ringed with coils."""
    c = a.c
    a.limb([(430, y), (232, y + 70), (92, y - 190), (18, y - 440), (-20, y - 650)], [44, 50, 46, 38], [c['leg'], c['leg'], c['leg'], c['tip']])
    for m in (lambda q: q, flip):
        for k in range(4):
            t = .22 + k * .17
            x, yy = 92 + (18 - 92) * t, y - 190 - 250 * t
            (x, yy) = m((x, yy))
            a.add(f'<ellipse cx="{x}" cy="{yy}" rx="62" ry="19" fill="{c["coil"]}" stroke="{a.p["line"]}" stroke-width="9" transform="rotate({16 if x > CX else -16} {x} {yy})"/>'
                  f'<ellipse cx="{x - 16}" cy="{yy - 5}" rx="22" ry="5" fill="#fff" opacity=".8"/>')


def sli_bands(a, y, to, dy):
    for m in (-1, 1):
        x0 = CX + m * 516
        x1 = CX + m * to
        n = 6
        pts = []
        for i in range(n + 1):
            t = i / n
            pts.append((round(x0 + (x1 - x0) * t), round(y - 560 + (dy - y + 560) * t + (0 if i in (0, n) else (26 if i % 2 else -26)))))
        a.bolt_of_light(pts, 18)


def sli_legs(a, y):
    c = a.c
    a.limb([(420, y), (206, y - 60), (96, y + 170), (20, y + 380)], [34, 36, 30], [c['leg'], c['leg'], c['tip']], far=True)
    a.limb([(430, y + 40), (270, y + 10), (190, y + 230), (130, y + 420)], [34, 36, 30], [c['leg'], c['leg'], c['tip']])
    a.limb([(450, y + 70), (356, y + 80), (318, y + 280), (290, y + 450)], [34, 36, 30], [c['leg'], c['leg'], c['tip']])


def sli_crest(a, cy, ry):
    """Lightning-bolt spines along the top of the abdomen."""
    c = a.c
    for x, h, lean in ((-150, 150, -70), (150, 150, 70), (0, 230, 0)):
        b = cy - ry + (52 if x else 24)
        X = CX + x
        s = -1 if x < 0 else 1
        a.solid(f'M{X - 56},{b} L{X - 34 + lean * .4},{b - h * .5} L{X - 62 + lean * .4},{b - h * .5} L{X + 20 * s + lean},{b - h} L{X + 22 + lean * .7},{b - h * .58} L{X + 50 + lean * .7},{b - h * .58} L{X + 56},{b}Z', c['spark'] if not x else c['ab'], (10, 8))


def sli_stripes(cy, rx, c):
    return ''.join(f'<path d="M{CX - rx - 40},{cy + k - 60} L{CX - 90},{cy + k + 20} L{CX - 40},{cy + k - 40} L{CX + 40},{cy + k + 40} L{CX + 90},{cy + k - 20} L{CX + rx + 40},{cy + k - 60}" stroke="{c["mark"]}" stroke-width="30" fill="none" stroke-linejoin="miter"/>' for k in (-110, 20, 150))


def slingloom_front(c, p):
    a = Mega(c)
    sli_legs(a, 740)
    sli_crest(a, 480, 230)
    a.ball(CX, 480, 220, 230, c['ab'], sli_stripes(430, 220, c))
    sli_fork(a, 760)
    sli_bands(a, 760, 176, 640)
    for m in (-1, 1):
        a.solid(f'M{CX + m * 60},880 C{CX + m * 76},944 {CX + m * 52},986 {CX + m * 18},1000 C{CX + m * 30},960 {CX + m * 16},926 {CX + m * 10},890Z', c['tip'], (6, 6), w=9)
    a.solid(f'M{CX},600 C{CX + 120},596 {CX + 200},664 {CX + 196},756 C{CX + 190},850 {CX + 100},916 {CX},920 C{CX - 100},916 {CX - 190},850 {CX - 196},756 C{CX - 200},664 {CX - 120},596 {CX},600Z', c['leg'], (18, 18), blob(CX - 70, 640, 56, 18, tone(c['leg'], .4), -14))
    a.solid(f'M{CX - 204},716 Q{CX},650 {CX + 204},716 L{CX + 196},826 Q{CX + 100},880 {CX},806 Q{CX - 100},880 {CX - 196},826Z', c['mark'], (8, 8))   # racing goggles
    for m in (-1, 1):
        a.eye(CX + m * 100, 766, 74, c['eye'])
        a.add(f'<path d="M{CX + m * 20},700 L{CX + m * 186},676" stroke="{a.p["line"]}" stroke-width="20" stroke-linecap="round"/>')
        a.solid(f'M{CX + m * 40},620 L{CX + m * 150},520 L{CX + m * 116},640Z', c['tip'], (6, 6), w=9)
    return a.svg()


def slingloom_back(c, p):
    a = Mega(c)
    sli_fork(a, 560)
    a.solid(f'M{CX},250 C{CX + 90},250 {CX + 140},300 {CX + 140},400 L{CX - 140},400 C{CX - 140},300 {CX - 90},250 {CX},250Z', c['leg'], (16, 14))
    sli_legs(a, 660)
    sli_crest(a, 650, 280)
    sli_bands(a, 560, 140, 500)
    a.ball(CX, 650, 256, 280, c['ab'], sli_stripes(620, 256, c))
    a.solid(f'M{CX - 40},916 Q{CX},900 {CX + 40},916 L{CX + 18},972 Q{CX},984 {CX - 18},972Z', c['tip'], (6, 6), w=9)
    return a.svg()


# ------------------------------------------------------------------ Mega Ogranet: the great net
OGR = [dict(ab='#A9672F', mark='#7D7068', leg='#E0603A', tip='#4A403E', eye='#FFB02E', line='#2c1a14'),
       dict(ab='#35A04A', mark='#7D7068', leg='#46D856', tip='#4A403E', eye='#C070FF', line='#14281a')]
NET = [(-110, 40), (1134, 40), (1010, 1010), (14, 1010)]


def ogr_net(a, corners, n=8):
    """A square casting net, its edges pulled in between the corners that the forelegs hold."""
    q = corners
    cx = sum(x for x, _ in q) / 4
    cy = sum(y for _, y in q) / 4

    def at(u, v):
        x = (1 - v) * ((1 - u) * q[0][0] + u * q[1][0]) + v * ((1 - u) * q[3][0] + u * q[2][0])
        y = (1 - v) * ((1 - u) * q[0][1] + u * q[1][1]) + v * ((1 - u) * q[3][1] + u * q[2][1])
        pull = .2 * max(math.sin(math.pi * u) * abs(2 * v - 1) ** 2, math.sin(math.pi * v) * abs(2 * u - 1) ** 2)
        return x + (cx - x) * pull, y + (cy - y) * pull

    def line(f):
        return 'M' + ' L'.join('%.0f,%.0f' % f(i / 24) for i in range(25))
    grid = [line(lambda t, k=k: at(k / n, t)) for k in range(n + 1)] + [line(lambda t, k=k: at(t, k / n)) for k in range(n + 1)]
    edge = [grid[0], grid[n], grid[n + 1], grid[-1]]
    a.add(f'<path d="{" ".join(grid)}" fill="none" stroke="{a.p["silkd"]}" stroke-width="19" stroke-linejoin="round"/>')
    a.add(f'<path d="{" ".join(edge)}" fill="none" stroke="{a.p["line"]}" stroke-width="32" stroke-linejoin="round" stroke-linecap="round"/>')
    a.add(f'<path d="{" ".join(grid)}" fill="none" stroke="{a.p["silk"]}" stroke-width="11" stroke-linejoin="round"/>')
    a.add(f'<path d="{" ".join(edge)}" fill="none" stroke="{a.p["silk"]}" stroke-width="20" stroke-linejoin="round" stroke-linecap="round"/>')


def ogr_arms(a, y):
    c = a.c
    a.limb([(440, y), (300, y - 170), (60, y - 270), (-120, 30)], [36, 38, 32], [c['leg'], c['leg'], c['tip']])
    a.limb([(440, y + 70), (250, y + 60), (120, y + 230), (0, 1024)], [36, 38, 32], [c['leg'], c['leg'], c['tip']])


def ogr_marks(cx, cy, c):
    return ''.join(diamond(cx + x, cy + y, 34, 34, c['mark'], r) for x, y, r in ((-120, -60, 20), (120, -60, -20), (0, -150, 0), (-90, 90, -14), (90, 90, 14), (0, 10, 0)))


def ogranet_front(c, p):
    a = Mega(c)
    ogr_net(a, NET)
    a.limb([(450, 700), (386, 840), (372, 990), (340, 1140)], [32, 34, 28], [c['leg'], c['leg'], c['tip']], far=True)
    a.ball(CX, 330, 176, 250, c['ab'], ogr_marks(CX, 300, c))
    ogr_arms(a, 620)
    a.limb([(462, 760), (440, 880), (452, 1010), (440, 1150)], [32, 34, 28], [c['leg'], c['leg'], c['tip']])
    for m in (-1, 1):   # horns and tusks
        a.solid(f'M{CX + m * 80},470 C{CX + m * 100},400 {CX + m * 160},340 {CX + m * 240},320 C{CX + m * 216},380 {CX + m * 210},440 {CX + m * 190},520Z', c['leg'], (10, 10))
        a.solid(f'M{CX + m * 96},800 C{CX + m * 130},880 {CX + m * 100},950 {CX + m * 30},980 C{CX + m * 54},920 {CX + m * 40},860 {CX + m * 20},820Z', c['tip'], (8, 8))
    a.solid(f'M{CX},450 C{CX + 160},444 {CX + 280},520 {CX + 276},640 C{CX + 268},770 {CX + 130},842 {CX},846 C{CX - 130},842 {CX - 268},770 {CX - 276},640 C{CX - 280},520 {CX - 160},444 {CX},450Z', c['leg'], (20, 20), blob(CX - 100, 484, 60, 16, tone(c['leg'], .4), -16))
    for m in (-1, 1):
        a.eye(CX + m * 134, 640, 128, c['eye'])
        a.add(f'<path d="M{CX + m * 16},556 L{CX + m * 250},500" stroke="{a.p["line"]}" stroke-width="26" stroke-linecap="round"/>')
        a.eye(CX + m * 38, 500, 20, c['eye'])
    return a.svg()


def ogranet_back(c, p):
    a = Mega(c)
    ogr_net(a, NET)
    ogr_arms(a, 480)
    for m in (-1, 1):
        a.solid(f'M{CX + m * 60},260 C{CX + m * 80},190 {CX + m * 130},130 {CX + m * 210},110 C{CX + m * 186},170 {CX + m * 180},230 {CX + m * 150},310Z', c['leg'], (10, 10))
    a.solid(f'M{CX},220 C{CX + 120},220 {CX + 190},290 {CX + 180},400 L{CX - 180},400 C{CX - 190},290 {CX - 120},220 {CX},220Z', c['leg'], (16, 14), blob(CX - 70, 260, 50, 16, tone(c['leg'], .4), -16))
    a.limb([(430, 720), (300, 760), (262, 960), (224, 1140)], [34, 36, 30], [c['leg'], c['leg'], c['tip']], far=True)
    a.limb([(450, 800), (390, 880), (384, 1020), (366, 1170)], [34, 36, 30], [c['leg'], c['leg'], c['tip']])
    a.ball(CX, 640, 230, 300, c['ab'], ogr_marks(CX, 640, c))
    a.solid(f'M{CX - 40},926 Q{CX},910 {CX + 40},926 L{CX + 18},982 Q{CX},994 {CX - 18},982Z', c['tip'], (6, 6), w=9)
    return a.svg()


# ------------------------------------------------------------------ Mega Bastilid: the walking gatehouse
BAS = [dict(ab='#5C7580', mark='#E8B94A', leg='#5C6266', tip='#8FAAB2', head='#4A4A4C', rim='#8C9CA2', eye='#FF7A2E', line='#1a2228'),
       dict(ab='#716C86', mark='#E8B94A', leg='#5C6266', tip='#A9A0BC', head='#4A4A4C', rim='#9C98A8', eye='#5CC8FF', line='#1e1a28')]


def bas_gate(a, cy, r, turn=0):
    """The abdominal plate as a fortress gate: battlements on the rim, a barred web and a keystone star."""
    c = a.c
    n = 16
    pts = []
    for i in range(n):
        for da, rr in ((-.34, r), (-.33, r + 56), (.33, r + 56), (.34, r)):
            t = 2 * math.pi * (i + da) / n + turn
            pts.append(f'{CX + rr * math.sin(t):.0f},{cy - rr * math.cos(t):.0f}')
    a.solid('M' + ' L'.join(pts) + 'Z', c['rim'], (14, 14))
    a.ball(CX, cy, r, r, c['rim'])
    gold = c['mark']
    star = 'M' + ' L'.join('%.0f,%.0f' % (CX + k * math.sin(math.pi * i / 8), cy - k * math.cos(math.pi * i / 8)) for i in range(16) for k in [r * (.36 if i % 4 == 0 else .2 if i % 2 == 0 else .1)]) + 'Z'
    rays = ''.join(f'<path d="M{CX},{cy} L{CX + r * .78 * math.sin(math.pi * i / 4):.0f},{cy - r * .78 * math.cos(math.pi * i / 4):.0f}" stroke="{gold}" stroke-width="14"/>' for i in range(8))
    ring = ''.join('<path d="M' + ' L'.join('%.0f,%.0f' % (CX + r * k * math.sin(math.pi * i / 4), cy - r * k * math.cos(math.pi * i / 4)) for i in range(8)) + f'Z" fill="none" stroke="{gold}" stroke-width="14" stroke-linejoin="round"/>' for k in (.52, .76))
    a.ball(CX, cy, r * .86, r * .86, c['ab'], rays + ring + f'<path d="{star}" fill="{gold}" stroke="{tone(gold, -.45)}" stroke-width="8" stroke-linejoin="round"/>')
    for i in range(8):
        t = math.pi * (i + .5) / 4
        a.add(f'<circle cx="{CX + r * .93 * math.sin(t):.0f}" cy="{cy - r * .93 * math.cos(t):.0f}" r="13" fill="{tone(c["rim"], .4)}" stroke="{a.p["line"]}" stroke-width="7"/>')


def bas_legs(a, y):
    c = a.c
    a.limb([(400, y), (150, y - 130), (20, y + 130), (-60, y + 360)], [50, 54, 44], [c['leg'], c['leg'], c['tip']], far=True)
    a.limb([(420, y + 40), (250, y - 20), (150, y + 220), (96, y + 430)], [50, 54, 44], [c['leg'], c['leg'], c['tip']], far=True)


def bas_tower(a, x, y, k=1.0):
    """A front leg that ends in a tower shield with a portcullis."""
    c = a.c
    for m in (-1, 1):
        X = CX + m * x
        w, h = 128 * k, 390 * k
        T = [(-1, 0), (-1, -.14), (-.62, -.14), (-.62, 0), (-.2, 0), (-.2, -.14), (.2, -.14), (.2, 0), (.62, 0), (.62, -.14), (1, -.14), (1, 0), (1, .74), (0, 1), (-1, .74)]
        a.solid('M' + ' L'.join(f'{X + u * w:.0f},{y + v * h:.0f}' for u, v in T) + 'Z', c['rim'], (14, 14))
        i = .76
        bars = ''.join(f'<path d="M{X + u * w:.0f},{y} V{y + h}" stroke="{c["mark"]}" stroke-width="13"/>' for u in (-.38, 0, .38)) + ''.join(f'<path d="M{X - w:.0f},{y + v * h:.0f} H{X + w:.0f}" stroke="{c["mark"]}" stroke-width="13"/>' for v in (.3, .52, .74))
        a.solid(f'M{X - w * i:.0f},{y + h * .1:.0f} H{X + w * i:.0f} V{y + h * .68:.0f} L{X},{y + h * .87:.0f} L{X - w * i:.0f},{y + h * .68:.0f}Z', c['ab'], (12, 12), None, bars, 9)


def bastilid_front(c, p):
    a = Mega(c)
    bas_legs(a, 700)
    bas_gate(a, 380, 380)
    a.limb([(430, 800), (330, 720), (236, 800)], [52, 54], [c['leg'], c['leg']])
    for m in (-1, 1):
        a.solid(f'M{CX + m * 64},950 C{CX + m * 84},1020 {CX + m * 60},1066 {CX + m * 20},1084 C{CX + m * 34},1040 {CX + m * 20},1000 {CX + m * 10},960Z', c['tip'], (6, 6), w=9)
    a.solid(f'M{CX},680 C{CX + 130},680 {CX + 196},760 {CX + 190},850 C{CX + 180},940 {CX + 90},990 {CX},990 C{CX - 90},990 {CX - 180},940 {CX - 190},850 C{CX - 196},760 {CX - 130},680 {CX},680Z', c['head'], (16, 16))
    for m in (-1, 1):
        a.eye(CX + m * 84, 862, 46, c['eye'], c['eye'])
        a.add(f'<circle cx="{CX + m * 34}" cy="916" r="13" fill="{c["eye"]}" stroke="{a.p["line"]}" stroke-width="6"/>')
    a.solid(f'M{CX},620 C{CX + 150},624 {CX + 236},720 {CX + 226},840 L{CX + 30},800 L{CX},872 L{CX - 30},800 L{CX - 226},840 C{CX - 236},720 {CX - 150},624 {CX},620Z', c['rim'], (16, 16), None,
            f'<path d="M{CX},600 V880" stroke="{c["mark"]}" stroke-width="26"/><path d="M{CX - 240},842 L{CX - 30},800 L{CX},872 L{CX + 30},800 L{CX + 240},842" fill="none" stroke="{c["mark"]}" stroke-width="24"/>')
    bas_tower(a, 372, 780)
    return a.svg()


def bastilid_back(c, p):
    a = Mega(c)
    bas_tower(a, 470, 330, .9)
    a.limb([(400, 440), (260, 330), (60, 390)], [48, 50], [c['leg'], c['leg']], far=True)
    a.solid(f'M{CX},60 C{CX + 120},60 {CX + 180},120 {CX + 180},240 L{CX - 180},240 C{CX - 180},120 {CX - 120},60 {CX},60Z', c['head'], (16, 14))
    bas_legs(a, 740)
    a.limb([(440, 880), (330, 900), (290, 1050), (262, 1200)], [50, 52, 42], [c['leg'], c['leg'], c['tip']])
    bas_gate(a, 580, 390)
    return a.svg()


DRAW = {'arbaloom-mega': (ARB, arbaloom_front, arbaloom_back), 'slingloom-mega': (SLI, slingloom_front, slingloom_back),
        'ogranet-mega': (OGR, ogranet_front, ogranet_back), 'bastilid-mega': (BAS, bastilid_front, bastilid_back)}

if __name__ == '__main__':
    out = Path(sys.argv[1])
    out.mkdir(exist_ok=True, parents=True)
    for look, (colours, front, back) in DRAW.items():
        for i, tail in enumerate(('', '_shiny')):
            palette = SHINY if i else NORMAL
            (out / f'{look}_front{tail}.svg').write_text(front(colours[i], palette))
            (out / f'{look}_back{tail}.svg').write_text(back(colours[i], palette))
