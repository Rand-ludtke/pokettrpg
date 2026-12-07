"""Queue WAI-illustrious designs of the Silkweave family in a My AI world (owner 2026-12-07: "for images im fine with a 96x96
version but also make one with the WAI model").

My AI paints new Pokemon designs with WAI-illustrious in quiet moments (wai_queue, T860/T882/T920): the front from the
species' written description, then its back view after the front, then shiny front and back from the colour changer, and
keeps them as the species' 'Design' sprite set next to the sets it already has. The 96x96 Silkweave set stays the chosen set.
This script only queues those jobs, through My AI's own rules:
  - each species record gets an 'art_card' written from the design bible (animal, body plan, look, size, pose), the field
    the encyclopedist would otherwise write, so no model is asked to describe it
  - every later stage names its previous stage ('prev'), so it is painted after it with the painted design as its reference
  - Petalurk's Buttercup, Cherry and Autumn forms follow the painted Daisy design, in their own petal colours
The running app's design ticker paints them (Settings 'wai_idle_minutes' of no input, or a battle on the battle screen).

    python -B scripts/silkweave/myai_wai.py <ttrpg data root> <world id> [--dry-run]
    python -B scripts/silkweave/myai_wai.py <ttrpg data root> <world id> --status
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import silkweave_data as D  # noqa: E402
from myai_world import myai  # noqa: E402

# the base Petalurk's petal clause, replaced in each seasonal form by its own colours
DAISY = 'Wide flat cream abdomen with six petal-like extensions and a golden pollen-center knot.'
FORM_PETALS = {
    'petalurk-buttercup': 'Wide flat abdomen with six glossy buttercup-yellow petal-like extensions and a red-orange center knot.',
    'petalurk-cherry': 'Wide flat abdomen with six soft pink cherry-blossom petal-like extensions and a pale gold center knot.',
    'petalurk-autumn': 'Wide flat abdomen with six burnt-orange autumn-leaf petal-like extensions and a russet center knot.',
}
POSE = {'silkbit': 'sitting low, one foreleg raised', 'petalurk': 'low ambush pose, front legs open like petals'}
# (animal it is based on, its 3-5 defining features), from the bible's look text
DESIGN = {
    'silkbit': ('jumping spiderling', ['oversized fluffy head', 'two huge glossy black eyes', 'small cream yarn-ball abdomen with a brown knot', 'eight short legs with dark round paws']),
    'tensilk': ('ray spider', ['V-shaped dark goggle-like brow', 'yellow teardrop abdomen with three spring-like dark bands', 'long hooked front legs pulling a taut silk strand']),
    'arbaloom': ('ballista spider', ['small angular orange head with narrow eyes', 'tall lime-olive pear-shaped abdomen', 'very long front legs angled like ballista arms', 'conical silk lure hanging below']),
    'triarac': ('triangle-weaver spider', ['wide wedge body like a crossbow stock', 'overlapping gunmetal plates with copper joints', 'two narrow red eyes', 'triangular web held in the second legs']),
    'slingloom': ('slingshot spider', ['lemon-yellow lightning-bolt abdomen with electric-blue bands', 'large cyan eyes with racing-goggle markings', 'three windblown head tufts', 'sparks on two taut threads']),
    'loomlet': ('orb-weaver spider', ['round chestnut head with a curled tuft', 'glossy oversized eyes and pale cheeks', 'circular abdomen like an embroidery hoop with a cream spiral', 'small round web held up in the forelegs']),
    'bolaselle': ('bolas spider', ['enormous amethyst eyes and swept-back crests', 'pearl-pink round abdomen with a heart marking', 'scalloped plates like a layered dress', 'looping thread ending in a pink droplet']),
    'ogranet': ('ogre-faced spider', ['long stick-like bark-brown body', 'two huge amber-white eyes', 'dark tusk-like mouthparts', 'rectangular silk net held in the forelegs']),
    'hatchit': ('trapdoor spider', ['squat dark-brown body', 'grumpy brow over tiny black eyes', 'shovel-like front legs', 'round earthy manhole-like plate with moss']),
    'bastilid': ('armored trapdoor spider', ['huge round steel shield plate on the abdomen', 'scalloped rim with copper-gold engraving', 'two amber eyes under a visor', 'thick armoured legs']),
    'pursnare': ('purseweb spider', ['slender pitch-black body', 'long ivory-violet fangs', 'blade-like front legs with violet joints', 'tattered dark-grey silk sleeve like a cloak with glowing seams']),
    'skimlet': ('fishing spider', ['flat soft-blue body with cream side stripes', 'round curious face with blue-black eyes', 'eight long thin legs with fluffy pads', 'ripple rings on water under its feet']),
    'bellubble': ('diving bell spider', ['broad round face with glossy black eyes', 'navy round abdomen inside a big clear air bubble', 'pale silk bands like a basket under the bubble', 'flipper-tipped legs']),
    'pipounce': ('jumping spider', ['large fuzzy black head', 'two enormous forward eyes with white brows', 'iridescent turquoise mouthparts', 'stocky pale-banded fuzzy legs, front pair raised']),
    'portiarch': ('jumping spider', ['elegant pale-grey fur with violet markings', 'crown of three ivory head points', 'two luminous violet eyes', 'bishop-like abdomen with a diamond marking']),
    'myrmidot': ('ant-mimic spider', ['body shaped like three ant segments', 'red-brown face with black mask patches', 'front legs raised like antennae', 'pointed abdomen with a dark red insignia']),
    'petalurk': ('flower crab spider', ['small pale-yellow face with emerald eyes and pink cheeks', 'wide flat abdomen with six petal-like extensions', 'broad curved front legs spread sideways', 'slender green stem-like rear legs']),
}
FORM_FEATURE = {
    'petalurk-buttercup': 'six glossy buttercup-yellow petals with a red-orange center',
    'petalurk-cherry': 'six soft pink cherry-blossom petals with a pale gold center',
    'petalurk-autumn': 'six burnt-orange autumn-leaf petals with a russet center',
}


def looks():
    """[(name, id, species dict, look text, prev name)]: the 17 species in line order, then Petalurk's three other forms."""
    out = []
    for s in D.SPECIES:
        prev = (s.get('evo') or {}).get('prevo') or None
        out.append((s['name'], s['id'], s, s['look'], prev))
    base = D.BY_ID['petalurk']
    for f in D.PETALURK_FORMS:
        if f.get('base'):
            continue
        look = base['look'].replace(DAISY, FORM_PETALS[f['id']])
        if look == base['look']:
            raise SystemExit('The Daisy petal clause changed in silkweave_data; update DAISY in myai_wai.py.')
        out.append((f['name'], f['id'], base, look, 'Petalurk'))
    return out


