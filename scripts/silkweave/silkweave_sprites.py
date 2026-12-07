"""The Silkweave sprites: front and back for every species and Petalurk form, drawn from the design bible; shiny front and
back made from them by My AI's colour changer (pokemon_recolour: Photoshop "Replace Color" style, one colour group at a
time, eyes, outlines and the other colours kept); animated idle GIFs of all four.

Each look has a PALETTE (named parts, the bible's hex colours) and a SHINY ({part: colour}, the bible's shiny line). The
colour changer is given swaps {'from': part colour, 'to': shiny colour}; check_shiny() then proves, part by part, that each
changed part landed on its shiny colour and every other part kept its own.
"""
from __future__ import annotations

import colorsys
import io
import math
import os
import sys
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import silkweave_data as D  # noqa: E402
from sprite_kit import Sprite, mirror_pts, rgb, hexof  # noqa: E402

MYAI = Path(os.environ.get('MYAI_TEAM_DIR') or
            'C:/Users/Rand L/Documents/Codex/2026-10-16/ok-x20/outputs/claude-collaboration/team/main')


def recolour_module():
    """My AI's colour changer (pokemon_recolour.py), loaded from the My AI source tree."""
    if str(MYAI) not in sys.path:
        sys.path.insert(0, str(MYAI))
    import pokemon_recolour
    return pokemon_recolour


# =====================================================================================================================
# palettes and shinies. Keys are parts; colours are the bible's (lightly tuned so each part that changes on the shiny sits
# in its own hue group for the colour changer, and fixed dark markings sit in the outline band it never touches).
# =====================================================================================================================
INK = '#141016'   # fixed dark markings (the colour changer's outline band: never recoloured)
PALETTES = {
    'silkbit': dict(fur='#F4E3C6', abdomen='#E2C79C', legs='#A98A69', paws='#7A2A4A', eye='#241F26', knot='#7A5A40',
                    mouth='#3A2A28', silk='#FFFDF6', glint='#FFFFFF', smalleye='#241F26'),
    'tensilk': dict(abdomen='#F7DC6E', head='#FFF3DA', legs='#94503A', band=INK, eye='#1C1614', silk='#FFFDF4', glint='#FFFFFF',
                    knot='#FBF4E2'),
    'arbaloom': dict(abdomen='#C4D866', spots='#3E5632', body='#DB9A42', legs='#C98A3C', legtip='#2E241C', eye='#1C1814',
                     silk='#E6EEE2', lure='#A9BF55', glint='#FFFFFF', arrow='#33452A', smalleye='#1C1814'),
    'triarac': dict(armor='#A2B8C6', plate='#7E8E98', dark='#2E3A44', joints='#B0703F', eye='#E84A5E', silk='#F4F7F8',
                    glint='#FFFFFF'),
    'slingloom': dict(body='#FFEC6E', bodydark='#E8B83A', legs='#B08A2C', bands='#58E0F4', eye='#58E0F4', goggle='#262E5E',
                      pupil=INK, silk='#FFFFF2', glint='#FFFFFF'),
    'loomlet': dict(body='#C49360', rim='#8A5A3A', cheek='#EBCDA3', spiral='#FFF6E2', feet='#5A2A36', eye='#241F26',
                    glint='#FFFFFF'),
    'bolaselle': dict(face='#FFF2E2', abdomen='#F4B9D3', frill='#DC77AD', heart='#C9508F', eye='#7A44C8', legs='#FFF2E2',
                      thread='#FFF0F8', drop='#FFA3A3', droprim='#F27D7D', glint='#FFFFFF', pupil=INK),
    'ogranet': dict(bark='#9A8268', spots='#E8D9B4', limbs='#5E4A58', eye='#FFF6E2', pupil=INK, tusk=INK, net='#E8DCC0',
                    glint='#FFFFFF'),
    'hatchit': dict(body='#8A4A36', plate='#B4A45C', moss='#6E9A4E', ivory='#F2EAD8', eye=INK, brow=INK, hole='#2A1E18'),
    'bastilid': dict(steel='#B4B6AF', steeldark='#5C6A72', visor='#2E3A42', gold='#C46E3C', eye='#F0E65A', glint='#FFFFFF'),
    'pursnare': dict(sleeve='#544D62', seam='#A89CBE', body='#1E1B24', fang='#E6DDF2', eye='#E6DDF2', joint='#B08CD8',
                     tear='#120F16'),
    'skimlet': dict(body='#A8D8EA', stripe='#F6E2C4', eye='#121A24', pad='#E8F6FC', ripple='#D8EEF8', glint='#FFFFFF'),
    'bellubble': dict(face='#7EB4E0', navy='#315D7F', cheek='#E0CC96', gold='#D7C08A', bubble='#C8F5EE', bubblerim='#8FDCCF',
                      silk='#F2FAFA', eye='#141A22', glint='#FFFFFF'),
    'pipounce': dict(fur='#363744', brow='#F2EADB', band='#B8B6B0', mouth='#54B9B4', eye='#0E0E12', toe='#0E0E12',
                     eyerim='#8A8C96', glint='#FFFFFF'),
    'portiarch': dict(fur='#EAE6DC', grey='#B8ACCD', violet='#8E74AC', crown='#F1E6C2', eye='#F07ACB', pupil=INK,
                      glint='#FFFFFF'),
    'myrmidot': dict(body='#C66A4A', legs='#94405A', mask=INK, knot='#5A1E22', eye=INK, joints='#D6A56C', glint='#FFFFFF'),
}
SHINY = {
    'silkbit': dict(fur='#E2D6F6', paws='#74386E', silk='#5FDCD2'),
    'tensilk': dict(abdomen='#9BE3B4', legs='#C8642F'),
    'arbaloom': dict(abdomen='#7A45B0', body='#E0502E', silk='#F0CC5A'),
    'triarac': dict(plate='#9C6B3A', silk='#5CC8C0', eye='#4A86E8'),
    'slingloom': dict(body='#FF8A5C', bands='#A46BFF', goggle='#F4F4F8'),
    'loomlet': dict(body='#7C9CC4', feet='#2B3E78', spiral='#EEF2F7'),
    'bolaselle': dict(abdomen='#8FE0C8', eye='#E8B83A', drop='#A9D8FF'),
    'ogranet': dict(bark='#8E8C8A', limbs='#1E1C22', eye='#B48CF0'),
    'hatchit': dict(body='#B5523B', plate='#5B3F6E'),
    'bastilid': dict(steel='#C08A50', steeldark='#4A3520', gold='#6E8F3E', eye='#4A86E8'),
    'pursnare': dict(sleeve='#ECEAF0', fang='#D2283C'),
    'skimlet': dict(body='#7FDDB5', stripe='#FF9A9A'),
    'bellubble': dict(face='#9C9CE8', bubble='#F5C6E4', silk='#E8C860'),
    'pipounce': dict(fur='#E8742A', brow='#F2D9A0', mouth='#9A5FD0'),
    'portiarch': dict(fur='#F3E5C0', grey='#2A2830', crown='#E6B83A', eye='#3CCB7A'),
    'myrmidot': dict(body='#2EA86A', legs='#7A4A26'),
}
# Petalurk's four seasonal forms: one drawing, a palette per form, a shiny per form
for _f in D.PETALURK_FORMS:
    PALETTES[_f['id']] = dict(petal=_f['petals'], center=_f['center'], face=_f['face'], cheek=_f['cheeks'], leg=_f['legs'],
                              eye='#1E7A4E', glint='#FFFFFF')
    SHINY[_f['id']] = dict(petal=_f['shiny']['petals'], center=_f['shiny']['center'], leg=_f['shiny']['legs'])
PALETTES['petalurk']['petal'] = '#FFF6E0'   # Daisy's cream (#FFF5D9) kept just under the changer's colour line, so all its tones stay one white group
# parts that share a hue group with a changed part and follow it on the shiny (by design: Silkbit's whole fluffy coat turns
# lavender, not only its head; eye glints take the shiny's highlight colour; small marks ride with their body colour)
ALSO = {
    'silkbit': {'abdomen', 'legs', 'knot', 'eye', 'mouth'},
    'tensilk': set(),
    'arbaloom': {'arrow', 'eye', 'legs', 'lure', 'spots', 'legtip'},
    'triarac': {'armor', 'dark', 'joints'},
    'slingloom': {'eye', 'legs'},
    'loomlet': {'cheek', 'rim'},
    'bolaselle': {'frill', 'heart'},
    'ogranet': {'pupil', 'spots', 'net'},
    'hatchit': set(),
    'bastilid': {'visor'},
    'pursnare': {'joint', 'tear', 'seam', 'eye'},
    'skimlet': set(),
    'bellubble': {'eye', 'navy', 'bubblerim'},
    'pipounce': {'band', 'eye', 'eyerim'},
    'portiarch': {'violet'},
    'myrmidot': {'joints', 'knot'},
    'petalurk': {'face', 'cheek'},
}
GROUND = 86   # default ground line for large sprites


# =====================================================================================================================
# drawings
# =====================================================================================================================
def leg_pair(sp, key, root, knee, foot, w0, w1, z, tip=None, tip_r=None, cx=48.0):
    """One leg and its mirror image."""
    sp.limb(key, [root, knee, foot], w0, w1, z=z, tip=tip, tip_r=tip_r)
    sp.limb(key, mirror_pts([root, knee, foot], cx), w0, w1, z=z, tip=tip, tip_r=tip_r)


def fluff_ring(sp, key, cx, cy, r, n, bump, z):
    for i in range(n):
        a = 2 * math.pi * i / n
        sp.ellipse(key, cx + math.cos(a) * r, cy + math.sin(a) * r * 0.92, bump, bump, z=z)


