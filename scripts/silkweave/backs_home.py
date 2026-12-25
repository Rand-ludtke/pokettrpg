"""HOME back views of the Silkweave looks whose painted back showed the spider's face, drawn as vectors with Arbaloom's kit
(arbaloom_home.py). Colours, markings and accessories follow each look's painted HOME front and its shiny.

    python -B scripts/silkweave/backs_home.py <out dir>      writes <look>.svg and <look>_shiny.svg

Render each SVG at 1024x1080 on a transparent background (any browser), then wai_export.fit() makes the 192x192 PNG for
sprites/home-back and sprites/home-back-shiny.
"""
import colorsys
import math
import sys
from pathlib import Path

from arbaloom_home import CX, Art, NORMAL

CY, RX, RY = 500, 262, 262      # the abdomen, nearest the viewer
LINE = 6


# stance: (spread of the legs, how far the knees rise, body width, body height); 1 is the plain stance
STANCE = {
    'triarac': (1.02, 1.1, 1.0, .96), 'slingloom': (1.12, .8, .9, .98), 'bolaselle': (1.1, 1.15, .9, .88), 'ogranet': (.98, .8, 1.12, 1.06),
    'hatchit': (1.06, 1.0, 1.1, .94), 'bastilid': (1.1, .95, 1.08, 1.06), 'skimlet': (1.16, 1.2, .84, 1.0), 'bellubble': (1.14, 1.15, .96, .86),
    'pipounce': (1.02, 1.2, 1.02, .94), 'portiarch': (1.12, 1.05, .94, .92), 'myrmidot': (.98, .85, 1.14, .96), 'petalurk': (.98, 1.35, .9, .9),
    'petalurk-buttercup': (1.1, .9, .96, .9), 'petalurk-cherry': (1.14, 1.1, .94, .92), 'petalurk-autumn': (1.12, .85, 1.04, .88),
}


def tone(colour, k):
    """The colour made lighter (k > 0) or darker (k < 0)."""
    r, g, b = (int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5))
    if k <= 0:
        return '#%02x%02x%02x' % tuple(round(255 * v * (1 + k)) for v in (r, g, b))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    l += (1 - l) * k
    return '#%02x%02x%02x' % tuple(round(255 * v) for v in colorsys.hls_to_rgb(h, l, s))


