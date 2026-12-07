"""Put the Silkweave family into a My AI world: the world the owner plays (Pokémon: Cendaria Chronicles, b6e6f7fcd7d0458f).

What it adds, all from silkweave_data.py (the owner's design bible) and the built sprites:
  custom_species   17 species + Petalurk's 3 seasonal forms, as designed: stats, types, abilities, dex entries, look, size,
                   habitat, the designed learnset ('learnset': levels / tm / egg / tutor, T981), the signature move, the
                   evolution method ('level 18 knowing Tension Thread', 'use a Water Stone', ...; T981 parses these into
                   move, held-item, item and friendship evolutions with their minimum level), and a design record in the
                   idea wheels' shape ('spins', so the World check's ISC-24..27 can read it; 'design': 'owner')
  custom_lines     one line per branch (Silkbit -> intermediate -> final), so every edge has its method
  world_moves      the 13 signature moves and 14 abilities in the world kit, each built on the official effect closest to
                   the bible's (the world's battles run on Pokemon Showdown through these clones; pokettrpg's own battle
                   backend runs the exact bible handlers), and the signature map
  encounter_tables wild rows by habitat, with level ranges, night-only hunters, water methods and Petalurk's forms each in
                   its own season
  pokemon          custom_sprites (front, back, shiny front, shiny back: the same files as pokettrpg's) and the chosen set
  art_links        the species' pictures (front as reference, back) so the Pokédex shows them and no design is repainted
  custom dex       every species and line in My AI's custom dex database (ISC-26)

    python -B scripts/silkweave/myai_world.py <ttrpg data root> <world id> [--media <Generated Media dir>] [--dry-run]

Writes go through Play._owned_commit, the creation runner's own path (the world keys the build owns are written there and
nowhere else), so a turn or panel save in the running app keeps them. Running it again replaces its own rows (idempotent).
"""
from __future__ import annotations

import copy
import json
import os
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import silkweave_data as D  # noqa: E402
import silkweave_sprites as W  # noqa: E402

MYAI = Path(os.environ.get('MYAI_TEAM_DIR') or
            'C:/Users/Rand L/Documents/Codex/2026-10-16/ok-x20/outputs/claude-collaboration/team/main')
SPRITES = HERE.parent.parent / 'tauri-app' / 'public' / 'vendor' / 'showdown' / 'sprites'
FAMILY = 'silkweave'
SET_ID = 'silkweave'          # the custom sprite set id (pokemon_battle_sprites.SET allows custom:<1-12 a-z0-9>)
SOURCE = "Owner's design (Silkweave design bible, made with ChatGPT)"


def myai():
    if str(MYAI) not in sys.path:
        sys.path.insert(0, str(MYAI))


def key(name):
    return re.sub(r'[^a-z0-9]', '', str(name or '').casefold())


