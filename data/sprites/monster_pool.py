"""The pool of monsters whose sprites the expert model draws, written to ``sprites_to_generate.jsonl``.

Each monster's description and its ``expected_sprites`` are built from the same pose list, so the two
always agree. ``expected_sprites`` is a guide to what the description asks for (for the judge and for
wiring), not names the expert must use. ``split`` holds out about a fifth of the pool by family.
"""

from __future__ import annotations

import json
import random
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

GAME_SRC = Path(__file__).resolve().parents[2] / "game/src"
OUT_PATH = Path(__file__).resolve().parent / "sprites_to_generate.jsonl"

DIFFICULTY_COUNTS = {"easy": 60, "medium": 80, "hard": 60}
TEST_SHARE = 0.2
HERO_MENTION_SHARE = (0.15, 0.25)  # how often a description compares the monster to the hero
SPLIT_SEED = 0

Difficulty = Literal["easy", "medium", "hard"]
Size = Literal["tiny", "small", "medium", "large", "huge"]


@dataclass(frozen=True)
class Pose:
    name: str
    frames: int
    phrase: str


@dataclass(frozen=True)
class Part:
    """An attack effect (``name`` is the sprite suffix) or a projectile (``name`` is its kind)."""

    name: str
    text: str


@dataclass(frozen=True)
class Monster:
    kind: str
    family: str
    difficulty: Difficulty
    size: Size
    name: str
    look: str
    poses: tuple[Pose, ...]
    effect: Part | None = None
    projectile: Part | None = None


def anim(name: str, frames: int, phrase: str) -> Pose:
    return Pose(name, frames, f"a {frames}-frame {phrase}")


def pose(name: str, phrase: str) -> Pose:
    return Pose(name, 1, phrase)


