"""Checks of the Silkweave build: every data file and every sprite against the design bible (silkweave_data.py).

    python -B scripts/silkweave/test_silkweave.py        (from the pokettrpg root)
"""
import io
import json
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import silkweave_data as D  # noqa: E402
import build_silkweave as B  # noqa: E402
import silkweave_sprites as W  # noqa: E402
from PIL import Image  # noqa: E402


def img(path):
    """A picture read fully into memory (no open file left behind)."""
    return Image.open(io.BytesIO(Path(path).read_bytes()))

FINALS = ('arbaloom', 'triarac', 'slingloom', 'bolaselle', 'ogranet', 'bastilid', 'pursnare', 'bellubble', 'portiarch', 'myrmidot', 'petalurk')
INTERMEDIATES = ('tensilk', 'loomlet', 'hatchit', 'skimlet', 'pipounce')
SIGNATURE = {'arbaloom': 'ballistasnare', 'triarac': 'trifoldshot', 'slingloom': 'slingspark', 'bolaselle': 'lurelasso',
             'ogranet': 'nightcast', 'bastilid': 'hatchguard', 'pursnare': 'veilpierce', 'bellubble': 'bellshelter',
             'portiarch': 'falsesignal', 'myrmidot': 'coverbreak', 'petalurk': 'petalpincer'}


def js_object(path, name):
    """The object of a one-line `exports.Name = {...};` file (it is JSON-compatible only for our quoted entries, so the test
    pulls just our entries out by key)."""
    text = path.read_text(encoding='utf-8')
    assert text.startswith('exports.%s = {' % name), path
    return text


def js_entry(text, key):
    at = text.find(',"%s":{' % key)
    if at < 0:
        return None
    start = at + len(',"%s":' % key)
    end = B._end_of_value(text, start)
    return json.loads(text[start:end])


