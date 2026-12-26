"""The Silkweave family: 17 spider Pokémon and Petalurk's four flower forms, as one source of truth.

Transcribed from the owner's design bible (Silkweave_Fakemon_Design_Bible.docx, version 1.0, made with ChatGPT). Every number,
name, ability, move, learnset, evolution, Pokédex entry, sprite note and palette below comes from that bible. Two additions
are the owner's own answers: Petalurk's four flower forms are seasonal forms, each with its own shiny ("yes to the seasonal
forms of the grass type one each with individual shinies"); the bible names the forms (Daisy, Buttercup, Cherry, Autumn) and
gives one shiny for Petalurk, used for its Daisy form; the other three forms' shinies are designed here in the same spirit.

build_silkweave.py turns this module into the app's data files (Showdown dex, learnsets, moves, abilities, the backend's
custom dex) and the sprites; the tests read it to check every output.
"""

NUM_START = 3101   # free range: only Conductree (3019) lives in 3000-29999

# ---------------------------------------------------------------- species
# Each species: id, name, num, types, stats (hp atk def spa spd spe), abilities (0, 1, H), height m, weight kg, catch rate,
# base exp, EV yield, dex colour, category ("The X Pokémon"), entries (Pokédex), look (the bible's sprite design), branch,
# biology, footprint (w, h on the 96 x 96 canvas), palette (bible hex order), shiny (the bible's line), evolution.
SPECIES = [
    dict(id='silkbit', name='Silkbit', types=['Bug'], stats=(45, 40, 40, 40, 40, 65),
         abilities=('Run Away', 'Swarm', 'Silkcraft'), height=0.2, weight=1.2, catch=190, exp=55, ev={'spe': 1}, color='White',
         category='Apprentice', branch='Origin', inspiration='Ballooning spiderlings and juvenile jumping spiders; apprentice',
         biology='A tiny fluffy spider with an oversized head and yarn-ball abdomen. Its developing spinnerets leave threads on everything. It imitates other spiders\' techniques and disperses by ballooning, releasing silk to ride the wind.',
         look='Two round body sections, oversized fluffy head and smaller cream abdomen with a brown knot marking. Two huge glossy black eyes, six smaller dots. Eight short legs ending in dark rounded paws; one foreleg raised. Sit low; abdomen bounces as it walks, loose silk sticks to its feet.',
         footprint=(32, 28), palette=['#F4E6CE', '#D7BE98', '#A48C73', '#574B48', '#241F26'],
         shiny_text='Pale lavender fur, plum paws, turquoise eye highlights.',
         entries=['Silkbit practices weaving from the moment it hatches. Although its first webs are usually tangled messes, the shape of these webs can reveal what it will eventually evolve into.',
                  'On particularly windy days, groups of Silkbit release long strands of silk and float into the sky. Siblings carried to different habitats often evolve into entirely different Pokémon.'],
         evo=None, role='Early generalist; learns a variety of hunting techniques.', cute='Cute 10/10; creepy 0/10'),
    dict(id='tensilk', name='Tensilk', types=['Bug'], stats=(60, 65, 55, 65, 55, 85),
         abilities=('Silkcraft', 'Sniper', 'Preload'), height=0.4, weight=5.8, catch=120, exp=140, ev={'spe': 2}, color='Yellow',
         category='Tension', branch='Tension', inspiration='Ray spiders; apprentice engineer',
         biology='Tensilk tightens elastic silk like a spring and experiments with traps, often launching objects accidentally. Smooth amber plates protect its joints.',
         look='Rounded head with V-shaped dark goggle-like brow and two expressive eyes. Yellow teardrop abdomen with three spring-like dark bands. First four legs elongated with hooked tips for gripping silk, middle pair walking, rear pair thick anchors. Lean back while pulling a short stretched strand with central knot; idle animation shows it over-tightening and tumbling.',
         footprint=(48, 42), palette=['#F6D977', '#DCA650', '#A57243', '#655449', '#FFF4D8'],
         shiny_text='Mint-green abdomen, copper legs.',
         entries=['It stores energy in its elastic threads by drawing them tighter and tighter. Experienced Tensilk can launch objects many times heavier than themselves.',
                  'The forests inhabited by Tensilk are filled with strange contraptions. Many are abandoned halfway through construction when their creators discover a more efficient weaving technique.'],
         evo=dict(prevo='Silkbit', evoType='levelMove', evoMove='Tension Thread', evoLevel=18,
                  text='Silkbit at level 18+ knowing Tension Thread'),
         role='Setup-oriented intermediate.', cute='Cute 7/10; cool 5/10'),
    dict(id='arbaloom', name='Arbaloom', types=['Bug', 'Dark'], stats=(75, 120, 100, 65, 85, 75),
         abilities=('Trapwright', 'Stakeout', 'Preload'), height=1.3, weight=24.8, catch=45, exp=235, ev={'atk': 2, 'def': 1}, color='Green',
         category='Retaliation', branch='Tension', inspiration='Australian ballista spider (Propostira sp.); siege engineer and trapper',
         biology='Unlike the other tension-weavers, Arbaloom makes prey trigger its own launch. The real Australian ballista spider uses a tensioned silk trap to launch green tree ants into its web. Arbaloom\'s fictional scent glands produce territorial warning signals, applied to a small conical lure; aggressive Pokémon attack the bait and are catapulted into the capture web.',
         look='Small angular orange cephalothorax, two narrow calculating eyes and six tiny eyes. Elevated pear-shaped lime/olive abdomen with two dark side spots and an arrowhead knot. First leg pair extremely long, angled like ballista arms; second pair hooked for silk; third thin walking legs; fourth reinforced anchors with dark tips. Pale threads converge on a suspended conical lure below the body. Tall suspended silhouette, not a literal crossbow.',
         footprint=(88, 82), palette=['#C4D866', '#8CA64B', '#425B37', '#DB9A42', '#79502C', '#DFE9DB'],
         shiny_text='Deep violet abdomen, crimson-orange legs, golden silk.',
         entries=['Arbaloom constructs elaborate snares along the routes of territorial Bug Pokémon. The more aggressively its prey attacks the bait, the more violently the trap springs shut.',
                  'Its silk is capable of storing tremendous amounts of energy. Arbaloom rarely attacks first, preferring to remain motionless while opponents unknowingly provide the means of their own capture.',
                  'Researchers initially believed Arbaloom\'s elaborate webs were defective. It was only after watching a Durant attack one that they understood the true purpose of its construction.'],
         evo=dict(prevo='Tensilk', evoType='other', evoLevel=36,
                  evoCondition='at level 36+ after landing Tension Thread and Counter in the same battle',
                  text='Tensilk at level 36+ after using Tension Thread and Counter successfully in one battle'),
         role='Bulky reactive physical attacker. Ballista Snare / Crunch / Counter / Sticky Web.', cute='Cute 3/10; cool 10/10; creepy 6/10'),
    dict(id='triarac', name='Triarac', types=['Bug', 'Steel'], stats=(70, 135, 115, 45, 75, 80),
         abilities=('Sniper', 'Preload', 'Tinted Lens'), height=1.2, weight=54.0, catch=45, exp=235, ev={'atk': 3}, color='Gray',
         category='Crossbow', branch='Tension', inspiration='Hyptiotes cavatus triangle-weaver; crossbowman',
         biology='Triangle-weavers use body and silk to store energy and release a triangular web around prey. Triarac creates metallic elastic threads and senses prey through its anchor line.',
         look='Compact wedge body, broad triangular abdomen like a crossbow stock. Overlapping gunmetal plates, copper joints and pale silk. Two narrow red eyes below a pointed brow. First legs sweep outward in crescents; second pair holds triangular web; remaining four form stable firing stance. Three bright lines converge toward abdomen. Wide horizontal silhouette contrasts Arbaloom.',
         footprint=(88, 58), palette=['#BCC6C8', '#798890', '#36434D', '#AD7547', '#E66450'],
         shiny_text='Bronze armor, teal silk, blue eyes.',
         entries=['Triarac produces metallic silk that becomes remarkably elastic when stretched. It launches entire sections of its web to capture prey that would otherwise escape.',
                  'Triarac spend years perfecting their aim. Old individuals can judge the distance of an approaching Pokémon using only vibrations transmitted through their anchor thread.'],
         evo=dict(prevo='Tensilk', evoType='levelHold', evoItem='Metal Coat', evoLevel=36,
                  text='Tensilk at level 36+ holding Metal Coat'),
         role='Physical wallbreaker. Trifold Shot / X-Scissor / Drill Run / Tension Thread.', cute='Cool 10/10; cute 2/10'),
    dict(id='slingloom', name='Slingloom', types=['Bug', 'Electric'], stats=(65, 55, 60, 115, 90, 135),
         abilities=('Volt Absorb', 'Preload', 'Elastic Launch'), height=0.7, weight=13.6, catch=45, exp=235, ev={'spe': 3}, color='Yellow',
         category='Launch', branch='Tension', inspiration='Slingshot spiders (Epeirotypus, Theridiosoma); stunt performer',
         biology='Slingshot spiders draw their webs into a cone and release them toward prey. Slingloom generates electrostatic silk, stores energy and launches itself and its web at high speed.',
         look='Small aerodynamic body; elongated lemon-yellow lightning-bolt abdomen, electric-blue spring bands. Large cyan eyes and dark racing-goggle markings. Eight swept-back short legs, powerful rear pair. Front legs grip web edges, rear legs pull central strand; three windblown head tufts. Show two taut threads and sparks instead of a full web. Sprint-start stance.',
         footprint=(62, 55), palette=['#FFF079', '#F2C638', '#A88324', '#58D7F4', '#283A63'],
         shiny_text='Coral-orange body, violet electricity, white racing stripes.',
         entries=['Slingloom launches itself with such force that its silk trails briefly glow. By the time its prey notices the flash, it has already been caught.',
                  'Young Slingloom compete to see which can travel the farthest using a single web. They occasionally need rescuing after launching themselves into distant treetops.'],
         evo=dict(prevo='Tensilk', evoType='useItem', evoItem='Thunder Stone', text='Thunder Stone on Tensilk'),
         role='Fast special sweeper/pivot. Slingspark / Bug Buzz / Volt Switch / Agility.', cute='Cute 7/10; cool 9/10'),
    dict(id='loomlet', name='Loomlet', types=['Bug'], stats=(65, 50, 70, 70, 80, 50),
         abilities=('Swarm', 'Silkcraft', 'Tailor'), height=0.5, weight=6.4, catch=120, exp=140, ev={'spd': 2}, color='Brown',
         category='Weaver', branch='Web tools', inspiration='Garden orb-weavers; seamster',
         biology='Orb-weavers construct radial frames and sticky spiral threads; some recycle silk by eating old webs. Loomlet creates several types of silk and experiments with intricate patterns and shelters.',
         look='Round chestnut head, glossy oversized eyes and pale cheeks. Large circular abdomen resembling an embroidery hoop, cream spiral and central knot. Delicate rounded front legs manipulate silk; middle four walk; rear two handle spinneret threads. Curled head tuft. Hold a little circular web between raised forelegs.',
         footprint=(44, 43), palette=['#EBCDA3', '#C89760', '#94643E', '#674638', '#FFF4DC'],
         shiny_text='Dusty blue body, silver-white web patterns, dark blue feet.',
         entries=['It can produce several different kinds of thread. Experienced Loomlet weave shelters that are waterproof on the outside and exceptionally soft within.',
                  'Loomlet carefully consumes damaged portions of its web before replacing them. Clothing repaired by a trained Loomlet is said to be stronger than when it was new.'],
         evo=dict(prevo='Silkbit', evoType='levelMove', evoMove='Bug Bite', evoLevel=18, text='Silkbit level 18+ knowing Bug Bite'),
         role='Support and screen setter.', cute='Cute 9/10; creepy 1/10'),
    dict(id='bolaselle', name='Bolaselle', types=['Bug', 'Fairy'], stats=(80, 55, 75, 120, 105, 85),
         abilities=('Aroma Veil', 'Cute Charm', 'Alluring Silk'), height=0.8, weight=16.2, catch=45, exp=235, ev={'spa': 3}, color='Pink',
         category='Silk Lasso', branch='Web tools', inspiration='Mastophora bolas spiders; ribbon dancer and trick roper',
         biology='Bolas spiders attract moths using chemical mimicry and catch them with adhesive droplets on silk lines. Bolaselle swings a fragrant, luminous orb in intricate dance-like patterns.',
         look='Cream face with enormous amethyst eyes, pink cheeks and swept-back crests. Pearl-pink round abdomen, glossy heart-shaped marking and scalloped edge plates like a layered dress. Eight slender legs; rear six support dancer, one foreleg holds a line while other guides it. Long white-pink looping thread ends in translucent pink droplet with star highlight. Tilt body sideways with foreleg raised.',
         footprint=(78, 70), palette=['#FFF0DD', '#F4B9D3', '#DC77AD', '#8F568B', '#F8E5FF'],
         shiny_text='Seafoam abdomen, gold eyes, pale blue bolas.',
         entries=['Its fragrant silk attracts Pokémon from far beyond the reach of a normal web. It captures them with a single graceful swing.',
                  'The fragrance of its adhesive droplets changes throughout the night. Bolaselle remembers which scents attract different species and adjusts its technique accordingly.'],
         evo=dict(prevo='Loomlet', evoType='useItem', evoItem='Shiny Stone', text='Shiny Stone on Loomlet'),
         role='Special disruptor. Lure Lasso / Bug Buzz / Mystical Fire / Calm Mind.', cute='Cute 8/10; elegant 10/10'),
    dict(id='ogranet', name='Ogranet', types=['Bug', 'Dark'], stats=(75, 125, 75, 55, 80, 110),
         abilities=('Keen Eye', 'Frisk', 'Night Hunter'), height=1.5, weight=29.1, catch=45, exp=235, ev={'atk': 2, 'spe': 1}, color='Brown',
         category='Net Caster', branch='Web tools', inspiration='Deinopis ogre-faced net-casting spider; nocturnal monster hunter',
         biology='Ogre-faced spiders have enormous low-light eyes and capture prey with small silk nets held in their legs. Ogranet hangs motionless above trails and senses prey with its eyes and sensory hairs.',
         look='Elongated stick-like body with jagged taper. Small head dominated by two huge amber-white eyes (~70% of face), angular dark tusk-like mouthparts. Four crooked long forelegs hold rectangular net forward/downward. Four thin hindlegs extend backward like branches. Bark-brown abdomen with ivory spots and broken knot. Diagonal suspended pose.',
         footprint=(80, 88), palette=['#9A886F', '#645540', '#3E3534', '#E5D3A6', '#FFDA72'],
         shiny_text='Ash-gray body, near-black limbs, violet eyes.',
         entries=['Its enormous eyes can detect movements in almost complete darkness. Prey that passes beneath it is captured in a net before realizing that the branch above was alive.',
                  'Ogranet folds its body into the shape of a dead twig during daylight. Hikers sometimes mistake its enormous eyes for markings in the bark.'],
         evo=dict(prevo='Loomlet', evoType='levelMove', evoMove='Spider Web', evoLevel=36, evoCondition='at night',
                  text='Loomlet, level 36+ at night knowing Spider Web'),
         role='Fast physical ambusher. Nightcast / Leech Life / Sucker Punch / Knock Off.', cute='Creepy 10/10; cool 8/10'),
    dict(id='hatchit', name='Hatchit', types=['Bug', 'Ground'], stats=(70, 70, 105, 35, 65, 40),
         abilities=('Sturdy', 'Sand Veil', 'Burrow Guard'), height=0.5, weight=15.3, catch=120, exp=140, ev={'def': 2}, color='Brown',
         category='Burrow', branch='Concealed traps', inspiration='Ummidia trapdoor spiders; miner',
         biology='Trapdoor spiders build silk-lined burrows with concealed hinged entrances, detecting prey via vibrations. Hatchit is protective of its home and makes doors of soil, vegetation and silk.',
         look='Squat dark-brown body, rounded head, thick abdomen. Tiny black eyes under grumpy brow, ivory downward mouthparts. Eight sturdy short digging legs; first pair shovel-like. Circular earthy manhole-like abdomen plate with moss and blade of grass. Pose halfway emerged beneath raised plate, front legs forward.',
         footprint=(46, 35), palette=['#BA9668', '#876344', '#503D32', '#D7C09A', '#799454'],
         shiny_text='Red clay body, dark purple soil plate.',
         entries=['Hatchit spends several days constructing a single burrow. It becomes extremely upset when another Pokémon mistakes the entrance for an ordinary stone.',
                  'It detects footsteps through silk strands buried around its home. It can distinguish the footsteps of its Trainer from those of unfamiliar Pokémon.'],
         evo=dict(prevo='Silkbit', evoType='levelMove', evoMove='Dig', evoLevel=18, text='Silkbit level 18+ knowing Dig'),
         role='Physical defender and burrow specialist.', cute='Cute 8/10; grumpy 10/10'),
    dict(id='bastilid', name='Bastilid', types=['Bug', 'Steel'], stats=(90, 95, 150, 40, 110, 35),
         abilities=('Sturdy', 'Shell Armor', 'Burrow Guard'), height=1.6, weight=178.6, catch=45, exp=235, ev={'def': 3}, color='Gray',
         category='Bastion', branch='Concealed traps', inspiration='Cork-lid trapdoor spiders and Cyclocosmia armored trapdoor spiders; fortress knight',
         biology='Cyclocosmia spiders have a truncated abdomen that acts as a defensive plug. Bastilid builds fortifications of mineral-rich silk and seals its burrow with its reinforced abdominal shield.',
         look='Low wide mobile fortress. Huge circular abdominal plate occupies nearly half the sprite; scalloped steel rim, radial grooves, geometric knot, copper-gold engraving. Head beneath visor, two amber eyes. Eight thick segmented reinforced legs; first pair shield-like, middle legs load-bearing.',
         footprint=(90, 68), palette=['#B4B6AF', '#737F80', '#36454B', '#AD8956', '#E5B45E'],
         shiny_text='Dark bronze armor, moss-green engravings, blue eyes.',
         entries=['It reinforces the entrance to its burrow with plates of mineral-rich silk. Even Pokémon several times its size struggle to force the entrance open.',
                  'When protecting its young, Bastilid seals its chamber using the enormous plate on its abdomen. It will endure tremendous pressure without abandoning its post.'],
         evo=dict(prevo='Hatchit', evoType='levelHold', evoItem='Metal Coat', evoLevel=36,
                  text='Hatchit, level 36+ holding Metal Coat'),
         role='Physical wall/hazards. Hatch Guard / Body Press / Iron Defense / Stealth Rock.', cute='Cool 10/10; intimidating 9/10'),
    dict(id='pursnare', name='Pursnare', types=['Bug', 'Ghost'], stats=(70, 130, 85, 50, 85, 100),
         abilities=('Infiltrator', 'Stakeout', 'Thread Ambush'), height=1.4, weight=21.5, catch=45, exp=235, ev={'atk': 3}, color='Black',
         category='Hidden Fang', branch='Concealed traps', inspiration='Atypus and Sphodros purseweb spiders; assassin and haunted cocoon',
         biology='Purseweb spiders live in camouflaged silk tubes and seize prey by piercing the silk with their fangs, pulling prey inside and repairing the damage. Pursnare resembles a haunted tree root and rarely fully emerges.',
         look='Slender pitch-black spider, long abdomen and elongated ivory-violet fangs. Small glowing eyes, irregular facial plates. Long blade-like front legs, violet joints; six folded legs visible through tears. Dark-gray silken sleeve trails like tattered cloak, faint glowing seams and knot-shaped tear. Head and forelegs emerge from ragged opening.',
         footprint=(68, 90), palette=['#24212B', '#45404E', '#70647D', '#A89CBE', '#DCD3ED'],
         shiny_text='White silk, crimson fangs, charcoal body.',
         entries=['Its silken burrow resembles a harmless tree root. Pokémon that step upon it are seized by fangs that emerge directly through the silk.',
                  'Pursnare repairs every tear in its home after hunting. An abandoned sleeve sometimes continues to twitch long after its inhabitant has departed.'],
         evo=dict(prevo='Hatchit', evoType='useItem', evoItem='Dusk Stone', text='Dusk Stone on Hatchit'),
         role='Physical assassin. Veil Pierce / Leech Life / Shadow Sneak / Swords Dance.', cute='Cute 0/10; creepy 10/10'),
    dict(id='skimlet', name='Skimlet', types=['Bug', 'Water'], stats=(55, 75, 50, 65, 55, 85),
         abilities=('Water Absorb', 'Swift Swim', 'Waterwalker'), height=0.6, weight=7.5, catch=120, exp=140, ev={'spe': 2}, color='Blue',
         category='Pond Skater', branch='Aquatic', inspiration='Dolomedes fishing spiders; fisherman',
         biology='Fishing spiders use water-repellent hairs to walk on water and detect prey through surface vibrations. Skimlet extends forelegs over ponds and waits for ripples.',
         look='Flattened soft-blue body with cream side stripes; small pebble abdomen and droplet knot. Round curious face with blue-black eyes. Eight long thin horizontal legs with fluffy pads; front pair reaches forward. Two or three ripple rings near feet. Expression like a child patiently fishing.',
         footprint=(62, 35), palette=['#A8D8EA', '#6EA9C4', '#367393', '#F6E7CE', '#344C65'],
         shiny_text='Seafoam green, coral-pink stripes.',
         entries=['Skimlet treats the surface of a pond as an enormous web. Even the smallest ripple can reveal the location of a nearby Pokémon.',
                  'Its feet are covered in fine hairs that repel water. Groups of Skimlet are often seen racing across calm lakes just before sunset.'],
         evo=dict(prevo='Silkbit', evoType='useItem', evoItem='Water Stone', text='Water Stone on Silkbit'),
         role='Agile aquatic attacker.', cute='Cute 9/10; cool 5/10'),
    dict(id='bellubble', name='Bellubble', types=['Bug', 'Water'], stats=(105, 55, 85, 100, 125, 50),
         abilities=('Water Absorb', 'Hydration', 'Air Reservoir'), height=1.0, weight=22.7, catch=45, exp=235, ev={'spd': 3}, color='Blue',
         category='Diving Bell', branch='Aquatic', inspiration='Argyroneta aquatica diving bell spider; antique diver',
         biology='Diving bell spiders live underwater, building silk-supported air chambers that exchange oxygen with water. Bellubble transports air to its shelter and protects smaller Pokémon inside.',
         look='Broad round face, enormous glossy black eyes, cream cheeks. Navy spherical abdomen enclosed by a translucent air bubble about 1.5 times the head\'s diameter. Pearly blue edges, white highlights, pale silk bands form a basket around the lower bubble. Eight thick soft legs with flattened flipper tips; subtle golden lines suggest old diving gear. Float with relaxed legs and raised abdomen. The bubble surrounds the abdomen, not the head.',
         footprint=(69, 80), palette=['#CBF2F7', '#8FD3E1', '#62A9C9', '#315D7F', '#D7C89B'],
         shiny_text='Lavender-blue body, pink iridescent bubbles, golden silk.',
         entries=['Bellubble carries air from the surface to its underwater silk chamber. Smaller Pokémon sometimes gather inside the chamber when storms disturb their homes.',
                  'It carefully monitors the air within its shelter, replacing it whenever necessary. A healthy Bellubble can remain beneath the water for days without abandoning its home.'],
         evo=dict(prevo='Skimlet', evoType='levelMove', evoMove='Dive', evoLevel=36, text='Skimlet, level 36+ knowing Dive'),
         role='Special tank. Bell Shelter / Surf / Bug Buzz / Sticky Web.', cute='Cute 10/10; whimsical 10/10'),
    dict(id='pipounce', name='Pipounce', types=['Bug'], stats=(55, 80, 55, 65, 55, 75),
         abilities=('Technician', 'Keen Eye', 'Limber'), height=0.4, weight=4.1, catch=120, exp=140, ev={'spe': 2}, color='Black',
         category='Leaping', branch='Active hunter', inspiration='Phidippus regius regal jumping spider; explorer',
         biology='Jumping spiders stalk prey using vision and leap with silk safety lines. Pipounce observes its surroundings and follows trainers out of curiosity.',
         look='Large fuzzy black head nearly half the body, two enormous forward eyes and six smaller ones. White brows and mouth fur; rounded abdomen with three cream marks, one knot-shaped. Iridescent turquoise mouthparts. Eight stocky pale-banded fuzzy legs, rounded black toes; front pair raised inquisitively. Catlike pouncing stance.',
         footprint=(42, 36), palette=['#F0E7D8', '#B8B6B0', '#41434C', '#22232B', '#54B9B4'],
         shiny_text='Orange fur, cream brows, violet mouthparts.',
         entries=['Pipounce carefully judges the distance of every jump before leaving the ground. Even when it misses, a safety thread allows it to climb back to its original position.',
                  'Its excellent eyesight allows it to recognize its Trainer from far away. Excited individuals repeatedly leap into the air when their favorite person returns home.'],
         evo=dict(prevo='Silkbit', evoType='levelFriendship', evoLevel=18,
                  text='Silkbit level 18+ with high friendship'),
         role='Agile active hunter.', cute='Cute 10/10; playful 10/10'),
    dict(id='portiarch', name='Portiarch', types=['Bug', 'Psychic'], stats=(75, 65, 80, 125, 100, 75),
         abilities=('Anticipation', 'Analytic', 'Mastermind'), height=0.9, weight=18.9, catch=45, exp=235, ev={'spa': 2, 'spd': 1}, color='Purple',
         category='Strategist', branch='Active hunter', inspiration='Portia jumping spiders; chessmaster',
         biology='Portia spiders use flexible hunting strategies, aggressive mimicry and indirect routes to hunt other spiders. Portiarch plucks other webs to imitate trapped prey and senses movement through a psychic silk network.',
         look='Elegant pale-gray fur, violet markings, long ornamental limb tufts. Three ivory head points form a crown; two luminous violet eyes. Rounded bishop-like abdomen with diamond marking. Forelegs held in a thoughtful pose, four fringed middle legs, rear pair supports raised abdomen. Keep Pipounce\'s facial resemblance.',
         footprint=(70, 74), palette=['#EAE5D8', '#B8ACCD', '#8E74AC', '#514361', '#C49AE6'],
         shiny_text='Black and cream fur, gold ornaments, emerald eyes.',
         entries=['Portiarch plucks the webs of other spider Pokémon, reproducing vibrations that resemble struggling prey. It changes its signals whenever an opponent becomes suspicious.',
                  'It has been observed taking lengthy detours to reach prey from an unexpected direction. Some Trainers claim it can anticipate the outcome of an entire battle before making its first move.'],
         evo=dict(prevo='Pipounce', evoType='levelMove', evoMove='Calm Mind', evoLevel=36, text='Pipounce, level 36+ knowing Calm Mind'),
         role='Tactical special wallbreaker. False Signal / Bug Buzz / Calm Mind / Shadow Ball.', cute='Cute 6/10; elegant 9/10; cool 9/10'),
    dict(id='myrmidot', name='Myrmidot', types=['Bug', 'Dark'], stats=(65, 110, 80, 55, 80, 130),
         abilities=('Infiltrator', 'Adaptability', 'False Colony'), height=0.8, weight=12.1, catch=45, exp=235, ev={'spe': 3}, color='Red',
         category='Infiltrator', branch='Active hunter', inspiration='Myrmarachne ant-mimicking jumping spiders; undercover spy',
         biology='Ant-mimicking jumping spiders often imitate ants for predator protection. Myrmidot shelters near ant Pokémon colonies and adopts their movement patterns to remain unnoticed.',
         look='Small oval head, black eyes in red-brown facial markings. Narrowed cephalothorax creates the illusion of three insect body sections. Elongated pointed abdomen, dark red knot like an ant insignia. Front legs raised as false antennae; remaining six thin pointed legs walk. Two black mask-like facial patches.',
         footprint=(72, 55), palette=['#CB7651', '#96412E', '#5D2E2F', '#28242C', '#D6A56C'],
         shiny_text='Emerald body, dark copper legs.',
         entries=['It raises its foremost legs to resemble the antennae of Durant. Many predators pass it by, believing that an entire colony must be lurking nearby.',
                  'Myrmidot can reproduce the walking patterns of numerous Bug Pokémon. Researchers distinguish it from genuine ant Pokémon by observing it when it suddenly begins to run.'],
         evo=dict(prevo='Pipounce', evoType='levelMove', evoMove='Mimic', evoLevel=36, text='Pipounce, level 36+ knowing Mimic'),
         role='Fast physical pivot. Cover Break / U-turn / Knock Off / First Impression.', cute='Cute 5/10; cool 9/10'),
    dict(id='petalurk', name='Petalurk', types=['Bug', 'Grass'], stats=(90, 115, 95, 60, 110, 50),
         abilities=('Chlorophyll', 'Flower Veil', 'Blossom Ambush'), height=0.7, weight=11.6, catch=45, exp=235, ev={'atk': 2, 'spd': 1}, color='White',
         category='Flower Ambush', branch='Camouflage', inspiration='Misumena vatia flower crab spider; florist',
         biology='Female flower crab spiders can shift between white and yellow coloration and ambush pollinators. Petalurk changes its pigmentation to match blossoms and produces silk for shelters and eggs rather than hunting.',
         look='Small pale-yellow face, emerald eyes and pink cheeks. Wide flat cream abdomen with six petal-like extensions and a golden pollen-center knot. First two leg pairs broad, curved and flattened, extending sideways; rear four slender green stem-like legs. Low pose with front legs open as if hugging. Back resembles a flower with tiny green legs.',
         footprint=(76, 55), palette=['#FFF5D9', '#F0D77A', '#E79CA9', '#91BF73', '#426B4F'],
         shiny_text='Lavender petals, pale gold center, blue-green legs.',
         entries=['Petalurk slowly alters the pigments in its body to resemble the flowers around it. It remains motionless for hours while awaiting unsuspecting visitors.',
                  'Many Trainers mistake a resting Petalurk for an unusually large blossom. When disturbed, its petals suddenly unfold into powerful grasping limbs.'],
         evo=dict(prevo='Silkbit', evoType='useItem', evoItem='Leaf Stone', text='Leaf Stone on Silkbit; fully evolved in two stages'),
         role='Bulky physical attacker/sun sweeper. Petal Pincer / Leech Life / Synthesis / Swords Dance.', cute='Cute 10/10; creepy 3/10'),
]
for _i, _s in enumerate(SPECIES):
    _s['num'] = NUM_START + _i