def art_card(s, look, sid):
    """The design bible's words in the shape the encyclopedist writes ('art_card', ttrpg_image_prompts.species_card)."""
    animal, features = DESIGN[s['id']]
    if sid in FORM_FEATURE:
        features = [FORM_FEATURE[sid] if 'petal' in f else f for f in features]
    return {'animal': animal, 'body_plan': 'insectoid', 'features': list(features),
            'description': ('A spider Pokemon with eight legs. ' + look)[:700], 'size': '%.1f m' % s['height'],
            'pose': POSE.get(sid.split('-')[0], 'standing on all eight legs')}


def queue(world, dry=False):
    import art_links
    import ttrpg_image_prompts as prompts
    import wai_queue
    records = {str(r.get('name') or '').casefold(): r for r in world.get('custom_species') or [] if isinstance(r, dict)}
    out = []
    for name, sid, s, look, prev in looks():
        rec = records.get(name.casefold())
        if rec is None:
            raise SystemExit('%s is not in this world yet; run myai_world.py first.' % name)
        rec['art_card'] = art_card(s, look, sid)
        eid = art_links.custom(world, 'species', name)
        card = prompts.species_card(rec, name, rec.get('types') or s['types'], '', '', '')
        before = art_links.custom(world, 'species', prev) if prev else None
        job = wai_queue.add(world, eid, name, card, before, [eid], kind='species')
        req = wai_queue.request_for(world, job)
        out.append({'name': name, 'entity': eid, 'status': job['status'], 'prev': before, 'prompt': req['prompt'] if dry else None})
    return out


def status(world):
    import wai_queue
    names = {n.casefold() for n, *_ in looks()}
    return [{'job': j['entity'].rsplit(':', 1)[-1], 'status': j.get('status'), 'image': j.get('image'), 'error': j.get('error')}
            for j in wai_queue.jobs(world) if str(j.get('name') or '').casefold() in names]


def main(argv):
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument('root')
    ap.add_argument('world')
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--status', action='store_true')
    a = ap.parse_args(argv[1:])
    myai()
    import ttrpg_play
    play = ttrpg_play.Play(Path(a.root))
    if a.status:
        print(json.dumps(status(play.load(a.world)), indent=1))
        return
    if a.dry_run:
        print(json.dumps(queue(play.load(a.world), dry=True), indent=1, ensure_ascii=False))
        return
    out = []
    play._owned_commit(a.world, lambda w: out.extend(queue(w)))
    print(json.dumps(out, indent=1))


if __name__ == '__main__':
    main(sys.argv)