# ---------------------------------------------------------------------------------------------------------------- facts
STAT_KEYS = ('hp', 'attack', 'defense', 'sp_atk', 'sp_def', 'speed')
HABITAT = {
    'silkbit': ['meadows', 'forest edges', 'windy hills'], 'tensilk': ['forests'], 'arbaloom': ['rainforest canopy'],
    'triarac': ['mountain forests'], 'slingloom': ['windy uplands'], 'loomlet': ['gardens', 'forests'],
    'bolaselle': ['night meadows', 'vineyards'], 'ogranet': ['rainforest trails at night'], 'hatchit': ['canyons', 'caves'],
    'bastilid': ['caves', 'volcanic highlands'], 'pursnare': ['hidden valleys', 'tree roots'], 'skimlet': ['ponds', 'water meadows'],
    'bellubble': ['ponds', 'rivers'], 'pipounce': ['meadows', 'forest edges'], 'portiarch': ['rainforest'],
    'myrmidot': ['badlands near ant colonies'], 'petalurk': ['flower meadows'],
}
# where each lives in Cendaria: (encounter table key, weight, [min, max] levels, extra row fields)
WILD = {
    'silkbit': [('lanternfold vale', 3, [3, 12], {}), ('larkspire downs district', 3, [4, 14], {}), ('willowrun lowlands', 2, [5, 14], {}),
                ('millrace valley', 2, [5, 14], {}), ('bramblecrest highlands', 2, [6, 15], {}), ('gearwind plateau', 2, [6, 15], {})],
    'tensilk': [('larkspire downs district', 1, [18, 26], {}), ('emberleaf rainforest reach', 1, [20, 28], {})],
    'loomlet': [('larkspire downs district', 1, [18, 26], {}), ('lanternfold vale', 1, [18, 24], {}), ('millrace valley', 1, [18, 26], {})],
    'hatchit': [('sablecrest canyonlands', 2, [18, 26], {}), ('drumhollow reach', 2, [18, 28], {'method': ['grass', 'cave']})],
    'skimlet': [('willowrun lowlands', 2, [18, 26], {'method': ['grass', 'surf']}), ('wardstone marches', 2, [18, 26], {'method': ['grass', 'surf']}),
                ('sedgewater delta', 1, [20, 28], {'method': ['grass', 'surf']})],
    'pipounce': [('lanternfold vale', 1, [18, 24], {}), ('larkspire downs district', 1, [18, 26], {}), ('bramblecrest highlands', 1, [18, 26], {})],
    'arbaloom': [('emberleaf rainforest reach', 1, [36, 44], {}), ('tamarind deepgreen', 1, [36, 46], {})],
    'triarac': [('carillon spine highlands', 1, [36, 44], {}), ('quillmont plateau', 1, [36, 44], {})],
    'slingloom': [('voltmarch reach', 1, [36, 44], {}), ('gearwind plateau', 1, [36, 44], {})],
    'bolaselle': [('quillmont plateau', 1, [36, 44], {'time': ['evening', 'night']}), ('larkspire downs district', 1, [36, 44], {'time': ['evening', 'night']})],
    'ogranet': [('murmurveil rainforest', 1, [36, 46], {'time': ['night']}), ('hushfold valley', 1, [36, 44], {'time': ['night']})],
    'bastilid': [('drumhollow reach', 1, [36, 46], {'method': ['grass', 'cave']}), ('cinderloft highlands', 1, [36, 46], {})],
    'pursnare': [('hushfold valley', 1, [36, 46], {'time': ['evening', 'night']}), ('murmurveil rainforest', 1, [36, 46], {'time': ['evening', 'night']})],
    'bellubble': [('willowrun lowlands', 1, [36, 44], {'method': ['surf']}), ('wardstone marches', 1, [36, 44], {'method': ['surf']}),
                  ('millrace valley', 1, [36, 44], {'method': ['surf']})],
    'portiarch': [('tamarind deepgreen', 1, [36, 46], {}), ('emberleaf rainforest reach', 1, [36, 46], {})],
    'myrmidot': [('cinderbelt badlands', 1, [36, 44], {}), ('redmesa badlands', 1, [36, 44], {}), ('sablecrest canyonlands', 1, [36, 44], {})],
}
PETALURK_MEADOWS = (('lanternfold vale', [26, 34]), ('larkspire downs district', [28, 36]), ('millrace valley', [28, 36]),
                    ('willowrun lowlands', [28, 36]))
