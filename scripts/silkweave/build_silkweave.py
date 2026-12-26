"""Build the Silkweave family into pokettrpg: dex data, learnsets, moves, abilities, the backend's custom dex and the sprites.

    python -B scripts/silkweave/build_silkweave.py data      # every data file (idempotent: a rebuild replaces its own entries)
    python -B scripts/silkweave/build_silkweave.py sprites   # front, back, shiny front, shiny back (+ animated) for every look
    python -B scripts/silkweave/build_silkweave.py all

Source of truth: silkweave_data.py (the owner's design bible). Files written:
  tauri-app/public/vendor/showdown/data/{pokedex,learnsets,moves,abilities,items}.json and {pokedex,moves,abilities,items}.js
  tauri-app/public/data/custom-overrides/generated/{extra-pokemon,pokedex.extra-pokemon,learnsets.extra-pokemon,moves.extra-pokemon,
    items.extra-pokemon}.json
  pokemonttrpg-backend/data/customdex.json (species + moves; abilities live in dist/data/silkweave-handlers.js with their code)
  tauri-app/public/vendor/showdown/sprites/{gen5,gen5-back,gen5-shiny,gen5-back-shiny,ani,ani-back,ani-shiny,ani-back-shiny}/
  tauri-app/public/vendor/showdown/sprites/index.json (the folder index)
"""
from __future__ import annotations

import base64
import io
import json
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import silkweave_data as D  # noqa: E402

ROOT = HERE.parent.parent
PUB = ROOT / 'tauri-app' / 'public'
VENDOR = PUB / 'vendor' / 'showdown' / 'data'
SPRITES = PUB / 'vendor' / 'showdown' / 'sprites'
OVERRIDES = PUB / 'data' / 'custom-overrides' / 'generated'
CUSTOMDEX = ROOT / 'pokemonttrpg-backend' / 'data' / 'customdex.json'
GEN = 9
MOVE_NUM = -21101      # custom move numbers, below Atom Split's -20033 and SS2's -21000 abilities
ABILITY_NUM = -22101
ITEM_NUM = -22201       # Mega Stones
SPRITE_FOLDERS = ('gen5', 'gen5-back', 'gen5-shiny', 'gen5-back-shiny', 'ani', 'ani-back', 'ani-shiny', 'ani-back-shiny')


# ------------------------------------------------------------------ JSON helpers (keep the files' own style)
def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def write_json(path, data, indent=None):
    """Write `data` in the existing file's own style (indent, \\u escapes or raw text, line endings, final newline), so the
    diff shows only what changed."""
    old = path.read_bytes().decode('utf-8') if path.exists() else None   # bytes: read_text would hide CRLF
    ascii_only = bool(old) and all(ord(c) < 128 for c in old)
    text = json.dumps(data, ensure_ascii=ascii_only, indent=indent, separators=(',', ': ') if indent else (',', ':'))
    if old is None:
        text += '\n'
    else:
        crlf, lf = old.count('\r\n'), old.count('\n')
        if crlf and crlf == lf:
            text = text.replace('\n', '\r\n')
        elif crlf:   # a lone CRLF before the closing brace (left by an earlier Windows edit)
            if old.rstrip('\r\n').endswith('\r\n}') and text.endswith('\n}'):
                text = text[:-2] + '\r\n}'
        if old.endswith('\r\n'):
            text += '\r\n'
        elif old.endswith('\n'):
            text += '\n'
    path.write_bytes(text.encode('utf-8'))


def json_style(path):
    """Indent of an existing JSON file (None for one-line files)."""
    head = path.read_bytes()[:200].decode('utf-8', 'ignore').replace('\r\n', '\n')
    if '\n' not in head.strip():
        return None
    second = head.split('\n')[1]
    return len(second) - len(second.lstrip(' ')) or 2


# ------------------------------------------------------------------ the entries
def stats_of(s):
    hp, atk, de, spa, spd, spe = s['stats']
    return {'hp': hp, 'atk': atk, 'def': de, 'spa': spa, 'spd': spd, 'spe': spe}


def _num(x):
    """1.0 -> 1 (JavaScript writes integral numbers without a decimal point)."""
    return int(x) if isinstance(x, float) and x.is_integer() else x