MONSTERS: tuple[Monster, ...] = (
    # --- wolves and dogs ---
    Monster(
        "snow_wolf", "wolf", "easy", "large",
        "A snow wolf.",
        "a large white wolf seen from the side, a little bulkier than a grey wolf, with pale blue-grey "
        "shading on its belly and legs, a thick ruff of fur at its neck, pointed ears, an icy blue eye "
        "and a bushy tail held out behind it",
        (anim("run", 2, "running animation"), pose("crouch", "a crouched wind-up pose"),
         pose("bite", "a biting pose with its jaws open")),
        effect=Part("bite_arc", "While the bite lands, a pale blue bite arc flashes in front of its jaws: "
                    "a thin crescent taller than the wolf, bulging forward."),
    ),
    Monster(
        "coyote", "wolf", "easy", "medium",
        "A coyote.",
        "a lean sandy-brown coyote seen from the side, a little longer than the hero is tall, with a cream throat and belly, "
        "large pointed ears, a narrow muzzle, amber eyes and a black-tipped bushy tail hanging low",
        (anim("run", 2, "loping running animation"), pose("crouch", "a crouched wind-up pose"),
         pose("bite", "a snapping pose with its jaws open")),
    ),
    Monster(
        "jackal", "wolf", "easy", "small",
        "A jackal.",
        "a small golden jackal seen from the side, thin-legged, with a darker saddle of black and silver "
        "fur on its back, tall ears, a pointed snout and a short bushy tail",
        (anim("run", 2, "running animation"), pose("crouch", "a low crouched wind-up pose"),
         pose("bite", "a biting pose lunging forward")),
    ),
    Monster(
        "dire_wolf", "wolf", "medium", "large",
        "A dire wolf.",
        "a large, rangy black wolf seen from the side, about as tall as the hero and much longer, with a "
        "bristling grey mane along its spine, a scarred muzzle, long yellowed fangs, glowing red eyes "
        "and ragged ears",
        (anim("run", 2, "running animation"), pose("crouch", "a crouched wind-up pose with its hackles up"),
         pose("bite", "a biting pose with its jaws wide, showing its long fangs")),
        effect=Part("bite_arc", "While the bite lands, a dark red bite arc flashes in front of its jaws: "
                    "a thick crescent taller than the wolf."),
    ),
    Monster(
        "shadow_wolf", "wolf", "medium", "medium",
        "A shadow wolf.",
        "a medium-sized wolf made of smoke and shadow, seen from the side, partly see-through, its dark "
        "purple-black body breaking into wisps at the tail and paws, with two glowing violet eyes",
        (anim("run", 2, "running animation with the wisps trailing"),
         pose("crouch", "a crouched wind-up pose"), pose("bite", "a biting pose with its jaws open")),
        effect=Part("bite_arc", "While the bite lands, a violet bite arc flashes in front of its jaws: "
                    "a thin crescent of smoke."),
    ),
    Monster(
        "three_headed_wolf", "wolf", "hard", "huge",
        "A three-headed hound.",
        "a huge three-headed hound seen from the side, with dark brown fur, a broad chest, three heads "
        "on thick necks fanning up and forward, each with red eyes and its own jaws, and a spiked iron "
        "collar on each neck",
        (anim("run", 2, "running animation"),
         pose("crouch", "a crouched wind-up pose with all three heads drawn back"),
         pose("bite", "a biting pose with all three heads lunging forward, jaws open")),
        effect=Part("bite_arc", "While the bite lands, a wide orange bite arc flashes in front of the "
                    "heads: a thick crescent much taller than the hound, wide enough to cover all three "
                    "jaws."),
    ),
    Monster(
        "stray_dog", "dog", "easy", "small",
        "A stray dog.",
        "a small, scruffy mutt seen from the side, with patchy tan and white fur, one floppy ear and one "
        "upright ear, a dark nose, a stubby tail and a frayed rope collar",
        (anim("run", 2, "running animation"), pose("crouch", "a crouched, growling wind-up pose"),
         pose("bite", "a biting pose with its jaws open")),
    ),
    Monster(
        "guard_dog", "dog", "medium", "medium",
        "A guard dog.",
        "a medium-sized, stocky brindle bulldog seen from the side, with a wide jaw, an underbite showing "
        "two fangs, cropped ears, a thick neck in a spiked black leather collar and a short leather "
        "harness with an iron ring on its back",
        (anim("run", 2, "running animation"), pose("crouch", "a crouched wind-up pose"),
         pose("bite", "a biting pose with its wide jaws open")),
    ),
    Monster(
        "hellhound", "dog", "medium", "large",
        "A hellhound.",
        "a large black hound seen from the side, with glowing orange cracks running through its hide like "
        "cooling lava, burning yellow eyes, a ridge of small flames along its back and a smouldering tail",
        (anim("run", 2, "running animation with the flames flickering"),
         pose("crouch", "a crouched wind-up pose"), pose("bite", "a biting pose with its jaws open")),
        effect=Part("fire_bite", "While the bite lands, a burst of orange and yellow flame flashes in "
                    "front of its jaws, shaped like a short crescent."),
    ),
    # --- trolls ---
    Monster(
        "bridge_troll", "troll", "medium", "large",
        "A bridge troll that fights with its fists.",
        "a large, squat brown troll seen from the front, round-bellied and about as wide as it is tall, "
        "with mossy patches on its shoulders, a long drooping nose, stringy black hair and a rope belt",
        (anim("walk", 2, "waddling walking animation"),
         pose("windup", "a wind-up pose with one fist pulled back"),
         pose("punch", "a punching pose with that fist thrust forward")),
    ),
    Monster(
        "troll_shaman", "troll", "hard", "large",
        "A troll shaman that casts green hexes.",
        "a large green troll seen from the front, a little hunched, wearing a cloak of grey feathers and "
        "a bone necklace, with a long gnarled staff topped with a glowing green crystal in its right hand",
        (anim("walk", 2, "walking animation with the staff planted at its side"),
         pose("cast", "a casting pose with the staff raised high and the crystal flaring")),
        projectile=Part("hex_orb", "The hex orb is its own small sprite: a round swirl of bright green "
                        "magic with a pale core and a short trailing wisp."),
    ),
    Monster(
        "cave_troll", "troll", "hard", "huge",
        "A cave troll.",
        "a huge grey-blue troll seen from the front, towering over the hero, with rough stone-like skin, "
        "a heavy brow, small tusks, moss in the cracks of its skin and a spiked wooden club in its right "
        "hand",
        (anim("walk", 2, "lumbering walking animation with the club dragging"),
         pose("windup", "a wind-up pose with the club lifted overhead"),
         pose("slam", "a slam pose with the club smashed into the ground in front of it")),
        effect=Part("shockwave", "While the slam lands, a burst of cracked earth and dust flies up in "
                    "front of it: a low, wide spray of brown and grey chunks."),
    ),
    # --- cats ---
    Monster(
        "cat", "cat", "easy", "small",
        "A cat.",
        "an orange tabby cat seen from the side, small, with darker orange stripes, green eyes, white paws "
        "and a tail",
        (anim("run", 2, "running animation"), pose("crouch", "a crouched wind-up pose"),
         pose("pounce", "a pouncing pose")),
    ),
    Monster(
        "black_cat", "cat", "easy", "small",
        "A black cat.",
        "a sleek black cat seen from the side, much smaller than the hero, with a dark grey sheen along its back, bright yellow "
        "eyes, a pink nose and a long tail curled up at the tip",
        (anim("run", 2, "running animation"),
         pose("crouch", "a wind-up pose with its back arched and fur puffed up"),
         pose("pounce", "a pouncing pose with its claws out")),
    ),
    Monster(
        "lynx", "cat", "easy", "medium",
        "A lynx.",
        "a medium-sized grey-brown lynx seen from the side, with black tufts on its ears, a ruff of pale "
        "fur along its jaw, faint dark spots on its legs, big paws and a short black-tipped tail",
        (anim("run", 2, "running animation"), pose("crouch", "a crouched wind-up pose"),
         pose("pounce", "a pouncing pose")),
    ),
    Monster(
        "sabertooth_cat", "cat", "medium", "large",
        "A sabertooth cat.",
        "a large, muscular tawny cat seen from the side, with two long curved white fangs hanging below "
        "its jaw, darker brown spots on its haunches, a short stubby tail and heavy front paws",
        (anim("run", 2, "running animation"), pose("crouch", "a crouched wind-up pose"),
         pose("pounce", "a pouncing pose with its jaws wide")),
        effect=Part("claw_slash", "While the pounce lands, a claw slash flashes in front of it: three "
                    "parallel white streaks, slightly curved."),
    ),
    # --- spiders ---
    Monster(
        "cave_spider", "spider", "easy", "small",
        "A cave spider.",
        "a brown spider seen from above, about half the hero's size, with a round hairy abdomen, eight short legs, two pale fangs "
        "and a cluster of tiny black eyes",
        (anim("walk", 2, "walking animation with its legs alternating"),
         pose("rear", "a wind-up pose reared up with its front legs raised"),
         pose("bite", "a biting pose lunging forward with its fangs out")),
    ),
    Monster(
        "spider", "spider", "medium", "small",
        "A spider that shoots webs.",
        "a black spider seen from above, slightly smaller than the hero, with eight thin legs, a red mark "
        "on its back and small red eyes",
        (anim("walk", 2, "walking animation with its legs alternating"),
         pose("raised", "a raised pose while it gets ready to shoot")),
        projectile=Part("web", "The web ball is its own small sprite: a white and light grey web pattern."),
    ),
    Monster(
        "jumping_spider", "spider", "medium", "tiny",
        "A jumping spider.",
        "a tiny, fuzzy jumping spider seen from above, with two big shiny front eyes, a black body, white "
        "bands on its legs and a small blue-green shimmering patch on its back",
        (anim("hop", 2, "hopping animation"), pose("crouch", "a crouched wind-up pose"),
         pose("leap", "a leaping pose with its front legs reaching out")),
    ),
    Monster(
        "frost_spider", "spider", "medium", "medium",
        "A frost spider that spits ice.",
        "a medium-sized pale blue spider seen from above, with a frosted white abdomen, eight jagged legs "
        "tipped with icicles and six glinting white eyes",
        (anim("walk", 2, "walking animation with its legs alternating"),
         pose("raised", "a raised pose with its abdomen lifted, getting ready to spit")),
        projectile=Part("frost_web", "The frost web is its own small sprite: a light blue web pattern "
                        "glittering with white ice crystals."),
    ),
    Monster(
        "giant_tarantula", "spider", "hard", "huge",
        "A giant tarantula.",
        "a huge tarantula seen from above, covered in brown and orange banded hair, with eight thick "
        "jointed legs, large curved black fangs and a glossy cluster of eyes",
        (anim("walk", 3, "walking animation with its legs stepping in waves"),
         pose("rear", "a wind-up pose reared up with its front legs raised"),
         pose("bite", "a biting pose with its fangs driven forward")),
        effect=Part("fang_strike", "While the bite lands, two curved white streaks flash in front of its "
                    "fangs."),
    ),
    Monster(
        "arachne", "spider", "hard", "large",
        "A spider queen.",
        "a large creature with the upper body of a pale woman and the lower body of a giant black spider, "
        "seen from the front, with long silver hair, a crown of black thorns, four red eyes, eight jointed "
        "legs and a curved bone spear",
        (anim("walk", 2, "walking animation with its spider legs alternating"),
         pose("raise", "a wind-up pose with the spear raised"),
         pose("thrust", "a thrusting pose with the spear driven forward")),
        effect=Part("spear_thrust", "While the thrust lands, a narrow white streak flashes in front of "
                    "the spear point."),
    ),
    # --- rabbits ---
    Monster(
        "bunny", "rabbit", "easy", "small",
        "A bunny that never attacks.",
        "a white bunny seen from the side, small, with long ears that are pink inside, a pink nose, a "
        "black eye and a round white tail",
        (anim("hop", 2, "hopping animation"),),
    ),
    Monster(
        "dust_bunny", "rabbit", "easy", "tiny",
        "A dust bunny that never attacks.",
        "a tiny round ball of grey dust and lint with two small black eyes and a few stray fluff strands "
        "sticking out",
        (anim("bounce", 2, "bouncing animation"),),
    ),
    Monster(
        "jackalope", "rabbit", "medium", "small",
        "A jackalope.",
        "a small brown hare seen from the side, its antlers reaching about the hero's waist, with long ears, a pair of branching antlers like a deer's, "
        "a white belly and a fluffy white tail",
        (anim("hop", 2, "hopping animation"),
         pose("crouch", "a wind-up pose with its head lowered and antlers forward"),
         pose("charge", "a charging pose leaping forward antlers first")),
    ),
    # --- snakes ---
    Monster(
        "viper", "snake", "easy", "small",
        "A viper.",
        "a small green viper seen from the side, low to the ground in an S-curve, with a pale yellow belly, "
        "a diamond-shaped head, a dark zigzag along its back and a red forked tongue",
        (anim("slither", 2, "slithering animation"),
         pose("coil", "a coiled wind-up pose with its head drawn back"),
         pose("strike", "a striking pose with its head shot forward and fangs bared")),
    ),
    Monster(
        "cobra", "snake", "medium", "medium",
        "A cobra that spits venom.",
        "a medium-sized tan cobra rearing up from the ground, with a wide hood marked with a dark "
        "spectacle pattern, a cream belly, black eyes and a forked tongue",
        (anim("slither", 2, "slithering animation"),
         pose("hood", "a wind-up pose reared up with its hood flared wide"),
         pose("spit", "a spitting pose with its mouth open and head thrust forward")),
        projectile=Part("venom_spit", "The venom is its own small sprite: a glob of green venom with a few "
                        "droplets trailing behind it."),
    ),
    Monster(
        "winged_snake", "snake", "hard", "medium",
        "A red snake with white wings that spits fireballs.",
        "a red snake with white feathered wings, about the hero's size, coiled on the ground while it "
        "moves, with a paler red belly, yellow eyes and a forked tongue",
        (anim("coil", 2, "coiled slithering animation on the ground"),
         pose("hover", "a hovering pose high in the air with its white wings spread"),
         pose("spit", "a spitting pose in the air with its mouth open")),
        projectile=Part("fireball", "The fireball is its own sprite, relatively large: a bright yellow core "
                        "inside orange and red flames with a short tail."),
    ),
    Monster(
        "two_headed_serpent", "snake", "hard", "large",
        "A two-headed serpent.",
        "a large purple serpent seen from the side, its thick body coiled in loops, with gold scales on "
        "its belly, a frill of spines along its back, and two heads on forked necks, each with green "
        "eyes and long fangs",
        (anim("slither", 2, "slithering animation"),
         pose("rear", "a wind-up pose with both heads raised high"),
         pose("strike", "a striking pose with both heads lunging forward")),
        effect=Part("double_bite", "While the strike lands, two small white bite arcs flash in front of "
                    "the heads, one above the other."),
    ),
    # --- rats ---
    Monster(
        "rat", "rat", "easy", "tiny",
        "A rat.",
        "a tiny brown rat seen from the side, no taller than the hero's ankle, with a pink nose, pink ears, beady black eyes and a long "
        "pink tail",
        (anim("scurry", 2, "scurrying animation"), pose("crouch", "a crouched wind-up pose"),
         pose("bite", "a biting pose with its teeth bared")),
    ),
    Monster(
        "giant_rat", "rat", "easy", "medium",
        "A giant rat.",
        "a grey rat about as big as the hero, seen from the side, with matted fur, yellow buck teeth, red "
        "eyes, a torn ear and a thick scaly tail",
        (anim("run", 2, "running animation"), pose("crouch", "a crouched wind-up pose"),
         pose("bite", "a biting pose with its teeth bared")),
    ),
    Monster(
        "plague_rat", "rat", "medium", "small",
        "A plague rat.",
        "a small, sickly rat seen from the side, with patchy greenish-grey fur, bald spots, oozing sores, "
        "glowing green eyes and a ragged tail, with a faint green drip under its jaw",
        (anim("scurry", 2, "scurrying animation"), pose("crouch", "a crouched wind-up pose"),
         pose("bite", "a biting pose")),
        effect=Part("poison_cloud", "While the bite lands, a puff of sickly green gas bursts in front of "
                    "its mouth: a small lumpy cloud in two shades of green."),
    ),
    Monster(
        "rat_king", "rat", "hard", "medium",
        "A rat king.",
        "a medium-sized tangle of six grey rats seen from above, their pink tails knotted together in the "
        "middle and their heads pointing outward in a ring, each with red eyes and bared teeth",
        (anim("writhe", 3, "writhing animation with the rats squirming"),
         pose("bunch", "a wind-up pose with all the heads pulled in"),
         pose("lunge", "a lunging pose with all the heads snapping outward")),
    ),
    # --- bats ---
    Monster(
        "bat", "bat", "easy", "tiny",
        "A bat.",
        "a tiny brown bat seen from the front, about the size of the hero's head, with leathery wings, big pointed ears, tiny fangs and beady "
        "black eyes",
        (anim("flap", 2, "flapping animation"), pose("rise", "a wind-up pose with its wings raised high"),
         pose("dive", "a diving pose with its wings swept back")),
    ),
    Monster(
        "vampire_bat", "bat", "medium", "small",
        "A vampire bat.",
        "a small black bat seen from the front, with wide wings whose membranes are dark red, glowing red "
        "eyes, long white fangs and a tuft of grey fur on its chest",
        (anim("flap", 2, "flapping animation"), pose("rise", "a wind-up pose with its wings raised high"),
         pose("dive", "a diving pose with its fangs bared")),
    ),
    Monster(
        "fire_bat", "bat", "medium", "small",
        "A fire bat.",
        "a small bat of glowing embers seen from the front, with a charcoal-black body, wings edged in "
        "orange flame, bright yellow eyes and a few sparks trailing below it",
        (anim("flap", 3, "flapping animation with the flames flickering"),
         pose("rise", "a wind-up pose with its wings raised and flaring"),
         pose("dive", "a diving pose with its wings swept back")),
    ),
    Monster(
        "bat_swarm", "bat", "hard", "large",
        "A swarm of bats.",
        "a large cloud of five small black bats seen from the front, flying close together at different "
        "heights and angles, each with spread wings and tiny red eyes",
        (anim("flap", 3, "flapping animation with the bats shifting places"),
         pose("gather", "a wind-up pose with the bats bunched tightly together"),
         pose("swoop", "a swooping pose with the bats streaming forward in a line")),
    ),
    # --- slimes ---
    Monster(
        "green_slime", "slime", "easy", "small",
        "A green slime.",
        "a green slime, a round jelly blob about half the hero's height, with a lighter green shine on top, a darker green base "
        "and two black dot eyes",
        (anim("bounce", 2, "bouncing animation, squashing and stretching"),
         pose("swell", "a wind-up pose swelled up tall"), pose("slam", "a slam pose splatted flat and wide")),
    ),
    Monster(
        "blue_slime", "slime", "easy", "small",
        "A blue slime.",
        "a small blue slime shaped like a teardrop, with a white highlight on its top, a pale blue drip at "
        "its base and a tiny smiling mouth",
        (anim("bounce", 2, "bouncing animation"), pose("swell", "a wind-up pose swelled up tall"),
         pose("slam", "a slam pose splatted flat")),
    ),
    Monster(
        "pink_slime", "slime", "easy", "tiny",
        "A pink slime.",
        "a tiny pink slime, a little dome of jelly with a glossy white shine, rosy cheeks and two "
        "sparkling black eyes",
        (anim("bounce", 2, "bouncing animation"), pose("swell", "a wind-up pose swelled up"),
         pose("slam", "a slam pose splatted flat")),
    ),
    Monster(
        "acid_slime", "slime", "medium", "medium",
        "An acid slime that spits acid.",
        "a medium-sized yellow-green slime, see-through, with darker bubbles and a half-dissolved bone "
        "floating inside it, two hollow eyes and a sizzling rim at its base",
        (anim("bounce", 2, "bouncing animation"), pose("swell", "a wind-up pose puffed up"),
         pose("spit", "a spitting pose with a wide open mouth")),
        projectile=Part("acid_glob", "The acid glob is its own small sprite: bright yellow-green acid with "
                        "darker spots and a dripping tail."),
    ),
    Monster(
        "magma_slime", "slime", "medium", "medium",
        "A magma slime.",
        "a medium-sized slime of molten rock, a dark cracked crust over glowing orange cracks, with a "
        "bright yellow core showing through and two white-hot eyes",
        (anim("bounce", 2, "bouncing animation with the cracks glowing brighter and dimmer"),
         pose("swell", "a wind-up pose swelled up"), pose("slam", "a slam pose splatted flat and wide")),
    ),
    Monster(
        "king_slime", "slime", "hard", "huge",
        "A king slime.",
        "a huge purple slime, a wobbly dome three times as wide as the hero, with a lighter purple shine, two large eyes, a wide grinning "
        "mouth and a small golden crown set on top",
        (anim("bounce", 2, "bouncing animation"), pose("swell", "a wind-up pose swelled up tall"),
         pose("slam", "a slam pose splatted flat and wide")),
        effect=Part("splash", "While the slam lands, a wide splash of purple goo bursts out in front: a low "
                    "spray of droplets and splats."),
    ),
    Monster(
        "slime_knight", "slime", "hard", "medium",
        "A slime knight.",
        "a medium-sized teal slime wearing a dented knight's helmet with a red plume, a small round shield "
        "stuck to one side of its body and a short sword held in a stretched-out arm of goo",
        (anim("bounce", 2, "bouncing animation"),
         pose("raise", "a wind-up pose with the sword raised on its goo arm"),
         pose("swing", "a swinging pose with the sword brought down")),
        effect=Part("sword_slash", "While the swing lands, a white crescent slash flashes in front of it."),
    ),
    # --- goblins ---
    Monster(
        "goblin_runt", "goblin", "easy", "small",
        "A goblin runt.",
        "a small green goblin seen from the front, shorter than the hero, with long pointed ears, a big "
        "nose, a toothy grin, a ragged brown tunic and bare feet",
        (anim("walk", 2, "walking animation"),
         pose("windup", "a wind-up pose with its clawed hands raised"),
         pose("scratch", "a scratching pose lunging forward with its claws out")),
    ),
    Monster(
        "goblin", "goblin", "medium", "medium",
        "A goblin with a dagger.",
        "a goblin seen from the front, about the hero's size, with green skin, pointed ears, yellow eyes, a patched "
        "leather vest and a rusty dagger in its right hand",
        (anim("walk", 2, "walking animation"), pose("raise", "a wind-up pose with the dagger raised"),
         pose("stab", "a stabbing pose with the dagger thrust forward")),
        effect=Part("slash", "While the stab lands, a short white slash streak flashes in front of the "
                    "dagger."),
    ),
    Monster(
        "goblin_archer", "goblin", "medium", "medium",
        "A goblin archer that shoots arrows.",
        "a medium-sized goblin seen from the front, with green skin, a brown leather hood, a quiver of "
        "arrows on its back and a short bow in its left hand",
        (anim("walk", 2, "walking animation with the bow held low"),
         pose("raised", "a pose with the bow raised"),
         pose("drawn", "a pose with the bow drawn and an arrow nocked")),
        projectile=Part("goblin_arrow", "The arrow is its own small sprite: a crude arrow with a black "
                        "stone head and red feather fletching."),
    ),
    Monster(
        "goblin_bomber", "goblin", "medium", "small",
        "A goblin that throws bombs.",
        "a small goblin seen from the front, with green skin, leather goggles pushed up on its forehead, a "
        "soot-smudged apron and a round black bomb with a lit fuse in its right hand",
        (anim("walk", 2, "walking animation"),
         pose("windup", "a throwing wind-up pose with the bomb held back over its shoulder"),
         pose("throw", "a throwing pose with its arm swung forward and its hand empty")),
        projectile=Part("bomb", "The bomb is its own small sprite: a round black bomb with a grey highlight "
                        "and a short fuse sparking yellow."),
    ),
    Monster(
        "hobgoblin", "goblin", "medium", "medium",
        "A hobgoblin with a spear.",
        "a hobgoblin seen from the front, a little taller and broader than the hero, with orange-red skin, "
        "a flat nose, small tusks, scale armour over a dark tunic and a long iron-tipped spear",
        (anim("walk", 2, "walking animation with the spear upright"),
         pose("ready", "a wind-up pose with the spear pulled back"),
         pose("thrust", "a thrusting pose with the spear driven forward")),
        effect=Part("spear_thrust", "While the thrust lands, a narrow white streak flashes in front of the "
                    "spear point."),
    ),
    Monster(
        "goblin_shaman", "goblin", "hard", "small",
        "A goblin shaman that throws fireballs.",
        "a small, hunched goblin seen from the front, with green skin, a horned animal skull worn as a "
        "mask, a cloak of patched furs, beaded necklaces and a twisted staff with a flickering flame on "
        "top",
        (anim("walk", 2, "walking animation"),
         pose("cast", "a casting pose with the staff thrust forward and the flame flaring")),
        projectile=Part("goblin_fireball", "The fireball is its own small sprite: orange flames around a "
                        "yellow core with a red tail."),
    ),
    Monster(
        "goblin_wolf_rider", "goblin", "hard", "large",
        "A goblin riding a wolf.",
        "a large figure seen from the side: a small green goblin in a leather cap riding a brown wolf, "
        "sitting on a red saddle blanket, gripping the reins with one hand and a short curved sword with "
        "the other; the wolf has yellow eyes and bared teeth",
        (anim("run", 2, "running animation with the wolf galloping"),
         pose("windup", "a wind-up pose with the wolf crouched and the goblin's sword raised"),
         pose("attack", "an attacking pose with the wolf lunging and the goblin slashing")),
        effect=Part("slash", "While the attack lands, a white crescent slash flashes in front of the "
                    "wolf's head."),
    ),
    # --- undead ---
    Monster(
        "skeleton", "skeleton", "easy", "medium",
        "A skeleton.",
        "a skeleton seen from the front, as tall as the hero, with off-white bones, a grinning skull with dark eye "
        "sockets, a see-through ribcage and bony arms ending in long fingers",
        (anim("walk", 2, "shambling walking animation"),
         pose("windup", "a wind-up pose with both bony arms raised"),
         pose("swipe", "a swiping pose with its arms slashing down")),
    ),
    Monster(
        "skeleton_dog", "skeleton", "easy", "small",
        "A skeleton dog.",
        "a small skeletal dog seen from the side, with off-white bones, visible ribs, a bony tail and a "
        "skull with glowing green eye sockets",
        (anim("run", 2, "running animation"), pose("crouch", "a crouched wind-up pose"),
         pose("bite", "a biting pose with its jaws open")),
    ),
    Monster(
        "skeleton_warrior", "skeleton", "medium", "medium",
        "A skeleton warrior.",
        "a medium-sized skeleton seen from the front, with a dented iron helmet, a round wooden shield on "
        "its left arm and a chipped short sword in its right hand",
        (anim("walk", 2, "walking animation"), pose("raise", "a wind-up pose with the sword raised"),
         pose("swing", "a swinging pose with the sword brought down")),
        effect=Part("sword_slash", "While the swing lands, a white crescent slash flashes in front of it, "
                    "about as tall as the skeleton."),
    ),
    Monster(
        "skeleton_archer", "skeleton", "medium", "medium",
        "A skeleton archer that shoots arrows.",
        "a medium-sized skeleton seen from the front, with a tattered green hood, a quiver on its back and "
        "a longbow in its left hand",
        (anim("walk", 2, "walking animation with the bow held low"),
         pose("raised", "a pose with the bow raised"),
         pose("drawn", "a pose with the bow drawn and an arrow nocked")),
        projectile=Part("bone_arrow", "The arrow is its own small sprite: a thin arrow carved from bone, "
                        "with a white shaft, a jagged bone tip and grey fletching."),
    ),
    Monster(
        "skeleton_pirate", "skeleton", "medium", "medium",
        "A skeleton pirate.",
        "a medium-sized skeleton seen from the front, with a red bandana, a black eye patch over one "
        "socket, a torn striped shirt, a gold earring and a curved cutlass",
        (anim("walk", 2, "swaggering walking animation"),
         pose("raise", "a wind-up pose with the cutlass raised"),
         pose("slash", "a slashing pose with the cutlass swept across")),
        effect=Part("cutlass_slash", "While the slash lands, a curved white streak flashes in front of it."),
    ),
    Monster(
        "skeleton_knight", "skeleton", "hard", "large",
        "A skeleton knight.",
        "a large skeleton in black plate armour seen from the front, taller than the hero, with a horned "
        "helm, a tattered purple cape, glowing blue eyes in its skull and a huge two-handed sword",
        (anim("walk", 2, "walking animation"), pose("raise", "a wind-up pose with the sword raised high"),
         pose("swing", "a swinging pose with the sword brought down")),
        effect=Part("greatsword_slash", "While the swing lands, a wide pale blue crescent slash flashes in "
                    "front of it, taller than the knight."),
    ),
    Monster(
        "zombie", "zombie", "easy", "medium",
        "A zombie.",
        "a zombie seen from the front, slightly taller than the hero, with grey-green skin, a torn blue shirt, ragged "
        "trousers, sunken white eyes and arms held out stiffly in front",
        (anim("walk", 2, "shambling walking animation"),
         pose("windup", "a wind-up pose leaning back with its arms raised"),
         pose("grab", "a grabbing pose lunging forward")),
    ),
    Monster(
        "zombie_dog", "zombie", "easy", "medium",
        "A zombie dog.",
        "a medium-sized rotting dog seen from the side, with patchy brown fur, bare ribs showing on one "
        "flank, one milky white eye and a ragged ear",
        (anim("run", 2, "limping running animation"), pose("crouch", "a crouched wind-up pose"),
         pose("bite", "a biting pose")),
    ),
    Monster(
        "bloated_zombie", "zombie", "medium", "large",
        "A bloated zombie that spits bile.",
        "a large, swollen zombie seen from the front, round and wide, with blotchy purple-green skin "
        "stretched tight, stitches across its belly, a tiny head and stubby arms",
        (anim("walk", 2, "waddling walking animation"),
         pose("swell", "a wind-up pose with its cheeks and belly puffed out"),
         pose("spew", "a spewing pose with its mouth open wide")),
        projectile=Part("bile_glob", "The bile is its own small sprite: a glob of yellow-green bile with a "
                        "few drips."),
    ),
    Monster(
        "zombie_miner", "zombie", "medium", "medium",
        "A zombie miner.",
        "a medium-sized zombie seen from the front, with a dented hard hat whose lamp glows a dim yellow, "
        "a dusty grey coat, grey-green skin and a pickaxe gripped in both hands",
        (anim("walk", 2, "shambling walking animation"),
         pose("raise", "a wind-up pose with the pickaxe raised overhead"),
         pose("swing", "a swinging pose with the pickaxe brought down")),
    ),
    Monster(
        "mummy", "mummy", "easy", "medium",
        "A mummy.",
        "a mummy about the hero's size seen from the front, wrapped head to toe in dirty cream bandages "
        "with a few loose strips hanging, and two glowing green eyes peering out",
        (anim("walk", 2, "shambling walking animation"),
         pose("raise", "a wind-up pose with its arms raised"),
         pose("swipe", "a swiping pose with its arms swung down")),
    ),
    Monster(
        "mummy_priest", "mummy", "hard", "medium",
        "A mummy priest that hurls scarabs.",
        "a medium-sized mummy seen from the front, wrapped in cream bandages, wearing a gold death mask, "
        "a blue and gold striped headdress and a beaded collar, holding a staff topped with a gold scarab",
        (anim("walk", 2, "walking animation"),
         pose("cast", "a casting pose with the staff raised and the scarab glowing green")),
        projectile=Part("scarab", "The scarab is its own small sprite: a black beetle with a glinting green "
                        "shell and tiny legs."),
    ),
    Monster(
        "vampire", "vampire", "hard", "medium",
        "A vampire.",
        "a medium-sized vampire seen from the front, pale, with slicked black hair, red eyes, two fangs, a "
        "dark grey waistcoat and a black high-collared cape lined with red",
        (anim("walk", 2, "gliding walking animation"),
         pose("cloak", "a wind-up pose with the cape spread wide like wings"),
         pose("lunge", "a lunging pose with its clawed hands reaching forward")),
        effect=Part("claw_slash", "While the lunge lands, three thin red claw streaks flash in front of it."),
    ),
    Monster(
        "dullahan", "undead_rider", "hard", "huge",
        "A headless horseman.",
        "a huge figure seen from the side: a headless knight in dark green armour and a tattered black "
        "cloak, riding a black horse with glowing blue eyes and a misty mane, and holding its own helmeted "
        "head under one arm while the other hand holds a long whip",
        (anim("ride", 2, "galloping animation"),
         pose("rear", "a wind-up pose with the horse rearing and the whip raised"),
         pose("lash", "a lashing pose with the whip cracked forward")),
        effect=Part("whip_lash", "While the lash lands, a long wavy streak of ghostly blue light flashes in "
                    "front of it."),
    ),
    # --- ghosts ---
    Monster(
        "will_o_wisp", "ghost", "easy", "tiny",
        "A will-o'-the-wisp.",
        "a tiny floating ball of pale blue light with a brighter white core, a soft glow and a flickering "
        "flame-like tip",
        (anim("flicker", 2, "flickering animation"), pose("flare", "a wind-up pose glowing larger"),
         pose("dart", "a darting pose stretched into a streak")),
    ),
    Monster(
        "ghost", "ghost", "medium", "medium",
        "A ghost.",
        "a medium-sized floating ghost, a white sheet-like shape that fades into a wispy tail instead of "
        "legs, partly see-through, with pale blue edges, two hollow black eyes and a round open mouth",
        (anim("float", 2, "floating animation bobbing up and down"),
         pose("loom", "a wind-up pose stretched up tall with its arms raised"),
         pose("lunge", "a lunging pose swooping forward")),
    ),
    Monster(
        "lantern_ghost", "ghost", "medium", "small",
        "A lantern ghost that throws ghost fire.",
        "a small grey ghost seen from the front, its body fading into wisps below, with sad hollow eyes "
        "and an old iron lantern held out in front, burning with a green flame",
        (anim("float", 2, "floating animation with the lantern swinging"),
         pose("raise", "a wind-up pose with the lantern raised and the flame flaring")),
        projectile=Part("ghost_fire", "The ghost fire is its own small sprite: a wisp of green flame with a "
                        "pale core."),
    ),
    Monster(
        "wraith", "ghost", "hard", "large",
        "A wraith.",
        "a large wraith, a floating tattered black cloak with nothing inside but two glowing cyan eyes, "
        "skeletal grey hands and a long scythe with a curved silver blade",
        (anim("float", 2, "floating animation with the cloak rippling"),
         pose("raise", "a wind-up pose with the scythe raised high"),
         pose("reap", "a reaping pose with the scythe swept low")),
        effect=Part("scythe_arc", "While the reap lands, a wide cyan crescent streak flashes in front of "
                    "it."),
    ),
    Monster(
        "banshee", "ghost", "hard", "medium",
        "A banshee.",
        "a pale ghostly woman about the hero's size, partly see-through, with long white hair streaming "
        "upward, a tattered grey gown fading into wisps, hollow eyes and a wide screaming mouth",
        (anim("float", 2, "floating animation"),
         pose("gather", "a wind-up pose with her arms spread wide"),
         pose("scream", "a screaming pose leaning forward")),
        effect=Part("scream_wave", "While the scream lands, three pale blue sound rings spread out in front "
                    "of her, each a thin curved line wider than the last."),
    ),
    # --- orcs ---
    Monster(
        "orc_warrior", "orc", "medium", "large",
        "An orc warrior.",
        "a large orc seen from the front, a head taller than the hero and broad-shouldered, with olive-green skin, small tusks, a heavy "
        "brow, a studded leather harness and a notched iron axe in its right hand",
        (anim("walk", 2, "walking animation"), pose("raise", "a wind-up pose with the axe raised"),
         pose("chop", "a chopping pose with the axe brought down")),
        effect=Part("axe_slash", "While the chop lands, a thick white crescent slash flashes in front of "
                    "it."),
    ),
    Monster(
        "orc_archer", "orc", "medium", "large",
        "An orc archer that shoots arrows.",
        "a large orc seen from the front, with grey-green skin, braided black hair, fur shoulder pads, "
        "a leather bracer and a big recurve bow",
        (anim("walk", 2, "walking animation with the bow held low at its side"),
         pose("raised", "a pose with the bow raised"),
         pose("drawn", "a pose with the bow drawn and an arrow nocked")),
        projectile=Part("orc_arrow", "The arrow is its own small sprite: a heavy arrow with an iron head "
                        "and black fletching."),
    ),
    Monster(
        "orc_warlord", "orc", "hard", "huge",
        "An orc warlord.",
        "a huge orc seen from the front, with dark green skin, long tusks, a red war-paint stripe across "
        "its eyes, a horned iron helmet, a spiked pauldron on one shoulder, a chainmail skirt and a massive "
        "two-handed cleaver",
        (anim("walk", 2, "heavy walking animation"),
         pose("raise", "a wind-up pose with the cleaver raised overhead"),
         pose("cleave", "a cleaving pose with the cleaver brought down")),
        effect=Part("cleave_slash", "While the cleave lands, a wide red crescent slash flashes in front of "
                    "it."),
    ),
    # --- small humanoids ---
    Monster(
        "kobold", "kobold", "easy", "small",
        "A kobold.",
        "a kobold seen from the front, a little shorter than the hero, a scaly reddish-brown lizard-person with a snout, two small "
        "horns, yellow eyes, a tattered loincloth and a long tail",
        (anim("walk", 2, "walking animation"), pose("windup", "a wind-up pose with its claws raised"),
         pose("claw", "a clawing pose lunging forward")),
    ),
    Monster(
        "kobold_slinger", "kobold", "medium", "small",
        "A kobold that slings stones.",
        "a small kobold seen from the front, with grey-blue scales, a leather cap, a pouch of stones on its "
        "belt and a sling in its right hand",
        (anim("walk", 2, "walking animation"),
         anim("whirl", 2, "wind-up animation spinning the sling over its head"),
         pose("throw", "a throwing pose with the sling snapped forward")),
        projectile=Part("sling_stone", "The stone is its own tiny sprite: a grey pebble with a lighter "
                        "highlight."),
    ),
    Monster(
        "imp", "imp", "medium", "small",
        "An imp that throws fireballs.",
        "a small red imp seen from the front, about half the hero's height, hovering on bat-like wings, with little curved horns, a "
        "pointed tail, a wide grin and yellow eyes",
        (anim("hover", 2, "hovering animation with its wings beating"),
         pose("cast", "a wind-up pose with a fireball forming between its hands"),
         pose("throw", "a throwing pose with its arms flung forward")),
        projectile=Part("imp_fireball", "The fireball is its own small sprite: orange flames around a yellow "
                        "core."),
    ),
    Monster(
        "frost_imp", "imp", "medium", "small",
        "A frost imp that throws ice shards.",
        "a small pale blue imp seen from the front, with icicle horns, frosted translucent wings, white "
        "eyes and a puff of frosty breath",
        (anim("hover", 2, "hovering animation"),
         pose("cast", "a wind-up pose with an ice shard forming in its hands"),
         pose("throw", "a throwing pose")),
        projectile=Part("ice_shard", "The ice shard is its own small sprite: a sharp light-blue crystal with "
                        "a white edge."),
    ),
    Monster(
        "kappa", "kappa", "medium", "small",
        "A kappa.",
        "a small green river creature seen from the front, turtle-like, with a shell on its back, webbed "
        "hands and feet, a beak, and a shallow dish of water on top of its head ringed by shaggy hair",
        (anim("walk", 2, "waddling walking animation"),
         pose("windup", "a wind-up pose crouched with its webbed hands raised"),
         pose("grab", "a grabbing pose lunging forward")),
    ),
    Monster(
        "dwarf_miner", "dwarf", "medium", "small",
        "A dwarf miner.",
        "a stocky dwarf seen from the front, coming up to the hero's shoulders, with a long braided red beard, a dented iron helmet "
        "with a candle on top, a brown leather apron and a pickaxe",
        (anim("walk", 2, "stomping walking animation"),
         pose("raise", "a wind-up pose with the pickaxe raised"),
         pose("swing", "a swinging pose with the pickaxe brought down")),
    ),
    Monster(
        "pixie", "fairy", "easy", "tiny",
        "A pixie.",
        "a tiny pixie seen from the front, smaller than the hero's hand, with pink skin, light blue butterfly wings, a green leaf dress "
        "and a faint glow around her",
        (anim("flutter", 2, "fluttering animation"), pose("rise", "a wind-up pose rising up"),
         pose("dart", "a darting pose")),
    ),
    Monster(
        "fairy_archer", "fairy", "medium", "tiny",
        "A fairy archer.",
        "a tiny fairy seen from the front, with dragonfly wings, a brown acorn cap for a helmet, a green "
        "tunic and a tiny bow",
        (anim("flutter", 2, "fluttering animation"), pose("drawn", "a pose with the bow drawn")),
        projectile=Part("thorn_arrow", "The arrow is its own tiny sprite: a sharp green thorn."),
    ),
    # --- people ---
    Monster(
        "bandit", "human", "medium", "medium",
        "A bandit.",
        "a medium-sized bandit seen from the front, with a brown hood, a red scarf over the lower face, a "
        "leather jerkin and a curved dagger in each hand",
        (anim("walk", 2, "walking animation"),
         pose("crouch", "a crouched wind-up pose with both daggers ready"),
         pose("slash", "a slashing pose with both daggers swept across")),
        effect=Part("dagger_slash", "While the slash lands, two crossed white slash streaks flash in front "
                    "of it."),
    ),
    Monster(
        "cultist", "human", "medium", "medium",
        "A cultist that hurls dark flames.",
        "a medium-sized cultist in a long dark red robe with gold trim and a deep hood that hides the face "
        "except for two glowing yellow eyes, holding a black candle",
        (anim("walk", 2, "walking animation"),
         pose("cast", "a casting pose with the candle thrust forward, its flame flaring purple")),
        projectile=Part("dark_flame", "The flame is its own small sprite: a flickering tongue of purple fire."),
    ),
    Monster(
        "crossbowman", "human", "medium", "medium",
        "A crossbowman.",
        "a medium-sized soldier seen from the front, with a steel cap, a padded blue jacket, brown boots "
        "and a heavy wooden crossbow",
        (anim("walk", 2, "walking animation with the crossbow held across the chest"),
         pose("aim", "an aiming pose with the crossbow levelled"),
         pose("fire", "a firing pose with the crossbow kicked back")),
        projectile=Part("crossbow_bolt", "The bolt is its own small sprite: a short, thick bolt with an iron "
                        "head and stubby grey fins."),
    ),
    Monster(
        "shadow_assassin", "human", "medium", "medium",
        "An assassin that throws stars.",
        "a medium-sized assassin seen from the front, wrapped in black cloth with a grey sash and a mask "
        "that shows only two glowing red eyes",
        (anim("walk", 2, "sneaking walking animation"),
         pose("aim", "a wind-up pose with a throwing star held back"),
         pose("throw", "a throwing pose with its arm flung forward")),
        projectile=Part("throwing_star", "The throwing star is its own small sprite: a four-pointed silver "
                        "star with a dark centre."),
    ),
    Monster(
        "dark_wizard", "wizard", "medium", "medium",
        "A dark wizard.",
        "a medium-sized wizard seen from the front, in long purple robes with silver stars, a tall pointed "
        "hat, a long grey beard and a crooked staff tipped with a violet orb",
        (anim("walk", 2, "walking animation"),
         pose("cast", "a casting pose with the staff raised and the orb glowing")),
        projectile=Part("shadow_orb", "The orb is its own small sprite: a ball of violet magic with a black "
                        "core."),
    ),
    Monster(
        "necromancer", "wizard", "hard", "medium",
        "A necromancer.",
        "a gaunt necromancer seen from the front, about the hero's height, in tattered black robes with a "
        "ragged hood, a grey skeletal face, glowing green eyes, a belt of tiny skulls and a staff topped "
        "with a horned skull",
        (anim("walk", 2, "walking animation"),
         pose("raise", "a wind-up pose raising the staff, green fire in the skull's eyes"),
         pose("cast", "a casting pose with the staff thrust forward")),
        projectile=Part("bone_shard", "The bone shard is its own small sprite: a jagged white shard with a "
                        "green glow."),
    ),
    Monster(
        "lich", "wizard", "hard", "large",
        "A lich.",
        "a large lich seen from the front, a floating skeletal king in rotting purple robes with gold trim, "
        "a jagged iron crown, glowing blue eye sockets and a black iron staff set with a blue gem, the hem "
        "of its robe fading into mist",
        (anim("float", 2, "floating animation"), pose("raise", "a wind-up pose with the staff raised"),
         pose("cast", "a casting pose with one bony hand thrust forward")),
        projectile=Part("soul_flame", "The soul flame is its own small sprite: a blue flame shaped like a "
                        "screaming skull."),
    ),
    Monster(
        "ice_witch", "witch", "hard", "medium",
        "An ice witch.",
        "a tall, slender witch seen from the front, in a flowing pale blue gown with a white fur collar, "
        "long white hair, a crown of ice spikes and a staff topped with a glowing snowflake crystal",
        (anim("walk", 2, "gliding walking animation with the gown swaying"),
         pose("raise", "a wind-up pose with the staff raised and frost swirling around it"),
         pose("cast", "a casting pose with the staff pointed forward")),
        projectile=Part("ice_spear", "The ice spear is its own sprite: a long, narrow shard of blue ice with "
                        "a white point."),
    ),
    Monster(
        "dark_knight", "knight", "hard", "large",
        "A dark knight.",
        "a large knight in black plate armour seen from the front, with a closed helm and a red plume, a "
        "red tabard with a grey skull emblem, a kite shield and a long sword",
        (anim("walk", 2, "walking animation"), pose("raise", "a wind-up pose with the sword raised"),
         pose("swing", "a swinging pose with the sword brought down")),
        effect=Part("sword_slash", "While the swing lands, a red crescent slash flashes in front of it."),
    ),
    Monster(
        "haunted_armor", "knight", "hard", "medium",
        "A suit of haunted armour.",
        "an empty suit of dented silver armour seen from the front, about the hero's height, with a faint "
        "purple glow leaking from its joints and visor, a broken plume and a rusty halberd",
        (anim("walk", 2, "clanking walking animation"),
         pose("raise", "a wind-up pose with the halberd raised"),
         pose("thrust", "a thrusting pose with the halberd driven forward")),
        effect=Part("halberd_thrust", "While the thrust lands, a purple streak flashes in front of the "
                    "halberd."),
    ),
    # --- lizards and dragons ---
    Monster(
        "lizard", "lizard", "easy", "small",
        "A lizard.",
        "a small green lizard seen from above, with a long tapering tail, four splayed legs, darker green "
        "spots on its back and a flicking tongue",
        (anim("scurry", 2, "scurrying animation"), pose("rear", "a wind-up pose with its head raised"),
         pose("bite", "a biting pose")),
    ),
    Monster(
        "fire_lizard", "lizard", "medium", "small",
        "A lizard that spits fireballs.",
        "a small orange lizard seen from the side, with red spines down its back, a yellow belly and smoke "
        "curling from its nostrils",
        (anim("run", 2, "running animation"),
         pose("rear", "a wind-up pose reared back with its mouth glowing"),
         pose("spit", "a spitting pose with its mouth open")),
        projectile=Part("lizard_fireball", "The fireball is its own small sprite: a round fireball, yellow "
                        "in the middle and orange outside."),
    ),
    Monster(
        "frilled_lizard", "lizard", "medium", "medium",
        "A frilled lizard.",
        "a medium-sized sandy lizard seen from the side, running on its hind legs, with a wide frill around "
        "its neck patterned in red and yellow that folds flat while it runs",
        (anim("run", 2, "running animation"),
         pose("frill", "a wind-up pose with the frill flared open"),
         pose("lunge", "a lunging pose with its jaws open")),
    ),
    Monster(
        "chameleon", "lizard", "medium", "small",
        "A chameleon.",
        "a small green chameleon seen from the side, with a curled tail, a crested head, turret-like eyes "
        "and faint yellow and teal stripes",
        (anim("walk", 2, "slow walking animation"),
         pose("aim", "a wind-up pose with its eyes locked forward and its mouth slightly open"),
         pose("lash", "a lashing pose with its mouth open")),
        effect=Part("tongue_lash", "While the lash lands, a long pink tongue with a round tip shoots out in "
                    "front of its mouth."),
    ),
    Monster(
        "basilisk", "lizard", "hard", "large",
        "A basilisk.",
        "a large dark green reptile seen from the side, with six legs, a crown-like crest of bone on its "
        "head, spiked scales down its back and glowing yellow eyes",
        (anim("walk", 2, "walking animation"),
         pose("glare", "a wind-up pose with its crest raised and eyes blazing"),
         pose("bite", "a biting pose")),
        projectile=Part("gaze_bolt", "The gaze bolt is its own small sprite: a stubby bolt of yellow light "
                        "with a white core."),
    ),
    Monster(
        "dragon_whelp", "dragon", "medium", "small",
        "A dragon whelp.",
        "a small red dragon whelp seen from the side, with stubby wings, a cream belly, tiny horns, big "
        "eyes and a curled tail",
        (anim("flap", 2, "flapping animation, hovering low"),
         pose("rear", "a wind-up pose reared back"), pose("bite", "a biting pose")),
    ),
    Monster(
        "red_dragon", "dragon", "hard", "huge",
        "A red dragon that breathes fire.",
        "a huge red dragon seen from the side, much bigger than the hero, with overlapping dark red scales, "
        "a gold belly, curved black horns, large bat-like wings, a spiked tail and glowing orange eyes",
        (anim("walk", 2, "walking animation"),
         pose("rear", "a wind-up pose reared back with its chest glowing"),
         pose("breathe", "a breathing pose with its jaws open wide and its neck stretched forward")),
        effect=Part("flame_breath", "While the breath lands, a long cone of fire bursts from its jaws: bright "
                    "yellow at the mouth, then orange and red flames widening and breaking into licks at "
                    "the end."),
    ),
    Monster(
        "frost_drake", "dragon", "hard", "large",
        "A frost drake.",
        "a large pale blue wingless drake seen from the side, with frosty white spines, an icy belly, four "
        "powerful legs, icicles hanging from its jaw and a long tail",
        (anim("walk", 2, "walking animation"), pose("rear", "a wind-up pose reared back"),
         pose("breathe", "a breathing pose with its jaws open wide")),
        effect=Part("frost_breath", "While the breath lands, a cone of swirling white and light blue frost "
                    "with snowflake glints bursts from its jaws."),
    ),
    Monster(
        "wyvern", "dragon", "hard", "large",
        "A wyvern.",
        "a large green wyvern seen from the side, standing on two clawed legs, with huge leathery wings, a "
        "pale yellow belly, a horned head and a long tail ending in a barbed stinger",
        (anim("fly", 2, "flying animation with its wings beating"),
         pose("rear", "a wind-up pose with its tail curled forward over its back"),
         pose("sting", "a stinging pose with the barbed tail struck forward")),
        effect=Part("sting_flash", "While the sting lands, a small burst of green venom flashes in front of "
                    "the stinger."),
    ),
    Monster(
        "bone_dragon", "dragon", "hard", "huge",
        "A bone dragon.",
        "a huge dragon skeleton seen from the side, with off-white bones, a ribcage you can see through, "
        "ragged wing bones with torn grey membrane, a horned skull and ghostly green fire in its eye "
        "sockets and chest",
        (anim("walk", 2, "walking animation"), pose("rear", "a wind-up pose reared back"),
         pose("breathe", "a breathing pose with its jaws open wide")),
        effect=Part("ghost_breath", "While the breath lands, a cone of ghostly green fire bursts from its "
                    "jaws, fading to pale wisps at the end."),
    ),
    Monster(
        "dragon_turtle", "dragon", "hard", "huge",
        "A dragon turtle.",
        "a huge turtle with a dragon's head seen from the side, with a domed bronze shell covered in "
        "spikes, teal scaly skin, a frilled head with horns and a short spiked tail",
        (anim("walk", 2, "heavy walking animation"),
         pose("rear", "a wind-up pose with its head pulled back"),
         pose("breathe", "a breathing pose with its jaws open")),
        effect=Part("steam_breath", "While the breath lands, a cone of white steam with a few hot orange "
                    "sparks bursts from its jaws."),
    ),
    # --- plants and fungi ---
    Monster(
        "mushroom_creeper", "mushroom", "easy", "small",
        "A walking mushroom.",
        "a small walking mushroom seen from the side, with a red cap covered in white spots, a stubby cream "
        "stem with two little legs and two black eyes under the cap",
        (anim("walk", 2, "waddling walking animation"), pose("crouch", "a wind-up pose squashed down"),
         pose("headbutt", "a headbutt pose leaning forward")),
    ),
    Monster(
        "spore_shroom", "mushroom", "medium", "medium",
        "A mushroom that puffs spores.",
        "a medium-sized purple mushroom with a wide drooping cap dotted with glowing teal spots, frilly "
        "gills underneath and roots for feet",
        (anim("walk", 2, "shuffling walking animation"),
         pose("swell", "a wind-up pose with its cap puffed up"),
         pose("puff", "a puffing pose with the cap squeezed down")),
        projectile=Part("spore_cloud", "The spore cloud is its own small sprite: a soft round puff of teal "
                        "spores with brighter specks."),
    ),
    Monster(
        "carnivorous_plant", "plant", "medium", "medium",
        "A carnivorous plant.",
        "a medium-sized carnivorous plant, a green bulb head with a red mouth lined with white teeth, two "
        "leaves for arms and roots that shuffle along the ground",
        (anim("walk", 2, "shuffling animation"), pose("open", "a wind-up pose with its jaws open wide"),
         pose("chomp", "a chomping pose lunging forward with its jaws snapping shut")),
    ),
    Monster(
        "cactus_creature", "plant", "medium", "medium",
        "A cactus creature that shoots needles.",
        "a medium-sized cactus creature, green with ridged stripes, pale yellow spines, a pink flower on "
        "top, two stubby arms and a grumpy face",
        (anim("walk", 2, "waddling walking animation"),
         pose("bristle", "a wind-up pose with its spines bristling"),
         pose("shoot", "a shooting pose leaning forward")),
        projectile=Part("cactus_needle", "The needle is its own small sprite: a thin pale-yellow needle "
                        "with a dark tip."),
    ),
    Monster(
        "treant", "plant", "hard", "huge",
        "A treant.",
        "a huge tree creature seen from the front, with dark brown bark, a knotted face with glowing green "
        "eyes, branches for arms with leafy tufts and thick roots for legs",
        (anim("walk", 2, "lumbering walking animation"),
         pose("raise", "a wind-up pose with both branch arms raised"),
         pose("slam", "a slam pose with its branches smashed down")),
        effect=Part("root_burst", "While the slam lands, a burst of brown roots and dirt erupts from the "
                    "ground in front of it."),
    ),
    # --- bugs ---
    Monster(
        "beetle", "beetle", "easy", "small",
        "A beetle.",
        "a small black beetle seen from above, with a shiny oval shell split down the middle, a blue-green "
        "sheen, six short legs and two small pincers",
        (anim("crawl", 2, "crawling animation"),
         pose("rear", "a wind-up pose with its pincers raised"), pose("pinch", "a pinching pose")),
    ),
    Monster(
        "fire_beetle", "beetle", "medium", "small",
        "A fire beetle that spits flame.",
        "a small beetle seen from above, with a red-orange shell, two glowing yellow spots on its back and "
        "black legs",
        (anim("crawl", 2, "crawling animation"),
         pose("rear", "a wind-up pose with its spots glowing brighter"),
         pose("spit", "a spitting pose")),
        projectile=Part("flame_spit", "The flame is its own small sprite: a spurt of orange flame."),
    ),
    Monster(
        "rhino_beetle", "beetle", "medium", "medium",
        "A rhinoceros beetle.",
        "a medium-sized dark brown beetle seen from the side, with a large curved horn on its head, a "
        "glossy shell and six jointed legs",
        (anim("walk", 2, "walking animation"),
         pose("lower", "a wind-up pose with its horn lowered"),
         pose("charge", "a charging pose with its horn thrust forward")),
    ),
    Monster(
        "scorpion", "scorpion", "medium", "small",
        "A scorpion.",
        "a small sandy-yellow scorpion seen from above, with two pincers, eight legs and a segmented tail "
        "curled over its back ending in a dark stinger",
        (anim("crawl", 2, "crawling animation"),
         pose("raise", "a wind-up pose with its tail raised high"),
         pose("sting", "a stinging pose with the tail struck forward")),
    ),
    Monster(
        "giant_scorpion", "scorpion", "hard", "huge",
        "A giant scorpion.",
        "a huge black scorpion seen from above, with glossy armour plates, huge serrated pincers, red "
        "joints, eight legs and a long segmented tail curled forward with a glowing green stinger",
        (anim("crawl", 3, "crawling animation"),
         pose("raise", "a wind-up pose with its tail and pincers raised"),
         pose("sting", "a stinging pose")),
        effect=Part("venom_splash", "While the sting lands, a small burst of green venom droplets flashes in "
                    "front of the stinger."),
    ),
    Monster(
        "hornet", "insect", "easy", "tiny",
        "A hornet.",
        "a tiny hornet seen from the side, with a yellow and black striped abdomen, clear wings, big black "
        "eyes and a stinger",
        (anim("buzz", 2, "buzzing animation"),
         pose("curl", "a wind-up pose curling its stinger forward"), pose("sting", "a stinging pose")),
    ),
    Monster(
        "giant_mosquito", "insect", "easy", "small",
        "A giant mosquito.",
        "a small mosquito seen from the side, with a grey-brown body, long thin legs, see-through wings and "
        "a long needle-like mouth",
        (anim("buzz", 2, "buzzing animation"), pose("rear", "a wind-up pose reared back"),
         pose("stab", "a stabbing pose with its needle thrust forward")),
    ),
    Monster(
        "ant", "insect", "easy", "tiny",
        "An ant.",
        "a tiny red ant seen from above, with three body segments, six thin legs, two bent antennae and "
        "small mandibles",
        (anim("crawl", 2, "crawling animation"), pose("rear", "a wind-up pose reared up"),
         pose("bite", "a biting pose")),
    ),
    Monster(
        "firefly", "insect", "easy", "tiny",
        "A firefly.",
        "a tiny firefly seen from the side, with a black body, see-through wings and a glowing yellow-green "
        "tail",
        (anim("buzz", 2, "buzzing animation"), pose("glow", "a wind-up pose with its tail glowing bright"),
         pose("dart", "a darting pose")),
    ),
    Monster(
        "butterfly", "insect", "easy", "tiny",
        "A butterfly that never attacks.",
        "a tiny butterfly seen from above, with orange wings edged in black and dotted with white spots",
        (anim("flutter", 2, "fluttering animation"),),
    ),
    Monster(
        "mantis", "insect", "medium", "medium",
        "A mantis.",
        "a praying mantis about the hero's height seen from the side, bright green, with a triangular head, "
        "big eyes, a long thin body and two folded scythe-like forearms",
        (anim("walk", 2, "walking animation"),
         pose("raise", "a wind-up pose with the scythe arms raised"),
         pose("strike", "a striking pose with the scythe arms snapped forward")),
        effect=Part("scythe_slash", "While the strike lands, two thin green crescent streaks flash in front "
                    "of it."),
    ),
    Monster(
        "giant_moth", "insect", "medium", "medium",
        "A giant moth.",
        "a medium-sized moth seen from above, with broad brown wings patterned with two big orange and "
        "black eye spots, a fuzzy cream body and feathery antennae",
        (anim("flap", 2, "flapping animation"), pose("rise", "a wind-up pose with its wings raised"),
         pose("dust", "a dusting pose with its wings swept forward")),
        effect=Part("wing_dust", "While the dusting lands, a burst of glittering pale yellow dust flashes in "
                    "front of it."),
    ),
    Monster(
        "queen_bee", "insect", "hard", "large",
        "A queen bee that shoots stingers.",
        "a large queen bee seen from the side, with fuzzy yellow and black stripes, a small gold crown, "
        "four shimmering wings and a long abdomen ending in a stinger",
        (anim("buzz", 2, "buzzing animation"),
         pose("aim", "a wind-up pose with its abdomen curled forward"),
         pose("shoot", "a shooting pose")),
        projectile=Part("stinger_dart", "The stinger is its own small sprite: a thin black dart with a "
                        "yellow base."),
    ),
    Monster(
        "leech", "worm", "easy", "small",
        "A leech.",
        "a small dark green leech seen from above, a slimy segmented body with a lighter stripe down its "
        "back and a round sucker mouth",
        (anim("crawl", 2, "inching animation"), pose("rear", "a wind-up pose reared up"),
         pose("bite", "a biting pose")),
    ),
    Monster(
        "centipede", "worm", "medium", "medium",
        "A centipede.",
        "a medium-length red centipede seen from above, with many segments, a pair of yellow legs on each "
        "segment, long antennae and curved pincers",
        (anim("crawl", 3, "crawling animation with its legs rippling"),
         pose("rear", "a wind-up pose reared up"), pose("bite", "a biting pose")),
    ),
    Monster(
        "sandworm", "worm", "hard", "huge",
        "A sandworm.",
        "a huge sandworm bursting up from the ground, seen from the side, with a segmented sandy-tan body, "
        "a round mouth ringed with rows of inward teeth, and a spray of sand at its base",
        (anim("sway", 2, "swaying animation"), pose("rear", "a wind-up pose reared back high"),
         pose("slam", "a slam pose crashing forward")),
        effect=Part("sand_burst", "While the slam lands, a burst of sand and rocks sprays in front of it."),
    ),
    # --- small critters ---
    Monster(
        "crab", "crab", "easy", "small",
        "A crab.",
        "a small red crab seen from the front, with a wide round shell, two big claws held up, eyes on "
        "stalks and six pointed legs",
        (anim("scuttle", 2, "sideways scuttling animation"),
         pose("raise", "a wind-up pose with both claws raised high"), pose("pinch", "a pinching pose")),
    ),
    Monster(
        "hermit_crab", "crab", "medium", "small",
        "A hermit crab.",
        "a small orange crab peeking out of a spiral snail shell that is pale pink with brown stripes, with "
        "one big claw and eyes on stalks",
        (anim("scuttle", 2, "scuttling animation"),
         pose("hide", "a wind-up pose pulled back into its shell"),
         pose("pinch", "a pinching pose with the claw out")),
    ),
    Monster(
        "giant_crab", "crab", "medium", "large",
        "A giant crab.",
        "a large blue-grey crab seen from the front, with barnacles on its shell, one huge claw and one "
        "small one, and eyes on stalks",
        (anim("scuttle", 2, "sideways scuttling animation"),
         pose("raise", "a wind-up pose with the big claw raised"),
         pose("pinch", "a pinching pose with the big claw snapped shut")),
        effect=Part("claw_snap", "While the pinch lands, a small white burst of lines flashes at the claw."),
    ),
    Monster(
        "frog", "frog", "easy", "small",
        "A frog.",
        "a small green frog seen from the side, with a pale yellow throat, bulging eyes, darker spots and "
        "long folded back legs",
        (anim("hop", 2, "hopping animation"), pose("crouch", "a crouched wind-up pose"),
         pose("leap", "a leaping pose with its legs stretched out")),
    ),
    Monster(
        "toad", "frog", "easy", "small",
        "A toad.",
        "a small, squat brown toad seen from the side, with bumpy skin, a pale belly, gold eyes and a wide "
        "mouth",
        (anim("hop", 2, "hopping animation"), pose("puff", "a wind-up pose puffed up"),
         pose("leap", "a leaping pose")),
    ),
    Monster(
        "poison_toad", "frog", "medium", "medium",
        "A poison toad that spits poison.",
        "a medium-sized purple toad seen from the side, with warty skin, bright orange warning spots, gold "
        "eyes and a wide mouth",
        (anim("hop", 2, "hopping animation"), pose("puff", "a wind-up pose with its throat puffed out"),
         pose("spit", "a spitting pose")),
        projectile=Part("poison_glob", "The poison is its own small sprite: a purple glob with orange "
                        "flecks."),
    ),
    Monster(
        "snail", "snail", "easy", "small",
        "A snail that never attacks.",
        "a small snail seen from the side, with a brown spiral shell, a soft grey body and two eye stalks",
        (anim("crawl", 2, "slow crawling animation"),),
    ),
    Monster(
        "hedgehog", "hedgehog", "medium", "small",
        "A hedgehog that shoots quills.",
        "a small brown hedgehog seen from the side, with a cream face, a black nose and a back covered in "
        "pale-tipped spines",
        (anim("scurry", 2, "scurrying animation"),
         pose("curl", "a wind-up pose curled into a spiky ball"),
         pose("shoot", "a shooting pose with its spines fanned out")),
        projectile=Part("quill", "The quill is its own small sprite: a thin quill, brown with a white tip."),
    ),
    Monster(
        "armadillo", "armadillo", "easy", "small",
        "An armadillo.",
        "a small armadillo seen from the side, with a banded grey-pink shell, a pointy snout, small ears "
        "and a short tail",
        (anim("walk", 2, "walking animation"), pose("curl", "a wind-up pose curled into a ball"),
         pose("roll", "a rolling pose")),
    ),
    Monster(
        "mole", "mole", "easy", "small",
        "A mole.",
        "a small dark grey mole seen from the side, with big pink digging claws, a pink nose and tiny eyes",
        (anim("walk", 2, "waddling animation"),
         pose("burrow", "a wind-up pose half buried in a mound of dirt"),
         pose("pop", "an attack pose popping up with its claws raised")),
    ),
    Monster(
        "monkey", "monkey", "medium", "small",
        "A monkey that throws coconuts.",
        "a small brown monkey seen from the side, with a cream face, big round ears and a long curly tail",
        (anim("run", 2, "running animation"),
         pose("windup", "a wind-up pose holding a coconut over its head"),
         pose("throw", "a throwing pose")),
        projectile=Part("coconut", "The coconut is its own small sprite: a round brown coconut."),
    ),
    Monster(
        "ice_penguin", "penguin", "easy", "small",
        "A penguin.",
        "a small penguin seen from the side, with a black back, a white belly, an orange beak and feet and "
        "a little blue scarf",
        (anim("walk", 2, "waddling walking animation"), pose("crouch", "a wind-up pose leaning forward"),
         pose("slide", "a belly-sliding pose")),
    ),
    # --- beasts ---
    Monster(
        "boar", "boar", "easy", "medium",
        "A boar.",
        "a medium-sized brown boar seen from the side, with bristly fur, a darker mane along its back, "
        "small curved tusks, a flat pink snout and short legs",
        (anim("run", 2, "running animation"),
         pose("paw", "a wind-up pose pawing the ground with its head lowered"),
         pose("charge", "a charging pose with its tusks forward")),
    ),
    Monster(
        "warthog", "boar", "easy", "medium",
        "A warthog.",
        "a medium-sized grey warthog seen from the side, with large curving tusks, a tufted mane, bumps on "
        "its face and a thin tail with a tuft",
        (anim("run", 2, "running animation"), pose("paw", "a wind-up pose with its head lowered"),
         pose("charge", "a charging pose")),
    ),
    Monster(
        "wild_piglet", "boar", "easy", "tiny",
        "A wild piglet.",
        "a tiny striped piglet seen from the side, with light brown fur, cream stripes along its back, a "
        "pink snout and a curly tail",
        (anim("run", 2, "running animation"), pose("paw", "a wind-up pose"),
         pose("charge", "a charging pose")),
    ),
    Monster(
        "armored_boar", "boar", "medium", "large",
        "An armoured boar.",
        "a large black boar seen from the side, with riveted iron plates on its back and head, long ivory "
        "tusks capped with iron and red eyes",
        (anim("run", 2, "running animation"),
         pose("paw", "a wind-up pose pawing the ground with its head lowered"),
         pose("charge", "a charging pose")),
    ),
    Monster(
        "polar_bear", "bear", "easy", "large",
        "A polar bear.",
        "a large white bear seen from the side, on all fours, with cream shading, a black nose and eyes, "
        "and small round ears",
        (anim("walk", 2, "walking animation"), pose("rear", "a wind-up pose rearing up on its hind legs"),
         pose("swipe", "a swiping pose bringing a paw down")),
    ),
    Monster(
        "bear", "bear", "medium", "large",
        "A bear.",
        "a large brown bear seen from the side, on all fours, its back level with the hero's head, with shaggy fur, a lighter muzzle, small "
        "round ears and big claws",
        (anim("walk", 2, "walking animation"), pose("rear", "a wind-up pose rearing up on its hind legs"),
         pose("swipe", "a swiping pose bringing a paw down")),
        effect=Part("claw_slash", "While the swipe lands, three white claw streaks flash in front of it."),
    ),
    Monster(
        "owl_bear", "bear", "hard", "large",
        "An owl-headed bear.",
        "a large creature with the body of a brown bear and the head of a great horned owl, seen from the "
        "side, with a cream feathered face, a hooked yellow beak, big orange eyes, feather tufts on its "
        "head and shaggy brown fur",
        (anim("walk", 2, "walking animation"), pose("rear", "a wind-up pose rearing up"),
         pose("swipe", "a swiping pose")),
        effect=Part("claw_slash", "While the swipe lands, three white claw streaks flash in front of it."),
    ),
    Monster(
        "cursed_stag", "deer", "medium", "large",
        "A cursed stag.",
        "a large dark brown stag seen from the side, with huge branching antlers hung with moss, hollow "
        "glowing green eyes and a ragged mane",
        (anim("run", 2, "running animation"),
         pose("lower", "a wind-up pose with its antlers lowered"), pose("charge", "a charging pose")),
    ),
    Monster(
        "land_shark", "shark", "medium", "large",
        "A shark that swims through the floor.",
        "a large grey shark seen from the side, with only its dorsal fin and the top of its back showing "
        "above a ripple of broken floor stones",
        (anim("swim", 2, "gliding animation with the ripple shifting"),
         pose("rise", "a wind-up pose with its head breaching the floor, jaws open"),
         pose("bite", "a biting pose leaping out with its jaws snapping")),
    ),
    Monster(
        "electric_eel", "eel", "medium", "medium",
        "An electric eel.",
        "a long dark blue eel slithering on land, seen from the side, with yellow zigzag markings, a pale "
        "belly, small white eyes and a fin running along its back",
        (anim("slither", 2, "slithering animation"),
         pose("coil", "a wind-up pose coiled with its markings glowing"),
         pose("zap", "a zapping pose with its head thrust forward")),
        effect=Part("zap_arc", "While the zap lands, a jagged burst of yellow electricity crackles in front "
                    "of it."),
    ),
    Monster(
        "octopus", "octopus", "hard", "medium",
        "An octopus that squirts ink.",
        "a medium-sized octopus on land, seen from the front, with an orange-red bulbous head, big gold "
        "eyes with bar-shaped pupils and eight curling tentacles with pale suckers",
        (anim("crawl", 2, "crawling animation with its tentacles curling"),
         pose("puff", "a wind-up pose with its head puffed up"), pose("squirt", "a squirting pose")),
        projectile=Part("ink_blob", "The ink is its own small sprite: a blob of black ink with a purple "
                        "sheen."),
    ),
    # --- birds ---
    Monster(
        "crow", "bird", "easy", "small",
        "A crow.",
        "a small black crow seen from the side, with a glossy blue-black sheen, a grey beak and a beady "
        "yellow eye",
        (anim("flap", 2, "flapping animation"), pose("rise", "a wind-up pose with its wings raised"),
         pose("peck", "a diving peck pose")),
    ),
    Monster(
        "vulture", "bird", "easy", "medium",
        "A vulture.",
        "a medium-sized vulture seen from the side, with a bald pink head, a hooked beak, brown wings and a "
        "ruff of white feathers around its neck",
        (anim("flap", 2, "flapping animation"), pose("rise", "a wind-up pose with its wings raised"),
         pose("peck", "a pecking pose")),
    ),
    Monster(
        "owl", "bird", "easy", "small",
        "An owl.",
        "a small brown owl seen from the front, with a round face, big orange eyes, little ear tufts and "
        "speckled wings",
        (anim("flap", 2, "flapping animation"), pose("rise", "a wind-up pose with its wings raised"),
         pose("swoop", "a swooping pose with its talons out")),
    ),
    Monster(
        "chicken", "bird", "easy", "small",
        "A chicken that never attacks.",
        "a small white chicken seen from the side, with a red comb and wattle, a yellow beak and yellow "
        "legs",
        (anim("walk", 2, "pecking walking animation"),),
    ),
    Monster(
        "cockatrice", "bird", "medium", "small",
        "A cockatrice.",
        "a small rooster-like creature seen from the side, with white and orange feathers, a red comb, a "
        "scaly green dragon tail and a hooked beak",
        (anim("run", 2, "running animation"), pose("puff", "a wind-up pose with its feathers puffed up"),
         pose("peck", "a pecking pose")),
    ),
    Monster(
        "harpy", "bird", "hard", "medium",
        "A harpy.",
        "a harpy seen from the front, about the hero's size, with a woman's pale face and wild dark hair, brown "
        "feathered wings instead of arms, a feathered body and yellow taloned bird legs",
        (anim("flap", 2, "flapping animation"), pose("rise", "a wind-up pose with its wings raised"),
         pose("rake", "a raking pose with its talons thrust forward")),
        effect=Part("talon_slash", "While the rake lands, three short white streaks flash in front of the "
                    "talons."),
    ),
    Monster(
        "phoenix", "bird", "hard", "large",
        "A phoenix.",
        "a large phoenix seen from the side, a bird of fire with crimson and gold feathers, a long trailing "
        "tail of flames, wings spread wide and bright white eyes",
        (anim("flap", 3, "flapping animation with its flames flickering"),
         pose("rise", "a wind-up pose with its wings swept up"),
         pose("shoot", "a shooting pose with its wings flung forward")),
        projectile=Part("phoenix_feather", "The feather is its own small sprite: a burning feather, gold at "
                        "the quill and orange flames at the tip."),
    ),
    Monster(
        "gryphon", "bird", "hard", "large",
        "A gryphon.",
        "a large gryphon seen from the side, with the head, wings and front talons of a white-headed eagle "
        "and the tawny body, hind legs and tufted tail of a lion",
        (anim("run", 2, "running animation with its wings half open"),
         pose("rear", "a wind-up pose rearing up with its wings spread"),
         pose("strike", "a striking pose with its talons and beak thrust forward")),
        effect=Part("talon_slash", "While the strike lands, three white talon streaks flash in front of it."),
    ),
    # --- constructs ---
    Monster(
        "pebble_golem", "golem", "easy", "tiny",
        "A pebble golem.",
        "a tiny golem made of a few round grey pebbles stacked together, with two glowing blue dot eyes and "
        "stubby pebble feet",
        (anim("walk", 2, "hopping walking animation"), pose("crouch", "a wind-up pose squashed down"),
         pose("bump", "a bumping pose leaning forward")),
    ),
    Monster(
        "clay_golem", "golem", "medium", "large",
        "A clay golem.",
        "a large golem of reddish clay seen from the front, with a blocky body, lumpy arms, a glowing rune "
        "carved on its chest and two glowing eye slits",
        (anim("walk", 2, "walking animation"), pose("raise", "a wind-up pose with both fists raised"),
         pose("slam", "a slam pose with its fists brought down")),
    ),
    Monster(
        "stone_golem", "golem", "hard", "huge",
        "A stone golem.",
        "a huge golem of grey stone blocks seen from the front, towering over the hero, with moss in the "
        "cracks, glowing blue runes along its arms and a small head sunk between massive shoulders",
        (anim("walk", 2, "heavy walking animation"),
         pose("raise", "a wind-up pose with both fists raised"),
         pose("slam", "a slam pose with its fists smashed into the ground")),
        effect=Part("shockwave", "While the slam lands, a wide spray of grey rubble and dust bursts in front "
                    "of it."),
    ),
    Monster(
        "iron_golem", "golem", "hard", "large",
        "An iron golem.",
        "a large golem of riveted dark iron plates seen from the front, with a furnace grate in its chest "
        "glowing orange, steam venting from its shoulders and a visor with one red eye",
        (anim("walk", 2, "clanking walking animation"),
         pose("raise", "a wind-up pose with one fist pulled back"),
         pose("punch", "a punching pose")),
        effect=Part("steam_burst", "While the punch lands, a burst of white steam puffs out in front of its "
                    "fist."),
    ),
    Monster(
        "scrap_robot", "robot", "easy", "medium",
        "A scrap robot.",
        "a medium-sized, boxy robot made of rusty scrap metal, with a dented square head, two round lamp "
        "eyes, an antenna and wheels for feet",
        (anim("roll", 2, "rolling animation"), pose("windup", "a wind-up pose with one arm pulled back"),
         pose("punch", "a punching pose")),
    ),
    Monster(
        "clockwork_spider", "robot", "medium", "small",
        "A clockwork spider.",
        "a small brass clockwork spider seen from above, with a round body showing a gear, eight thin "
        "copper legs, rivets and a single red glass eye",
        (anim("walk", 2, "walking animation"), pose("rear", "a wind-up pose reared up"),
         pose("bite", "a biting pose")),
    ),
    Monster(
        "sentry_turret", "robot", "medium", "medium",
        "A sentry turret that fires arcane bolts.",
        "a medium-sized stone sentry turret, a squat round base carved with runes and a turning top with a "
        "short barrel and a blue crystal in the middle",
        (anim("idle", 2, "idle animation with the crystal pulsing"),
         pose("charge", "a charging pose with the crystal glowing bright"),
         pose("fire", "a firing pose with the barrel kicked back")),
        projectile=Part("arcane_bolt", "The bolt is its own small sprite: a bolt of blue arcane energy with "
                        "a lighter trail."),
    ),
    Monster(
        "mech_walker", "robot", "hard", "large",
        "A mech walker that fires cannon shells.",
        "a large two-legged walking machine seen from the side, about one and a half times the hero's height, with a rounded steel cockpit, a red visor "
        "slit, bent bird-like legs with pistons, yellow and black hazard stripes and a cannon on its back",
        (anim("walk", 2, "stomping walking animation"),
         pose("aim", "an aiming pose with the cannon swung forward"),
         pose("fire", "a firing pose with the cannon kicked back")),
        projectile=Part("cannon_shell", "The shell is its own small sprite: a stubby brass shell with a "
                        "flame trail."),
    ),
    # --- elementals ---
    Monster(
        "spark_elemental", "elemental", "medium", "small",
        "A spark elemental.",
        "a small crackling ball of yellow electricity with jagged arcs around it and two white eyes",
        (anim("flicker", 2, "flickering animation"),
         pose("charge", "a wind-up pose with the arcs crackling wider"), pose("zap", "a zapping pose")),
        projectile=Part("spark_bolt", "The bolt is its own small sprite: a short zigzag bolt of yellow "
                        "electricity."),
    ),
    Monster(
        "fire_elemental", "elemental", "hard", "large",
        "A fire elemental.",
        "a large swirling figure of fire seen from the front, with a body of orange and yellow flames "
        "rising from a narrow base, flickering arms, a white-hot core and two dark eyes",
        (anim("flicker", 3, "flickering animation"),
         pose("gather", "a wind-up pose drawing its flames inward"),
         pose("blast", "a blasting pose with its arms thrust forward")),
        projectile=Part("flame_orb", "The orb is its own small sprite: a round orb of fire with a white-hot "
                        "centre."),
    ),
    Monster(
        "water_elemental", "elemental", "hard", "large",
        "A water elemental.",
        "a large figure of rippling blue water seen from the front, see-through, with foam crests on its "
        "shoulders, bubbles inside its body and two pale glowing eyes",
        (anim("flow", 2, "flowing animation"), pose("rise", "a wind-up pose rising up tall"),
         pose("crash", "a crashing pose surging forward")),
        effect=Part("wave_splash", "While the crash lands, a curling wave of blue water with white foam "
                    "bursts in front of it."),
    ),
    Monster(
        "earth_elemental", "elemental", "hard", "huge",
        "An earth elemental.",
        "a huge hulking figure of brown rock and packed earth seen from the front, with glowing amber "
        "crystals jutting from its shoulders, roots and pebbles tumbling from its body and two deep-set "
        "glowing eyes",
        (anim("walk", 2, "lumbering walking animation"),
         pose("raise", "a wind-up pose with both arms raised"),
         pose("slam", "a slam pose with its arms brought down")),
        effect=Part("rock_spikes", "While the slam lands, a row of jagged brown rock spikes erupts from the "
                    "ground in front of it."),
    ),
    # --- odd things ---
    Monster(
        "barrel_mimic", "mimic", "easy", "small",
        "A barrel mimic.",
        "a small wooden barrel with iron hoops, a toothy crack across its front, two beady eyes and little "
        "stubby legs",
        (anim("hop", 2, "hopping animation"), pose("open", "a wind-up pose with its crack opened wide"),
         pose("bite", "a biting pose")),
    ),
    Monster(
        "mimic", "mimic", "medium", "medium",
        "A mimic.",
        "a treasure chest monster about the hero's size, seen from the side, wooden with iron bands and a "
        "gold lock, whose lid opens to show rows of sharp teeth and a long purple tongue, on small stubby "
        "legs",
        (anim("hop", 2, "hopping animation with the lid shut"),
         pose("open", "a wind-up pose with the lid creaking open"),
         pose("chomp", "a chomping pose lunging forward with the lid wide open")),
    ),
    Monster(
        "floating_eye", "eye", "medium", "small",
        "A floating eye that fires beams.",
        "a small floating eyeball, white with red veins, a big green iris and a black pupil, with a few "
        "pink tendrils dangling below it",
        (anim("float", 2, "floating animation"),
         pose("stare", "a wind-up pose with its pupil narrowed and the eye glowing"),
         pose("fire", "a firing pose with the eye wide open")),
        projectile=Part("eye_beam", "The beam is its own small sprite: a short pulse of pink light with a "
                        "white core."),
    ),
    Monster(
        "jellyfish", "jelly", "medium", "small",
        "A floating jellyfish.",
        "a small floating jellyfish, a see-through pink bell with a brighter rim and four wavy trailing "
        "tentacles",
        (anim("float", 2, "floating animation with the bell pulsing"),
         pose("squeeze", "a wind-up pose with the bell squeezed small"),
         pose("sting", "a stinging pose with its tentacles flung forward")),
        effect=Part("sting_spark", "While the sting lands, a small burst of pink sparks flashes in front of "
                    "the tentacles."),
    ),
    Monster(
        "gelatinous_cube", "jelly", "hard", "large",
        "A gelatinous cube.",
        "a large see-through green cube of jelly, big enough to swallow the hero whole, with soft rounded edges and a brighter shine on its top "
        "face, with a sword, a skull and a few coins floating inside it",
        (anim("slide", 2, "wobbling sliding animation"), pose("rise", "a wind-up pose stretched tall"),
         pose("engulf", "an engulfing pose surging forward")),
    ),
    Monster(
        "pumpkin_head", "pumpkin", "easy", "small",
        "A pumpkin head.",
        "a small orange jack-o'-lantern bouncing on a short green vine, with a carved triangle-eyed grin "
        "glowing yellow inside and a curly stem on top",
        (anim("bounce", 2, "bouncing animation"), pose("swell", "a wind-up pose with its grin glowing"),
         pose("chomp", "a chomping pose lunging forward")),
    ),
    Monster(
        "scarecrow", "pumpkin", "medium", "medium",
        "A scarecrow.",
        "a scarecrow about the hero's size seen from the front, with a burlap sack head with a stitched "
        "mouth and button eyes, a floppy straw hat, a patched plaid shirt with straw poking out and a rusty "
        "sickle",
        (anim("walk", 2, "jerky walking animation"), pose("raise", "a wind-up pose with the sickle raised"),
         pose("slash", "a slashing pose")),
        effect=Part("sickle_slash", "While the slash lands, a curved white streak flashes in front of it."),
    ),
    Monster(
        "snowman", "snowman", "medium", "medium",
        "A snowman that throws snowballs.",
        "a snowman about as tall as the hero, three stacked snowballs with pale blue shading, coal eyes and buttons, a "
        "carrot nose, stick arms, a red scarf and a black top hat",
        (anim("walk", 2, "shuffling animation"),
         pose("windup", "a wind-up pose with a stick arm pulled back holding a snowball"),
         pose("throw", "a throwing pose")),
        projectile=Part("snowball", "The snowball is its own small sprite: a round white snowball with a "
                        "light blue shade."),
    ),
    Monster(
        "living_candle", "candle", "easy", "tiny",
        "A living candle.",
        "a tiny living candle, a stubby cream wax stick with drips, two black dot eyes, little wax feet and "
        "a flickering flame on its head",
        (anim("hop", 2, "hopping animation"), pose("flare", "a wind-up pose with its flame flaring tall"),
         pose("singe", "an attack pose leaning forward with its flame streaming")),
    ),
    Monster(
        "animated_book", "book", "medium", "small",
        "A flying spellbook.",
        "a small floating spellbook with a red leather cover, gold corners and a single eye on the cover, "
        "flapping its pages like wings",
        (anim("flap", 2, "flapping animation"),
         pose("open", "a wind-up pose with its pages fanned open and glowing")),
        projectile=Part("rune_page", "The page is its own small sprite: a torn page with a glowing blue "
                        "rune."),
    ),
    Monster(
        "snapping_turtle", "turtle", "easy", "medium",
        "A snapping turtle.",
        "a medium-sized turtle seen from the side, with a dark green ridged shell, a wrinkled olive head "
        "with a hooked beak and a short tail",
        (anim("walk", 2, "walking animation"), pose("crouch", "a wind-up pose with its head drawn back"),
         pose("snap", "a snapping pose")),
    ),
    Monster(
        "spiked_turtle", "turtle", "medium", "medium",
        "A spiked turtle.",
        "a medium-sized turtle seen from the side, with an orange-red shell covered in bony spikes and "
        "sandy scaled skin",
        (anim("walk", 2, "walking animation"),
         pose("hide", "a wind-up pose pulled into its shell"),
         anim("spin", 2, "spinning attack animation curled into its shell")),
    ),
    # --- aliens ---
    Monster(
        "blob_alien", "alien", "easy", "small",
        "A blob alien.",
        "a small cyan alien blob with one big eye on a stalk and a wide toothless grin",
        (anim("bounce", 2, "bouncing animation"), pose("swell", "a wind-up pose swelled up"),
         pose("slam", "a slam pose")),
    ),
    Monster(
        "grey_alien", "alien", "medium", "small",
        "A grey alien with a ray gun.",
        "a small grey alien seen from the front, with a large bald head, huge black almond-shaped eyes, a "
        "thin body, three-fingered hands and a silver ray gun",
        (anim("walk", 2, "walking animation"), pose("aim", "an aiming pose with the ray gun raised"),
         pose("fire", "a firing pose")),
        projectile=Part("laser_bolt", "The laser bolt is its own small sprite: a short glowing green bolt "
                        "with a white core."),
    ),
    Monster(
        "alien_crawler", "alien", "medium", "medium",
        "An alien crawler.",
        "a medium-sized spiky alien seen from above, with a glossy black-green shell, six jointed legs, a "
        "long barbed tail and a cluster of glowing magenta eyes",
        (anim("crawl", 2, "crawling animation"), pose("rear", "a wind-up pose reared up"),
         pose("pounce", "a pouncing pose")),
    ),
    Monster(
        "tentacle_alien", "alien", "hard", "large",
        "A tentacled alien.",
        "a large purple alien seen from the front, with a bulbous head, five glowing yellow eyes in a row, "
        "six writhing tentacles instead of legs and a pair of thin clawed arms",
        (anim("writhe", 3, "writhing animation"),
         pose("rear", "a wind-up pose reared up with its arms spread"),
         pose("lash", "a lashing pose with two tentacles whipped forward")),
        effect=Part("tentacle_lash", "While the lash lands, a curved purple streak flashes in front of it."),
    ),
    # --- mythic giants and hybrids ---
    Monster(
        "minotaur", "minotaur", "hard", "huge",
        "A minotaur.",
        "a huge minotaur seen from the front, more than twice the hero's height, with a bull's head, long curved horns, a brass ring in its "
        "nose, a muscular brown-furred body, a leather kilt and hooves, holding a double-headed axe",
        (anim("walk", 2, "stomping walking animation"),
         pose("lower", "a wind-up pose with its head lowered and horns forward"),
         pose("charge", "a charging pose")),
    ),
    Monster(
        "gorgon", "gorgon", "hard", "medium",
        "A gorgon.",
        "a medium-sized gorgon seen from the front, a woman with green scaly skin, a head of writhing "
        "green snakes for hair, glowing yellow eyes and a serpent's tail instead of legs",
        (anim("slither", 2, "slithering animation with the snakes writhing"),
         pose("glare", "a wind-up pose with her eyes blazing")),
        projectile=Part("stone_gaze", "The gaze is its own small sprite: a short beam of pale yellow light."),
    ),
    Monster(
        "naga", "naga", "hard", "large",
        "A naga warrior.",
        "a large naga seen from the front, with the upper body of a teal-skinned warrior and a long coiled "
        "snake tail, a gold breastplate, a cobra-hood headdress and a three-pronged trident",
        (anim("slither", 2, "slithering animation"),
         pose("raise", "a wind-up pose with the trident pulled back"),
         pose("thrust", "a thrusting pose with the trident driven forward")),
        effect=Part("trident_thrust", "While the thrust lands, three short white streaks flash in front of "
                    "the prongs."),
    ),
    Monster(
        "werewolf", "werewolf", "hard", "large",
        "A werewolf.",
        "a large werewolf standing on two legs, seen from the front, with dark grey fur, a wolf's head, "
        "hunched shoulders, long claws and torn trousers",
        (anim("walk", 2, "prowling walking animation"), pose("crouch", "a crouched wind-up pose"),
         pose("slash", "a slashing pose with its claws swept across")),
        effect=Part("claw_slash", "While the slash lands, three white claw streaks flash in front of it."),
    ),
    Monster(
        "yeti", "yeti", "hard", "huge",
        "A yeti that throws ice boulders.",
        "a huge yeti seen from the front, covered in shaggy white fur, with a blue-grey face, a wide mouth "
        "with small tusks, long arms and big flat feet",
        (anim("walk", 2, "walking animation"),
         pose("lift", "a wind-up pose lifting a big ice boulder over its head"),
         pose("throw", "a throwing pose")),
        projectile=Part("ice_boulder", "The boulder is its own sprite: a chunk of blue-white ice."),
    ),
    Monster(
        "cyclops", "giant", "hard", "huge",
        "A cyclops.",
        "a huge cyclops seen from the front, about twice the hero's height, with tan skin, one large eye in "
        "the middle of its forehead, a bald head, a hide loincloth and a tree-trunk club",
        (anim("walk", 2, "walking animation"), pose("raise", "a wind-up pose with the club raised"),
         pose("slam", "a slam pose")),
        effect=Part("ground_crack", "While the slam lands, a burst of dust and jagged cracks spreads in "
                    "front of it."),
    ),
    Monster(
        "fire_giant", "giant", "hard", "huge",
        "A fire giant.",
        "a huge fire giant seen from the front, with charcoal-grey skin, a beard and hair of living orange "
        "flame, heavy bronze armour on its chest and shoulders and a glowing red-hot greatsword",
        (anim("walk", 2, "walking animation"), pose("raise", "a wind-up pose with the sword raised"),
         pose("swing", "a swinging pose")),
        effect=Part("fire_slash", "While the swing lands, a wide crescent of fire flashes in front of it."),
    ),
    Monster(
        "horned_demon", "demon", "hard", "large",
        "A horned demon.",
        "a large horned demon seen from the front, with dark crimson skin, two thick curving black horns, "
        "burning orange eyes, black claws, hooved feet, a spiked tail and small flames licking off its "
        "shoulders",
        (anim("walk", 2, "walking animation"), pose("raise", "a wind-up pose with its claws raised"),
         pose("slash", "a slashing pose")),
        effect=Part("fire_slash", "While the slash lands, a crescent of fire flashes in front of it."),
    ),
    Monster(
        "manticore", "manticore", "hard", "large",
        "A manticore that shoots tail spikes.",
        "a large manticore seen from the side, with a lion's tawny body and mane, a human-like face with a "
        "fanged grin, leathery bat wings and a scorpion tail tipped with spikes",
        (anim("walk", 2, "prowling walking animation"),
         pose("rear", "a wind-up pose with its tail curled forward"), pose("fire", "a firing pose")),
        projectile=Part("tail_spike", "The spike is its own small sprite: a dark red spike."),
    ),
    Monster(
        "hydra", "hydra", "hard", "huge",
        "A hydra.",
        "a huge green hydra seen from the side, a heavy scaly body on four short legs with five long necks, "
        "each ending in a snake-like head with yellow eyes",
        (anim("walk", 2, "walking animation with the necks swaying"),
         pose("rear", "a wind-up pose with all heads drawn back"),
         pose("strike", "a striking pose with all heads lunging forward")),
    ),
    Monster(
        "chimera", "chimera", "hard", "large",
        "A chimera.",
        "a large chimera seen from the side, with a lion's body and head, a goat's head with curled horns "
        "rising from its back, and a tail that ends in a hissing green snake head",
        (anim("walk", 2, "prowling walking animation"),
         pose("rear", "a wind-up pose with all three heads raised"),
         pose("bite", "a biting pose with the lion's jaws open")),
        effect=Part("bite_arc", "While the bite lands, a white bite arc flashes in front of the lion's "
                    "jaws."),
    ),
    Monster(
        "nine_tailed_fox", "fox", "hard", "large",
        "A nine-tailed fox.",
        "a large white fox seen from the side, with nine long flowing tails fanned out behind it, gold "
        "eyes, red markings around its eyes and pale blue flames at the tip of each tail",
        (anim("run", 2, "running animation with the tails flowing"),
         pose("crouch", "a crouched wind-up pose with the tails fanned wide"),
         pose("cast", "a casting pose with its head thrown forward")),
        projectile=Part("fox_flame", "The flame is its own small sprite: a wisp of pale blue fire."),
    ),
    Monster(
        "fox", "fox", "easy", "small",
        "A fox.",
        "a small red fox seen from the side, with a white chest and tail tip, black legs, pointed ears and "
        "a bushy tail",
        (anim("run", 2, "running animation"), pose("crouch", "a crouched wind-up pose"),
         pose("pounce", "a pouncing pose")),
    ),
    Monster(
        "fennec", "fox", "easy", "tiny",
        "A fennec fox.",
        "a tiny sand-coloured fennec fox seen from the side, with huge ears, a black nose and a fluffy "
        "black-tipped tail",
        (anim("run", 2, "running animation"), pose("crouch", "a crouched wind-up pose"),
         pose("bite", "a biting pose")),
    ),
    Monster(
        "spirit_fox", "fox", "medium", "small",
        "A spirit fox.",
        "a small pale blue fox with two flowing tails, glowing white markings on its face and a small blue "
        "flame floating beside it",
        (anim("run", 2, "running animation"), pose("crouch", "a crouched wind-up pose"),
         pose("cast", "a casting pose")),
        projectile=Part("fox_fire", "The fox fire is its own small sprite: a wisp of blue flame."),
    ),
    Monster(
        "gargoyle", "gargoyle", "medium", "medium",
        "A gargoyle.",
        "a medium-sized gargoyle of cracked grey stone seen from the front, with bat wings, curved horns, a "
        "fanged snout and clawed feet",
        (anim("flap", 2, "flapping animation"), pose("rise", "a wind-up pose with its wings raised"),
         pose("dive", "a diving pose")),
    ),
    Monster(
        "dark_elf_archer", "elf", "medium", "medium",
        "A dark elf archer.",
        "a medium-sized dark elf seen from the front, with ash-grey skin, long white hair, pointed ears, a "
        "purple leather tunic and an elegant black longbow",
        (anim("walk", 2, "walking animation with the bow held low"),
         pose("raised", "a pose with the bow raised"),
         pose("drawn", "a pose with the bow drawn and an arrow nocked")),
        projectile=Part("shadow_arrow", "The arrow is its own small sprite: a sleek black arrow with a "
                        "violet glow on its head."),
    ),
    Monster(
        "sheep", "sheep", "easy", "small",
        "A sheep that never attacks.",
        "a small fluffy white sheep seen from the side, with a black face, black legs and floppy ears",
        (anim("walk", 2, "trotting animation"),),
    ),
)