METHOD = {   # the evolution method text My AI's pokemon_progress.method_row reads (T981)
    'tensilk': 'level 18 knowing Tension Thread', 'loomlet': 'level 18 knowing Bug Bite', 'hatchit': 'level 18 knowing Dig',
    'pipounce': 'level 18 with high friendship', 'skimlet': 'use a Water Stone', 'petalurk': 'use a Leaf Stone',
    'triarac': 'level 36 holding a Metal Coat', 'arbaloom': 'level 36 knowing Counter', 'slingloom': 'use a Thunder Stone',
    'bolaselle': 'use a Shiny Stone', 'ogranet': 'level 36 at night knowing Spider Web', 'bastilid': 'level 36 holding a Metal Coat',
    'pursnare': 'use a Dusk Stone', 'bellubble': 'level 36 knowing Dive', 'portiarch': 'level 36 knowing Calm Mind',
    'myrmidot': 'level 36 knowing Mimic',
}
METHOD_NOTE = {'arbaloom': 'The design: at level 36 after landing Tension Thread and Counter in the same battle (the world reads: level 36 knowing Counter).'}
# the world kit: each signature move on the official effect closest to the bible's (pokemon_world_moves.MOVE_PATTERNS)
KIT_MOVES = {
    'tensionthread': ('dance', None, {}, None),
    'ballistasnare': ('speed_strike', 95, {'priority': -4}, 'arbaloom'),
    'trifoldshot': ('crit_strike', 90, {}, 'triarac'),
    'slingspark': ('blast', 120, {}, 'slingloom'),
    'lurelasso': ('trap_beam', 75, {}, 'bolaselle'),
    'nightcast': ('speed_strike', 85, {}, 'ogranet'),
    'hatchguard': ('spiky', None, {}, 'bastilid'),
    'veilpierce': ('strike', 80, {}, 'pursnare'),
    'ripplestrike': ('speed_strike', 65, {}, None),
    'bellshelter': ('recover', None, {}, 'bellubble'),
    'falsesignal': ('beam', 80, {}, 'portiarch'),
    'coverbreak': ('pivot_strike', 65, {}, 'myrmidot'),
    'petalpincer': ('strike', 85, {}, 'petalurk'),
}
KIT_ABILITIES = {   # (pattern, like / type / stat / status)
    'silkcraft': ('clone', {'like': 'compoundeyes'}), 'preload': ('pinch', {'type': 'Bug'}),
    'trapwright': ('contact_status', {'status': 'par', 'chance': 30}), 'elasticlaunch': ('type_power', {'type': 'Electric'}),
    'tailor': ('clone', {'like': 'regenerator'}), 'alluringsilk': ('entry_drop', {'stat': 'spa'}),
    'nighthunter': ('clone', {'like': 'compoundeyes'}), 'burrowguard': ('clone', {'like': 'sturdy'}),
    'threadambush': ('clone', {'like': 'moxie'}), 'waterwalker': ('resist', {'type': 'Ground'}),
    'airreservoir': ('resist', {'type': 'Electric'}), 'mastermind': ('clone', {'like': 'unaware'}),
    'falsecolony': ('resist', {'type': 'Fire'}), 'blossomambush': ('clone', {'like': 'moxie'}),
}


def stats_row(s):
    return dict(zip(STAT_KEYS, s['stats']))


def size_of(height):
    return 'tiny' if height < 0.5 else 'small' if height < 1.0 else 'medium' if height < 1.8 else 'large'


def colour_names(hexes):
    """(names, {name: hex}) for palette colours, by My AI's own colour table (nearest named colour)."""
    myai()
    import pokemon_colours
    table = pokemon_colours.table()
    out, hexmap = [], {}
    for h in hexes:
        r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
        best = min(table, key=lambda row: sum((a - c) ** 2 for a, c in zip(row['rgb'], (r, g, b))))
        if best['name'] not in hexmap:
            out.append(best['name'])
            hexmap[best['name']] = h.lower()
    return out, hexmap


def class_of(s):
    return s['inspiration'].split(';', 1)[1].strip() if ';' in s['inspiration'] else ''


def concept_of(s):
    real = s['inspiration'].split(';', 1)[0].strip()
    return [{'domain': 'animal', 'sub_domain': 'spider', 'specific': real, 'gloss': 'a spider'},
            {'domain': 'object', 'sub_domain': 'textile', 'specific': 'silk thread', 'gloss': 'silk'}]


def stage_of(sid):
    if sid == 'silkbit':
        return 1, 3, 'line3'
    if sid == 'petalurk':
        return 2, 2, 'line2'
    if sid in ('tensilk', 'loomlet', 'hatchit', 'skimlet', 'pipounce'):
        return 2, 3, 'line3'
    return 3, 3, 'line3'


def line_id_of(sid):
    return FAMILY if sid == 'silkbit' else '%s-%s' % (FAMILY, sid)


def design_learnset(sid):
    levels = {}
    for lv, name in D.level_moves(sid):
        levels.setdefault(str(lv), [])
        if name not in levels[str(lv)]:
            levels[str(lv)].append(name)
    return {'levels': levels, 'tm': list(D.tms_of(sid)), 'egg': list(D.EGG_MOVES) if sid == 'silkbit' else [], 'tutor': []}


def dex_text(s, spins):
    """The bible's Pokédex entries; when they name neither the concept nor a colour or class (the World check reads them
    against the design record), the bible's own biology and look follow."""
    myai()
    import pokemon_randomizer as randomizer
    text = ' '.join(s['entries'])
    cols = spins['colours']
    plain = 'Its colours are %s%s.' % (' and '.join(cols['main']), (' with %s accents' % ' and '.join(cols['secondary'])) if cols['secondary'] else '')
    for more in (s['biology'], s['look'], plain):
        if not randomizer.dex_gaps(text, spins):
            break
        text = text + ' ' + more
    return text[:1600]