BY_ID = {s['id']: s for s in SPECIES}

# ---------------------------------------------------------------- Petalurk's seasonal forms
# The bible: "Cosmetic forms: Daisy (cream), Buttercup (yellow), Cherry (pink), Autumn (orange); same stats." The owner made
# them seasonal. Daisy is the base form (the bible's own palette). Seasons follow the bloom: Cherry in spring, Buttercup in
# summer, Autumn in autumn, Daisy through the cold months (white like the first snow). Each form has its own shiny.
PETALURK_FORMS = [
    dict(forme='Daisy', id='petalurk', name='Petalurk', season='Winter', base=True,
         petals='#FFF5D9', petal_shade='#EFE3BC', center='#F0D77A', cheeks='#E79CA9', legs='#91BF73', legs_dark='#426B4F',
         face='#FBEFB8',
         note='Cream daisy petals and a golden pollen center; the bible\'s own Petalurk.',
         shiny=dict(petals='#CDB8EC', center='#F3E6A2', legs='#4FAFA0', text='Lavender petals, pale gold center, blue-green legs (the bible\'s shiny).')),
    dict(forme='Buttercup', id='petalurk-buttercup', name='Petalurk-Buttercup', season='Summer',
         petals='#FFE04A', petal_shade='#EDC12E', center='#D83A30', cheeks='#E79CA9', legs='#86B85E', legs_dark='#3F6A3A',
         face='#FFF1A8',
         note='Glossy buttercup-yellow petals with a red-orange center, for the long summer days.',
         shiny=dict(petals='#E5505F', center='#FFD45C', legs='#4FAFA0', text='Red-buttercup crimson petals, sunny gold center, blue-green legs.')),
    dict(forme='Cherry', id='petalurk-cherry', name='Petalurk-Cherry', season='Spring',
         petals='#F7B8CC', petal_shade='#E99AB4', center='#F5E08C', cheeks='#F2867A', legs='#8CC071', legs_dark='#3F6A4A',
         face='#FCE6EC',
         note='Pink cherry-blossom petals with a pale gold center, for spring.',
         shiny=dict(petals='#9FCBF2', center='#FFF6C8', legs='#4FAFA0', text='Pale sky-blue blossom petals, cream-white center, blue-green legs.')),
    dict(forme='Autumn', id='petalurk-autumn', name='Petalurk-Autumn', season='Autumn',
         petals='#F2914A', petal_shade='#D8733A', center='#A8323A', cheeks='#E7807A', legs='#91B86A', legs_dark='#4A6A3A',
         face='#FAD9A8',
         note='Burnt-orange autumn petals with a russet center, for autumn.',
         shiny=dict(petals='#E4ECF2', center='#9CC9E6', legs='#4FAFA0', text='Frost-silver petals with an icy blue center, blue-green legs: the first frost.')),
]
SEASON_MONTHS = {'Spring': (1, 2, 3), 'Summer': (4, 5, 6), 'Autumn': (7, 8, 9), 'Winter': (10, 11, 12)}