def dex_entry(s):
    out = {'num': s['num'], 'name': s['name'], 'types': list(s['types']), 'baseStats': stats_of(s),
           'abilities': {'0': s['abilities'][0], '1': s['abilities'][1], 'H': s['abilities'][2]},
           'heightm': _num(s['height']), 'weightkg': _num(s['weight']), 'color': s['color']}
    evo = s.get('evo')
    if evo:
        out['prevo'] = evo['prevo']
        if evo.get('evoType'):
            out['evoType'] = evo['evoType']
        for k in ('evoLevel', 'evoItem', 'evoMove', 'evoCondition'):
            if evo.get(k) is not None:
                out[k] = evo[k]
    evos = D.evos_of(s['id'])
    if evos:
        out['evos'] = evos
    out['eggGroups'] = ['Bug']
    if s['id'] == 'petalurk':
        out['baseForme'] = 'Daisy'
        out['cosmeticFormes'] = [f['name'] for f in D.PETALURK_FORMS if not f.get('base')]
        out['formeOrder'] = [f['name'] for f in D.PETALURK_FORMS]
    megas = [m['name'] for m in D.MEGAS if m['base'] == s['id']]
    if megas:
        out['otherFormes'] = megas
        out['formeOrder'] = [s['name']] + megas
    out.update({'tier': 'Custom', 'isNonstandard': 'Custom', 'tags': ['Custom', 'Silkweave'],
                # the bible's Pokédex data (Showdown ignores keys it does not know)
                'category': s['category'] + ' Pokémon', 'catchRate': s['catch'], 'baseExp': s['exp'], 'evYield': dict(s['ev']),
                'growthRate': 'Medium Fast', 'baseFriendship': 50, 'eggCycles': 20, 'genderRatio': {'M': 0.5, 'F': 0.5},
                'dexEntries': list(s['entries']), 'family': 'Silkweave', 'branch': s['branch']})
    return out


def mega_entry(m):
    base = D.BY_ID[m['base']]
    return {'num': base['num'], 'name': m['name'], 'baseSpecies': base['name'], 'forme': 'Mega', 'types': list(m['types']),
            'baseStats': stats_of(m), 'abilities': {'0': m['ability']}, 'heightm': _num(m['height']), 'weightkg': _num(m['weight']),
            'color': m['color'], 'eggGroups': ['Bug'], 'requiredItem': m['stone'], 'isMega': True, 'changesFrom': base['name'],
            'tier': 'Custom', 'isNonstandard': 'Custom', 'tags': ['Custom', 'Silkweave'], 'category': base['category'] + ' Pokémon',
            'genderRatio': {'M': 0.5, 'F': 0.5}, 'dexEntries': list(m['entries']), 'family': 'Silkweave', 'branch': base['branch']}


# The official Mega Stone icon, by part: a outline, b and l glass, h and e shine, d first swirl (f, g lighter, c, n darker),
# i second swirl (k, m blended into the glass, j into the first).
STONE = '''
..........aaaa..........
........aabcdcaa........
.......abefddgbba.......
......abehhfddgbba......
......abehhfdddgba......
.....abbieeiddddbba.....
.....abbiiiijddddba.....
.....abbkiiiijdddba.....
.....albbmiiiidddla.....
......abbbkiiindla......
......albbbmiinnla......
.......allbbicnla.......
........aallcnaa........
..........aaaa..........
'''.split()


def stone_icon(colours):
    """A Mega Stone in the given colours, as a 24x24 PNG data address (the app shows an item's `sprite` directly)."""
    from PIL import Image

    def mix(colour, other, t):
        a, b = (tuple(int(c[i:i + 2], 16) for i in (1, 3, 5)) for c in (colour, other))
        return tuple(round(x + (y - x) * t) for x, y in zip(a, b)) + (255,)
    glass, one, two = colours
    paint = {'a': mix('#313131', one, 0), 'b': mix(glass, one, 0), 'l': mix(glass, '#ffffff', .5), 'h': mix('#ffffff', one, 0),
             'e': mix(glass, '#ffffff', .75), 'd': mix(one, two, 0), 'f': mix(one, '#ffffff', .55), 'g': mix(one, glass, .5),
             'c': mix(one, '#000000', .35), 'n': mix(one, '#000000', .2), 'i': mix(two, one, 0), 'k': mix(two, glass, .5),
             'm': mix(two, glass, .3), 'j': mix(two, '#000000', .3)}
    im = Image.new('RGBA', (24, 24))
    for y, row in enumerate(STONE):
        for x, ch in enumerate(row):
            if ch in paint:
                im.putpixel((x, y + 5), paint[ch])
    out = io.BytesIO()
    im.save(out, 'PNG')
    return 'data:image/png;base64,' + base64.b64encode(out.getvalue()).decode('ascii')