def species_row(s, form=None):
    """A world custom_species row for a species (or one of Petalurk's forms)."""
    sid = s['id']
    stage, stages, kind = stage_of(sid)
    pal = W.palette_of(form['id'] if form else sid)
    names, hexmap = colour_names([v for k, v in pal.items() if k not in ('glint', 'eye', 'pupil', 'band', 'tusk', 'mask', 'brow', 'tear', 'hole') and v.upper() != W.INK.upper()][:5])
    spins = {'seed': 'owner-design|%s|%s' % (FAMILY, key(form['name'] if form else s['name'])), 'design': 'owner',
             'kind': 'form_set' if form and not form.get('base') else kind, 'type_count': len(s['types']), 'types': list(s['types']),
             'concept': concept_of(s), 'class': class_of(s) or None, 'colours': {'main': names[:2], 'secondary': names[2:4]},
             'max_bst': 520 if stage == stages or sid == 'petalurk' else sum(s['stats'])}
    name = form['name'] if form else s['name']
    row = {
        'name': name, 'types': list(s['types']), 'look': s['look'] + (' ' + form['note'] if form else ''), 'dex_entry': '',
        'category': s['category'] + ' Pokémon', 'from': 'owner_design', 'idea': FAMILY, 'kind': spins['kind'],
        'kind_label': 'Owner-designed Silkweave family (%s branch)' % s['branch'], 'line_id': line_id_of(sid), 'stage': stage,
        'stages_in_line': stages, 'region': '', 'legendary': False, 'mythical': False, 'bst': sum(s['stats']),
        'stats': stats_row(s), 'rule_base': None, 'spins': spins, 'colours': names, 'colour_hex': hexmap,
        'concept': spins['concept'], 'class': spins['class'],
        'abilities': {'primary': s['abilities'][0], 'secondary': s['abilities'][1], 'hidden': s['abilities'][2]},
        'height_m': s['height'], 'weight_kg': s['weight'], 'size': size_of(s['height']), 'habitat': list(HABITAT[sid]),
        'based_on': s['inspiration'].split(';', 1)[0].strip(), 'method': '' if form and not form.get('base') else METHOD.get(sid, ''),
        'learnset': design_learnset(sid), 'family': FAMILY, 'design_source': SOURCE, 'dex_number': s['num'],
        'catch_rate': s['catch'], 'base_exp': s['exp'], 'ev_yield': dict(s['ev']), 'growth': 'medium_fast', 'egg_groups': ['Bug'],
        'base_friendship': 50, 'egg_cycles': 20, 'gender_ratio': {'M': 0.5, 'F': 0.5},
        'shiny': (form['shiny']['text'] if form else s['shiny_text']), 'battle_role': s['role'],
    }
    sig = next((m for m, (_, _, _, holder) in KIT_MOVES.items() if holder == sid), None)
    if sig:
        row['signature'] = next(m['name'] for m in D.MOVES if m['id'] == sig)
    if s.get('evo') and not (form and not form.get('base')):
        row['evolves_from'] = s['evo']['prevo']
        if sid in METHOD_NOTE:
            row['method_note'] = METHOD_NOTE[sid]
    if form and not form.get('base'):
        row.update(form=D.PETALURK_FORMS.index(form), species='Petalurk', season=form['season'], form_name=form['forme'])
    elif sid == 'petalurk':
        row.update(season=D.PETALURK_FORMS[0]['season'], form_name=D.PETALURK_FORMS[0]['forme'],
                   forms=[f['name'] for f in D.PETALURK_FORMS if not f.get('base')])
    row['dex_entry'] = dex_text(s, spins) + (' ' + form['note'] if form and not form.get('base') else '')
    first = (WILD.get(sid) or [((PETALURK_MEADOWS[0][0]),)])[0][0]
    row['region'] = first.title()
    return row


def all_species_rows():
    """Every row; an evolution by a held item comes before one by a known move from the same species (a Tensilk holding a
    Metal Coat becomes Triarac even though it knows Counter: holding the coat is the choice), as the world tries a species'
    evolutions in row order."""
    order = sorted(D.SPECIES, key=lambda s: (D.SPECIES.index(s) if 'holding' not in METHOD.get(s['id'], '') else
                                             min(D.SPECIES.index(x) for x in D.SPECIES if x.get('evo') and s.get('evo')
                                                 and x['evo']['prevo'] == s['evo']['prevo']) - 0.5))
    rows = [species_row(s) for s in order]
    pet = D.BY_ID['petalurk']
    rows += [species_row(pet, f) for f in D.PETALURK_FORMS if not f.get('base')]
    return rows