# ---------------------------------------------------------------- signature moves (the bible's 13)
MOVES = [
    dict(id='tensionthread', name='Tension Thread', type='Bug', category='Status', power=0, accuracy=True, pp=15, priority=0,
         target='self', flags={'snatch': 1, 'metronome': 1}, boosts={'atk': 1, 'spe': 1},
         short='Raises the user\'s Attack and Speed by 1.',
         desc='The user draws its elastic silk tight like a spring, raising its Attack and Speed by 1 stage.'),
    dict(id='ballistasnare', name='Ballista Snare', type='Bug', category='Physical', power=120, accuracy=100, pp=5, priority=-4,
         target='normal', flags={'protect': 1, 'mirror': 1, 'metronome': 1}, secondary={'chance': 100, 'boosts': {'spe': -1}},
         short='Fails unless the target hit the user this turn. Lowers its Speed.',
         desc='Usually goes last. Fails unless the selected target directly damaged the user earlier this turn (indirect damage and other attackers do not count; the user must survive). Lowers the target\'s Speed by 1 stage. Does not make contact.'),
    dict(id='trifoldshot', name='Trifold Shot', type='Steel', category='Physical', power=90, accuracy=100, pp=10, priority=0,
         target='normal', flags={'protect': 1, 'mirror': 1, 'metronome': 1}, critRatio=2,
         short='High critical hit ratio. Does not make contact.',
         desc='The user launches a folded triangle of metallic silk. Has a higher chance for a critical hit. Does not make contact.'),
    dict(id='slingspark', name='Slingspark', type='Electric', category='Special', power=120, accuracy=100, pp=5, priority=0,
         target='normal', flags={'protect': 1, 'mirror': 1, 'metronome': 1}, self={'boosts': {'spe': -1}},
         short='Lowers the user\'s Speed by 1 after a hit.',
         desc='The user slings itself at the target on electrostatic silk. Lowers the user\'s Speed by 1 stage after a successful hit.'),
    dict(id='lurelasso', name='Lure Lasso', type='Fairy', category='Special', power=75, accuracy=100, pp=10, priority=0,
         target='normal', flags={'protect': 1, 'mirror': 1, 'metronome': 1},
         short='Prevents the target from switching out while the user stays.',
         desc='The user swings a fragrant bolas. The target cannot switch out while the user remains active (standard trapping immunities apply: Ghost types and Shed Shell escape).'),
    dict(id='nightcast', name='Nightcast', type='Dark', category='Physical', power=85, accuracy=100, pp=10, priority=0,
         target='normal', flags={'protect': 1, 'mirror': 1, 'metronome': 1}, secondary={'chance': 100, 'boosts': {'spe': -1}},
         short='Lowers the target\'s Speed by 1. Hits Fly and Bounce.',
         desc='The user drops a silk net on the target. Lowers the target\'s Speed by 1 stage and can hit a target in the air during Fly or Bounce. Does not make contact.'),
    dict(id='hatchguard', name='Hatch Guard', type='Steel', category='Status', power=0, accuracy=True, pp=10, priority=4,
         target='self', flags={'noassist': 1, 'failcopycat': 1}, stallingMove=True, volatileStatus='hatchguard',
         short='Protects the user. Contact: attacker\'s Attack -1.',
         desc='The user seals itself under its armored lid, protecting it from most moves this turn. A Pokemon that makes contact with it has its Attack lowered by 1 stage. Fails more often if used in a row.'),
    dict(id='veilpierce', name='Veil Pierce', type='Ghost', category='Physical', power=80, accuracy=100, pp=10, priority=0,
         target='normal', flags={'contact': 1, 'protect': 1, 'mirror': 1, 'bypasssub': 1, 'metronome': 1},
         short='Ignores Substitute, Reflect and Aurora Veil.',
         desc='The user\'s fangs pierce straight through any barrier. Bypasses Substitute, Reflect and Aurora Veil, but not Protect.'),
    dict(id='ripplestrike', name='Ripple Strike', type='Water', category='Physical', power=65, accuracy=100, pp=15, priority=0,
         target='normal', flags={'contact': 1, 'protect': 1, 'mirror': 1, 'metronome': 1}, secondary={'chance': 30, 'boosts': {'spe': -1}},
         short='30% chance to lower the target\'s Speed by 1.',
         desc='The user strikes from a spreading ripple. Has a 30% chance to lower the target\'s Speed by 1 stage.'),
    dict(id='bellshelter', name='Bell Shelter', type='Water', category='Status', power=0, accuracy=True, pp=10, priority=0,
         target='self', flags={'snatch': 1, 'heal': 1, 'metronome': 1},
         short='Heals 1/3 HP (1/2 in rain), raises Sp. Def by 1.',
         desc='The user refills its air bell. Restores 1/3 of its maximum HP, or 1/2 in rain, and raises its Special Defense by 1 stage.'),
    dict(id='falsesignal', name='False Signal', type='Psychic', category='Special', power=80, accuracy=100, pp=10, priority=0,
         target='normal', flags={'protect': 1, 'mirror': 1, 'metronome': 1},
         short='120 power if the target used a status move this turn.',
         desc='The user plucks a web to mimic trapped prey. Power becomes 120 if the target has successfully used a status move earlier this turn.'),
    dict(id='coverbreak', name='Cover Break', type='Dark', category='Physical', power=65, accuracy=100, pp=15, priority=0,
         target='normal', flags={'contact': 1, 'protect': 1, 'mirror': 1, 'metronome': 1}, selfSwitch=True,
         short='User switches out after damaging the target.',
         desc='The user drops its disguise to strike, then switches out like U-turn.'),
    dict(id='petalpincer', name='Petal Pincer', type='Grass', category='Physical', power=85, accuracy=100, pp=10, priority=0,
         target='normal', flags={'contact': 1, 'protect': 1, 'mirror': 1, 'metronome': 1}, secondary={'chance': 30, 'boosts': {'atk': -1}},
         short='30% chance to lower the target\'s Attack by 1.',
         desc='The user\'s petals snap shut around the target. Has a 30% chance to lower the target\'s Attack by 1 stage.'),
]
MOVES_BY_NAME = {m['name']: m for m in MOVES}