def draw_silkbit(sp, view):
    if view == 'front':
        # abdomen: a yarn ball peeking up behind the head
        sp.ellipse('abdomen', 57, 53, 8.5, 8, z=1)
        sp.ellipse('knot', 60, 50, 2.2, 1.6, z=1.5, kind='mark')
        # legs: four each side, short, dark round paws; the left foreleg raised in a little wave
        for (root, knee, foot) in [((44, 64), (37, 64), (34, 70.5)), ((45, 66), (39, 69), (37, 73)), ((50, 66), (55, 69.5), (57, 73)),
                                   ((52, 64), (59, 64.5), (62, 70.5))]:
            sp.limb('legs', [root, knee, foot], 2.6, 2.2, z=2, tip='paws', tip_r=2.3)
        sp.limb('legs', [(41, 60), (34, 56), (31, 50)], 2.6, 2.2, z=4, tip='paws', tip_r=2.4)   # raised foreleg
        sp.limb('legs', [(55, 61), (62, 60), (65, 64)], 2.6, 2.2, z=1.8, tip='paws', tip_r=1.9)
        # the big fluffy head
        sp.ellipse('fur', 47, 59, 11, 9.5, z=3)
        fluff_ring(sp, "fur", 47, 58.5, 9.9, 11, 2.2, z=3)
        sp.ellipse('eye', 42.6, 59, 3.3, 3.9, z=5, kind='eye')
        sp.ellipse('eye', 51.6, 59, 3.3, 3.9, z=5, kind='eye')
        for x, y in ((40, 53.5), (44, 52.5), (50, 52.5), (54, 53.5), (38, 55.5), (56, 55.5)):
            sp.dot('smalleye', x, y)
        sp.dot('mouth', 46, 64, 1, 1).dot('mouth', 48, 64, 1, 1).dot('mouth', 47, 65, 1, 1)
        sp.strand('silk', [(57, 73), (66, 76), (72, 74)]).strand('silk', [(34, 70.5), (27, 74)])
    else:
        # from behind: the yarn-ball abdomen in front with its brown knot, the fluffy head behind it
        sp.ellipse('fur', 47, 54, 10.5, 8.5, z=1)
        fluff_ring(sp, "fur", 47, 53.5, 9.2, 10, 2.1, z=1)
        for (root, knee, foot) in [((40, 62), (33, 62), (30, 69)), ((42, 66), (36, 68), (34, 73)), ((53, 66), (59, 68), (61, 73)),
                                   ((55, 62), (62, 62), (65, 69))]:
            sp.limb('legs', [root, knee, foot], 2.7, 2.3, z=2, tip='paws', tip_r=2.0)
        sp.ellipse('abdomen', 47.5, 63, 10, 9, z=4)
        sp.ellipse('knot', 47.5, 63.5, 3.2, 2.4, z=5, kind='mark')
        sp.ellipse('abdomen', 47.5, 63.5, 1.4, 1.0, z=6, kind='mark')
        for x, y in ((40, 58), (55, 59), (43, 69), (52, 69)):
            sp.dot('fur', x, y, 2, 1)
        sp.strand('silk', [(47, 72), (45, 78), (49, 84)]).strand('silk', [(30, 69), (25, 72)])


def draw_arbaloom(sp, view):
    cx = 48
    if view == 'front':
        # pale threads from the ballista arms converge on the hanging lure
        sp.strand('silk', [(10, 18), (48, 76)]).strand('silk', [(86, 18), (48, 76)])
        sp.strand('silk', [(48, 52), (48, 76)])
        # anchor legs (fourth pair), dark tips, down to the ground
        leg_pair(sp, 'legs', (43, 48), (30, 60), (24, 86), 3.4, 2.6, z=1, tip='legtip', tip_r=1.8)
        # third pair: thin walking legs
        leg_pair(sp, 'legs', (44, 45), (32, 50), (30, 76), 2.0, 1.6, z=1.5)
        # the tall pear abdomen, raised above and behind
        sp.ellipse('abdomen', cx, 28, 13, 16, z=2)
        sp.ellipse('spots', cx - 10, 27, 1.8, 2.8, z=2.5, kind='mark', rot=-15)
        sp.ellipse('spots', cx + 10, 27, 1.8, 2.8, z=2.5, kind='mark', rot=15)
        sp.poly('arrow', [(cx, 20), (cx - 2.6, 15.5), (cx, 16.8), (cx + 2.6, 15.5)], z=2.6, kind='mark')
        # second pair: hooked silk-holders
        leg_pair(sp, 'legs', (42, 42), (30, 38), (33, 30), 2.2, 1.8, z=3)
        # first pair: the very long ballista arms
        leg_pair(sp, 'legs', (42, 40), (22, 24), (10, 18), 3.2, 2.0, z=3.5, tip='legtip', tip_r=1.4)
        # small angular orange cephalothorax
        sp.poly('body', [(cx - 7, 40), (cx + 7, 40), (cx + 9, 46), (cx + 5, 53), (cx - 5, 53), (cx - 9, 46)], z=4, kind='round',
                center=(cx, 45), radii=(9, 7))
        sp.ellipse('eye', cx - 3.6, 46, 2.4, 1.2, z=5, kind='eye', rot=-12)
        sp.ellipse('eye', cx + 3.6, 46, 2.4, 1.2, z=5, kind='eye', rot=12)
        for x, y in ((cx - 4, 42), (cx - 1, 42), (cx + 1, 42), (cx + 4, 42), (cx - 6, 43), (cx + 6, 43)):
            sp.dot('smalleye', x, y)
        # the conical lure
        sp.poly('lure', [(cx - 4.5, 74), (cx + 4.5, 74), (cx, 84)], z=5, kind='round', center=(cx, 77), radii=(5, 6))
        sp.ellipse('lure', cx, 74, 4.6, 1.8, z=5.1)
    else:
        sp.strand('silk', [(10, 20), (48, 78)]).strand('silk', [(86, 20), (48, 78)])
        leg_pair(sp, 'legs', (43, 52), (28, 62), (22, 88), 3.4, 2.6, z=1, tip='legtip', tip_r=1.8)
        leg_pair(sp, 'legs', (44, 50), (32, 54), (29, 78), 2.0, 1.6, z=1.5)
        sp.poly('body', [(cx - 7, 30), (cx + 7, 30), (cx + 9, 36), (cx + 5, 42), (cx - 5, 42), (cx - 9, 36)], z=1.2, kind='round',
                center=(cx, 35), radii=(9, 6))
        leg_pair(sp, 'legs', (42, 34), (22, 22), (10, 20), 3.2, 2.0, z=2, tip='legtip', tip_r=1.4)
        leg_pair(sp, 'legs', (42, 36), (31, 34), (32, 26), 2.2, 1.8, z=2.2)
        # the abdomen fills the view from behind: two side spots and the arrowhead knot
        sp.ellipse('abdomen', cx, 52, 15, 17, z=3)
        sp.ellipse('spots', cx - 9.5, 52, 2.6, 3.6, z=3.5, kind='mark')
        sp.ellipse('spots', cx + 9.5, 52, 2.6, 3.6, z=3.5, kind='mark')
        sp.poly('arrow', [(cx, 62), (cx - 5, 53), (cx, 56), (cx + 5, 53)], z=3.6, kind='mark')
        sp.poly('lure', [(cx - 4.5, 76), (cx + 4.5, 76), (cx, 86)], z=5, kind='round', center=(cx, 79), radii=(5, 6))
        sp.ellipse('lure', cx, 76, 4.6, 1.8, z=5.1)


def band(sp, key, a, b, w=1.4, z=9):
    sp.limb(key, [a, b], w, w, z=z, kind='mark', inner=False)


def draw_tensilk(sp, view):
    if view == 'front':
        # the stretched strand held up between the hooked forelegs, a knot in the middle
        sp.strand('silk', [(25, 42), (48, 45), (71, 42)])
        sp.ellipse('knot', 48, 45, 1.6, 1.3, z=9, kind='mark')
        # rear anchors and middle walking legs
        leg_pair(sp, 'legs', (42, 66), (30, 70), (26, 78), 3.4, 2.8, z=1)
        leg_pair(sp, 'legs', (43, 64), (34, 66), (33, 76), 2.4, 2.0, z=1.2)
        # yellow teardrop abdomen, three spring bands, tilted up behind the head
        sp.ellipse('abdomen', 57, 52, 10, 12.5, z=2, rot=38)
        sp.poly('abdomen', [(60, 44), (72, 34), (64, 47)], z=2.01, kind='round', center=(66, 40), radii=(5, 6))
        band(sp, 'band', (52, 47), (61, 56))
        band(sp, 'band', (56, 43), (65, 52))
        band(sp, 'band', (61, 40), (68, 47))
        # the four elongated forelegs, hooked tips gripping the strand
        sp.limb('legs', [(41, 58), (33, 52), (27, 44), (25, 41)], 2.3, 1.6, z=4)
        sp.limb('legs', [(43, 57), (36, 48), (31, 43), (30, 40)], 2.0, 1.5, z=3.5)
        sp.limb('legs', [(55, 58), (63, 52), (69, 44), (71, 41)], 2.3, 1.6, z=4)
        sp.limb('legs', [(53, 57), (60, 48), (65, 43), (66, 40)], 2.0, 1.5, z=3.5)
        # rounded head, V-shaped goggle brow, two expressive eyes
        sp.ellipse('head', 48, 62, 9.5, 8.5, z=5)
        sp.poly('band', [(39, 56), (48, 60.5), (57, 56), (57, 58.2), (48, 63), (39, 58.2)], z=6, kind='mark')
        sp.ellipse('eye', 44, 63.2, 2.8, 3.2, z=7, kind='eye')
        sp.ellipse('eye', 52, 63.2, 2.8, 3.2, z=7, kind='eye')
        sp.dot('band', 47, 68, 3, 1)
    else:
        sp.strand('silk', [(25, 34), (48, 37), (71, 34)])
        leg_pair(sp, 'legs', (42, 66), (29, 70), (25, 79), 3.4, 2.8, z=1)
        leg_pair(sp, 'legs', (43, 62), (33, 64), (31, 75), 2.4, 2.0, z=1.2)
        sp.ellipse('head', 48, 50, 8.5, 7, z=1.5)
        leg_pair(sp, 'legs', (43, 50), (33, 44), (25, 34), 2.3, 1.6, z=2)
        leg_pair(sp, 'legs', (45, 48), (37, 40), (31, 33), 2.0, 1.5, z=1.8)
        sp.ellipse('abdomen', 48, 63, 11, 13, z=4)
        sp.poly('abdomen', [(42, 72), (48, 82), (54, 72)], z=4.01, kind='round', center=(48, 74), radii=(6, 6))
        band(sp, 'band', (39, 58), (57, 58))
        band(sp, 'band', (38, 64), (58, 64))
        band(sp, 'band', (40, 70), (56, 70))