def line_rows():
    """One line per branch path: Silkbit -> intermediate -> final (Petalurk and the stone branches are two stages)."""
    out = []
    finals = [s['id'] for s in D.SPECIES if not D.evos_of(s['id'])]
    for fid in finals:
        path = D.line_of(fid)
        names = [D.BY_ID[x]['name'] for x in path]
        methods = [''] + [METHOD[x] for x in path[1:]]
        out.append({'id': line_id_of(fid), 'region': (WILD.get(fid) or [('lanternfold vale',)])[0][0].title(), 'kind': 'line%d' % len(path),
                    'stages': len(path), 'species': names, 'methods': methods, 'family': FAMILY, 'base': None, 'legendary': False,
                    'summary': 'Silkweave family, %s branch: %s.' % (D.BY_ID[fid]['branch'], ' -> '.join(names)),
                    'spins': species_row(D.BY_ID[fid])['spins']})
    return out


def kit_entries():
    """({move id: record}, {ability id: record}, {species key: move id}) for the world kit (pokemon_world_moves format)."""
    myai()
    import pokemon_world_moves as wm
    moves, sigs = {}, {}
    for m in D.MOVES:
        pattern, power, extra, holder = KIT_MOVES[m['id']]
        like, cat, _band, _acc, pp, chance, _what = wm.MOVE_PATTERNS[pattern]
        rec = {'id': m['id'], 'name': m['name'], 'type': m['type'], 'sim_type': wm.sim_type(m['type']), 'pattern': pattern,
               'like': like, 'category': m['category'] if cat != wm.X else wm.X,
               'power': power or 0, 'accuracy': (100 if cat != wm.X else (True if not _acc else min(100, _acc + 5))), 'pp': m['pp'],
               'short': m['short'], 'desc': m['desc'] + ' (In this world it works like the official %s.)' % like, 'family': FAMILY}
        if chance:
            rec['chance'] = 30 if pattern != 'speed_strike' else chance[0]
        rec.update(extra)
        if holder:
            rec['signature'] = D.BY_ID[holder]['name']
            rec['line'] = [D.BY_ID[holder]['name']] + ([f['name'] for f in D.PETALURK_FORMS if not f.get('base')] if holder == 'petalurk' else [])
            for n in rec['line']:
                sigs[key(n)] = m['id']
        moves[m['id']] = rec
    abilities = {}
    for a in D.ABILITIES:
        pattern, params = KIT_ABILITIES[a['id']]
        rec = {'id': a['id'], 'name': a['name'], 'pattern': pattern, 'type': params.get('type', 'Bug'),
               'sim_type': wm.sim_type(params.get('type', 'Bug')), 'short': a['short'],
               'desc': a['desc'] + ' (In this world it works like %s.)' % (('the official ' + params['like']) if pattern == 'clone' else
                                                                         wm.ABILITY_PATTERNS[pattern][1].format(type=params.get('type', 'Bug'), stat=wm.STAT_WORDS.get(params.get('stat'), ''))),
               'family': FAMILY}
        rec.update({k: v for k, v in params.items() if k != 'type'})
        abilities[a['id']] = rec
    return moves, abilities, sigs


def encounter_rows():
    """{table key: [rows]} of the family's wild rows."""
    out = {}
    for sid, places in WILD.items():
        s = D.BY_ID[sid]
        for table, weight, levels, extra in places:
            out.setdefault(table, []).append({'name': s['name'], 'weight': weight, 'what': s['category'] + ' Pokémon', 'source_kind': 'custom',
                                              'source': SOURCE, 'levels': list(levels), 'family': FAMILY, **copy.deepcopy(extra)})
    for f in D.PETALURK_FORMS:
        for table, levels in PETALURK_MEADOWS:
            out.setdefault(table, []).append({'name': f['name'], 'weight': 1, 'what': 'Flower Ambush Pokémon (%s Form)' % f['forme'],
                                              'source_kind': 'custom', 'source': SOURCE, 'levels': list(levels), 'family': FAMILY,
                                              'season': [f['season'].casefold()]})
    return out


def sprite_files(look):
    """{'front', 'back', 'front_shiny', 'back_shiny'}: the PNG bytes pokettrpg's build wrote for a look."""
    return {'front': (SPRITES / 'gen5' / (look + '.png')).read_bytes(), 'back': (SPRITES / 'gen5-back' / (look + '.png')).read_bytes(),
            'front_shiny': (SPRITES / 'gen5-shiny' / (look + '.png')).read_bytes(),
            'back_shiny': (SPRITES / 'gen5-back-shiny' / (look + '.png')).read_bytes()}