# ---------------------------------------------------------------- original abilities (the bible's 14)
ABILITIES = [
    dict(id='silkcraft', name='Silkcraft', short='Moves that lower Speed have 1.2x accuracy.',
         desc='This Pokemon\'s moves that lower a target\'s Speed have their accuracy multiplied by 1.2. No effect on Sticky Web or moves without an accuracy check.'),
    dict(id='preload', name='Preload', short='First self-boosting move each entry: next attack 1.3x.',
         desc='The first move after this Pokemon enters battle that raises its own stats makes its next damaging move 30% stronger. Cannot stack; lost on switching out.'),
    dict(id='trapwright', name='Trapwright', short='First contact attacker each entry: loses 1/8 HP and 1 Speed.',
         desc='The first Pokemon to make contact with this Pokemon after it enters battle loses 1/8 of its maximum HP and has its Speed lowered by 1 stage.'),
    dict(id='elasticlaunch', name='Elastic Launch', short='Damaging moves 1.2x vs a slower target.',
         desc='This Pokemon\'s damaging moves have 1.2x power against a target with a lower current Speed. Ignores priority and Trick Room ordering.'),
    dict(id='tailor', name='Tailor', short='Reflect, Light Screen and Safeguard last 7 turns.',
         desc='Reflect, Light Screen and Safeguard set by this Pokemon last 7 turns instead of 5. Light Clay\'s 8-turn screens take precedence.'),
    dict(id='alluringsilk', name='Alluring Silk', short='First foe to switch in each entry: Sp. Atk -1.',
         desc='The first opposing Pokemon to switch in while this Pokemon is active has its Special Attack lowered by 1 stage. Once per entry; respects stat-drop immunities.'),
    dict(id='nighthunter', name='Night Hunter', short='Damaging moves ignore own accuracy drops and target evasion.',
         desc='This Pokemon\'s damaging moves ignore its own negative accuracy stages and the target\'s evasion stages, keeping their base accuracy.'),
    dict(id='burrowguard', name='Burrow Guard', short='First physical hit taken each entry: 0.75x damage.',
         desc='The first physical hit this Pokemon takes after entering battle deals 25% less damage. Only the first strike of a multi-hit move is reduced.'),
    dict(id='threadambush', name='Thread Ambush', short='First hit on a target that has not moved: 1.3x.',
         desc='Once per entry, this Pokemon\'s first damaging move against a target that has not yet acted this turn has 1.3x power.'),
    dict(id='waterwalker', name='Waterwalker', short='Ground-type damage halved in rain.',
         desc='While it is raining, this Pokemon takes half damage from Ground-type moves.'),
    dict(id='airreservoir', name='Air Reservoir', short='Super-effective special damage taken: 0.75x.',
         desc='Super-effective special attacks deal 25% less damage to this Pokemon. No effect on physical or neutral special damage.'),
    dict(id='mastermind', name='Mastermind', short='First hit each entry ignores foe defense boosts.',
         desc='The first successful damaging move this Pokemon uses after entering battle ignores the target\'s positive Defense and Special Defense stages (not abilities, screens or resistances).'),
    dict(id='falsecolony', name='False Colony', short='First super-effective hit taken each entry: 0.75x.',
         desc='The first super-effective damaging move this Pokemon takes after entering battle deals 25% less damage. Only the first strike of a multi-hit move is reduced.'),
    dict(id='blossomambush', name='Blossom Ambush', short='First hit on a target that has not moved: 1.3x.',
         desc='Once per entry, this Pokemon\'s first damaging move against a target that has not yet acted this turn has 1.3x power. (The bible\'s twin of Thread Ambush.)'),
    # the Mega Evolutions' abilities
    dict(id='siegeengine', name='Siege Engine', short='Hit by a foe\'s attack: next attack 1.5x.',
         desc='When a foe\'s attack damages this Pokemon, its ballista winds up and its next damaging move is 50% stronger. Cannot stack; lost on switching out.'),
    dict(id='overdraw', name='Overdraw', short='Damaging moves 1.3x vs a slower target.',
         desc='This Pokemon\'s damaging moves have 1.3x power against a target with a lower current Speed. Ignores priority and Trick Room ordering.'),
    dict(id='dragnet', name='Dragnet', short='Attacks trap the target; 1.2x vs a trapped target.',
         desc='A target damaged by this Pokemon\'s attacks cannot switch out while this Pokemon stays in (Ghost types and Shed Shell escape). Its damaging moves have 1.2x power against a trapped target.'),
    dict(id='portcullis', name='Portcullis', short='Contact hits taken: 0.75x and the attacker loses 1 Speed.',
         desc='Contact moves deal 25% less damage to this Pokemon, and a Pokemon that hits it with one has its Speed lowered by 1 stage.'),
]
ABILITY_NAMES = {a['name'] for a in ABILITIES}