# ab: abdomen, mark: markings, leg / shin / tip: leg parts from hip to foot, head: the back of the head, collar: ring behind it
LOOKS = {
    'triarac': (dict(ab='#4C4744', mark='#E2622C', leg='#57504D', shin='#57504D', tip='#E8703A', head='#E2703A'),
                dict(mark='#35E0B0', tip='#3FE0B4', head='#35D0B8')),
    'slingloom': (dict(ab='#FFC52E', mark='#3C3230', leg='#E8732C', shin='#E8732C', tip='#3F3836', head='#E8732C', spark='#FFE35A'),
                  dict(ab='#2EEBBE', leg='#3ED98A', shin='#3ED98A', head='#3ED98A', spark='#7DFFE0')),
    'bolaselle': (dict(ab='#F49AB0', mark='#FBF0DC', leg='#F58CA0', shin='#F58CA0', tip='#F58CA0', head='#E0722E', collar='#453836'),
                  dict(head='#3BD83A')),
    'ogranet': (dict(ab='#A9672F', mark='#7D7068', leg='#E0603A', shin='#E0603A', tip='#4A403E', head='#E0603A'),
                dict(ab='#35A04A', leg='#46D856', shin='#46D856', head='#46D856')),
    'hatchit': (dict(ab='#5F7B5C', mark='#F07A30', leg='#A8603F', shin='#A8603F', tip='#403836', head='#A8603F', collar='#92A544'),
                dict(mark='#8444F0', leg='#7A52C0', shin='#7A52C0', head='#7A52C0')),
    'bastilid': (dict(ab='#5C7580', mark='#E8B94A', leg='#5C6266', shin='#5C6266', tip='#8FAAB2', head='#4A4A4C', rim='#8C9CA2'),
                 dict(ab='#716C86', tip='#A9A0BC', rim='#9C98A8')),
    'skimlet': (dict(ab='#4A4040', mark='#E07830', leg='#5C4C4A', shin='#5C4C4A', tip='#8CC0D0', head='#463C3C', collar='#A8D4E0'),
                dict(mark='#D83CE0', leg='#5C4C5C', shin='#5C4C5C')),
    'bellubble': (dict(ab='#1B8FCC', mark='#463C40', dot='#F08A3C', leg='#1B8FCC', shin='#1B8FCC', tip='#1577AC', head='#1B8FCC', collar='#463C40'),
                  dict(ab='#2ACB12', leg='#2ACB12', shin='#2ACB12', tip='#22A810', head='#2ACB12')),
    'pipounce': (dict(ab='#453C3A', mark='#D9742F', leg='#4E4442', shin='#4E4442', tip='#6E6462', head='#453C3A'), dict(mark='#5FD84C')),
    'portiarch': (dict(ab='#E4E0DC', mark='#6E5490', leg='#4C484A', shin='#4C484A', tip='#7A6C98', head='#4C484A'),
                  dict(mark='#4F8A70', tip='#5E9480')),
    'myrmidot': (dict(ab='#C05A48', mark='#3E5560', leg='#443E3E', shin='#443E3E', tip='#D8584A', head='#3C3636', collar='#C9A080'),
                 dict(ab='#45B5C0', mark='#2A6070', tip='#4CE0DC', collar='#7FB0C4')),
    'petalurk': (dict(ab='#E4C98C', mark='#9A6A40', leg='#E4C98C', shin='#6E9A50', tip='#5C8444', head='#E4C98C', petal='#FFFFFF', eye='#F5C230'),
                 dict(ab='#8CE6BC', mark='#3E8A58', leg='#8CE6BC', shin='#5E8A50', tip='#507846', head='#8CE6BC', eye='#4FD8A0')),
    'petalurk-buttercup': (dict(ab='#96B45C', mark='#F5E05C', leg='#A9C36C', shin='#A9C36C', tip='#A9C36C', head='#F2E4B0', petal='#F8DC4C', eye='#D89A2C'),
                           dict(mark='#F06CF0', leg='#8A5080', head='#EDB0F0', petal='#F07CF0', eye='#B040B8')),
    'petalurk-cherry': (dict(ab='#B5CC78', mark='#F0E060', leg='#B8CC78', shin='#B8CC78', tip='#B8CC78', head='#B8CC78', collar='#4A4040', petal='#FBD3DC', eye='#F2C84C'),
                        dict(ab='#7E9CCC', mark='#5CD8F0', leg='#86A6D6', shin='#86A6D6', tip='#86A6D6', head='#86A6D6', eye='#6CD8F0')),
    'petalurk-autumn': (dict(ab='#F0DC9C', mark='#D8503C', leg='#8FA868', shin='#8FA868', tip='#8FA868', head='#9CC078', collar='#4A3C34', petal='#EE641C', eye='#F8D040'),
                        dict(ab='#C49CF0', mark='#4A50C8', petal='#4420E4', eye='#B468F0')),
}


def blob(x, y, rx, ry, fill, rot=0, extra=''):
    return f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{rx}" ry="{ry}" fill="{fill}" transform="rotate({rot} {x:.0f} {y:.0f})" {extra}/>'


def diamond(x, y, w, h, fill, rot=0):
    return (f'<path d="M{x},{y - h} L{x + w},{y} L{x},{y + h} L{x - w},{y}Z" fill="{fill}" stroke="{tone(fill, -.45)}" stroke-width="5" '
            f'stroke-linejoin="round" transform="rotate({rot} {x} {y})"/>')


def rings(colour, ys, width, bow=46):
    """Bands across the abdomen, bowed like lines round a ball."""
    return ''.join(f'<path d="M{CX - 300},{y - bow} Q{CX},{y + bow} {CX + 300},{y - bow}" stroke="{colour}" stroke-width="{width}" fill="none"/>' for y in ys)