def stone_entry(m, i):
    base = D.BY_ID[m['base']]['name']
    text = 'If held by %s %s, this item allows it to Mega Evolve in battle.' % ('an' if base[0] in 'AEIOU' else 'a', base)
    return {'name': m['stone'], 'spritenum': m['spritenum'], 'megaStone': m['name'], 'megaEvolves': base, 'itemUser': [base],
            'num': ITEM_NUM - i, 'gen': GEN, 'isNonstandard': 'Custom', 'desc': text, 'shortDesc': text, 'sprite': stone_icon(m['icon'])}


def learnset_entry(s, known_moves):
    learn = {}

    def add(name, code):
        mid = D.toid(name)
        if mid not in known_moves:
            raise SystemExit('%s learns %r, which is not a known move' % (s['name'], name))
        codes = learn.setdefault(mid, [])
        if code not in codes:
            codes.append(code)
    for lv, name in D.level_moves(s['id']):
        add(name, '%dL%d' % (GEN, lv))
    for name in D.tms_of(s['id']):
        add(name, '%dM' % GEN)
    if s['id'] == 'silkbit':
        for name in D.EGG_MOVES:
            add(name, '%dE' % GEN)
    return {'learnset': learn}


def move_entry(m, i):
    out = {'num': MOVE_NUM - i, 'accuracy': m['accuracy'], 'basePower': m['power'], 'category': m['category'], 'name': m['name'],
           'pp': m['pp'], 'priority': m['priority'], 'flags': dict(m['flags']), 'target': m['target'], 'type': m['type']}
    for k in ('boosts', 'critRatio', 'selfSwitch', 'stallingMove', 'volatileStatus'):
        if m.get(k) is not None:
            out[k] = m[k]
    if m.get('self'):
        out['self'] = m['self']
    out['secondary'] = m.get('secondary')
    out.update({'isNonstandard': 'Custom', 'desc': m['desc'], 'shortDesc': m['short'], 'family': 'Silkweave'})
    return out


def ability_entry(a, i):
    return {'flags': {}, 'name': a['name'], 'rating': 3, 'num': ABILITY_NUM - i, 'isNonstandard': 'Custom',
            'desc': a['desc'], 'shortDesc': a['short']}


def customdex_species(s, learnset):
    return {'id': s['id'], 'name': s['name'], 'types': list(s['types']), 'baseStats': stats_of(s),
            'abilities': {'0': s['abilities'][0], '1': s['abilities'][1], 'H': s['abilities'][2]},
            'moves': sorted(learnset['learnset']), 'num': s['num'], 'family': 'Silkweave',
            **({'cosmeticFormes': [f['name'] for f in D.PETALURK_FORMS if not f.get('base')]} if s['id'] == 'petalurk' else {})}


def customdex_mega(m, learnset):
    base = D.BY_ID[m['base']]
    return {'id': m['id'], 'name': m['name'], 'types': list(m['types']), 'baseStats': stats_of(m), 'abilities': {'0': m['ability']},
            'moves': sorted(learnset['learnset']), 'num': base['num'], 'baseSpecies': base['name'], 'forme': 'Mega', 'isMega': True,
            'requiredItem': m['stone'], 'family': 'Silkweave'}


# ------------------------------------------------------------------ .js object literals ("exports.X = {...};")
def _end_of_value(text, start):
    """Index just past the {...} value starting at `start` (strings and escapes respected)."""
    depth, i, n = 0, start, len(text)
    in_str = None
    while i < n:
        ch = text[i]
        if in_str:
            if ch == '\\':
                i += 2
                continue
            if ch == in_str:
                in_str = None
        elif ch in '"\'':
            in_str = ch
        elif ch == '{':
            depth += 1
        elif ch == '}':
            depth -= 1
            if depth == 0:
                return i + 1
        i += 1
    raise ValueError('unbalanced object')


def js_upsert(path, entries):
    """Put `entries` ({id: value}) into a one-line `exports.X = {...};` file: an id this build added before (quoted key,
    preceded by a comma) is replaced; the rest are appended before the closing brace."""
    text = path.read_text(encoding='utf-8')
    for key in entries:
        marker = ',"%s":{' % key
        at = text.find(marker)
        while at >= 0:
            end = _end_of_value(text, at + len(marker) - 1)
            text = text[:at] + text[end:]
            at = text.find(marker)
    tail = text.rstrip()
    if not tail.endswith('};'):
        raise SystemExit('%s does not end with "};"' % path)
    body = tail[:-2]
    add = ''.join(',"%s":%s' % (k, json.dumps(v, ensure_ascii=False, separators=(',', ':'))) for k, v in entries.items())
    path.write_bytes((body + add + '};').encode('utf-8'))


def js_has(path, key):
    return (',"%s":{' % key) in path.read_text(encoding='utf-8')