# ---------------------------------------------------------------- Mega Evolutions
# Each one exaggerates what its base form is built around. +100 base stats, HP unchanged. `icon` is the stone's look:
# (glass, stripe, second colour); `spritenum` is the nearest official stone, for the battle client's icon sheet.
MEGAS = [
    dict(id='arbaloommega', base='arbaloom', name='Arbaloom-Mega', types=['Bug', 'Dark'], stats=(75, 165, 125, 65, 105, 85),
         ability='Siege Engine', height=2.4, weight=61.0, color='Green', stone='Arbaloomite', spritenum=613, icon=('#d8e6b0', '#c4d866', '#db9a42'),
         entries=['Mega Evolution has turned its whole body into a ballista. Its forelegs are the bow, twisted silk at its shoulders drives them, and a silk-wrapped bolt lies loaded along its back.',
                  'Every blow it takes winds the springs tighter. Whoever struck it is always the first target.']),
    dict(id='slingloommega', base='slingloom', name='Slingloom-Mega', types=['Bug', 'Electric'], stats=(65, 55, 70, 165, 100, 165),
         ability='Overdraw', height=1.6, weight=20.4, color='Yellow', stone='Slingloomite', spritenum=596, icon=('#c6ecf6', '#ffc52e', '#e8732c'),
         entries=['Its front legs have grown into the prongs of a giant slingshot, strung with bands of pure lightning. It has been seen launching itself across an entire valley.',
                  'The coils on its forelegs hum louder the further it pulls back. When the humming stops, it is already gone.']),
    dict(id='ogranetmega', base='ogranet', name='Ogranet-Mega', types=['Bug', 'Dark'], stats=(75, 165, 85, 55, 100, 140),
         ability='Dragnet', height=2.9, weight=48.5, color='Brown', stone='Ogranetite', spritenum=628, icon=('#e6dac8', '#a9672f', '#ffb02e'),
         entries=['It carries a net wide enough to cover a clearing. Nothing that brushes against the silk has ever been known to leave.',
                  'Its eyes have swollen until they fill its face. It can count the hairs on a Pokémon moving through total darkness.']),
    dict(id='bastilidmega', base='bastilid', name='Bastilid-Mega', types=['Bug', 'Steel'], stats=(90, 125, 200, 40, 140, 25),
         ability='Portcullis', height=3.1, weight=412.0, color='Gray', stone='Bastilidite', spritenum=621, icon=('#c8d2d8', '#5c7580', '#e8b94a'),
         entries=['The plate on its back has become a fortress gate ringed with battlements, and its forelegs end in tower shields. Whole colonies shelter behind it.',
                  'Anything that rams the gate finds the bars dropping behind it. It has never been moved from a post it chose to hold.']),
]