def mirror(items, fn):
    """Each (x offset, y, ...) drawn on both sides."""
    return ''.join(fn(CX + m * i[0], i[1], *i[2:4], m * (i[4] if len(i) > 4 else 0)) for i in items for m in (-1, 1))


def seated(method):
    """Draw a part of the head end lower when the body is less tall, so that it stays on the body."""
    def draw(self, *args, **kwargs):
        start = len(self.o)
        method(self, *args, **kwargs)
        part = ''.join(self.o[start:])
        self.o[start:] = [f'<g transform="translate(0,{RY * (1 - self.tall):.0f})">{part}</g>']
    return draw


class Back(Art):
    def __init__(self, c, stance):
        super().__init__(dict(NORMAL, line=tone('#4a3c38', -.45)))
        self.c = c
        self.spread, self.rise, self.wide, self.tall = stance

    def limb(self, pts, ws, far):
        c = self.c
        cols = [c['leg'], c['shin'], c['tip']]
        for i in range(3):
            base = tone(cols[i], -.24) if far else cols[i]
            self.seg(pts[i], pts[i + 1], ws[i] * .82, ws[i], ws[i + 1] * .8 if i < 2 else 3, base, tone(base, -.3), tone(base, .3), LINE)

    def legs(self):
        for pts, far in ([[(610, 500), (806, 300), (918, 440), (968, 612)], True], [[(640, 570), (862, 394), (948, 606), (984, 806)], True],
                         [[(640, 650), (806, 500), (868, 730), (892, 946)], False], [[(580, 700), (684, 640), (728, 840), (730, 1030)], False]):
            hip, knee, shin, foot = pts
            pts = [hip] + [(CX + (x - CX) * self.spread, y) for x, y in ((knee[0], hip[1] - (hip[1] - knee[1]) * self.rise), shin, foot)]
            for m in (False, True):
                self.limb([(2 * CX - x if m else x, y) for x, y in pts], [25, 26, 20], far)

    @seated
    def head(self):
        c = self.c
        path = f'M{CX},138 C{CX + 78},138 {CX + 118},186 {CX + 116},250 L{CX - 116},250 C{CX - 118},186 {CX - 78},138 {CX},138Z'
        self.shape(path, c['head'], tone(c['head'], -.28), None, (14, 12), blob(CX - 44, 172, 34, 13, tone(c['head'], .4), -18), LINE)
        if 'collar' in c:
            path = f'M{CX - 150},236 Q{CX},176 {CX + 150},236 L{CX + 170},300 L{CX - 170},300Z'
            self.shape(path, c['collar'], tone(c['collar'], -.28), None, (14, 8), None, LINE)

    def body(self, marks, over='', gloss=True):
        c = self.c
        rx, ry = RX * self.wide, RY * self.tall
        t, b = CY - ry, CY + ry
        path = (f'M{CX},{t} C{CX + rx * .58},{t} {CX + rx},{CY - ry * .5} {CX + rx},{CY + ry * .04} C{CX + rx},{CY + ry * .6} {CX + rx * .52},{b} {CX},{b} '
                f'C{CX - rx * .52},{b} {CX - rx},{CY + ry * .6} {CX - rx},{CY + ry * .04} C{CX - rx},{CY - ry * .5} {CX - rx * .58},{t} {CX},{t}Z')
        dark = tone(c['ab'], -.55)
        self.d.append(f'<radialGradient id="ag" gradientUnits="userSpaceOnUse" cx="{CX - rx * .35}" cy="{CY - ry * .42}" r="{ry * 1.6}">'
                      f'<stop offset=".45" stop-color="{dark}" stop-opacity="0"/><stop offset="1" stop-color="{dark}" stop-opacity=".8"/></radialGradient>')
        seam = f'stroke="{tone(c["ab"], -.35)}" stroke-width="4" fill="none" opacity=".7"'
        seams = f'<path d="M{CX},{t} V{b}" {seam}/><path d="M{CX - rx},{CY + 30} Q{CX},{CY + 120} {CX + rx},{CY + 30}" {seam}/>'
        shine = (blob(CX - rx * .42, CY - ry * .56, 66, 38, '#ffffff', -34, 'opacity=".34"') + blob(CX - rx * .5, CY - ry * .62, 24, 13, '#ffffff', -36, 'opacity=".9"')) if gloss else ''
        glow = f'<path d="M{CX + rx * .88},{CY - ry * .2} Q{CX + rx * .94},{CY + ry * .3} {CX + rx * .58},{CY + ry * .74}" stroke="{tone(c["ab"], .4)}" stroke-width="8" stroke-linecap="round" fill="none" opacity=".5"/>'
        soft = '<rect width="1024" height="1080" fill="url(#ag)"/>' + over + shine + glow
        self.shape(path, c['ab'], tone(c['ab'], -.24), None, (38, 34), seams + marks, LINE + 1, '', soft)
        s = tone(c['tip'], -.3)
        self.shape(f'M{CX - 30},{b - 14} Q{CX},{b - 24} {CX + 30},{b - 14} L{CX + 14},{b + 22} Q{CX},{b + 32} {CX - 14},{b + 22}Z', s, tone(s, -.3), None, (5, 4), None, LINE)

    @seated
    def stem(self, x, y, x1, y1):
        self.add(f'<path d="M{x},{y} Q{x1},{(y + y1) / 2} {x1},{y1}" stroke="{self.p["line"]}" stroke-width="20" fill="none"/>'
                 f'<path d="M{x},{y} Q{x1},{(y + y1) / 2} {x1},{y1}" stroke="#6E8C46" stroke-width="10" fill="none"/>')

    @seated
    def flower(self, x, y, r, n=5, narrow=.36, squash=1.0):
        c = self.c
        g = ''
        for i in range(n):
            g += (f'<g transform="rotate({360 / n * i})"><path d="M0,0 C{-r * narrow * 1.5},{-r * .45} {-r * narrow * 1.2},{-r} 0,{-r * .94} C{r * narrow * 1.2},{-r} {r * narrow * 1.5},{-r * .45} 0,0Z" '
                  f'fill="{c["petal"]}" stroke="{self.p["line"]}" stroke-width="{LINE}" stroke-linejoin="round"/>'
                  f'<path d="M0,{-r * .3} V{-r * .7}" stroke="{tone(c["petal"], -.2)}" stroke-width="5" stroke-linecap="round"/></g>')
        g += f'<circle r="{r * .24}" fill="{c["eye"]}" stroke="{self.p["line"]}" stroke-width="{LINE}"/><circle cx="{-r * .07}" cy="{-r * .08}" r="{r * .07}" fill="#fff" opacity=".7"/>'
        self.add(f'<g transform="translate({x},{y}) scale(1,{squash})">{g}</g>')

    def web_floor(self):
        """Triarac's round web, lying on the ground under its feet."""
        e = lambda k, w: f'<ellipse cx="{CX}" cy="930" rx="{470 * k}" ry="{120 * k}" fill="none" stroke="#3d3a3c" stroke-width="{w}"/>'
        spokes = ''.join(f'<path d="M{CX},930 L{CX + 470 * math.cos(a):.0f},{930 + 120 * math.sin(a):.0f}" stroke="#3d3a3c" stroke-width="4"/>' for a in (math.pi * i / 6 for i in range(12)))
        self.add(f'<ellipse cx="{CX}" cy="930" rx="470" ry="120" fill="#8d8a92" opacity=".75"/>' + e(1, 7) + e(.72, 4) + e(.45, 4) + spokes)

    @seated
    def horns(self):
        c = self.c
        for m in (-1, 1):
            self.shape(f'M{CX + m * 50},158 L{CX + m * 84},92 L{CX + m * 98},176Z', c['head'], tone(c['head'], -.28), None, (6, 5), None, LINE)

    @seated
    def waist(self):
        """Bolaselle's banded middle part, in front of its ball-shaped abdomen."""
        c = self.c
        self.shape(f'M{CX},196 C{CX + 150},196 {CX + 196},270 {CX + 190},350 L{CX - 190},350 C{CX - 196},270 {CX - 150},196 {CX},196Z', c['head'], tone(c['head'], -.28), None, (16, 12),
                   f'<path d="M{CX - 200},300 Q{CX},208 {CX + 200},300" stroke="{c["collar"]}" stroke-width="22" fill="none"/>', LINE)

    def svg(self):
        """The same canvas as Arbaloom's, with room for the wider stances."""
        return super().svg().replace('viewBox="0 0 1024 1080"', 'viewBox="-140 -40 1304 1375"')

    @seated
    def crown(self):
        x = CX
        self.shape(f'M{x - 70},150 L{x - 92},52 L{x - 44},92 L{x},26 L{x + 44},92 L{x + 92},52 L{x + 70},150 Q{x},172 {x - 70},150Z', '#F4F2F0', '#B9B4BC', None, (12, 6),
                   f'<path d="M{x - 80},128 Q{x},150 {x + 80},128" stroke="#8d8794" stroke-width="7" fill="none"/>', LINE)
        for px, py in ((x - 92, 48), (x, 22), (x + 92, 48)):
            self.add(f'<circle cx="{px}" cy="{py}" r="14" fill="#F4F2F0" stroke="{self.p["line"]}" stroke-width="{LINE}"/>')

    @seated
    def lantern(self):
        x, g = CX + 40, tone(self.c['ab'], -.45)
        self.shape(f'M{x - 44},250 L{x - 30},112 L{x + 30},112 L{x + 44},250Z', '#EAF6FA', '#B7D3DE', None, (16, 6), f'<path d="M{x},120 V250" stroke="#fff" stroke-width="16"/>', LINE)
        self.shape(f'M{x - 40},116 L{x - 18},76 L{x + 18},76 L{x + 40},116Z', g, tone(g, -.3), None, (8, 6), None, LINE)
        self.shape(f'M{x - 54},268 L{x - 46},238 L{x + 46},238 L{x + 54},268Z', g, tone(g, -.3), None, (8, 6), None, LINE)
        self.add(f'<circle cx="{x}" cy="58" r="17" fill="none" stroke="{self.p["line"]}" stroke-width="9"/>')

    def bolt(self, pts):
        d = 'M' + ' L'.join(f'{x},{y}' for x, y in pts)
        self.add(f'<path d="{d}" stroke="{tone(self.c["spark"], -.35)}" stroke-width="15" fill="none" stroke-linejoin="round" stroke-linecap="round"/>'
                 f'<path d="{d}" stroke="{self.c["spark"]}" stroke-width="8" fill="none" stroke-linejoin="round" stroke-linecap="round"/>')