def draw_triarac(sp, view):
    cx = 48
    if view == 'front':
        # stance legs
        leg_pair(sp, 'dark', (40, 62), (27, 71), (22, 85), 3.2, 2.6, z=1, tip='joints', tip_r=1.3)
        leg_pair(sp, 'dark', (43, 64), (36, 76), (34, 86), 3.0, 2.4, z=1.1, tip='joints', tip_r=1.2)
        # the broad triangular abdomen behind, overlapping gunmetal plates
        sp.poly('plate', [(cx, 26), (20, 56), (76, 56)], z=2, kind='round', center=(cx, 44), radii=(28, 15))
        sp.poly('armor', [(cx, 30), (30, 50), (66, 50)], z=2.2, kind='round', center=(cx, 42), radii=(18, 10))
        sp.poly('plate', [(cx, 34), (38, 46), (58, 46)], z=2.3, kind='round', center=(cx, 42), radii=(10, 6))
        # crescent first legs sweeping out
        sp.limb('dark', [(38, 56), (26, 48), (14, 50), (7, 58), (9, 66)], 3.4, 2.0, z=3, tip='joints', tip_r=1.2)
        sp.limb('dark', mirror_pts([(38, 56), (26, 48), (14, 50), (7, 58), (9, 66)]), 3.4, 2.0, z=3, tip='joints', tip_r=1.2)
        sp.ellipse('joints', 26, 48.5, 1.6, 1.6, z=3.1).ellipse('joints', 70, 48.5, 1.6, 1.6, z=3.1)
        # the wedge head with its pointed brow and narrow red eyes
        sp.poly('armor', [(36, 53), (60, 53), (56, 66), (40, 66)], z=4, kind='round', center=(cx, 58), radii=(12, 7))
        sp.poly('dark', [(36, 52), (cx, 57), (60, 52), (cx, 49)], z=5, kind='flat')
        sp.ellipse('eye', 43.5, 58.8, 2.6, 1.1, z=6, kind='eye', rot=18)
        sp.ellipse('eye', 52.5, 58.8, 2.6, 1.1, z=6, kind='eye', rot=-18)
        # second pair holds the triangular web; three bright lines converge on it
        leg_pair(sp, 'dark', (42, 63), (36, 68), (35, 73), 2.2, 1.8, z=6.5, tip='joints', tip_r=1.0)
        sp.strand('silk', [(35, 73), (61, 73), (48, 84), (35, 73)])
        sp.strand('silk', [(35, 73), (48, 67)]).strand('silk', [(61, 73), (48, 67)]).strand('silk', [(48, 84), (48, 67)])
    else:
        leg_pair(sp, 'dark', (40, 58), (26, 68), (20, 85), 3.2, 2.6, z=1, tip='joints', tip_r=1.3)
        leg_pair(sp, 'dark', (43, 60), (35, 74), (32, 86), 3.0, 2.4, z=1.1, tip='joints', tip_r=1.2)
        sp.poly('armor', [(36, 30), (60, 30), (56, 40), (40, 40)], z=1.5, kind='round', center=(cx, 35), radii=(12, 5))
        sp.limb('dark', [(38, 44), (24, 36), (12, 40), (6, 50), (8, 60)], 3.4, 2.0, z=2, tip='joints', tip_r=1.2)
        sp.limb('dark', mirror_pts([(38, 44), (24, 36), (12, 40), (6, 50), (8, 60)]), 3.4, 2.0, z=2, tip='joints', tip_r=1.2)
        # the crossbow-stock abdomen fills the view: three overlapping plates
        sp.poly('plate', [(cx, 84), (16, 38), (80, 38)], z=4, kind='round', center=(cx, 56), radii=(32, 24))
        sp.poly('armor', [(cx, 76), (24, 42), (72, 42)], z=4.2, kind='round', center=(cx, 54), radii=(24, 17))
        sp.poly('plate', [(cx, 68), (32, 46), (64, 46)], z=4.3, kind='round', center=(cx, 54), radii=(16, 11))
        sp.poly('armor', [(cx, 60), (40, 50), (56, 50)], z=4.4, kind='round', center=(cx, 53), radii=(8, 5))
        sp.strand('silk', [(16, 38), (48, 30), (80, 38)])


def draw_slingloom(sp, view):
    if view == 'front':
        # two taut threads from the front feet, sparks along them
        sp.strand('silk', [(17, 77), (4, 62)]).strand('silk', [(23, 79), (6, 88)])
        for x, y in ((9, 67), (12, 71), (10, 85), (16, 83), (6, 64)):
            sp.dot('bands', x, y)
        # swept-back short legs, a powerful rear pair
        sp.limb('legs', [(42, 72), (52, 76), (60, 80)], 3.0, 2.4, z=1)
        sp.limb('legs', [(40, 73), (46, 79), (52, 82)], 2.6, 2.0, z=1.1)
        sp.limb('legs', [(38, 73), (36, 79), (40, 82)], 2.4, 2.0, z=3)
        sp.limb('legs', [(34, 72), (24, 75), (17, 77)], 2.4, 1.8, z=3)
        sp.limb('legs', [(36, 74), (28, 78), (23, 79)], 2.4, 1.8, z=3.1)
        # the lightning-bolt abdomen raised behind
        sp.poly('body', [(40, 66), (58, 55), (54, 52), (70, 41), (66, 39), (86, 22), (73, 42), (77, 44), (60, 58), (64, 60), (46, 72)],
                z=2, kind='round', center=(62, 47), radii=(22, 22))
        band(sp, 'bands', (53, 56), (58, 64), w=2.0, z=2.5)
        band(sp, 'bands', (63, 46), (67, 52), w=2.0, z=2.5)
        band(sp, 'bands', (72, 36), (75, 42), w=1.8, z=2.5)
        # the low head in a sprint start: goggles, big cyan eyes, three windblown tufts
        sp.poly('body', [(40, 58), (52, 50), (48, 57)], z=3.5, kind='flat')
        sp.poly('body', [(42, 61), (56, 56), (50, 61)], z=3.5, kind='flat')
        sp.poly('body', [(43, 64), (57, 62), (50, 66)], z=3.5, kind='flat')
        sp.ellipse('body', 37, 67, 9.5, 7.5, z=4)
        sp.poly('goggle', [(27, 63), (47, 63), (47, 69), (27, 69)], z=5, kind='mark')
        sp.ellipse('eye', 32, 66, 3.4, 3.2, z=6, kind='eye')
        sp.ellipse('eye', 41.5, 66, 3.4, 3.2, z=6, kind='eye')
        sp.dot('pupil', 31, 66, 2, 2).dot('pupil', 40, 66, 2, 2)
    else:
        sp.ellipse('body', 48, 76, 9, 6.5, z=1)
        sp.poly('goggle', [(39, 74), (57, 74), (57, 78), (39, 78)], z=1.5, kind='mark')
        leg_pair(sp, 'legs', (42, 74), (32, 76), (24, 84), 2.6, 2.0, z=2)
        leg_pair(sp, 'legs', (43, 72), (31, 70), (22, 74), 2.4, 1.8, z=2)
        leg_pair(sp, 'legs', (44, 70), (36, 62), (30, 62), 2.2, 1.6, z=2)
        sp.poly('body', [(38, 74), (52, 60), (46, 58), (60, 42), (54, 40), (64, 18), (66, 38), (72, 40), (60, 58), (64, 60), (52, 78)],
                z=3, kind='round', center=(54, 50), radii=(16, 28))
        band(sp, 'bands', (44, 66), (56, 68), w=2.0, z=3.5)
        band(sp, 'bands', (52, 50), (63, 52), w=2.0, z=3.5)
        band(sp, 'bands', (58, 34), (66, 35), w=1.8, z=3.5)
        sp.strand('silk', [(24, 84), (8, 92)]).strand('silk', [(72, 84), (88, 92)])


def spiral_pts(cx, cy, r, turns=2.2, n=60, a0=0.0):
    return [(cx + math.cos(a0 + t * 2 * math.pi * turns) * r * t, cy + math.sin(a0 + t * 2 * math.pi * turns) * r * t * 0.95)
            for t in (i / n for i in range(1, n + 1))]


def draw_loomlet(sp, view):
    if view == 'front':
        leg_pair(sp, 'body', (42, 68), (33, 72), (30, 78), 2.6, 2.2, z=1, tip='feet', tip_r=1.7)
        leg_pair(sp, 'body', (43, 66), (36, 66), (34, 76), 2.4, 2.0, z=1.1, tip='feet', tip_r=1.6)
        # the embroidery-hoop abdomen behind: brown rim, cream spiral, central knot
        sp.ellipse('rim', 48, 51, 15, 14, z=2)
        sp.ellipse('body', 48, 51, 12.5, 11.5, z=2.1)
        sp.strand('spiral', spiral_pts(48, 51, 11, 2.4))
        # rear legs handle the spinneret threads
        leg_pair(sp, 'body', (40, 58), (32, 52), (31, 44), 2.2, 1.8, z=1.5, tip='feet', tip_r=1.4)
        # round chestnut head, curled tuft, pale cheeks, glossy eyes
        sp.ellipse('body', 48, 63, 10, 8.8, z=4)
        sp.limb('body', [(48, 55.5), (49, 51), (52.5, 50), (53, 53)], 2.0, 1.4, z=3.9)
        sp.ellipse('cheek', 41.5, 66, 2.4, 1.6, z=5, kind='mark').ellipse('cheek', 54.5, 66, 2.4, 1.6, z=5, kind='mark')
        sp.ellipse('eye', 44.2, 62.5, 3.1, 3.6, z=6, kind='eye').ellipse('eye', 51.8, 62.5, 3.1, 3.6, z=6, kind='eye')
        # forelegs raised, holding a little round web
        sp.limb('body', [(41, 67), (37, 71), (42, 74)], 2.2, 1.8, z=6.5, tip='feet', tip_r=1.3)
        sp.limb('body', mirror_pts([(41, 67), (37, 71), (42, 74)]), 2.2, 1.8, z=6.5, tip='feet', tip_r=1.3)
        sp.strand('spiral', [(48 + 5 * math.cos(t / 10 * 2 * math.pi), 74 + 4 * math.sin(t / 10 * 2 * math.pi)) for t in range(11)])
        for k in range(4):
            a = k * math.pi / 4
            sp.strand('spiral', [(48 + 5 * math.cos(a), 74 + 4 * math.sin(a)), (48 - 5 * math.cos(a), 74 - 4 * math.sin(a))])
    else:
        sp.ellipse('body', 48, 46, 8.5, 7, z=1)
        sp.limb('body', [(48, 39.5), (49, 35), (52.5, 34), (53, 37)], 2.0, 1.4, z=1)
        leg_pair(sp, 'body', (40, 64), (30, 70), (27, 79), 2.6, 2.2, z=1.2, tip='feet', tip_r=1.7)
        leg_pair(sp, 'body', (40, 58), (30, 58), (26, 68), 2.4, 2.0, z=1.2, tip='feet', tip_r=1.6)
        leg_pair(sp, 'body', (42, 52), (33, 48), (30, 54), 2.2, 1.8, z=1.2, tip='feet', tip_r=1.4)
        sp.ellipse('rim', 48, 62, 16, 15, z=3)
        sp.ellipse('body', 48, 62, 13.5, 12.5, z=3.1)
        sp.strand('spiral', spiral_pts(48, 62, 12, 2.6))
        sp.ellipse('spiral', 48, 62, 2.2, 2.0, z=4, kind='mark')