# ---------------------------------------------------------------- learnsets (the bible's tables)
# Level 0 = learned on evolution ("Evo" in the bible).
SILKBIT_LEVELS = [(1, 'Struggle Bug'), (1, 'Tackle'), (4, 'String Shot'), (7, 'Leer'), (10, 'Bug Bite'), (13, 'Bite'),
                  (15, 'Quick Attack'), (18, 'Tension Thread'), (21, 'Dig'), (24, 'Spider Web'), (27, 'Agility'),
                  (30, 'Sticky Web'), (34, 'Leech Life'), (38, 'Baton Pass'), (42, 'Bug Buzz')]
_INTER_LEVELS = (0, 20, 24, 28, 32, 36, 40, 44, 48, 52)
_INTER = {
    'tensilk': ['Bind', 'Focus Energy', 'Pin Missile', 'Agility', 'Counter', 'Tension Thread', 'Lunge', 'Baton Pass', 'X-Scissor', 'Fell Stinger'],
    'loomlet': ['Silk Trap', 'Protect', 'Struggle Bug', 'Sticky Web', 'Spider Web', 'Signal Beam', 'Light Screen', 'Reflect', 'Bug Buzz', 'Safeguard'],
    'hatchit': ['Sand Tomb', 'Defense Curl', 'Bulldoze', 'Dig', 'Iron Defense', 'Counter', 'Body Press', 'Iron Head', 'Earthquake', 'First Impression'],
    'skimlet': ['Water Gun', 'Aqua Jet', 'Ripple Strike', 'Aqua Ring', 'Water Pulse', 'Dive', 'Liquidation', 'Agility', 'Hydro Pump', 'Lunge'],
    'pipounce': ['Pounce', 'Quick Attack', 'Fury Swipes', 'Acrobatics', 'Mimic', 'Calm Mind', 'Sucker Punch', 'U-turn', 'Leech Life', 'First Impression'],
}
_FINAL_LEVELS = (0, 36, 40, 44, 48, 52, 56, 60)
_FINAL = {
    'arbaloom': ['Ballista Snare', 'Payback', 'Sucker Punch', 'Crunch', 'Counter', 'Sticky Web', 'First Impression', 'Foul Play'],
    'triarac': ['Trifold Shot', 'Metal Claw', 'Iron Head', 'Drill Run', 'X-Scissor', 'Iron Defense', 'Smart Strike', 'Megahorn'],
    'slingloom': ['Slingspark', 'Electroweb', 'Electro Ball', 'Volt Switch', 'Discharge', 'Agility', 'Bug Buzz', 'Thunder'],
    'bolaselle': ['Lure Lasso', 'Draining Kiss', 'Sweet Scent', 'Dazzling Gleam', 'Calm Mind', 'Bug Buzz', 'Moonblast', 'Mystical Fire'],
    'ogranet': ['Nightcast', 'Assurance', 'Sucker Punch', 'Throat Chop', 'Crunch', 'Leech Life', 'Nasty Plot', 'First Impression'],
    'bastilid': ['Hatch Guard', 'Metal Burst', 'Iron Head', 'Stealth Rock', 'Body Press', 'Iron Defense', 'Heavy Slam', 'Gyro Ball'],
    'pursnare': ['Veil Pierce', 'Shadow Sneak', 'Shadow Claw', 'Phantom Force', 'Leech Life', 'Spite', 'Swords Dance', 'Destiny Bond'],
}
_LATE_LEVELS = (0, 20, 24, 28, 32, 36, 40, 44, 48, 52, 56, 60)
_LATE = {   # None = "—" in the bible (the pre-evolution's own moves cover those levels)
    'bellubble': ['Bell Shelter', None, None, None, None, 'Bubble Beam', 'Brine', 'Surf', 'Whirlpool', 'Bug Buzz', 'Mirror Coat', 'Hydro Pump'],
    'portiarch': ['False Signal', None, None, None, None, 'Psybeam', 'Psychic', 'Trick', 'Calm Mind', 'Future Sight', 'Psychic Terrain', 'Stored Power'],
    'myrmidot': ['Cover Break', None, None, None, None, 'Feint', 'Assurance', 'Knock Off', 'U-turn', 'Taunt', 'Sucker Punch', 'First Impression'],
    'petalurk': ['Petal Pincer', 'Absorb', 'Sweet Scent', 'Magical Leaf', 'Grassy Terrain', 'Seed Bomb', 'Synthesis', 'Leech Life', 'Swords Dance', 'Grassy Glide', 'Power Whip', 'Solar Blade'],
}
EGG_MOVES = ['Lunge', 'Fell Stinger', 'First Impression', 'Struggle Bug', 'Skitter Smack', 'Infestation', 'Counter', 'Feint',
             'Disable', 'Lick', 'Memento', 'Poison Fang']