def back(look, shiny):
    normal, changes = LOOKS[look]
    c = dict(normal, **(changes if shiny else {}))
    a, k = Back(c, STANCE[look]), c['mark']
    if look == 'triarac':
        a.web_floor()
    if look == 'bolaselle':
        d = f'M{CX - 330},950 C{CX - 200},1010 {CX + 190},1016 {CX + 300},960 C{CX + 370},900 {CX - 120},880 {CX - 250},920'
        a.add(f'<path d="{d}" stroke="#6d5a4c" stroke-width="20" fill="none" stroke-linecap="round"/><path d="{d}" stroke="#D9C3A4" stroke-width="10" fill="none" stroke-linecap="round" stroke-dasharray="16 7"/>')
    if look == 'slingloom':
        a.silk((CX, 30), (CX, 170), 6)
        a.bolt([(150, 90), (196, 190), (150, 214), (206, 330)])
        a.bolt([(880, 90), (836, 180), (884, 206), (830, 300)])
    a.legs()
    if look == 'ogranet':
        a.horns()
    a.head()
    if look == 'bolaselle':
        a.waist()
    if look == 'triarac':
        a.body(diamond(CX, 330, 62, 60, k) + diamond(CX, 520, 74, 74, k) + diamond(CX, 690, 52, 50, k) + mirror([(150, 420, 58, 62, 8), (178, 600, 46, 60, 14)], lambda x, y, w, h, r: diamond(x, y, w, h, k, r)))
    elif look == 'slingloom':
        a.body(rings(k, (330, 470, 610), 26))
    elif look == 'bolaselle':
        a.body(rings(k, (330, 460, 590, 710), 52))
    elif look == 'ogranet':
        net = ''.join(f'<path d="M{620 + i * 46},180 Q{560 + i * 66},{CY} {600 + i * 46},830" stroke="#fff" stroke-width="7" fill="none"/>' for i in range(8))
        net += ''.join(f'<path d="M560,{y} Q700,{y + 44} 860,{y - 30}" stroke="#fff" stroke-width="7" fill="none"/>' for y in range(200, 830, 52))
        a.d.append('<clipPath id="net"><path d="M610,180 Q556,500 600,830 H900 V180Z"/></clipPath>')
        a.body(''.join(diamond(x, y, w, h, k, r) for x, y, w, h, r in ((470, 320, 40, 32, -10), (350, 420, 36, 36, -24), (470, 500, 42, 36, 6), (340, 600, 34, 34, 14), (490, 670, 38, 32, -8))),
               '<g clip-path="url(#net)">' + net + '</g><path d="M610,180 Q556,500 600,830" stroke="#fff" stroke-width="13" fill="none"/>')
    elif look == 'hatchit':
        spots = [(CX - 120, 360, 30, 46, 24), (CX + 96, 330, 48, 24, -10), (CX + 160, 480, 28, 52, -16), (CX - 176, 540, 24, 40, 14), (CX + 30, 520, 32, 48, 6), (CX - 70, 670, 40, 26, -8), (CX + 130, 650, 24, 34, -20)]
        a.body(''.join(blob(x, y, rx + 7, ry + 7, tone(k, -.4), r) + blob(x, y, rx, ry, k, r) for x, y, rx, ry, r in spots) + ''.join(blob(x, y, 12, 9, tone(c['ab'], -.35)) for x, y in ((420, 460), (590, 420), (470, 590), (640, 580), (340, 450), (560, 720))))
    elif look == 'bastilid':
        g = lambda d, w=11: f'<path d="{d}" stroke="{tone(k, -.45)}" stroke-width="{w + 7}" fill="none" stroke-linejoin="round"/><path d="{d}" stroke="{k}" stroke-width="{w}" fill="none" stroke-linejoin="round"/>'
        star = f'M{CX},400 L{CX + 24},476 L{CX + 100},500 L{CX + 24},524 L{CX},600 L{CX - 24},524 L{CX - 100},500 L{CX - 24},476Z'
        m = f'<ellipse cx="{CX}" cy="{CY}" rx="{RX * a.wide - 14:.0f}" ry="{RY * a.tall - 14:.0f}" fill="none" stroke="{c["rim"]}" stroke-width="34"/><ellipse cx="{CX}" cy="{CY}" rx="{RX * a.wide - 34:.0f}" ry="{RY * a.tall - 34:.0f}" fill="none" stroke="{tone(c["ab"], -.5)}" stroke-width="6"/>'
        for i in range(8):
            t = math.pi * (i + .5) / 4
            m += f'<circle cx="{CX + (RX * a.wide - 17) * math.cos(t):.0f}" cy="{CY + (RY * a.tall - 17) * math.sin(t):.0f}" r="9" fill="{tone(c["rim"], .5)}" stroke="{tone(c["ab"], -.5)}" stroke-width="4"/>'
        m += g(f'M{CX},400 V278 M{CX},600 V722 M{CX - 100},500 H{CX - 224} M{CX + 100},500 H{CX + 224}')
        m += g(f'M{CX},310 L{CX + 134},366 L{CX + 190},500 L{CX + 134},634 L{CX},690 L{CX - 134},634 L{CX - 190},500 L{CX - 134},366Z', 9) + g(f'M{CX - 134},366 L{CX - 40},460 M{CX + 134},366 L{CX + 40},460 M{CX - 134},634 L{CX - 40},540 M{CX + 134},634 L{CX + 40},540', 9)
        a.body(m + f'<path d="{star}" fill="{k}" stroke="{tone(k, -.45)}" stroke-width="6" stroke-linejoin="round"/>')
    elif look == 'skimlet':
        a.body(rings(k, (330, 430, 530, 630, 725), 46))
    elif look == 'bellubble':
        a.lantern()
        a.body(''.join(blob(x, y, rx, ry, k, r) for x, y, rx, ry, r in ((CX - 96, 470, 62, 50, -20), (CX + 110, 420, 46, 38, 16), (CX + 60, 610, 70, 54, 10), (CX - 130, 640, 36, 30, 0)))
               + ''.join(blob(x, y, 17, 14, c['dot'], 20) for x, y in ((CX + 180, 520), (CX + 10, 380), (CX - 20, 540), (CX - 190, 560), (CX + 170, 640))))
    elif look == 'pipounce':
        a.body(''.join(blob(x, y, rx + 6, ry + 6, tone(k, -.45), r) + blob(x, y, rx, ry, k, r) for x, y, rx, ry, r in ((CX - 84, 370, 46, 38, -20), (CX + 84, 370, 46, 38, 20), (CX - 168, 510, 42, 52, 10), (CX + 168, 510, 42, 52, -10), (CX, 520, 54, 50, 0), (CX - 92, 660, 46, 38, 14), (CX + 92, 660, 46, 38, -14)))
               + ''.join(blob(x, y, 11, 10, '#F2ECE6') for x, y in ((CX, 420), (CX - 94, 460), (CX + 94, 460), (CX - 70, 580), (CX + 70, 580), (CX, 640))))
    elif look == 'portiarch':
        a.crown()
        a.body(''.join(diamond(CX, y, w, h, k) for y, w, h in ((350, 30, 42), (490, 38, 54), (640, 32, 46))) + mirror([(110, 410, 26, 40, 24), (104, 570, 28, 42, 14), (196, 500, 22, 40, 20), (170, 640, 22, 34, 24)], lambda x, y, w, h, r: diamond(x, y, w, h, k, r)))
    elif look == 'myrmidot':
        a.body(diamond(CX, 350, 70, 66, k) + diamond(CX, 510, 54, 56, k) + diamond(CX, 650, 40, 44, k) + mirror([(142, 420, 28, 36, 16), (168, 570, 30, 40, 20)], lambda x, y, w, h, r: diamond(x, y, w, h, k, r)))
    elif look == 'petalurk':
        a.body(''.join(diamond(CX, y, w, h, k) for y, w, h in ((330, 34, 34), (430, 42, 40), (545, 46, 44), (660, 38, 36))))
        a.stem(CX + 60, 236, CX + 96, 150)
        a.flower(CX + 100, 128, 84, 12, .16)
    elif look == 'petalurk-buttercup':
        a.body(diamond(CX, 360, 58, 66, k) + diamond(CX, 540, 66, 74, k) + mirror([(142, 450, 44, 60, 14), (126, 630, 38, 50, 20)], lambda x, y, w, h, r: diamond(x, y, w, h, k, r)))
        a.stem(CX + 40, 240, CX + 110, 130)
        a.flower(CX + 116, 112, 100, 6, .3, .8)
    elif look == 'petalurk-cherry':
        a.body(diamond(CX, 370, 92, 62, k))
        a.flower(CX - 86, 196, 100, 5, .42, .85)
    elif look == 'petalurk-autumn':
        a.body(''.join(blob(x, y, rx + 6, ry + 6, tone(k, -.35), r) + blob(x, y, rx, ry, k, r) for x, y, rx, ry, r in ((CX - 60, 400, 44, 36, 10), (CX + 26, 410, 44, 36, -10), (CX + 160, 520, 36, 44, 0), (CX - 170, 560, 34, 42, 0), (CX + 40, 630, 46, 36, 8))))
        a.stem(CX, 250, CX + 6, 130)
        a.flower(CX + 6, 104, 190, 8, .3, .5)
    return a.svg()


if __name__ == '__main__':
    out = Path(sys.argv[1])
    out.mkdir(exist_ok=True, parents=True)
    for look in LOOKS:
        for shiny in (False, True):
            (out / (look + ('_shiny' if shiny else '') + '.svg')).write_text(back(look, shiny), encoding='utf-8')