# ------------------------------------------------------------------ the data build
def build_data(verbose=True):
    moves_json = read_json(VENDOR / 'moves.json')
    sig = {m['id']: move_entry(m, i) for i, m in enumerate(D.MOVES)}
    known = set(moves_json) | set(sig)
    dex = {s['id']: dex_entry(s) for s in D.SPECIES}
    learn = {s['id']: learnset_entry(s, known) for s in D.SPECIES}
    abil = {a['id']: ability_entry(a, i) for i, a in enumerate(D.ABILITIES)}
    dex.update({m['id']: mega_entry(m) for m in D.MEGAS})
    stones = {D.toid(m['stone']): stone_entry(m, i) for i, m in enumerate(D.MEGAS)}
    # every ability the family uses exists somewhere: official, or one of ours
    abilities_json = read_json(VENDOR / 'abilities.json')
    for s in D.SPECIES:
        for a in s['abilities']:
            if D.toid(a) not in abilities_json and D.toid(a) not in abil:
                raise SystemExit('%s has unknown ability %r' % (s['name'], a))
    for m in D.MEGAS:
        if D.toid(m['ability']) not in abil:
            raise SystemExit('%s has unknown ability %r' % (m['name'], m['ability']))
    # no number or id clashes with what is already there (other than our own earlier build)
    pokedex_json = read_json(VENDOR / 'pokedex.json')
    ours = set(dex)
    used = {v.get('num') for k, v in pokedex_json.items() if isinstance(v, dict) and k not in ours}
    clash = [s['name'] for s in D.SPECIES if s['num'] in used]
    if clash:
        raise SystemExit('dex numbers already used: %s' % clash)

    # vendor Showdown data (JSON: the app reads these first)
    for name, data in (('pokedex.json', dex), ('learnsets.json', learn), ('moves.json', sig), ('abilities.json', abil), ('items.json', stones)):
        path = VENDOR / name
        cur = read_json(path)
        cur.update(data)
        write_json(path, cur, json_style(path))
    # vendor Showdown data (JS: the battle client's globals)
    js_upsert(VENDOR / 'pokedex.js', dex)
    js_upsert(VENDOR / 'moves.js', sig)
    js_upsert(VENDOR / 'abilities.js', abil)
    js_upsert(VENDOR / 'items.js', stones)
    # the app's custom-override pack (client and battle engine both load it)
    for name, data in (('extra-pokemon.json', dex), ('pokedex.extra-pokemon.json', dex),
                       ('learnsets.extra-pokemon.json', learn), ('moves.extra-pokemon.json', sig),
                       ('items.extra-pokemon.json', stones)):
        path = OVERRIDES / name
        cur = read_json(path) if path.exists() else {}
        cur.update(data)
        write_json(path, cur, json_style(path) if path.exists() else 2)
    # the backend's custom dex (the Pi's /api/customdex database)
    cd = read_json(CUSTOMDEX)
    cd.setdefault('species', {}).update({s['id']: customdex_species(s, learn[s['id']]) for s in D.SPECIES})
    cd['species'].update({m['id']: customdex_mega(m, learn[m['base']]) for m in D.MEGAS})
    cd.setdefault('moves', {}).update(sig)
    write_json(CUSTOMDEX, cd, 2)
    if verbose:
        print('data: %d species, %d forms, %d megas, %d moves, %d abilities, %d learnset moves' % (
            len(D.SPECIES), len(D.PETALURK_FORMS) - 1, len(D.MEGAS), len(sig), len(abil), sum(len(v['learnset']) for v in learn.values())))
    return dex, learn, sig, abil


def update_sprite_index(ids):
    path = SPRITES / 'index.json'
    data = read_json(path)
    folders = data['folders']
    for folder in SPRITE_FOLDERS:
        have = set(folders.get(folder) or [])
        for sid in ids:
            ext = 'gif' if folder.startswith('ani') else 'png'
            if (SPRITES / folder / ('%s.%s' % (sid, ext))).exists():
                have.add(sid)
        folders[folder] = sorted(have)
    write_json(path, data, json_style(path))


def look_ids():
    return [s['id'] for s in D.SPECIES] + [f['id'] for f in D.PETALURK_FORMS if not f.get('base')]


def main(argv):
    what = argv[1] if len(argv) > 1 else 'all'
    if what in ('data', 'all'):
        build_data()
    if what in ('sprites', 'all'):
        import silkweave_sprites
        silkweave_sprites.build_all(SPRITES)
        update_sprite_index(look_ids())
        print('sprites: %d looks x %d folders' % (len(look_ids()), len(SPRITE_FOLDERS)))


if __name__ == '__main__':
    main(sys.argv)