FAMILY_TMS = ['Protect', 'Substitute', 'Rest', 'Sleep Talk', 'Endure', 'Facade', 'Helping Hand', 'Trailblaze', 'Struggle Bug',
              'Pounce', 'Bug Bite', 'Infestation', 'Skitter Smack', 'Tera Blast', 'Dig']   # "Dig is also available via TM"
BRANCH_TMS = {
    'arbaloom': ['Knock Off', 'Taunt', 'Foul Play', 'Poison Jab', 'Swords Dance'],
    'triarac': ['Flash Cannon', 'Steel Beam', 'Rock Blast', 'Iron Head', 'Drill Run'],
    'slingloom': ['Thunderbolt', 'Thunder Wave', 'Charge Beam', 'Energy Ball'],
    'bolaselle': ['Moonblast', 'Charm', 'Light Screen', 'Reflect', 'Misty Terrain'],
    'ogranet': ['Throat Chop', 'Night Slash', 'Low Sweep', 'Poison Jab'],
    'bastilid': ['Earthquake', 'Stone Edge', 'Body Press', 'Heavy Slam', 'Spikes'],
    'pursnare': ['Shadow Ball', 'Poltergeist', 'Will-O-Wisp', 'Hex', 'Taunt'],
    'bellubble': ['Ice Beam', 'Chilling Water', 'Rain Dance', 'Life Dew', 'Icy Wind'],
    'portiarch': ['Psychic', 'Psyshock', 'Trick Room', 'Shadow Ball', 'Dazzling Gleam'],
    'myrmidot': ['Low Kick', 'Thief', 'Acrobatics', 'Encore', 'Swords Dance'],
    'petalurk': ['Energy Ball', 'Sunny Day', 'Solar Blade', 'Leaf Storm', 'Bullet Seed'],
}