def draw_bolaselle(sp, view):
    if view == 'front':
        # the looping thread from the raised foreleg down to the glowing bolas
        sp.strand('thread', [(21, 21), (14, 24), (10, 32), (11, 41), (15, 47), (15, 53)])
        sp.glassball('drop', 15, 59, 5.6, alpha=170, rim='droprim')
        sp.dot('glint', 13, 57).dot('glint', 12, 58).dot('glint', 14, 58).dot('glint', 13, 59).dot('glint', 13, 56)
        # six rear legs: the dancer on tiptoe
        for root, knee, foot in (((48, 66), (38, 74), (34, 86)), ((52, 68), (46, 78), (45, 87)), ((58, 68), (62, 78), (60, 87)),
                                 ((62, 66), (70, 74), (73, 86)), ((60, 64), (74, 66), (80, 76)), ((50, 64), (40, 66), (31, 72))):
            sp.limb('legs', [root, knee, foot], 2.0, 1.4, z=1)
        # pearl-pink abdomen with a heart and a scalloped hem like a layered dress
        sp.ellipse('abdomen', 56, 55, 15, 14, z=2)
        for k in range(6):
            sp.ellipse('frill', 44 + k * 4.8, 67.5 - abs(k - 2.5) * 0.9, 3.0, 2.4, z=2.2)
        sp.poly('heart', [(56, 61), (50, 54.5), (50.5, 51.5), (53, 50), (56, 52.5), (59, 50), (61.5, 51.5), (62, 54.5)], z=2.5,
                kind='round', center=(56, 55), radii=(6, 6))
        # swept-back crests and the tilted cream face
        sp.poly('abdomen', [(42, 38), (58, 28), (52, 37)], z=2.8, kind='flat')
        sp.poly('abdomen', [(44, 41), (62, 35), (54, 42)], z=2.8, kind='flat')
        sp.ellipse('face', 40, 46, 9.5, 8.8, z=3, rot=-10)
        sp.ellipse('eye', 36.2, 46.5, 3.0, 3.8, z=4, kind='eye').ellipse('eye', 44, 45.2, 3.0, 3.8, z=4, kind='eye')
        sp.dot('pupil', 36, 47, 1, 2).dot('pupil', 44, 46, 1, 2)
        sp.ellipse('abdomen', 33, 51, 1.8, 1.1, z=4, kind='mark').ellipse('abdomen', 47, 50, 1.8, 1.1, z=4, kind='mark')
        # the raised foreleg holds the line; the other guides it
        sp.limb('legs', [(35, 50), (27, 38), (21, 21)], 2.0, 1.5, z=5)
        sp.limb('legs', [(37, 53), (27, 54), (20, 46)], 2.0, 1.5, z=5)
    else:
        sp.strand('thread', [(28, 26), (18, 30), (12, 40), (14, 50), (16, 56)])
        sp.glassball('drop', 16, 62, 5.6, alpha=170, rim='droprim')
        sp.dot('glint', 14, 60).dot('glint', 13, 61).dot('glint', 15, 61).dot('glint', 14, 62).dot('glint', 14, 59)
        sp.ellipse('face', 48, 40, 9, 8, z=1)
        sp.poly('abdomen', [(44, 36), (60, 22), (54, 34)], z=1.1, kind='flat')
        sp.poly('abdomen', [(48, 38), (66, 30), (58, 40)], z=1.1, kind='flat')
        sp.limb('legs', [(43, 40), (36, 32), (28, 26)], 2.0, 1.5, z=1.2)
        for root, knee, foot in (((40, 66), (30, 74), (28, 87)), ((44, 70), (40, 80), (40, 88)), ((52, 70), (56, 80), (56, 88)),
                                 ((56, 66), (66, 74), (68, 87)), ((58, 58), (72, 58), (78, 70)), ((38, 58), (26, 60), (22, 70))):
            sp.limb('legs', [root, knee, foot], 2.0, 1.4, z=1.5)
        sp.ellipse('abdomen', 48, 58, 16, 15, z=3)
        for k in range(7):
            sp.ellipse('frill', 33 + k * 5, 71 - abs(k - 3) * 1.2, 3.0, 2.5, z=3.2)
        sp.poly('heart', [(48, 66), (41, 58.5), (41.5, 54.5), (44.5, 53), (48, 56), (51.5, 53), (54.5, 54.5), (55, 58.5)], z=3.5,
                kind='round', center=(48, 59), radii=(7, 7))


def draw_ogranet(sp, view):
    net = [(17, 67), (57, 61), (63, 85), (23, 91)]

    def net_strands(corners):
        a, b, c, d = corners
        for t in (0, 0.25, 0.5, 0.75, 1):
            sp.strand('net', [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), (d[0] + (c[0] - d[0]) * t, d[1] + (c[1] - d[1]) * t)])
            sp.strand('net', [(a[0] + (d[0] - a[0]) * t, a[1] + (d[1] - a[1]) * t), (b[0] + (c[0] - b[0]) * t, b[1] + (c[1] - b[1]) * t)])
    if view == 'front':
        sp.strand('net', [(70, 0), (68, 9)])
        # hind legs reach back and up like branches
        sp.limb('limbs', [(62, 20), (74, 14), (80, 2)], 2.0, 1.3, z=1)
        sp.limb('limbs', [(64, 24), (78, 26), (86, 34)], 2.0, 1.3, z=1)
        sp.limb('limbs', [(58, 18), (52, 8), (46, 2)], 2.0, 1.3, z=1)
        sp.limb('limbs', [(60, 30), (74, 38), (78, 48)], 2.0, 1.3, z=1)
        # the stick-like body: jagged abdomen high, thorax down to the head
        sp.poly('bark', [(64, 8), (72, 14), (70, 22), (73, 26), (66, 34), (58, 38), (54, 34), (58, 26), (56, 20), (60, 14)], z=2,
                kind='round', center=(64, 23), radii=(9, 15))
        for x, y in ((64, 16), (61, 25), (66, 28)):
            sp.ellipse('spots', x, y, 1.3, 1.1, z=2.5, kind='mark')
        sp.ellipse('bark', 51, 41, 5.5, 8, z=2.6, rot=35)
        # four crooked long forelegs hold the net forward and down
        net_strands(net)
        sp.limb('limbs', [(44, 46), (30, 48), (24, 56), (17, 67)], 2.2, 1.4, z=3)
        sp.limb('limbs', [(45, 50), (36, 66), (30, 78), (23, 91)], 2.2, 1.4, z=3)
        sp.limb('limbs', [(50, 46), (60, 48), (60, 54), (57, 61)], 2.2, 1.4, z=3)
        sp.limb('limbs', [(51, 50), (62, 64), (66, 74), (63, 85)], 2.2, 1.4, z=3)
        # small head, two huge amber-white eyes, dark tusks
        sp.ellipse('bark', 43, 51, 8, 7, z=4)
        sp.ellipse('eye', 39.3, 50.5, 3.7, 4.0, z=5, kind='round')
        sp.ellipse('eye', 47, 49.5, 3.7, 4.0, z=5, kind='round')
        sp.ellipse('pupil', 39.6, 51, 1.6, 1.8, z=6, kind='eye').ellipse('pupil', 47.3, 50, 1.6, 1.8, z=6, kind='eye')
        sp.poly('tusk', [(39, 56), (42, 56), (40, 61)], z=6, kind='mark').poly('tusk', [(45, 56), (48, 55.5), (47, 60.5)], z=6, kind='mark')
    else:
        sp.strand('net', [(48, 0), (48, 9)])
        net_strands([(20, 70), (76, 70), (72, 92), (24, 92)])
        for pts in (((44, 40), (30, 34), (20, 22)), ((44, 46), (28, 50), (20, 70)), ((46, 52), (36, 70), (24, 92))):
            sp.limb('limbs', list(pts), 2.2, 1.4, z=1)
            sp.limb('limbs', mirror_pts(list(pts)), 2.2, 1.4, z=1)
        sp.limb('limbs', [(46, 20), (36, 8), (30, 2)], 2.0, 1.3, z=1).limb('limbs', mirror_pts([(46, 20), (36, 8), (30, 2)]), 2.0, 1.3, z=1)
        sp.ellipse('bark', 48, 56, 7, 6, z=2)
        sp.ellipse('bark', 48, 46, 6, 9, z=2.5)
        sp.poly('bark', [(48, 8), (56, 16), (54, 26), (57, 32), (50, 40), (46, 40), (39, 32), (42, 26), (40, 16)], z=3,
                kind='round', center=(48, 24), radii=(9, 16))
        for x, y in ((46, 16), (50, 22), (46, 28), (51, 33)):
            sp.ellipse('spots', x, y, 1.3, 1.1, z=3.5, kind='mark')


def draw_hatchit(sp, view):
    if view == 'front':
        sp.ellipse('hole', 48, 80, 19, 4.5, z=0, kind='mark')
        # the raised lid behind: an earthy plate with moss and a blade of grass
        sp.poly('moss', [(55, 52), (57, 40), (58.5, 52)], z=1, kind='flat')
        sp.ellipse('plate', 48, 57, 16, 7.5, z=1.2)
        sp.ellipse('moss', 41, 55.5, 4.5, 2.2, z=1.5, kind='mark').ellipse('moss', 53, 58, 3.5, 1.8, z=1.5, kind='mark')
        sp.limb('moss', [(56, 54), (57.5, 44), (60, 38)], 1.6, 1.0, z=1.6)
        # sturdy short digging legs; the first pair are shovels
        leg_pair(sp, 'body', (41, 71), (32, 71), (29, 78), 3.4, 3.0, z=2)
        leg_pair(sp, 'body', (43, 68), (35, 65), (31, 70), 3.0, 2.6, z=1.8)
        sp.ellipse('body', 48, 70, 12, 8.5, z=3)
        sp.ellipse('body', 37.5, 77, 4.2, 2.6, z=4, rot=-15).ellipse('body', 58.5, 77, 4.2, 2.6, z=4, rot=15)
        # the grumpy face: brow, tiny eyes, ivory mouthparts
        sp.poly('brow', [(41, 67), (47, 70), (47, 71.5), (41, 69)], z=5, kind='mark')
        sp.poly('brow', [(55, 67), (49, 70), (49, 71.5), (55, 69)], z=5, kind='mark')
        sp.dot('eye', 44, 71, 2, 2).dot('eye', 51, 71, 2, 2)
        sp.poly('ivory', [(45, 75), (47, 75), (46, 79)], z=5, kind='flat').poly('ivory', [(49, 75), (51, 75), (50, 79)], z=5, kind='flat')
    else:
        sp.ellipse('hole', 48, 82, 21, 5, z=0, kind='mark')
        leg_pair(sp, 'body', (40, 72), (30, 74), (26, 81), 3.4, 3.0, z=1)
        leg_pair(sp, 'body', (40, 66), (30, 64), (26, 70), 3.0, 2.6, z=1)
        sp.ellipse('body', 48, 74, 13, 8, z=1.5)
        sp.ellipse('plate', 48, 62, 17, 13, z=3)
        sp.ellipse('moss', 41, 58, 5, 3, z=3.5, kind='mark').ellipse('moss', 54, 66, 4, 2.5, z=3.5, kind='mark')
        sp.ellipse('moss', 47, 69, 3, 1.8, z=3.5, kind='mark')
        sp.limb('moss', [(53, 56), (55, 46), (58, 40)], 1.6, 1.0, z=3.6)