def _join(phrases: list[str]) -> str:
    return phrases[0] if len(phrases) == 1 else ", ".join(phrases[:-1]) + " and " + phrases[-1]


def describe(m: Monster) -> str:
    """The task text the expert sees: a name line, then the look, poses, effect and projectile."""
    text = (
        f"{m.name}\nLook: {m.look}. Give it {_join([p.phrase for p in m.poses])}, with the same dark "
        "outline as the other monsters."
    )
    for part in (m.effect, m.projectile):
        if part is not None:
            text += f" {part.text}"
    return text


def expected_sprites(m: Monster) -> dict[str, int]:
    """Each sprite the description asks for, under a suggested name, with its frame count."""
    table = {f"{m.kind}_{p.name}": p.frames for p in m.poses}
    if m.effect is not None:
        table[f"{m.kind}_{m.effect.name}"] = 1
    if m.projectile is not None:
        table[m.projectile.name] = 1
    return table


def _game_sprite_names() -> set[str]:
    sys.path.insert(0, str(GAME_SRC))
    from dungeon.render.assets.registry import SPRITES  # noqa: PLC0415 - the game is not installed here

    return set(SPRITES)


def validate_pool(monsters: tuple[Monster, ...]) -> None:
    """Raise ValueError unless kinds and sprite names are unique and the counts are as planned."""
    kinds = Counter(m.kind for m in monsters)
    if dupes := [k for k, n in kinds.items() if n > 1]:
        raise ValueError(f"kinds used twice: {dupes}")
    if bad := [k for k in kinds if not re.fullmatch(r"[a-z][a-z0-9_]*", k)]:
        raise ValueError(f"kinds that are not snake_case: {bad}")
    seen = _game_sprite_names()
    for m in monsters:
        for name in expected_sprites(m):
            if name in seen:
                raise ValueError(f"{m.kind}: sprite name {name!r} is already used")
            seen.add(name)
    counts = Counter(m.difficulty for m in monsters)
    if counts != Counter(DIFFICULTY_COUNTS):
        raise ValueError(f"difficulty counts {dict(counts)} differ from {DIFFICULTY_COUNTS}")
    hero_share = sum("hero" in describe(m) for m in monsters) / len(monsters)
    low, high = HERO_MENTION_SHARE
    if not low <= hero_share <= high:
        raise ValueError(f"{hero_share:.0%} of descriptions mention the hero, outside {low:.0%}-{high:.0%}")