def look_of(name):
    return D.toid(name) if '-' not in name else name.lower()


# ---------------------------------------------------------------------------------------------------------------- apply
def apply(world, media_root, write_media=True):
    """Put the family into `world` (a dict, changed in place); returns a summary. Media files are written to `media_root`
    (content-addressed) unless write_media is False (then only their names are computed)."""
    myai()
    import hashlib
    import art_links
    import pokemon_art
    rows = all_species_rows()
    names = {key(r['name']) for r in rows}
    old = [r for r in world.get('custom_species') or [] if isinstance(r, dict)]
    world['custom_species'] = [r for r in old if key(r.get('name')) not in names] + rows
    lines = line_rows()
    lids = {l['id'] for l in lines}
    world['custom_lines'] = [l for l in world.get('custom_lines') or [] if isinstance(l, dict) and l.get('id') not in lids] + lines
    tables = world.setdefault('encounter_tables', {})
    added = 0
    for table, new in encounter_rows().items():
        cur = [r for r in tables.get(table) or [] if not (isinstance(r, dict) and r.get('family') == FAMILY)]
        tables[table] = cur + new
        added += len(new)
    kit = world.get('world_moves')
    if isinstance(kit, dict) and isinstance(kit.get('moves'), dict):
        moves, abilities, sigs = kit_entries()
        kit['moves'].update(moves)
        kit.setdefault('abilities', {}).update(abilities)
        kit.setdefault('signatures', {}).update(sigs)
    poke = world.setdefault('pokemon', {})
    store = poke.setdefault('custom_sprites', {})
    sets = poke.setdefault('sprite_sets', {})
    links = world.setdefault('art_links', {})
    media = []
    for r in rows:
        files = sprite_files(look_of(r['name']))
        named = {}
        for view, raw in files.items():
            if write_media:
                named[view] = pokemon_art.media_copy(raw, media_root, {'family': FAMILY, 'species': r['name'], 'view': view,
                                                                       'source': 'pokettrpg Silkweave sprites (%s)' % view})
            else:
                named[view] = hashlib.md5(raw).hexdigest() + '.png'
            media.append(named[view])
        k = key(r['name'])
        mine = {'id': SET_ID, 'front': named['front'], 'back': named['back'], 'label': 'Silkweave design',
                'front_shiny': named['front_shiny'], 'front_shiny_of': named['front'],
                'back_shiny': named['back_shiny'], 'back_shiny_of': named['back']}
        store[k] = [mine] + [x for x in store.get(k) or [] if isinstance(x, dict) and x.get('id') != SET_ID][:5]
        sets[k] = 'custom:' + SET_ID
        links[art_links.custom(world, 'species', r['name'])] = {'pictures': [named['front'], named['back']], 'reference': named['front'],
                                                                'back': named['back'], 'family': FAMILY}
    return {'species': len(rows), 'lines': len(lines), 'wild_rows': added, 'media': len(set(media)),
            'kit': bool(isinstance(kit, dict) and kit.get('moves'))}


def store_dex(root, world):
    """Every Silkweave species and line in My AI's custom dex database (ISC-26)."""
    myai()
    import pokemon_custom_db as custom_db
    dex = custom_db.Dex(root)
    rows = [r for r in world.get('custom_species') or [] if isinstance(r, dict) and r.get('family') == FAMILY]
    lines = [l for l in world.get('custom_lines') or [] if isinstance(l, dict) and l.get('family') == FAMILY]
    custom_db.store_species(dex, world['id'], rows, lines)
    return len(rows), len(lines)


def main(argv):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('root')
    ap.add_argument('world')
    ap.add_argument('--media', default='O:/My AI/Projects/Generated Media')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args(argv[1:])
    myai()
    import ttrpg_play
    play = ttrpg_play.Play(Path(a.root))
    if a.dry_run:
        world = play.load(a.world)
        print(json.dumps(apply(world, a.media, write_media=False)))
        return
    out = {}
    play._owned_commit(a.world, lambda w: out.update(apply(w, a.media)))
    world = play.load(a.world)
    out['dex'] = store_dex(Path(a.root), world)
    print(json.dumps(out))


if __name__ == '__main__':
    main(sys.argv)