def draw_bastilid(sp, view):
    cx = 48

    def disc(cy, r, ry, z, grooves):
        for k in range(18):
            a = 2 * math.pi * k / 18
            sp.ellipse('steel', cx + math.cos(a) * r, cy + math.sin(a) * ry, 3.2, 3.0, z=z)
        sp.ellipse('steel', cx, cy, r, ry, z=z + 0.01)
        sp.ellipse('steeldark', cx, cy, r * 0.82, ry * 0.82, z=z + 0.02)
        sp.ellipse('steel', cx, cy, r * 0.74, ry * 0.74, z=z + 0.03)
        if grooves:
            for k in range(12):
                a = 2 * math.pi * k / 12 + 0.13
                sp.strand('steeldark', [(cx + math.cos(a) * r * 0.25, cy + math.sin(a) * ry * 0.25),
                                         (cx + math.cos(a) * r * 0.72, cy + math.sin(a) * ry * 0.72)])
        sp.strand('gold', [(cx + math.cos(t / 24 * 2 * math.pi) * r * 0.5, cy + math.sin(t / 24 * 2 * math.pi) * ry * 0.5) for t in range(25)])
        sp.poly('gold', [(cx, cy - 5), (cx + 5, cy), (cx, cy + 5), (cx - 5, cy)], z=z + 0.05, kind='round', center=(cx, cy), radii=(5, 5))
        sp.poly('steeldark', [(cx, cy - 2.4), (cx + 2.4, cy), (cx, cy + 2.4), (cx - 2.4, cy)], z=z + 0.06, kind='mark')
    if view == 'front':
        disc(44, 27, 23, 1, grooves=False)
        # thick segmented legs, middle ones load-bearing
        for root, knee, foot in (((38, 66), (20, 68), (10, 87)), ((40, 70), (28, 78), (24, 89)), ((43, 72), (37, 81), (36, 90))):
            sp.limb('steeldark', [root, knee, foot], 4.6, 3.6, z=2, tip='gold', tip_r=1.4)
            sp.limb('steeldark', mirror_pts([root, knee, foot]), 4.6, 3.6, z=2, tip='gold', tip_r=1.4)
        sp.ellipse('gold', 20, 68, 1.8, 1.8, z=2.1).ellipse('gold', 76, 68, 1.8, 1.8, z=2.1)
        # head beneath the visor, two amber eyes
        sp.ellipse('steeldark', cx, 70, 11.5, 7.5, z=3)
        sp.poly('visor', [(35, 66), (61, 66), (58, 70.5), (38, 70.5)], z=4, kind='flat')
        sp.ellipse('eye', 43.5, 72.5, 2.3, 1.3, z=5, kind='eye').ellipse('eye', 52.5, 72.5, 2.3, 1.3, z=5, kind='eye')
        # shield forelegs folded in front
        sp.ellipse('steel', 33, 76, 6.5, 8.5, z=6, rot=25).ellipse('steel', 63, 76, 6.5, 8.5, z=6, rot=-25)
        sp.ellipse('gold', 33, 76, 1.6, 2.2, z=6.2, rot=25, kind='mark').ellipse('gold', 63, 76, 1.6, 2.2, z=6.2, rot=-25, kind='mark')
    else:
        for root, knee, foot in (((30, 66), (16, 70), (8, 88)), ((34, 72), (24, 80), (20, 90)), ((40, 76), (34, 84), (33, 91)),
                                 ((32, 56), (16, 54), (8, 62))):
            sp.limb('steeldark', [root, knee, foot], 4.6, 3.6, z=1, tip='gold', tip_r=1.4)
            sp.limb('steeldark', mirror_pts([root, knee, foot]), 4.6, 3.6, z=1, tip='gold', tip_r=1.4)
        disc(58, 31, 27, 3, grooves=True)


def draw_pursnare(sp, view):
    # a silken sleeve like a haunted tree root: wavy sides, a ragged opening, roots flaring at the foot
    sleeve = [(28, 95), (34, 92), (37, 86), (35, 78), (37.5, 70), (36, 62), (38, 54), (37, 48), (40, 44), (43, 41), (45.5, 45),
              (48, 40), (50.5, 45), (53, 41), (56, 44), (59, 48), (60, 54), (58, 62), (60.5, 70), (59, 78), (61, 86), (63, 92), (69, 95)]

    def roots():
        sp.limb('sleeve', [(37, 90), (31, 93), (24, 95)], 3.0, 1.6, z=0.9)
        sp.limb('sleeve', [(60, 90), (67, 93), (74, 95)], 3.0, 1.6, z=0.9)
        sp.limb('sleeve', [(45, 92), (41, 95)], 2.4, 1.6, z=0.9)
    if view == 'front':
        roots()
        sp.poly('sleeve', sleeve, z=1, kind='flat', center=(48, 68), radii=(13, 27))
        # tears: folded legs glimpsed inside; a knot-shaped tear with glowing seams
        sp.ellipse('tear', 43, 66, 2.2, 3.4, z=1.5, kind='mark').ellipse('tear', 54, 80, 2.4, 3.6, z=1.5, kind='mark')
        sp.ellipse('tear', 49, 56, 2.6, 2.0, z=1.5, kind='mark')
        sp.strand('seam', [(46.5, 56), (49, 53.5), (51.5, 56), (49, 58.5), (46.5, 56)])
        sp.strand('seam', [(41, 86), (42, 74), (41, 64)], alpha=190).strand('seam', [(56, 92), (55, 72), (56, 60)], alpha=190)
        # long blade-like forelegs with violet joints
        sp.limb('body', [(43, 40), (28, 26), (13, 40), (10, 47)], 3.0, 1.2, z=2)
        sp.limb('body', mirror_pts([(43, 40), (28, 26), (13, 40), (10, 47)]), 3.0, 1.2, z=2)
        sp.ellipse('joint', 28, 26, 1.7, 1.7, z=2.1).ellipse('joint', 68, 26, 1.7, 1.7, z=2.1)
        # the head emerges from the ragged opening: small glowing eyes, long ivory-violet fangs
        sp.ellipse('body', 48, 37, 8.5, 7, z=3)
        sp.poly('body', [(41, 34), (48, 27), (55, 34)], z=3.1, kind='flat')
        for x, y in ((45, 35), (51, 35), (47, 33), (49, 33)):
            sp.dot('eye', x, y)
        sp.poly('fang', [(43.5, 41), (46.5, 41), (45, 51)], z=4, kind='flat').poly('fang', [(49.5, 41), (52.5, 41), (51, 51)], z=4, kind='flat')
    else:
        sp.limb('body', [(43, 44), (28, 30), (13, 44), (10, 51)], 3.0, 1.2, z=0.5)
        sp.limb('body', mirror_pts([(43, 44), (28, 30), (13, 44), (10, 51)]), 3.0, 1.2, z=0.5)
        sp.ellipse('joint', 28, 30, 1.7, 1.7, z=0.6).ellipse('joint', 68, 30, 1.7, 1.7, z=0.6)
        sp.ellipse('body', 48, 40, 9, 7.5, z=0.8)
        roots()
        sp.poly('sleeve', [(28, 95), (34, 92), (37, 84), (35, 74), (37, 64), (35.5, 54), (38, 47), (44, 45), (52, 45), (58, 47),
                           (60.5, 54), (59, 64), (61, 74), (59, 84), (62, 92), (68, 95)], z=1, kind='flat', center=(48, 70), radii=(14, 25))
        sp.ellipse('tear', 44, 70, 2.4, 3.6, z=1.5, kind='mark').ellipse('tear', 53, 60, 2.2, 3.0, z=1.5, kind='mark')
        sp.strand('seam', [(40, 90), (41, 66), (40, 50)], alpha=190).strand('seam', [(57, 88), (56, 64), (57, 50)], alpha=190)
        sp.strand('seam', [(46, 80), (48, 78), (50, 80), (48, 82), (46, 80)])


def ripple(sp, cx, cy, rx, ry):
    sp.strand('ripple', [(cx + math.cos(t / 16 * 2 * math.pi) * rx, cy + math.sin(t / 16 * 2 * math.pi) * ry) for t in range(17)], alpha=200)