class Data(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.dex = B.read_json(B.VENDOR / 'pokedex.json')
        cls.learn = B.read_json(B.VENDOR / 'learnsets.json')
        cls.moves = B.read_json(B.VENDOR / 'moves.json')
        cls.abil = B.read_json(B.VENDOR / 'abilities.json')
        cls.extra = B.read_json(B.OVERRIDES / 'extra-pokemon.json')
        cls.pextra = B.read_json(B.OVERRIDES / 'pokedex.extra-pokemon.json')
        cls.lextra = B.read_json(B.OVERRIDES / 'learnsets.extra-pokemon.json')
        cls.mextra = B.read_json(B.OVERRIDES / 'moves.extra-pokemon.json')
        cls.cd = B.read_json(B.CUSTOMDEX)
        cls.pjs = js_object(B.VENDOR / 'pokedex.js', 'BattlePokedex')
        cls.mjs = js_object(B.VENDOR / 'moves.js', 'BattleMovedex')
        cls.ajs = js_object(B.VENDOR / 'abilities.js', 'BattleAbilities')

    def test_family_size_and_numbers(self):
        self.assertEqual(len(D.SPECIES), 17)
        nums = [s['num'] for s in D.SPECIES]
        self.assertEqual(nums, list(range(3101, 3118)))
        others = {v.get('num') for k, v in self.dex.items() if isinstance(v, dict) and k not in D.BY_ID
                  and k not in {m['id'] for m in D.MEGAS}}
        self.assertFalse(set(nums) & others)

    def test_stat_totals_match_the_bible(self):
        for s in D.SPECIES:
            with self.subTest(s['name']):
                bst = sum(s['stats'])
                want = 270 if s['id'] == 'silkbit' else 385 if s['id'] in INTERMEDIATES else 520
                self.assertEqual(bst, want)

    def test_every_file_carries_every_species(self):
        for s in D.SPECIES:
            for name, data in (('pokedex.json', self.dex), ('extra-pokemon', self.extra), ('pokedex.extra', self.pextra)):
                with self.subTest(s['name'], file=name):
                    e = data[s['id']]
                    self.assertEqual(e['name'], s['name'])
                    self.assertEqual(e['types'], s['types'])
                    self.assertEqual(sum(e['baseStats'].values()), sum(s['stats']))
                    self.assertEqual([e['abilities']['0'], e['abilities']['1'], e['abilities']['H']], list(s['abilities']))
                    self.assertEqual(e['num'], s['num'])
            with self.subTest(s['name'], file='pokedex.js'):
                e = js_entry(self.pjs, s['id'])
                self.assertIsNotNone(e)
                self.assertEqual(e['baseStats'], self.dex[s['id']]['baseStats'])
            with self.subTest(s['name'], file='customdex'):
                c = self.cd['species'][s['id']]
                self.assertEqual(c['baseStats'], self.dex[s['id']]['baseStats'])
                self.assertEqual(sorted(c['moves']), sorted(self.learn[s['id']]['learnset']))

    def test_evolution_links_both_ways(self):
        for s in D.SPECIES:
            e = self.dex[s['id']]
            for child in e.get('evos', []):
                with self.subTest(s['name'], child=child):
                    self.assertEqual(self.dex[D.toid(child)]['prevo'], s['name'])
            if e.get('prevo'):
                with self.subTest(s['name'], prevo=e['prevo']):
                    self.assertIn(s['name'], self.dex[D.toid(e['prevo'])]['evos'])
        self.assertEqual(len(self.dex['silkbit']['evos']), 6)
        self.assertEqual(sorted(self.dex['tensilk']['evos']), ['Arbaloom', 'Slingloom', 'Triarac'])
        self.assertEqual(self.dex['skimlet']['evoItem'], 'Water Stone')
        self.assertEqual(self.dex['petalurk']['evoItem'], 'Leaf Stone')
        self.assertEqual(self.dex['triarac']['evoItem'], 'Metal Coat')
        self.assertEqual(self.dex['slingloom']['evoItem'], 'Thunder Stone')
        self.assertEqual(self.dex['bolaselle']['evoItem'], 'Shiny Stone')
        self.assertEqual(self.dex['pursnare']['evoItem'], 'Dusk Stone')
        self.assertEqual(self.dex['tensilk']['evoMove'], 'Tension Thread')
        self.assertEqual(self.dex['ogranet']['evoCondition'], 'at night')
        self.assertEqual(self.dex['pipounce']['evoType'], 'levelFriendship')

    def test_petalurk_seasonal_forms(self):
        p = self.dex['petalurk']
        self.assertEqual(p['baseForme'], 'Daisy')
        self.assertEqual(p['cosmeticFormes'], ['Petalurk-Buttercup', 'Petalurk-Cherry', 'Petalurk-Autumn'])
        self.assertEqual(p['formeOrder'][0], 'Petalurk')
        self.assertEqual(sorted(f['season'] for f in D.PETALURK_FORMS), ['Autumn', 'Spring', 'Summer', 'Winter'])
        self.assertEqual(self.cd['species']['petalurk']['cosmeticFormes'], p['cosmeticFormes'])

    def test_learnsets_follow_the_bible(self):
        for s in D.SPECIES:
            ls = self.learn[s['id']]['learnset']
            self.assertEqual(ls, self.lextra[s['id']]['learnset'])
            for lv, name in D.own_levels(s['id']):
                with self.subTest(s['name'], move=name, level=lv):
                    self.assertIn('9L%d' % lv, ls[D.toid(name)])
            for name in D.tms_of(s['id']):
                with self.subTest(s['name'], tm=name):
                    self.assertIn('9M', ls[D.toid(name)])
        for name in D.EGG_MOVES:
            self.assertIn('9E', self.learn['silkbit']['learnset'][D.toid(name)])
        for sid, mid in SIGNATURE.items():
            with self.subTest(sid, signature=mid):
                self.assertIn('9L0', self.learn[sid]['learnset'][mid])
                for other, om in SIGNATURE.items():
                    if other != sid:
                        self.assertNotIn(om, self.learn[sid]['learnset'])
        self.assertIn('9L18', self.learn['silkbit']['learnset']['tensionthread'])
        self.assertIn('9L36', self.learn['tensilk']['learnset']['tensionthread'])
        self.assertIn('9L36', self.learn['bellubble']['learnset']['bubblebeam'])
        self.assertIn('9L36', self.learn['bellubble']['learnset']['dive'])   # it had to know Dive to evolve: it keeps it
        self.assertIn('9L1', self.learn['bellubble']['learnset']['watergun'])   # Skimlet's evolution move, kept from level 1
        self.assertIn('9L36', self.learn['portiarch']['learnset']['calmmind'])

    def test_moves_everywhere_with_the_bibles_numbers(self):
        table = {'Tension Thread': ('Bug', 'Status', 0, 15), 'Ballista Snare': ('Bug', 'Physical', 120, 5),
                 'Trifold Shot': ('Steel', 'Physical', 90, 10), 'Slingspark': ('Electric', 'Special', 120, 5),
                 'Lure Lasso': ('Fairy', 'Special', 75, 10), 'Nightcast': ('Dark', 'Physical', 85, 10),
                 'Hatch Guard': ('Steel', 'Status', 0, 10), 'Veil Pierce': ('Ghost', 'Physical', 80, 10),
                 'Ripple Strike': ('Water', 'Physical', 65, 15), 'Bell Shelter': ('Water', 'Status', 0, 10),
                 'False Signal': ('Psychic', 'Special', 80, 10), 'Cover Break': ('Dark', 'Physical', 65, 15),
                 'Petal Pincer': ('Grass', 'Physical', 85, 10)}
        self.assertEqual(len(D.MOVES), 13)
        for m in D.MOVES:
            for name, data in (('moves.json', self.moves), ('moves.extra', self.mextra), ('customdex', self.cd['moves'])):
                with self.subTest(m['name'], file=name):
                    e = data[m['id']]
                    self.assertEqual((e['type'], e['category'], e['basePower'], e['pp']), table[m['name']])
            with self.subTest(m['name'], file='moves.js'):
                self.assertEqual(js_entry(self.mjs, m['id'])['basePower'], table[m['name']][2])
        self.assertEqual(self.moves['ballistasnare']['priority'], -4)
        self.assertEqual(self.moves['hatchguard']['priority'], 4)
        self.assertNotIn('contact', self.moves['ballistasnare']['flags'])
        self.assertNotIn('contact', self.moves['trifoldshot']['flags'])
        self.assertNotIn('contact', self.moves['nightcast']['flags'])
        self.assertEqual(self.moves['trifoldshot']['critRatio'], 2)
        self.assertEqual(self.moves['tensionthread']['boosts'], {'atk': 1, 'spe': 1})
        self.assertEqual(self.moves['slingspark']['self'], {'boosts': {'spe': -1}})
        self.assertTrue(self.moves['coverbreak']['selfSwitch'])
        self.assertEqual(self.moves['ripplestrike']['secondary'], {'chance': 30, 'boosts': {'spe': -1}})
        self.assertEqual(self.moves['petalpincer']['secondary'], {'chance': 30, 'boosts': {'atk': -1}})

    def test_abilities_for_display(self):
        self.assertEqual(len(D.ABILITIES), 18)
        for a in D.ABILITIES:
            with self.subTest(a['name']):
                self.assertEqual(self.abil[a['id']]['name'], a['name'])
                self.assertEqual(js_entry(self.ajs, a['id'])['name'], a['name'])
        used = {a for s in D.SPECIES for a in s['abilities']} | {m['ability'] for m in D.MEGAS}
        self.assertTrue(D.ABILITY_NAMES <= used)

    def test_mega_evolutions(self):
        items, ixtra = B.read_json(B.VENDOR / 'items.json'), B.read_json(B.OVERRIDES / 'items.extra-pokemon.json')
        ijs = js_object(B.VENDOR / 'items.js', 'BattleItems')
        index = B.read_json(B.SPRITES / 'index.json')['folders']
        for m in D.MEGAS:
            with self.subTest(m['name']):
                base, form = self.dex[m['base']], self.dex[m['id']]
                self.assertEqual(sum(m['stats']), sum(base['baseStats'].values()) + 100)
                self.assertEqual(m['stats'][0], base['baseStats']['hp'])
                self.assertEqual(base['otherFormes'], [m['name']])
                self.assertEqual((form['baseSpecies'], form['forme'], form['isMega'], form['requiredItem'], form['num']),
                                 (base['name'], 'Mega', True, m['stone'], base['num']))
                self.assertEqual(self.pextra[m['id']], form)
                self.assertEqual(self.cd['species'][m['id']]['baseStats'], form['baseStats'])
                stone = items[D.toid(m['stone'])]
                self.assertEqual((stone['megaStone'], stone['megaEvolves']), (m['name'], base['name']))
                self.assertEqual(ixtra[D.toid(m['stone'])], stone)
                self.assertEqual(js_entry(ijs, D.toid(m['stone'])), stone)
                for folder in ('home', 'home-shiny', 'home-back', 'home-back-shiny'):
                    look = m['base'] + '-mega'
                    self.assertEqual(img(B.SPRITES / folder / (look + '.png')).size, (192, 192))
                    self.assertIn(look, index[folder])

    def test_rebuild_is_idempotent(self):
        before = {p: p.read_bytes() for p in (B.VENDOR / 'pokedex.js', B.VENDOR / 'moves.json', B.CUSTOMDEX,
                                              B.OVERRIDES / 'learnsets.extra-pokemon.json')}
        B.build_data(verbose=False)
        for p, raw in before.items():
            with self.subTest(p.name):
                self.assertEqual(p.read_bytes(), raw)


class Sprites(unittest.TestCase):
    def test_every_look_has_all_eight_sprites(self):
        idx = B.read_json(B.SPRITES / 'index.json')['folders']
        for look in B.look_ids():
            for folder in B.SPRITE_FOLDERS:
                ext = 'gif' if folder.startswith('ani') else 'png'
                path = B.SPRITES / folder / ('%s.%s' % (look, ext))
                with self.subTest(look, folder=folder):
                    self.assertTrue(path.exists())
                    self.assertIn(look, idx[folder])
                    im = img(path)
                    self.assertEqual(im.size, (96, 96))
                    rgba = im.convert('RGBA')
                    alpha = rgba.getchannel('A')
                    self.assertEqual(alpha.getpixel((0, 0)), 0)          # transparent background
                    box = alpha.getbbox()
                    self.assertIsNotNone(box)
                    w, h = box[2] - box[0], box[3] - box[1]
                    self.assertGreater(w * h, 300)                       # a real creature, not a speck
                    if ext == 'gif':
                        self.assertGreaterEqual(getattr(im, 'n_frames', 1), 2)

    def test_shiny_back_and_front_differ(self):
        for look in B.look_ids():
            for a, b in (('gen5', 'gen5-shiny'), ('gen5-back', 'gen5-back-shiny'), ('gen5', 'gen5-back')):
                with self.subTest(look, pair=(a, b)):
                    x = img(B.SPRITES / a / (look + '.png')).convert('RGBA').tobytes()
                    y = img(B.SPRITES / b / (look + '.png')).convert('RGBA').tobytes()
                    self.assertNotEqual(x, y)

    def test_shinies_are_the_colour_changers_work_and_on_target(self):
        for look in B.look_ids():
            for view in ('front', 'back'):
                with self.subTest(look, view=view):
                    self.assertEqual(W.check_shiny(look, view), [])

    def test_shiny_keeps_outline_and_shape(self):
        """The colour changer changes colours only: the same pixels are filled, and the outline ink is untouched."""
        for look in B.look_ids():
            for base, shiny in (('gen5', 'gen5-shiny'), ('gen5-back', 'gen5-back-shiny')):
                with self.subTest(look, folder=base):
                    a = img(B.SPRITES / base / (look + '.png')).convert('RGBA')
                    b = img(B.SPRITES / shiny / (look + '.png')).convert('RGBA')
                    self.assertEqual(a.getchannel('A').tobytes(), b.getchannel('A').tobytes())

    def test_sprites_match_a_fresh_render(self):
        for look in B.look_ids():
            for view, folder in (('front', 'gen5'), ('back', 'gen5-back')):
                with self.subTest(look, view=view):
                    im, _, _ = W.render(look, view)
                    on_disk = img(B.SPRITES / folder / (look + '.png')).convert('RGBA')
                    self.assertEqual(im.tobytes(), on_disk.tobytes())

    def test_pixel_sprites_for_the_colour_changer(self):
        rc = W.recolour_module()
        for look in B.look_ids():
            with self.subTest(look):
                a = rc.analyse((B.SPRITES / 'gen5' / (look + '.png')).read_bytes())
                self.assertTrue(a.pixel)   # an exact palette: the changer maps colour for colour

    def test_petalurk_forms_differ_from_each_other(self):
        seen = set()
        for f in D.PETALURK_FORMS:
            for folder in ('gen5', 'gen5-shiny'):
                raw = img(B.SPRITES / folder / (f['id'] + '.png')).convert('RGBA').tobytes()
                self.assertNotIn(raw, seen)
                seen.add(raw)
        self.assertEqual(len(seen), 8)   # four forms, each with its own shiny

    def test_animated_shiny_is_recoloured(self):
        for look in B.look_ids():
            with self.subTest(look):
                a = img(B.SPRITES / 'ani' / (look + '.gif')).convert('RGBA').tobytes()
                b = img(B.SPRITES / 'ani-shiny' / (look + '.gif')).convert('RGBA').tobytes()
                self.assertNotEqual(a, b)


if __name__ == '__main__':
    unittest.main(verbosity=1)