def assign_splits(monsters: tuple[Monster, ...]) -> dict[str, str]:
    """Family -> "train" or "test": whole families held out until about TEST_SHARE of each difficulty."""
    by_family: dict[str, Counter[str]] = {}
    for m in monsters:
        by_family.setdefault(m.family, Counter())[m.difficulty] += 1
    quota = {d: round(TEST_SHARE * n) for d, n in DIFFICULTY_COUNTS.items()}
    families = sorted(by_family)
    random.Random(SPLIT_SEED).shuffle(families)
    split, held = {}, Counter[str]()
    for family in families:
        counts = by_family[family]
        take = all(held[d] + n <= quota[d] + 1 for d, n in counts.items())
        split[family] = "test" if take else "train"
        if take:
            held += counts
    return split


def main() -> None:
    validate_pool(MONSTERS)
    split = assign_splits(MONSTERS)
    with OUT_PATH.open("w") as f:
        for m in MONSTERS:
            row = {
                "kind": m.kind,
                "family": m.family,
                "difficulty": m.difficulty,
                "size": m.size,
                "split": split[m.family],
                "expected_sprites": expected_sprites(m),
                "projectile": m.projectile.name if m.projectile else None,
                "description": describe(m),
            }
            f.write(json.dumps(row) + "\n")
    test = [m for m in MONSTERS if split[m.family] == "test"]
    print(f"wrote {len(MONSTERS)} monsters to {OUT_PATH}")
    print(f"test: {len(test)} monsters in {sum(s == 'test' for s in split.values())} families, "
          f"{dict(Counter(m.difficulty for m in test))}")


if __name__ == "__main__":
    main()