def draw_skimlet(sp, view):
    feet = [(18, 75), (26, 78), (36, 80), (42, 81)]
    if view == 'front':
        for x, y in feet + mirror_pts(feet):
            ripple(sp, x, y + 1, 4.5, 1.4)
        for (x, y), root in zip(feet, ((40, 69), (41, 70), (43, 71), (45, 71))):
            sp.limb('body', [root, ((root[0] + x) / 2, root[1] + 1), (x, y)], 1.8, 1.4, z=1, tip='pad', tip_r=1.6)
            sp.limb('body', mirror_pts([root, ((root[0] + x) / 2, root[1] + 1), (x, y)]), 1.8, 1.4, z=1, tip='pad', tip_r=1.6)
        sp.ellipse('body', 48, 64, 6.5, 4.5, z=1.5)
        sp.ellipse('body', 48, 70, 11.5, 6, z=2)
        sp.ellipse('stripe', 39, 70, 2.8, 1.1, z=2.5, kind='mark').ellipse('stripe', 57, 70, 2.8, 1.1, z=2.5, kind='mark')
        sp.ellipse('body', 48, 69, 7, 6, z=3)
        sp.ellipse('eye', 45.2, 68.2, 2.1, 2.5, z=4, kind='eye').ellipse('eye', 50.8, 68.2, 2.1, 2.5, z=4, kind='eye')
        sp.dot('eye', 47, 72, 2, 1)
        # the front pair reaches forward
        sp.limb('body', [(43, 71), (39, 75), (41, 79)], 1.8, 1.4, z=4, tip='pad', tip_r=1.4)
        sp.limb('body', mirror_pts([(43, 71), (39, 75), (41, 79)]), 1.8, 1.4, z=4, tip='pad', tip_r=1.4)
    else:
        for x, y in feet + mirror_pts(feet):
            ripple(sp, x, y + 1, 4.5, 1.4)
        sp.ellipse('body', 48, 64, 6, 4, z=0.5)
        for (x, y), root in zip(feet, ((40, 70), (41, 72), (43, 73), (45, 74))):
            sp.limb('body', [root, ((root[0] + x) / 2, root[1] + 1), (x, y)], 1.8, 1.4, z=1, tip='pad', tip_r=1.6)
            sp.limb('body', mirror_pts([root, ((root[0] + x) / 2, root[1] + 1), (x, y)]), 1.8, 1.4, z=1, tip='pad', tip_r=1.6)
        sp.ellipse('body', 48, 72, 12, 6.5, z=2)
        sp.ellipse('stripe', 38, 72, 2.6, 1.2, z=2.5, kind='mark').ellipse('stripe', 58, 72, 2.6, 1.2, z=2.5, kind='mark')
        sp.ellipse('body', 48, 74, 6.5, 5, z=3)
        sp.poly('stripe', [(48, 71), (50.2, 75), (48, 77), (45.8, 75)], z=3.5, kind='mark')


def draw_bellubble(sp, view):
    if view == 'front':
        # relaxed thick legs with flipper tips, gold bands of old diving gear
        legs = [((40, 64), (30, 68), (24, 80)), ((42, 67), (35, 75), (33, 86)), ((50, 67), (57, 75), (60, 86)), ((53, 64), (63, 68), (69, 80))]
        for root, knee, foot in legs:
            sp.limb('face', [root, knee, foot], 4.2, 3.4, z=1, tip='face', tip_r=2.6)
            sp.strand('gold', [((root[0] + knee[0]) / 2 - 1.5, (root[1] + knee[1]) / 2 - 1), ((root[0] + knee[0]) / 2 + 1.5, (root[1] + knee[1]) / 2 + 1)])
        sp.limb('face', [(39, 60), (28, 58), (20, 62)], 3.8, 3.0, z=1, tip='face', tip_r=2.4)
        sp.limb('face', [(55, 59), (66, 56), (74, 60)], 3.8, 3.0, z=1, tip='face', tip_r=2.4)
        # broad round face, enormous glossy eyes, cream cheeks
        sp.ellipse('face', 47, 60, 12.5, 10.5, z=3)
        sp.ellipse('eye', 42, 59.5, 4.0, 4.6, z=4, kind='eye').ellipse('eye', 52, 59.5, 4.0, 4.6, z=4, kind='eye')
        sp.ellipse('cheek', 37, 65, 2.4, 1.5, z=4, kind='mark').ellipse('cheek', 57, 65, 2.4, 1.5, z=4, kind='mark')
        sp.dot('eye', 46, 66, 2, 1)
        # the navy abdomen raised behind the head, inside its air bubble; pale silk bands basket the lower bubble
        sp.ellipse('navy', 55, 37, 10.5, 10, z=2)
        sp.glassball('bubble', 55, 37, 16.5, alpha=95, rim='bubblerim', z=2.5)
        sp.limb('silk', [(55 + math.cos(math.pi * t / 12) * 15.6, 37 + math.sin(math.pi * t / 12) * 10.5) for t in range(13)],
                1.0, 1.0, z=2.6, kind='mark', inner=False)
        for t0 in (0.2, 0.4, 0.6, 0.8):
            a = math.pi * t0
            sp.limb('silk', [(55 + math.cos(a) * 16.2, 37 + math.sin(a) * 15.8), (55 + math.cos(a) * 15.2, 37 + math.sin(a) * 10.2)],
                    1.0, 1.0, z=2.6, kind='mark', inner=False)
        for x, y, r in ((24, 30, 2.2), (30, 18, 1.6), (20, 14, 2.6), (34, 8, 1.4)):
            sp.glassball('bubble', x, y, r, alpha=120, rim='bubblerim')
    else:
        for root, knee, foot in (((40, 70), (28, 76), (22, 86)), ((44, 74), (38, 82), (36, 90)), ((52, 74), (58, 82), (60, 90)),
                                 ((56, 70), (68, 76), (74, 86))):
            sp.limb('face', [root, knee, foot], 4.2, 3.4, z=1, tip='face', tip_r=2.6)
        sp.ellipse('face', 48, 72, 11, 8, z=1.5)
        sp.ellipse('navy', 48, 44, 13, 12.5, z=2)
        sp.glassball('bubble', 48, 44, 20.5, alpha=95, rim='bubblerim')
        for t0 in (0.12, 0.3, 0.5, 0.7, 0.88):
            a = math.pi * t0
            sp.strand('silk', [(48 + math.cos(a) * 20, 44 + math.sin(a) * 19.5), (48 + math.cos(a) * 11, 63)])
        sp.strand('silk', [(48 + math.cos(math.pi * t / 20) * 19.5, 44 + math.sin(math.pi * t / 20) * 13) for t in range(21)])
        for x, y, r in ((22, 22, 2.4), (74, 16, 1.8), (28, 8, 1.6)):
            sp.glassball('bubble', x, y, r, alpha=120, rim='bubblerim')


def draw_pipounce(sp, view):
    if view == 'front':
        # rounded abdomen raised behind in a pounce, three cream marks
        sp.ellipse('fur', 57, 58, 8.5, 7.5, z=1)
        sp.dot('brow', 58, 53, 2, 2).dot('brow', 62, 56, 2, 1)
        # stocky pale-banded legs, black toes; the front pair raised inquisitively
        for root, knee, foot in (((41, 69), (33, 71), (31, 77)), ((44, 70), (39, 74), (38, 78)), ((51, 70), (56, 74), (58, 78)),
                                 ((54, 68), (61, 70), (64, 77))):
            sp.limb('fur', [root, knee, foot], 3.0, 2.6, z=2, tip='toe', tip_r=1.5)
            sp.strand('band', [(knee[0] - 1, knee[1]), (knee[0] + 1, knee[1])])
        sp.limb('fur', [(39, 66), (33, 61), (32, 55)], 3.0, 2.6, z=5, tip='toe', tip_r=1.5)
        sp.limb('fur', [(55, 66), (61, 61), (62, 55)], 3.0, 2.6, z=5, tip='toe', tip_r=1.5)
        sp.strand('band', [(33, 61), (35, 61)]).strand('band', [(60, 61), (62, 61)])
        # the large fuzzy head, two enormous forward eyes, white brows and mouth fur, turquoise mouthparts
        sp.ellipse('fur', 47, 63, 11.5, 10, z=3)
        fluff_ring(sp, 'fur', 47, 62.5, 10.6, 12, 1.6, z=3)
        sp.ellipse('eyerim', 42.5, 62, 4.6, 4.8, z=3.5, kind='mark').ellipse('eyerim', 51.5, 62, 4.6, 4.8, z=3.5, kind='mark')
        sp.ellipse('eye', 42.5, 62, 4.0, 4.2, z=4, kind='eye').ellipse('eye', 51.5, 62, 4.0, 4.2, z=4, kind='eye')
        sp.poly('brow', [(38, 56.5), (44, 55), (46, 57), (39, 58)], z=4.5, kind='flat')
        sp.poly('brow', [(56, 56.5), (50, 55), (48, 57), (55, 58)], z=4.5, kind='flat')
        for x, y in ((41, 53), (53, 53), (45, 52), (49, 52), (39, 55), (55, 55)):
            sp.dot('band', x, y)
        sp.ellipse('brow', 47, 69, 4, 2.4, z=4.2)
        sp.ellipse('mouth', 45.5, 70.5, 1.4, 1.6, z=4.6).ellipse('mouth', 48.5, 70.5, 1.4, 1.6, z=4.6)
    else:
        sp.ellipse('fur', 48, 52, 10.5, 9, z=1)
        fluff_ring(sp, 'fur', 48, 51.5, 9.8, 11, 1.6, z=1)
        sp.poly('brow', [(40, 47), (46, 45.5), (47, 47)], z=1.5, kind='flat').poly('brow', [(56, 47), (50, 45.5), (49, 47)], z=1.5, kind='flat')
        for root, knee, foot in (((40, 66), (31, 69), (29, 77)), ((42, 70), (37, 75), (36, 79)), ((40, 60), (32, 58), (28, 63)),
                                 ((42, 56), (34, 50), (32, 45))):
            sp.limb('fur', [root, knee, foot], 3.0, 2.6, z=2, tip='toe', tip_r=1.5)
            sp.limb('fur', mirror_pts([root, knee, foot]), 3.0, 2.6, z=2, tip='toe', tip_r=1.5)
            sp.strand('band', [(knee[0] - 1, knee[1]), (knee[0] + 1, knee[1])])
            sp.strand('band', [(96 - knee[0] - 1, knee[1]), (96 - knee[0] + 1, knee[1])])
        sp.ellipse('fur', 48, 66, 10.5, 9.5, z=3)
        sp.ellipse('brow', 44, 61, 1.8, 1.8, z=3.5, kind='mark').ellipse('brow', 52, 61, 1.8, 1.8, z=3.5, kind='mark')
        sp.poly('brow', [(48, 66), (50.5, 69), (48, 72), (45.5, 69)], z=3.5, kind='mark')
        sp.ellipse('fur', 48, 69, 1.0, 1.0, z=3.6, kind='mark')