def own_levels(sid):
    """[(level, move name)] of a species' own table (0 = on evolution)."""
    if sid == 'silkbit':
        return list(SILKBIT_LEVELS)
    if sid in _INTER:
        return list(zip(_INTER_LEVELS, _INTER[sid]))
    if sid in _FINAL:
        return list(zip(_FINAL_LEVELS, _FINAL[sid]))
    if sid in _LATE:
        return [(lv, m) for lv, m in zip(_LATE_LEVELS, _LATE[sid]) if m]
    raise KeyError(sid)


def prevo_id(sid):
    evo = BY_ID[sid]['evo']
    return evo and evo['prevo'].lower()


def level_moves(sid):
    """[(level, move)] a species learns by level: its own table plus its pre-evolution's moves below the level its own table
    starts (the bible: evolved members may relearn their pre-evolution moves and Silkbit's level-one moves)."""
    mine = own_levels(sid)
    pre = prevo_id(sid)
    if not pre:
        return mine
    first = min(lv for lv, _ in mine if lv > 0)
    inherited = [(max(lv, 1), m) for lv, m in level_moves(pre) if lv < first]
    need = BY_ID[sid]['evo'].get('evoMove')   # the move it had to know to evolve stays learnable
    if need and need not in [m for _, m in inherited]:
        inherited += [(lv, m) for lv, m in level_moves(pre) if m == need][:1]
    return inherited + mine


def line_of(sid):
    """The species and its pre-evolutions, base first."""
    out = [sid]
    while prevo_id(out[0]):
        out.insert(0, prevo_id(out[0]))
    return out


def evos_of(sid):
    return [s['name'] for s in SPECIES if s['evo'] and s['evo']['prevo'].lower() == sid]


def tms_of(sid):
    return list(dict.fromkeys(FAMILY_TMS + BRANCH_TMS.get(sid, [])))


def all_move_names():
    names = set()
    for s in SPECIES:
        names.update(m for _, m in level_moves(s['id']))
        names.update(tms_of(s['id']))
    names.update(EGG_MOVES)
    return names


def toid(text):
    return ''.join(ch for ch in str(text).lower() if ch.isalnum())