def draw_portiarch(sp, view):
    if view == 'front':
        # the bishop-like abdomen raised behind, a diamond marking
        sp.poly('grey', [(48, 18), (58, 28), (64, 40), (60, 50), (36, 50), (32, 40), (38, 28)], z=1, kind='round', center=(48, 36), radii=(15, 16))
        sp.poly('violet', [(48, 26), (53, 34), (48, 42), (43, 34)], z=1.5, kind='round', center=(48, 34), radii=(5, 8))
        sp.poly('fur', [(48, 30), (50.5, 34), (48, 38), (45.5, 34)], z=1.6, kind='mark')
        # rear pair supports the raised abdomen; four fringed middle legs
        leg_pair(sp, 'grey', (40, 48), (30, 52), (26, 88), 2.6, 2.0, z=0.8, tip='violet', tip_r=1.3)
        for root, knee, foot in (((40, 64), (28, 66), (22, 86)), ((42, 66), (34, 74), (32, 88))):
            sp.limb('grey', [root, knee, foot], 2.6, 2.2, z=2, tip='violet', tip_r=1.3)
            sp.limb('grey', mirror_pts([root, knee, foot]), 2.6, 2.2, z=2, tip='violet', tip_r=1.3)
            for k in (0, 1):
                fx, fy = knee[0] + (foot[0] - knee[0]) * (0.3 + 0.3 * k), knee[1] + (foot[1] - knee[1]) * (0.3 + 0.3 * k)
                sp.strand('fur', [(fx, fy), (fx - 3, fy - 1)]).strand('fur', [(96 - fx, fy), (96 - fx + 3, fy - 1)])
        # Pipounce's face grown elegant: crown of three ivory points, luminous violet eyes
        sp.ellipse('fur', 48, 58, 11, 9.5, z=3)
        sp.poly('crown', [(40, 51), (41, 42), (44.5, 50)], z=2.9, kind='flat')
        sp.poly('crown', [(45.5, 49.5), (48, 39), (50.5, 49.5)], z=2.9, kind='flat')
        sp.poly('crown', [(51.5, 50), (55, 42), (56, 51)], z=2.9, kind='flat')
        sp.ellipse('violet', 43.5, 58, 4.6, 4.8, z=3.5, kind='mark').ellipse('violet', 52.5, 58, 4.6, 4.8, z=3.5, kind='mark')
        sp.ellipse('eye', 43.5, 58, 3.6, 3.9, z=4, kind='eye').ellipse('eye', 52.5, 58, 3.6, 3.9, z=4, kind='eye')
        sp.dot('pupil', 43, 58, 2, 2).dot('pupil', 52, 58, 2, 2)
        # forelegs held in a thoughtful pose under the chin
        sp.limb('grey', [(41, 64), (35, 69), (44, 70)], 2.6, 2.2, z=5, tip='violet', tip_r=1.2)
        sp.limb('grey', mirror_pts([(41, 64), (35, 69), (44, 70)]), 2.6, 2.2, z=5.1, tip='violet', tip_r=1.2)
    else:
        sp.ellipse('fur', 48, 34, 9.5, 8, z=0.5)
        sp.poly('crown', [(41, 30), (42, 21), (45, 29)], z=0.4, kind='flat')
        sp.poly('crown', [(46, 28), (48, 18), (50, 28)], z=0.4, kind='flat')
        sp.poly('crown', [(51, 29), (54, 21), (55, 30)], z=0.4, kind='flat')
        for root, knee, foot in (((40, 66), (26, 70), (20, 88)), ((42, 70), (34, 78), (32, 90)), ((40, 56), (26, 54), (18, 66)),
                                 ((42, 44), (30, 38), (26, 46))):
            sp.limb('grey', [root, knee, foot], 2.6, 2.2, z=1, tip='violet', tip_r=1.3)
            sp.limb('grey', mirror_pts([root, knee, foot]), 2.6, 2.2, z=1, tip='violet', tip_r=1.3)
        sp.poly('grey', [(48, 36), (60, 46), (66, 60), (62, 74), (34, 74), (30, 60), (36, 46)], z=3, kind='round', center=(48, 58), radii=(18, 19))
        sp.poly('violet', [(48, 46), (55, 57), (48, 68), (41, 57)], z=3.5, kind='round', center=(48, 57), radii=(7, 11))
        sp.poly('fur', [(48, 51), (51.5, 57), (48, 63), (44.5, 57)], z=3.6, kind='mark')


def draw_myrmidot(sp, view):
    if view == 'front':   # three-quarter side view, facing left: it walks like an ant
        legs = [((36, 62), (30, 70), (24, 80)), ((40, 62), (38, 72), (36, 81)), ((44, 62), (48, 72), (50, 81)),
                ((38, 63), (34, 72), (30, 81)), ((42, 63), (43, 72), (43, 81)), ((46, 62), (54, 70), (58, 80))]
        for root, knee, foot in legs:
            sp.limb('legs', [root, knee, foot], 2.0, 1.0, z=1)
        # elongated pointed abdomen with the dark-red knot insignia
        sp.ellipse('body', 64, 56, 14, 7, z=2, rot=-10)
        sp.poly('body', [(72, 50), (89, 47), (76, 60)], z=2.01, kind='round', center=(80, 52), radii=(8, 6))
        sp.ellipse('knot', 64, 55.5, 3.2, 2.2, z=2.5, kind='mark', rot=-10)
        # narrow waist and cephalothorax: the illusion of three insect sections
        sp.ellipse('body', 49, 59, 3, 2.4, z=2.2)
        sp.ellipse('body', 39, 60, 7.5, 4.6, z=3)
        sp.ellipse('joints', 33, 60, 1.6, 2.2, z=3.1, kind='mark')
        # small oval head, black mask patches, front legs raised as false antennae
        sp.ellipse('body', 26, 59, 7, 6, z=4)
        sp.ellipse('mask', 23.5, 57.5, 2.8, 2.4, z=5, kind='mark').ellipse('mask', 29.5, 57.5, 2.4, 2.4, z=5, kind='mark')
        sp.dot('glint', 23, 57).dot('glint', 29, 57)
        sp.limb('legs', [(24, 54), (18, 44), (10, 38), (6, 39)], 1.8, 1.1, z=4.5)
        sp.limb('legs', [(28, 54), (26, 42), (20, 34), (17, 34)], 1.8, 1.1, z=3.9)
    else:   # from behind: the pointed abdomen toward the viewer, antennae up
        sp.ellipse('body', 48, 36, 6.5, 5.5, z=1)
        sp.limb('legs', [(45, 32), (40, 22), (34, 14)], 1.8, 1.1, z=0.8).limb('legs', [(51, 32), (56, 22), (62, 14)], 1.8, 1.1, z=0.8)
        sp.ellipse('body', 48, 46, 7, 5, z=1.5)
        for root, knee, foot in (((42, 46), (30, 50), (22, 64)), ((42, 48), (32, 58), (28, 76)), ((43, 50), (38, 64), (36, 82))):
            sp.limb('legs', [root, knee, foot], 2.0, 1.0, z=1.2)
            sp.limb('legs', mirror_pts([root, knee, foot]), 2.0, 1.0, z=1.2)
        sp.ellipse('body', 48, 53, 2.6, 2.2, z=1.8)
        sp.ellipse('body', 48, 66, 11, 12.5, z=3)
        sp.poly('body', [(43, 76), (48, 86), (53, 76)], z=3.01, kind='round', center=(48, 79), radii=(5, 6))
        sp.ellipse('knot', 48, 64, 3.4, 2.4, z=3.5, kind='mark')


def draw_petalurk(sp, view):
    def flower(cx, cy, r, pr, z, rot0=-90):
        for k in range(6):
            a = math.radians(rot0 + k * 60)
            sp.ellipse('petal', cx + math.cos(a) * r, cy + math.sin(a) * r * 0.9, pr, pr * 0.62, z=z, rot=math.degrees(a))
        sp.ellipse('petal', cx, cy, r * 0.8, r * 0.75, z=z + 0.01)
    if view == 'front':
        # the wide flat flower abdomen behind; its golden pollen-center knot shows above the face
        flower(48, 50, 14, 8.5, z=1)
        sp.ellipse('center', 48, 46.5, 5, 4.2, z=1.5)
        for x, y in ((46, 45), (50, 46), (48, 48)):
            sp.dot('face', x, y)
        # slender green stem legs
        for root, foot in (((43, 68), (38, 82)), ((46, 69), (45, 83)), ((50, 69), (51, 83)), ((53, 68), (58, 82))):
            sp.limb('leg', [root, ((root[0] + foot[0]) / 2, root[1] + 7), foot], 1.8, 1.4, z=2)
        # broad, curved, flattened front leg pairs open as if hugging
        for (cx, cy, rot, rx, ry) in ((31, 60, -18, 10.5, 3.6), (32.5, 67.5, 12, 9.5, 3.3)):
            sp.ellipse('petal', cx, cy, rx, ry, z=3, rot=rot)
            sp.ellipse('petal', 96 - cx, cy, rx, ry, z=3, rot=-rot)
        sp.ellipse('petal', 21, 56.5, 2.4, 2.0, z=3.1).ellipse('petal', 75, 56.5, 2.4, 2.0, z=3.1)
        sp.ellipse('petal', 23.5, 70.5, 2.2, 1.9, z=3.1).ellipse('petal', 72.5, 70.5, 2.2, 1.9, z=3.1)
        # small pale face, emerald eyes, pink cheeks
        sp.ellipse('face', 48, 63, 8, 7, z=4)
        sp.ellipse('eye', 45, 62.5, 1.8, 2.3, z=5, kind='eye').ellipse('eye', 51, 62.5, 1.8, 2.3, z=5, kind='eye')
        sp.ellipse('cheek', 42.5, 66, 1.6, 1.0, z=5, kind='mark').ellipse('cheek', 53.5, 66, 1.6, 1.0, z=5, kind='mark')
        sp.dot('cheek', 47, 67, 2, 1)
    else:
        # from behind it is a flower: six petals, the golden knot, tiny green legs
        for root, foot in (((40, 66), (30, 80)), ((44, 70), (40, 84)), ((52, 70), (56, 84)), ((56, 66), (66, 80))):
            sp.limb('leg', [root, ((root[0] + foot[0]) / 2, root[1] + 6), foot], 1.8, 1.4, z=1)
        sp.ellipse('petal', 28, 72, 6, 2.6, z=1.2, rot=20).ellipse('petal', 68, 72, 6, 2.6, z=1.2, rot=-20)
        flower(48, 58, 17, 10, z=2)
        sp.ellipse('center', 48, 58, 6.5, 6, z=3)
        sp.poly('face', [(48, 54), (51.5, 58), (48, 62), (44.5, 58)], z=3.5, kind='mark')
        for x, y in ((45, 55), (51, 56), (46, 61), (51, 61)):
            sp.dot('face', x, y)


DRAW = {'silkbit': draw_silkbit, 'tensilk': draw_tensilk, 'arbaloom': draw_arbaloom, 'triarac': draw_triarac,
        'slingloom': draw_slingloom, 'loomlet': draw_loomlet, 'bolaselle': draw_bolaselle, 'ogranet': draw_ogranet,
        'hatchit': draw_hatchit, 'bastilid': draw_bastilid, 'pursnare': draw_pursnare, 'skimlet': draw_skimlet,
        'bellubble': draw_bellubble, 'pipounce': draw_pipounce, 'portiarch': draw_portiarch, 'myrmidot': draw_myrmidot,
        'petalurk': draw_petalurk}


# =====================================================================================================================
# building: base sprites, shinies by the colour changer, checks, animation
# =====================================================================================================================
def palette_of(look):
    return PALETTES[look]


def shiny_of(look):
    return SHINY[look]


def species_of(look):
    return look.split('-')[0]


def render(look, view):
    sp = Sprite(palette_of(look))
    DRAW[species_of(look)](sp, view)
    return sp.render()


def used_keys(look, view):
    """Every palette key a view draws with: shapes, threads, dots and glass."""
    sp = Sprite(palette_of(look))
    DRAW[species_of(look)](sp, view)
    return ({p['key'] for p in sp.parts} | {s[0] for s in sp.strands} | {d[0] for d in sp.dots} | {g['key'] for g in sp.glass}
            | {g['rim'] for g in sp.glass if g.get('rim')})


def png_bytes(im):
    buf = io.BytesIO()
    im.save(buf, 'PNG', optimize=True)
    return buf.getvalue()


def _hsv_hex(h):
    return colorsys.rgb_to_hsv(*(c / 255.0 for c in rgb(h)))


def _neutral(h):
    return _hsv_hex(h)[1] < 0.15


def _with_hue(hexcol, hue_deg):
    h, s, v = _hsv_hex(hexcol)
    return hexof(tuple(c * 255 for c in colorsys.hsv_to_rgb((hue_deg % 360) / 360.0, s, v)))


def apply_rows(raw, rows):
    """The colour changer over a sprite (PNG or GIF bytes), four swaps per pass."""
    rc = recolour_module()
    out = raw
    for i in range(0, len(rows), 4):
        out = rc.recolour(out, swap=[{'from': r['from'], 'to': r['to']} for r in rows[i:i + 4]])
    return out


_ROWS = {}


def swap_rows(look, view):
    """The colour changer's swaps for one view of a look, calibrated: the changer moves a whole hue group by one offset, so a
    swap's target hue is nudged until the part itself lands on the bible's shiny colour (measured on the result). Only parts
    present in the view get a row; a neutral (white or grey) part gets a row for its light and its grey shades."""
    if (look, view) in _ROWS:
        return _ROWS[(look, view)]
    from sprite_kit import tones
    im, lab, keys = render(look, view)
    raw = png_bytes(im)
    present = set(keys.values()) | used_keys(look, view)
    pal, sh = palette_of(look), shiny_of(look)
    rows = []
    for k, to in sh.items():
        if k not in present:
            continue
        rows.append({'key': k, 'from': pal[k], 'to': to, 'aim': to})
        if _neutral(pal[k]):
            rows.append({'key': k, 'from': hexof(tones(pal[k])['shade']), 'to': to, 'aim': to, 'optional': True})
    # one row per colour group: a second row on a group the first already took does nothing in the same pass, and in a
    # second pass the changer would regroup the recoloured picture (a recoloured part can join another group)
    analysis = recolour_module().analyse(raw)
    seen, kept = set(), []
    for r in rows:
        g = analysis.nearest(r['from']) if analysis else None
        gid = g['id'] if g else ('none', r['from'])
        if gid in seen:
            continue
        seen.add(gid)
        kept.append(r)
    rows = kept
    while len(rows) > 4 and any(r.get('optional') for r in rows):   # a white part's grey shades are the first to give way
        rows.remove(next(r for r in reversed(rows) if r.get('optional')))
    if len(rows) > 4:
        raise SystemExit('%s %s needs %d swaps; the colour changer takes 4 in one pass' % (look, view, len(rows)))
    for _ in range(6):
        shiny = Image.open(io.BytesIO(apply_rows(raw, rows))).convert('RGBA')
        moved = False
        for k in {r['key'] for r in rows}:
            aim = next(r['aim'] for r in rows if r['key'] == k)
            th, ts, _tv = _hsv_hex(aim)
            got = _part_hsv(shiny, lab, keys, k, part_mask(im, lab, keys, k, pal)) if k in keys.values() else None
            if not got or ts < 0.15 or _neutral(pal[k]):
                continue
            d = (got[0] - th * 360 + 180) % 360 - 180
            if abs(d) > 5:
                for r in rows:
                    if r['key'] == k:
                        r['to'] = _with_hue(r['to'], _hsv_hex(r['to'])[0] * 360 - d)
                moved = True
        if not moved:
            break
    _ROWS[(look, view)] = rows
    return rows


def make_shiny(raw, look, view='front'):
    """The shiny of a sprite (PNG or GIF bytes) by the colour changer with the view's calibrated swaps."""
    return apply_rows(raw, swap_rows(look, view))


def part_mask(base, lab, keys, key, palette):
    """The pixels that are a part's own body: inside its label AND, in the base sprite, one of its own four tones (so its
    outline, the threads drawn over it and eye glints are not counted)."""
    from sprite_kit import tones
    t = tones(palette[key])
    own = np.array([[round(c) for c in t[n]] for n in ('light', 'base', 'shade', 'deep')], float)
    a = np.asarray(base.convert('RGBA'), float)[:, :, :3]
    near = (np.abs(a[:, :, None, :] - own[None, None, :, :]).max(-1) <= 2).any(-1)
    return np.isin(lab, [k for k, v in keys.items() if v == key]) & near


def _part_hsv(im, lab, keys, key, mask=None):
    a = np.asarray(im.convert('RGBA'), float)
    sel = np.isin(lab, [k for k, v in keys.items() if v == key]) if mask is None else mask
    px = a[sel]
    px = px[px[:, 3] > 0][:, :3] / 255.0
    if not len(px):
        return None
    hs = np.array([colorsys.rgb_to_hsv(*p) for p in px])
    ang = np.radians(hs[:, 0] * 360)
    w = hs[:, 1] + 1e-6
    hue = math.degrees(math.atan2((np.sin(ang) * w).sum(), (np.cos(ang) * w).sum())) % 360
    return hue, float(hs[:, 1].mean()), float(hs[:, 2].mean()), px.mean(0) * 255


def check_shiny(look, view='front'):
    """[problems] of a look's shiny: every changed part near its shiny colour, every other part unchanged."""
    im, lab, keys = render(look, view)
    shiny = Image.open(io.BytesIO(make_shiny(png_bytes(im), look, view))).convert('RGBA')
    pal, sh = palette_of(look), shiny_of(look)
    also = ALSO.get(species_of(look), set()) | ALSO.get(look, set())
    problems = []
    for key in sorted(set(keys.values())):
        m = part_mask(im, lab, keys, key, pal)
        a = _part_hsv(im, lab, keys, key, m)
        b = _part_hsv(shiny, lab, keys, key, m)
        if not a or not b or key in also:
            continue
        if key in sh:
            th, ts, tv = colorsys.rgb_to_hsv(*(c / 255.0 for c in rgb(sh[key])))
            dh = abs((b[0] - th * 360 + 180) % 360 - 180)
            if ts >= 0.15 and dh > 30:
                problems.append('%s %s: %s hue %.0f, want %.0f' % (look, view, key, b[0], th * 360))
            if ts < 0.15 and b[1] > 0.25:
                problems.append('%s %s: %s sat %.2f, want grey/white' % (look, view, key, b[1]))
            if np.abs(b[3] - a[3]).max() < 12:
                problems.append('%s %s: %s did not change' % (look, view, key))
        else:
            if np.abs(b[3] - a[3]).max() > 10:
                problems.append('%s %s: %s changed (%s -> %s) but should not' % (look, view, key, hexof(a[3]), hexof(b[3])))
    return problems


def gif_bytes(frames, durations):
    buf = io.BytesIO()
    frames[0].save(buf, 'GIF', save_all=True, append_images=frames[1:], duration=durations, loop=0, disposal=2,
                   optimize=False)
    return buf.getvalue()


def animate(im):
    """An idle loop: the sprite breathes up a pixel and back (Gen 5 animated sprites in miniature)."""
    frames, w, h = [], im.size[0], im.size[1]
    for off in (0, 0, -1, -1, 0, 0, 1, 0):
        f = Image.new('RGBA', (w, h), (0, 0, 0, 0))
        f.paste(im, (0, off), im)
        frames.append(f)
    return gif_bytes(frames, [110] * len(frames))


def looks():
    out = [s["id"] for s in D.SPECIES] + [f["id"] for f in D.PETALURK_FORMS if not f.get("base")]
    return out


def build_look(look, sprites_root):
    """Write the eight files of one look; returns {folder: path}."""
    written = {}
    for view in ('front', 'back'):
        im, _, _ = render(look, view)
        raw = png_bytes(im)
        shiny = make_shiny(raw, look, view)
        ani = animate(im)
        ani_shiny = make_shiny(ani, look, view)
        suffix = '' if view == 'front' else '-back'
        for folder, data in (('gen5' + suffix, raw), ('gen5' + suffix + '-shiny', shiny),
                             ('ani' + suffix, ani), ('ani' + suffix + '-shiny', ani_shiny)):
            folder = folder.replace('gen5-back-shiny', 'gen5-back-shiny').replace('gen5-shiny', 'gen5-shiny')
            ext = 'gif' if folder.startswith('ani') else 'png'
            path = Path(sprites_root) / folder / ('%s.%s' % (look, ext))
            path.write_bytes(data)
            written[folder] = path
    return written


def build_all(sprites_root):
    for look in looks():
        build_look(look, sprites_root)


def sheet(path, which=None, scale=3):
    """A contact sheet: front, back, shiny front, shiny back for every look."""
    which = which or looks()
    cell = 96 * scale
    im = Image.new('RGBA', (cell * 4, cell * len(which)), (0, 0, 0, 0))
    for r, look in enumerate(which):
        f, _, _ = render(look, 'front')
        b, _, _ = render(look, 'back')
        fs = Image.open(io.BytesIO(make_shiny(png_bytes(f), look, 'front'))).convert('RGBA')
        bs = Image.open(io.BytesIO(make_shiny(png_bytes(b), look, 'back'))).convert('RGBA')
        for c, s in enumerate((f, b, fs, bs)):
            bg = Image.new('RGBA', (cell, cell), (196, 214, 200, 255) if c % 2 == 0 else (178, 196, 214, 255))
            bg.alpha_composite(s.resize((cell, cell), Image.NEAREST))
            im.paste(bg, (c * cell, r * cell))
    im.save(path)
    return path


if __name__ == '__main__':
    out = sheet(sys.argv[1] if len(sys.argv) > 1 else 'sheet.png', sys.argv[2:] or None)
    for look in looks():
        for view in ('front', 'back'):
            for p in check_shiny(look, view):
                print('SHINY:', p)
    print('sheet', out)
