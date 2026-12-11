"""New-monster and new-weapon requests: a spec the task grader reads and a prompt a player might write for it.

    python prompts/build_requests_cc_opus.py                 # check every spec and its coverage, write requests_cc_opus.jsonl
    python prompts/build_requests_cc_opus.py --tasks runs/x.jsonl --pick 2 --seed 0   # also: task rows for eval_dungeon

Run in the Halo image from the repo root: each spec is checked by the graders themselves (an unknown attribute or
band word raises). Pixel-only attributes are worded relative to the hero or the room and stored as a wide range.

Intent is to make sure that across all specs, every option of an editable attribute is asked for: each band (low
health, a fast projectile, a monster that chases or one that does not) in at least 3% of the requests the attribute
can apply to (BAND_FLOOR), so at least 3 of every 100. A number or range counts toward the band it falls in
("health": 3 is "low"). An attribute with no bands, which only takes a number (projectiles per shot, a trigger
range, a time between shots), is instead set in at least 20% of those requests (MENTION_FLOOR). I keep these bounds
lenient to account for variety in the type of possible specs. When calculating these
distributions, only consider monsters that can actually have that attribute. For example creating a zombie creature
that only has a melee attack should not be considered when calculating distributions for shot attribute specs, and a
monster with no attack none for its attack's attributes.

Requests do not have to contain all possible specs. You may have a variety of monsters that have a lot of specs or few
specs. The script refuses to write requests that break any of these bounds.
"""

from __future__ import annotations

import argparse
import collections
import json
import logging
import random
from pathlib import Path
from typing import Any

from halo.environments.tasks.dungeon import areas  # noqa: F401 - registers the families
from halo.environments.tasks.dungeon.new_monsters.grading import BANDS as MONSTER_BANDS
from halo.environments.tasks.dungeon.new_monsters.grading import MOVEMENT, PHASE_MOTION, NewMonster
from halo.environments.tasks.dungeon.new_weapons.grading import BANDS as WEAPON_BANDS
from halo.environments.tasks.dungeon.new_weapons.grading import attribute as weapon_attribute
from halo.environments.tasks.dungeon.spec_checks import SPREADS
from halo.environments.tasks.dungeon.task import Change, Task

logger = logging.getLogger(__name__)

HERE = Path(__file__).resolve().parent
BAND_FLOOR = 0.03  # every band of an attribute in at least this share of the requests the attribute can apply to
MENTION_FLOOR = 0.2  # an attribute with no bands set in at least this share of the requests it can apply to
FAR = 1000.0  # no upper limit (JSON has no infinity)
SHOT_ATTRIBUTES = {"projectile_speed", "projectile_count", "projectile_duration", "projectile_radius", "spread"}
# Monster attributes only a monster that attacks can have.
ATTACK_ATTRIBUTES = {"damage", "windup", "cooldown", "trigger_range", "telegraph", "distinct_poses", *PHASE_MOTION}
MOVEMENT_STYLE = "movement (style)"  # which of the MOVEMENT attributes a monster's spec sets: one band each

# Relative wording -> pixels. The hero is 21 px tall, the room 480 px wide and 320 tall, the probe's trigger lane 375 px.
NEXT_TO = [22.5, 60]  # "right next to / almost touching the hero"
FEW_STEPS = [45, 90]  # "within about three hero-heights"
HALF_ROOM = [180, 300]  # "about half the room away"
ACROSS_ROOM = [345, FAR]  # "from across the room"
PELLET = [0.75, 3.75]  # projectile radius: "tiny, pellet-sized"
HEAD_SIZED = [3.75, 6.75]  # "about the size of the hero's head"
HALF_HERO = [4.5, 7.5]  # "about half as tall as the hero"
NEAR_HERO = [8.25, 12.75]  # "nearly as big as the hero"
QUARTER_ROOM = [90, 165]  # weapon range: "about a quarter of the room"
HALF_ROOM_RANGE = [195, 285]  # "about half the room"
ROOM_WIDTH = [390, 540]  # "about the width of the room"


def monster(name: str, attack: str, count: int, attributes: dict[str, Any], prompt: str, projectile: str = "") -> dict:
    spec: dict[str, Any] = {"names": [name], "attack": attack, "count": count, "attributes": attributes}
    if projectile:
        spec["projectile_names"] = [projectile]
    return {"name": name, "prompt": prompt.strip(), "spec": spec}


def weapon(name: str, projectile: str, attributes: dict[str, Any], prompt: str) -> dict:
    spec = {"names": [name], "projectile_names": [projectile], "attributes": attributes}
    return {"name": name, "prompt": prompt.strip(), "spec": spec}


MONSTERS = [
    monster(
        "frost_spider",
        "ranged",
        2,
        {
            "health": "low",
            "speed": "fast",
            "retreats_when_hero_near": True,
            "projectile_speed": "slow",
            "projectile_count": 1,
            "spread": "aimed",
            "cooldown": 2,
        },
        """
Create a new "frost spider" monster that spits "frost webs".

Appearance: a pale blue spider about as big as the hero, with frosted white tips on its eight legs and a cluster of
icy blue eyes. Its frost web is a small white-blue tangle of threads.

Movement: it scuttles around fast and backs away whenever the hero gets close. It has low health.

Attack: it spits a single frost web straight at the hero. The webs travel slowly. It spits a web every 2 seconds.

Add 2 frost spiders to the start of the game.
""",
        "frost_web",
    ),
    monster(
        "coyote",
        "melee",
        3,
        {
            "health": 3,
            "size": "medium",
            "chases_hero": True,
            "wanders": False,
            "damage": "normal",
            "telegraph": False,
            "trigger_range": NEXT_TO,
        },
        """
Add a "coyote" monster to the game.

Look: a lean sandy-brown coyote seen from the side, about as long as the hero is tall, with a cream belly, big
pointed ears and a black-tipped tail.

It has 3 health and hunts the hero down, running straight at them; it never wanders off. It only bites when it is right next to the hero,
and it bites without any warning: no wind-up and no red flash. A bite does normal damage.

Put 3 coyotes in the starting room.
""",
    ),
    monster(
        "giant_tarantula",
        "melee",
        1,
        {
            "size": "very_large",
            "health": "high",
            "speed": "slow",
            "damage": "heavy",
            "windup": "slow",
            "cooldown": "slow",
            "moves_while_attacking": True,
            "distinct_poses": True,
        },
        """
Create a "giant tarantula" monster.

Appearance: a huge hairy brown tarantula, much bigger than the hero, with orange bands on its legs and two large
fangs. When it gets ready to attack it rears up on its back legs, which should be its own pose, and it lunges forward
with its fangs out when it bites.

It has high health and crawls slowly. Before biting it takes a slow wind-up, then lunges forward as it bites. A bite
does heavy damage. After a bite it waits a long time before it can bite again.

Add one giant tarantula to the start of the game.
""",
    ),
    monster(
        "goblin_bomber",
        "ranged",
        2,
        {
            "health": "tiny",
            "wanders": True,
            "projectile_speed": "very_slow",
            "projectile_radius": HALF_HERO,
            "projectile_duration": 1.5,
            "damage": "heavy",
            "windup": "slow",
            "cooldown": "medium",
        },
        """
I want a "goblin bomber" monster that throws "bombs".

The goblin bomber is a small green goblin with a big satchel of bombs slung over its shoulder and a lit match in its
hand. Its bomb is a round black bomb with a short fuse, about half as tall as the hero.

It has tiny health and wanders around the room aimlessly. It takes a long time to light and throw each bomb, and the
bombs roll through the air very slowly. A bomb that hits the hero does heavy damage. A bomb that misses fizzles out
after 1.5 seconds. It throws bombs at a medium pace.

Start the game with 2 goblin bombers.
""",
        "bomb",
    ),
    monster(
        "bunny",
        "none",
        4,
        {"health": "tiny", "speed": "fast", "size": "small", "retreats_when_hero_near": True},
        """
Add a "bunny" to the dungeon. It is harmless: it never attacks.

It is a small white bunny with long ears, a pink nose and a fluffy tail, smaller than the hero. It hops around fast
and runs away when the hero gets close. It has tiny health.

Add 4 bunnies to the start of the game.
""",
    ),
    monster(
        "troll_shaman",
        "ranged",
        1,
        {
            "health": "high",
            "speed": "slow",
            "retreats_when_hero_near": True,
            "projectile_count": 3,
            "spread": 15,
            "projectile_speed": "medium",
            "windup": 1.0,
            "moves_while_winding_up": False,
            "distinct_poses": True,
        },
        """
Create a "troll shaman" monster that casts "hex orbs".

Appearance: a hunched green troll a bit bigger than the hero, wearing a bone necklace and a feathered mask and holding
a gnarled wooden staff. When it is casting, it raises its staff above its head in a separate casting pose. A hex orb
is a glowing green ball.

It has high health, moves slowly, and keeps its distance by backing away when the hero comes close.

Attack: it stands still and raises its staff for a full second, then casts 3 hex orbs at once in a fan, 15 degrees
apart, aimed at the hero. The orbs travel at a medium speed.

Add one troll shaman to the start of the game.
""",
        "hex_orb",
    ),
    monster(
        "viper",
        "melee",
        3,
        {
            "size": "small",
            "stands_still": True,
            "moves_between_attacks": False,
            "damage": 2,
            "windup": 0.2,
            "cooldown": 1,
            "trigger_range": NEXT_TO,
            "telegraph": True,
        },
        """
Add a "viper" monster.

The viper is a small green snake with a diamond-patterned back and yellow eyes, slithering in an S shape.

It lies coiled and perfectly still, waiting in ambush, and it doesn't move between strikes either. When the hero is
right next to it, it flashes red for a quick 0.2 seconds as a warning and then strikes, dealing 2 damage. It can
strike again 1 second later.

Add 3 vipers to the start of the game.
""",
    ),
    monster(
        "stone_golem",
        "melee",
        1,
        {
            "health": "super_high",
            "speed": "very_slow",
            "size": "very_large",
            "damage": "lethal",
            "windup": "slow",
            "cooldown": 4,
            "trigger_range": FEW_STEPS,
            "moves_while_winding_up": False,
            "moves_while_attacking": False,
            "distinct_poses": True,
        },
        """
Create a new "stone golem" monster.

Appearance: a massive grey golem made of stacked boulders, about twice the hero's height, with moss on its shoulders
and two glowing blue eyes. To attack it raises both fists over its head (a pose of its own) and then slams them into
the ground.

Movement and health: it has super high health and lumbers around very slowly.

Attack: when the hero is within about three hero-heights of it, it stops, raises its fists in a slow wind-up and slams
the ground, staying planted the whole time. The slam does lethal damage. It needs 4 seconds before it can slam again.

Add 1 stone golem to the start of the game.
""",
    ),
    monster(
        "sentry_turret",
        "ranged",
        2,
        {
            "stands_still": True,
            "chases_hero": False,
            "moves_between_attacks": False,
            "health": "medium",
            "projectile_speed": "fast",
            "projectile_count": 1,
            "projectile_radius": PELLET,
            "cooldown": 0.5,
            "trigger_range": ACROSS_ROOM,
            "telegraph": False,
            "distinct_poses": False,
        },
        """
Make a "sentry turret" enemy that fires "arcane bolts".

It is a squat purple metal turret on a tripod with a single glowing eye in the middle, a little smaller than the hero.
It looks the same whether it is firing or not: no separate attack pose. An arcane bolt is a tiny purple spark, about
the size of a pellet.

The turret never moves, not even toward the hero, and has medium health. It spots the hero from across the room and fires one fast arcane bolt
right at them, with no warning beforehand. It waits half a second between shots.

Add 2 sentry turrets to the start of the game.
""",
        "arcane_bolt",
    ),
    monster(
        "acid_slime",
        "ranged",
        2,
        {
            "speed": "very_slow",
            "health": 6,
            "wanders": True,
            "projectile_count": 8,
            "spread": "ring",
            "projectile_speed": "very_slow",
            "projectile_duration": 4,
            "moves_between_attacks": True,
            "moves_while_winding_up": True,
            "moves_while_attacking": True,
            "distinct_poses": False,
        },
        """
Create a new monster called the "acid slime" that spits "acid globs".

Appearance: a bubbling lime-green slime, roughly as wide as the hero, with darker green bubbles inside it. It has no
separate attack pose: it looks the same whether it is spitting or not. An acid glob is a small dripping green blob.

It oozes around the room very slowly in random directions, and it never stops moving: not between attacks, not while
it gets ready to spit, and not while it spits. It takes 6 shots to kill.

Attack: it bursts 8 acid globs out in a ring all around it. The globs crawl through the air very slowly and linger for
4 seconds before disappearing.

Add 2 acid slimes to the start of the game.
""",
        "acid_glob",
    ),
    monster(
        "werewolf",
        "melee",
        1,
        {
            "size": "large",
            "health": 10,
            "speed": "very_fast",
            "chases_hero": True,
            "retreats_when_hero_near": False,
            "damage": "lethal",
            "windup": "medium",
            "cooldown": "medium",
            "moves_between_attacks": True,
            "moves_while_attacking": True,
            "distinct_poses": True,
        },
        """
Add a "werewolf" monster to the game.

Appearance: a large hunched werewolf, taller than the hero, with shaggy dark grey fur, glowing yellow eyes and long
claws. It crouches low before it attacks, then leaps forward with its claws out; both are their own poses.

It takes 10 shots to bring down, runs very fast and always chases the hero, never backing off even when the hero is close and never pausing
between attacks. When it attacks it crouches for a medium
amount of time and then pounces forward, slashing as it moves. A hit does lethal damage. Its attacks come at a medium
pace.

Add one werewolf to the start of the game.
""",
    ),
    monster(
        "skeleton_archer",
        "ranged",
        3,
        {
            "health": "low",
            "speed": "medium",
            "retreats_when_hero_near": True,
            "projectile_speed": "fast",
            "projectile_count": 1,
            "spread": "aimed",
            "windup": "medium",
            "cooldown": "medium",
            "trigger_range": HALF_ROOM,
            "moves_between_attacks": True,
            "moves_while_winding_up": False,
        },
        """
Create a "skeleton archer" monster that shoots "bone arrows".

Appearance: a bony white skeleton about the hero's height, wearing a torn hood and holding a short bow. A bone arrow
is a thin pale arrow with a bone tip.

The skeleton archer has low health and walks at a medium speed. It moves around between shots and steps back when the
hero comes near.

Attack: once the hero is about half the room away, it stops to draw its bow for a medium amount of time, then fires one
fast bone arrow straight at the hero. It shoots at a medium pace.

Add 3 skeleton archers to the start of the game.
""",
        "bone_arrow",
    ),
    monster(
        "butterfly",
        "none",
        3,
        {"health": 1, "speed": "slow", "size": "small", "wanders": True},
        """
Add a "butterfly" to the dungeon. It is harmless and never attacks.

The butterfly is small, with bright orange and black wings that flap as it flies. It drifts slowly around the room in
random directions. It has 1 health.

Add 3 butterflies to the start of the game.
""",
    ),
    monster(
        "hornet",
        "melee",
        4,
        {
            "size": "small",
            "health": "tiny",
            "speed": "very_fast",
            "chases_hero": True,
            "stands_still": False,
            "damage": 1,
            "windup": "fast",
            "cooldown": "fast",
            "trigger_range": NEXT_TO,
            "moves_between_attacks": True,
            "moves_while_winding_up": True,
            "telegraph": True,
        },
        """
Create a "hornet" monster.

The hornet is a small yellow-and-black striped insect with see-through wings and a sharp stinger, smaller than the
hero.

It has tiny health, flies very fast, and always zips straight at the hero, buzzing around between stings; it never hovers in place. When it is
right next to the hero it flashes red for a split second, still darting about, and then stings for 1 damage. It stings again quickly.

Add 4 hornets to the start of the game.
""",
    ),
    monster(
        "fire_elemental",
        "ranged",
        1,
        {
            "size": "large",
            "health": "high",
            "wanders": True,
            "projectile_count": 5,
            "spread": 20,
            "projectile_radius": HALF_HERO,
            "damage": "heavy",
            "cooldown": "slow",
            "moves_while_winding_up": False,
            "moves_while_attacking": False,
        },
        """
Create a new "fire elemental" monster that throws "flame orbs".

Appearance: a large living column of fire, taller than the hero, with a bright yellow core, orange flames and two
white-hot eyes. A flame orb is a round ball of fire about half as tall as the hero.

It has high health and drifts around the room in random directions.

Attack: it stops completely while it gathers its flames and while it throws them. It throws 5 flame orbs at once in a
fan, with 20 degrees between neighbouring orbs, centred on the hero. Each orb does heavy damage. It attacks slowly,
with a long rest between attacks.

Add 1 fire elemental to the start of the game.
""",
        "flame_orb",
    ),
    monster(
        "bear",
        "melee",
        2,
        {
            "size": "large",
            "health": 12,
            "speed": "medium",
            "damage": 3,
            "windup": 0.5,
            "cooldown": 2.5,
            "trigger_range": [30, 60],
            "distinct_poses": True,
        },
        """
Add a "bear" monster.

Look: a large brown bear on all fours, bigger than the hero, with a lighter muzzle and small round ears. Before it
swipes, it rears up on its hind legs in a pose of its own.

It takes 12 shots to kill and walks at a medium speed. When the hero is within about two hero-heights, it rears
up for half a second and swipes with its paw for 3 damage. It waits 2.5 seconds before it can swipe again.

Add 2 bears to the start of the game.
""",
    ),
    monster(
        "kobold_slinger",
        "ranged",
        3,
        {
            "size": "small",
            "health": "low",
            "speed": "fast",
            "retreats_when_hero_near": True,
            "projectile_speed": "medium",
            "projectile_count": 1,
            "projectile_radius": PELLET,
            "projectile_duration": 1,
            "cooldown": "fast",
            "moves_between_attacks": True,
            "moves_while_winding_up": True,
        },
        """
I'd like a "kobold slinger" monster that slings "sling stones".

It is a small reddish-brown lizard-like kobold, shorter than the hero, with a leather sling. A sling stone is a tiny
grey pebble.

It has low health, runs fast, keeps moving between throws and even while winding up its sling, and backs off
whenever the hero gets close. It slings one
stone at a time at the hero, and the stones fly at a medium speed and drop after 1 second if they hit nothing. It
throws often.

Put 3 kobold slingers in the starting room.
""",
        "sling_stone",
    ),
    monster(
        "carnivorous_plant",
        "melee",
        2,
        {
            "stands_still": True,
            "size": "medium",
            "health": "medium",
            "damage": "heavy",
            "windup": "slow",
            "trigger_range": NEXT_TO,
            "cooldown": "medium",
            "telegraph": True,
            "distinct_poses": True,
        },
        """
Create a "carnivorous plant" monster.

Appearance: a big green flytrap head on a thick stalk, about the hero's height, with red insides and spiky teeth. When
it is about to bite it opens its jaws wide, which is a separate pose.

It is rooted in place and never moves. It has medium health. When the hero walks right up to it, it flashes red and
slowly opens its jaws, then snaps them shut for heavy damage. It bites at a medium pace.

Add 2 carnivorous plants to the start of the game.
""",
    ),
    monster(
        "mimic",
        "melee",
        1,
        {
            "stands_still": True,
            "size": "medium",
            "health": "medium",
            "damage": 4,
            "trigger_range": NEXT_TO,
            "cooldown": "slow",
            "telegraph": False,
        },
        """
Add a "mimic" monster that looks like a treasure chest.

Appearance: a wooden chest with gold trim, about as tall as the hero. When it attacks, the lid flies open to show rows
of teeth and a long tongue.

It sits perfectly still and has medium health. If the hero comes right up next to it, it snaps without any warning,
dealing 4 damage. After a snap it waits a long while before snapping again.

Add one mimic to the start of the game.
""",
    ),
    monster(
        "lantern_ghost",
        "ranged",
        2,
        {
            "speed": "slow",
            "health": "low",
            "wanders": True,
            "projectile_speed": "slow",
            "projectile_duration": 3,
            "projectile_count": 2,
            "spread": 30,
            "projectile_radius": HEAD_SIZED,
            "windup": "fast",
            "moves_while_winding_up": True,
            "telegraph": True,
            "distinct_poses": False,
        },
        """
Create a "lantern ghost" monster that throws "ghost fire".

Appearance: a pale see-through ghost carrying an old iron lantern with a blue flame. It uses the same floating pose
for everything, with no separate attack pose. Ghost fire is a ball of blue flame about the size of the hero's head.

It has low health and floats slowly around the room in random directions. It keeps drifting while it gets ready to
throw. Its wind-up is short and it glows red while winding up.

Attack: it throws 2 balls of ghost fire at once, 30 degrees apart and centred on the hero. They float slowly and fade
away after 3 seconds.

Add 2 lantern ghosts to the start of the game.
""",
        "ghost_fire",
    ),
    monster(
        "armored_boar",
        "melee",
        2,
        {
            "size": "large",
            "health": "high",
            "speed": "fast",
            "chases_hero": True,
            "damage": "heavy",
            "windup": 0.8,
            "moves_while_attacking": True,
            "cooldown": "medium",
        },
        """
Add an "armored boar" monster.

Appearance: a large dark brown boar, bigger than the hero, wearing riveted iron plates on its back and head, with two
long curved tusks.

It has high health, runs fast and charges at the hero. Before charging it paws the ground for 0.8 seconds, then rushes
forward and gores the hero with its tusks for heavy damage. It charges at a medium pace.

Add 2 armored boars to the start of the game.
""",
    ),
    monster(
        "spore_shroom",
        "ranged",
        2,
        {
            "stands_still": True,
            "moves_between_attacks": False,
            "size": "medium",
            "health": "medium",
            "projectile_count": 8,
            "spread": "ring",
            "projectile_speed": "very_slow",
            "projectile_duration": 6,
            "projectile_radius": NEAR_HERO,
            "damage": 1,
            "windup": "slow",
            "cooldown": "slow",
        },
        """
Create a "spore shroom" monster that puffs "spore clouds".

Appearance: a purple mushroom about the hero's height with white spots on its cap and a stubby stalk. A spore cloud is
a hazy purple puff nearly as big as the hero.

It never moves, not even between attacks, and has medium health. It slowly swells up before each attack, then puffs 8 spore clouds out in a ring
around itself. The clouds drift very slowly, hang in the air for 6 seconds and deal 1 damage. It attacks slowly.

Add 2 spore shrooms to the start of the game.
""",
        "spore_cloud",
    ),
    monster(
        "cockatrice",
        "melee",
        2,
        {
            "size": "small",
            "health": 4,
            "speed": "medium",
            "chases_hero": True,
            "damage": "normal",
            "windup": "medium",
            "trigger_range": NEXT_TO,
            "moves_while_winding_up": False,
            "telegraph": True,
        },
        """
Make a "cockatrice" monster.

The cockatrice is a small rooster-like creature with a lizard tail, green scales on its legs and a red comb, smaller
than the hero.

It has 4 health, walks at a medium speed and chases the hero. When it is right next to the hero it stops and flashes red
for a medium wind-up, then pecks for normal damage.

Add 2 cockatrices to the start of the game.
""",
    ),
    monster(
        "crossbowman",
        "ranged",
        2,
        {
            "speed": "medium",
            "health": "medium",
            "projectile_speed": "fast",
            "damage": 2,
            "windup": 0.9,
            "cooldown": 3,
            "trigger_range": ACROSS_ROOM,
            "retreats_when_hero_near": True,
            "moves_between_attacks": True,
            "moves_while_winding_up": False,
            "moves_while_attacking": False,
        },
        """
Create a "crossbowman" monster that fires "crossbow bolts".

Appearance: a human soldier about the hero's height in a dented steel helmet and a red tabard, carrying a heavy
crossbow. A crossbow bolt is a short dark bolt with a steel tip.

It has medium health and walks at a medium speed, moving around between shots and backing away when the hero gets
close.

Attack: it can spot the hero from across the room. It stops, aims for 0.9 seconds, and fires a fast bolt that does
2 damage. It stays put until the bolt is fired. After each shot it needs 3 seconds before the next one.

Add 2 crossbowmen to the start of the game.
""",
        "crossbow_bolt",
    ),
    monster(
        "sheep",
        "none",
        3,
        {"health": "low", "speed": "slow", "size": "small", "wanders": True},
        """
Add a "sheep" to the dungeon. It is peaceful and never attacks.

It is a small fluffy white sheep with a black face and black legs. It has low health and wanders slowly around the
room.

Add 3 sheep to the start of the game.
""",
    ),
    monster(
        "queen_bee",
        "ranged",
        1,
        {
            "size": "large",
            "health": "high",
            "wanders": True,
            "projectile_count": 3,
            "spread": 10,
            "projectile_speed": "fast",
            "damage": "normal",
            "windup": "fast",
            "cooldown": "fast",
            "moves_while_winding_up": True,
            "moves_while_attacking": True,
        },
        """
I want a new monster, the "queen bee", which shoots "stinger darts".

Appearance: a large plump bee, bigger than the hero, with a tiny golden crown, striped body and shimmering wings. A
stinger dart is a thin black dart.

The queen bee has high health and buzzes around the room randomly. She never stops flying, even while getting ready
to shoot and while shooting.

Attack: after a short wind-up she fires 3 stinger darts in a fan, 10 degrees apart, centred on the hero. The darts fly
fast and do normal damage. She attacks often.

Add one queen bee to the start of the game.
""",
        "stinger_dart",
    ),
    monster(
        "centipede",
        "melee",
        3,
        {
            "size": "medium",
            "health": 5,
            "speed": "medium",
            "chases_hero": True,
            "damage": 1,
            "telegraph": False,
            "cooldown": 1.5,
            "moves_between_attacks": True,
            "moves_while_attacking": True,
            "distinct_poses": True,
        },
        """
Create a "centipede" monster.

Appearance: a long segmented reddish-brown centipede with many little legs and a pair of curved pincers, about as long
as the hero is tall. It has a separate biting pose with its pincers spread wide.

It has 5 health and skitters toward the hero at a medium speed, never stopping: it keeps crawling between bites and
while it bites. It bites with no warning beforehand, dealing 1 damage, and can bite again 1.5 seconds later.

Add 3 centipedes to the start of the game.
""",
    ),
    monster(
        "yeti",
        "ranged",
        1,
        {
            "size": "very_large",
            "health": "super_high",
            "speed": "slow",
            "chases_hero": True,
            "projectile_speed": "slow",
            "projectile_radius": NEAR_HERO,
            "damage": "lethal",
            "windup": "slow",
            "cooldown": "very_slow",
            "trigger_range": HALF_ROOM,
            "moves_while_winding_up": False,
            "moves_while_attacking": False,
        },
        """
Create a "yeti" monster that throws "ice boulders".

Appearance: a huge white-furred yeti, about twice as tall as the hero, with blue-grey skin on its face and hands and
small black eyes. An ice boulder is a chunk of pale blue ice nearly as big as the hero.

It has super high health and plods slowly toward the hero.

Attack: once the hero is about half the room away, it stands still and slowly lifts a boulder over its head, then
hurls it while still standing in place. The boulders fly slowly but deal lethal damage. It throws very rarely.

Add one yeti to the start of the game.
""",
        "ice_boulder",
    ),
    monster(
        "floating_eye",
        "ranged",
        2,
        {
            "stands_still": True,
            "health": "low",
            "projectile_speed": "fast",
            "projectile_count": 1,
            "damage": "heavy",
            "telegraph": True,
            "distinct_poses": True,
            "trigger_range": HALF_ROOM,
            "cooldown": 2,
        },
        """
Create a "floating eye" monster that fires "eye beams".

Appearance: a single giant bloodshot eyeball, a bit smaller than the hero, with a purple iris and a few thin tentacles
dangling under it. Before it fires, its eye opens wide and glows, which is its own pose. An eye beam is a short red
streak of light.

It has low health and hovers in place without ever moving.

Attack: when the hero is about half the room away, it flashes red as a warning and fires a single fast eye beam at the
hero for heavy damage. It fires every 2 seconds.

Add 2 floating eyes to the start of the game.
""",
        "eye_beam",
    ),
    monster(
        "dire_wolf",
        "melee",
        2,
        {
            "size": "large",
            "health": "medium",
            "speed": "fast",
            "chases_hero": True,
            "damage": 2,
            "windup": "medium",
            "cooldown": "fast",
            "trigger_range": [30, 67.5],
            "moves_while_winding_up": False,
            "moves_while_attacking": True,
            "distinct_poses": True,
        },
        """
Add a "dire wolf" monster, a bigger and meaner cousin of the wolf.

Appearance: a large black wolf, bigger than the hero, with red eyes, a scarred muzzle and a thick ruff of fur. It has
its own crouching pose before it attacks and a lunging pose with jaws open.

It has medium health, runs fast and chases the hero. When the hero is within about two hero-heights, it crouches still
for a medium wind-up, then lunges forward and bites for 2 damage. It attacks again quickly.

Add 2 dire wolves to the start of the game.
""",
    ),
    monster(
        "spider",
        "ranged",
        3,
        {
            "health": "tiny",
            "size": "small",
            "speed": "fast",
            "chases_hero": True,
            "projectile_speed": "slow",
            "projectile_count": 1,
            "spread": "aimed",
            "projectile_radius": HEAD_SIZED,
            "cooldown": "medium",
            "trigger_range": HALF_ROOM,
        },
        """
Create a "spider" monster that shoots "webs".

Look: a black spider seen from above, slightly smaller than the hero, with eight thin legs, a red mark on its back and
small red eyes. Its web is a round white sticky blob of threads about the size of the hero's head.

It has tiny health and scurries fast straight toward the hero. Once the hero is about half the room away it shoots a
single web straight at them. Webs travel slowly, and it waits a medium amount of time between shots.

Put 3 spiders in the starting room.
""",
        "web",
    ),
    monster(
        "cobra",
        "ranged",
        2,
        {
            "stands_still": True,
            "moves_between_attacks": False,
            "health": "low",
            "projectile_speed": "medium",
            "projectile_count": 1,
            "windup": "fast",
            "telegraph": True,
            "damage": "heavy",
        },
        """
Add a "cobra" monster that spits "venom spit" at the hero.

Appearance: a medium-sized tan cobra rearing up from the ground, with a wide hood marked with a dark spectacle pattern,
a cream belly, black eyes and a forked tongue. The venom spit is a small green droplet.

The cobra never moves from where it starts, not even between attacks. It has low health. It flashes red for a short
moment before each spit, then spits one venom spit at the hero at medium speed. A hit does heavy damage.

Add 2 cobras to the start of the game.
""",
        "venom_spit",
    ),
    monster(
        "winged_snake",
        "ranged",
        2,
        {
            "health": "medium",
            "speed": "medium",
            "wanders": True,
            "projectile_count": 3,
            "spread": "fan",
            "projectile_speed": "medium",
            "cooldown": 2.5,
            "moves_while_attacking": False,
        },
        """
I want a new monster, a "winged snake" that breathes "fireballs".

It is a red snake with white feathered wings, about the hero's size, coiled on the ground while it moves, with a paler
red belly, yellow eyes and a forked tongue. Fireballs are small orange balls of flame.

It has medium health and slithers around the room at a medium pace with no particular goal. Every 2.5 seconds it
stops and breathes 3 fireballs at once, spread out in a fan toward the hero; it holds still while it breathes them.
The fireballs fly at medium speed.

Start the game with 2 winged snakes.
""",
        "fireball",
    ),
    monster(
        "goblin_archer",
        "ranged",
        3,
        {
            "health": "low",
            "retreats_when_hero_near": True,
            "chases_hero": False,
            "projectile_speed": "fast",
            "projectile_count": 1,
            "spread": "aimed",
            "windup": "medium",
            "trigger_range": ACROSS_ROOM,
        },
        """
Add a "goblin archer" monster that shoots "goblin arrows".

Appearance: a medium-sized goblin seen from the front, with green skin, a brown leather hood, a quiver of arrows on its
back and a short bow in its left hand. Goblin arrows are thin wooden arrows with crude stone tips.

It has low health. It never runs at the hero; it keeps its distance and backs off when the hero gets close. It starts
shooting from across the room: after drawing its bow for a medium moment it looses one arrow straight at the hero.
The arrows fly fast.

Place 3 goblin archers in the starting room.
""",
        "goblin_arrow",
    ),
    monster(
        "goblin_shaman",
        "ranged",
        1,
        {
            "health": "tiny",
            "size": "small",
            "retreats_when_hero_near": True,
            "projectile_count": 4,
            "spread": "ring",
            "projectile_speed": "slow",
            "cooldown": "slow",
            "distinct_poses": True,
            "moves_while_winding_up": False,
        },
        """
Create a "goblin shaman" monster that casts "goblin fireballs".

Look: a small, hunched goblin seen from the front, smaller than the hero, with green skin, a horned animal skull worn as
a mask, a cloak of patched furs, beaded necklaces and a twisted staff with a flickering flame on top. Give it its own
casting pose with the staff raised, different from how it looks while walking.

It has tiny health and shuffles away from the hero whenever they come near. To cast, it stands still and raises its
staff, then releases 4 goblin fireballs in a ring that flies out in every direction. The fireballs drift slowly. It
casts slowly, with a long rest between casts.

Add 1 goblin shaman to the start of the game.
""",
        "goblin_fireball",
    ),
    monster(
        "bloated_zombie",
        "ranged",
        1,
        {
            "size": "large",
            "health": "high",
            "speed": "very_slow",
            "chases_hero": True,
            "projectile_speed": "very_slow",
            "projectile_radius": NEAR_HERO,
            "projectile_duration": 5,
            "damage": "heavy",
            "windup": "slow",
            "cooldown": "very_slow",
        },
        """
Add a "bloated zombie" that vomits "bile globs".

Appearance: a large, swollen zombie seen from the front, clearly bigger than the hero, round and wide, with blotchy
purple-green skin stretched tight, stitches across its belly, a tiny head and stubby arms. A bile glob is a big
sickly yellow-green blob, nearly as big as the hero.

It has high health and shambles toward the hero very slowly. Its attack has a long, slow wind-up, then it heaves out
one bile glob that crawls through the air very slowly and lasts 5 seconds before it splats and disappears. A glob does
heavy damage. After each vomit it needs a very long rest before the next.

Add 1 bloated zombie.
""",
        "bile_glob",
    ),
    monster(
        "mummy_priest",
        "ranged",
        1,
        {
            "health": "medium",
            "wanders": True,
            "projectile_count": 2,
            "spread": 20,
            "projectile_speed": "slow",
            "projectile_duration": 3,
            "cooldown": "medium",
            "telegraph": True,
        },
        """
Make a "mummy priest" monster that summons flying "scarabs".

Look: a medium-sized mummy seen from the front, wrapped in cream bandages, wearing a gold death mask, a blue and gold
striped headdress and a beaded collar, holding a staff topped with a gold scarab. Each scarab is a small shiny
blue-green beetle.

The mummy priest has medium health and wanders around the tomb aimlessly. It glows red as it raises its staff, then
sends out 2 scarabs at once, 20 degrees apart, toward the hero. Scarabs fly slowly and crumble to dust after 3
seconds. It waits a medium time between attacks.

Put 1 mummy priest in the first room.
""",
        "scarab",
    ),
    monster(
        "orc_archer",
        "ranged",
        2,
        {
            "size": "large",
            "health": "high",
            "speed": "slow",
            "retreats_when_hero_near": False,
            "projectile_speed": "fast",
            "damage": 4,
            "windup": "slow",
            "cooldown": "slow",
            "trigger_range": ACROSS_ROOM,
            "moves_while_winding_up": False,
        },
        """
Add an "orc archer" enemy that fires "orc arrows".

Appearance: a large orc seen from the front, noticeably bigger than the hero, with grey-green skin, braided black hair,
fur shoulder pads, a leather bracer and a big recurve bow. Orc arrows are long, heavy black-fletched arrows.

It has high health and lumbers around slowly; it stands its ground and never backs away from the hero. It can shoot
from across the room. It plants its feet and draws its bow for a long time, then looses one fast arrow that does 4
damage. It rests a long while between shots.

Start the game with 2 orc archers.
""",
        "orc_arrow",
    ),
    monster(
        "imp",
        "ranged",
        3,
        {
            "size": "small",
            "health": "low",
            "speed": "very_fast",
            "wanders": True,
            "projectile_speed": "medium",
            "projectile_radius": PELLET,
            "cooldown": "fast",
            "moves_between_attacks": True,
            "moves_while_attacking": True,
        },
        """
Add an "imp" monster that flings "imp fireballs".

Look: a small red imp seen from the front, about half the hero's height, hovering on bat-like wings, with little curved
horns, a pointed tail, a wide grin and yellow eyes. Imp fireballs are tiny, pellet-sized sparks of fire.

It has low health and zips around the room very fast and at random. It flings imp fireballs at medium speed and
attacks often, with only a short pause between throws. It never stops flying, not even while it throws.

Put 3 imps in the starting room.
""",
        "imp_fireball",
    ),
    monster(
        "frost_imp",
        "ranged",
        2,
        {
            "health": "tiny",
            "speed": "fast",
            "retreats_when_hero_near": True,
            "projectile_count": 3,
            "spread": 12,
            "projectile_speed": "fast",
            "projectile_radius": PELLET,
            "windup": "fast",
            "damage": "normal",
        },
        """
Create a "frost imp" monster that throws "ice shards".

Appearance: a small pale blue imp seen from the front, with icicle horns, frosted translucent wings, white eyes and a
puff of frosty breath. Ice shards are tiny, pellet-sized white-blue splinters.

It has tiny health and flies fast; when the hero gets close it darts away. It only takes a quick moment to wind up,
then throws 3 ice shards at once in a narrow fan, 12 degrees apart, aimed at the hero. The shards fly fast and do
normal damage.

Spawn 2 frost imps at the start.
""",
        "ice_shard",
    ),
    monster(
        "fairy_archer",
        "ranged",
        4,
        {
            "size": "small",
            "health": "tiny",
            "speed": "fast",
            "wanders": True,
            "stands_still": False,
            "projectile_speed": "fast",
            "projectile_count": 1,
            "spread": "aimed",
            "cooldown": 1,
        },
        """
Add a "fairy archer" monster that shoots "thorn arrows".

Look: a tiny fairy seen from the front, much smaller than the hero, with dragonfly wings, a brown acorn cap for a
helmet, a green tunic and a tiny bow. Thorn arrows are small green thorns.

It has tiny health and is never still: it flits around the room fast and at random. Every second it shoots one thorn
arrow straight at the hero, and the arrows fly fast.

Put 4 fairy archers in the starting room.
""",
        "thorn_arrow",
    ),
    monster(
        "cultist",
        "ranged",
        2,
        {
            "health": "medium",
            "speed": "slow",
            "chases_hero": True,
            "projectile_speed": "slow",
            "projectile_duration": 2,
            "damage": "heavy",
            "windup": 1.2,
            "telegraph": True,
            "distinct_poses": True,
        },
        """
Add a "cultist" monster that casts "dark flames".

Appearance: a medium-sized cultist in a long dark red robe with gold trim and a deep hood that hides the face except for
two glowing yellow eyes, holding a black candle. Give it a separate chanting pose, candle held high, for its wind-up.
A dark flame is a small flickering purple-black fire.

The cultist has medium health and walks slowly toward the hero. It chants for 1.2 seconds, glowing red the whole time,
then hurls a dark flame that floats slowly toward the hero and burns out after 2 seconds. A dark flame does heavy
damage.

Add 2 cultists to the first room.
""",
        "dark_flame",
    ),
    monster(
        "dark_wizard",
        "ranged",
        1,
        {
            "health": "high",
            "retreats_when_hero_near": True,
            "projectile_count": 5,
            "spread": 15,
            "projectile_speed": "medium",
            "windup": "slow",
            "cooldown": "slow",
            "moves_while_winding_up": False,
            "moves_while_attacking": False,
        },
        """
Create a "dark wizard" that casts "shadow orbs".

Appearance: a medium-sized wizard seen from the front, in long purple robes with silver stars, a tall pointed hat, a
long grey beard and a crooked staff tipped with a violet orb. Shadow orbs are small dark violet spheres.

He has high health and backs away from the hero whenever they get close. He casts slowly: he stands still through a
long wind-up and while casting, then releases 5 shadow orbs in a fan, each 15 degrees from the next. The orbs fly at
medium speed. After a cast he takes a long rest before casting again.

Add 1 dark wizard.
""",
        "shadow_orb",
    ),
    monster(
        "necromancer",
        "ranged",
        1,
        {
            "health": "medium",
            "stands_still": True,
            "projectile_count": 6,
            "spread": "ring",
            "projectile_speed": "medium",
            "cooldown": 4,
            "telegraph": True,
            "damage": "normal",
        },
        """
Add a "necromancer" monster that blasts "bone shards".

Appearance: a gaunt necromancer seen from the front, about the hero's height, in tattered black robes with a ragged
hood, a grey skeletal face, glowing green eyes, a belt of tiny skulls and a staff topped with a horned skull. Bone
shards are small jagged white splinters of bone.

It has medium health and stays rooted to one spot. It glows red as it gathers power, then bursts 6 bone shards out in a
ring in every direction. The shards fly at medium speed and do normal damage. It attacks every 4 seconds.

Put 1 necromancer in the middle of the room.
""",
        "bone_shard",
    ),
    monster(
        "lich",
        "ranged",
        1,
        {
            "size": "large",
            "health": "super_high",
            "speed": "slow",
            "chases_hero": True,
            "wanders": False,
            "projectile_count": 8,
            "spread": "ring",
            "projectile_speed": "slow",
            "projectile_duration": 4,
            "damage": 4,
            "windup": "slow",
            "cooldown": "very_slow",
            "distinct_poses": True,
        },
        """
I want a boss monster: a "lich" that releases "soul flames".

Look: a large lich seen from the front, bigger than the hero, a floating skeletal king in rotting purple robes with gold
trim, a jagged iron crown, glowing blue eye sockets and a black iron staff set with a blue gem, the hem of its robe
fading into mist. It should have its own staff-raised pose for its wind-up. Soul flames are small ghostly blue fires.

It has super high health. It never drifts around aimlessly; it floats slowly but steadily after the hero. Its attack has
a long wind-up, after which it releases 8 soul flames in a full ring around itself. The flames drift slowly, fade after
4 seconds and each does 4 damage. Between attacks it rests a very long time.

Add 1 lich.
""",
        "soul_flame",
    ),
    monster(
        "ice_witch",
        "ranged",
        1,
        {
            "health": "high",
            "speed": "medium",
            "retreats_when_hero_near": True,
            "projectile_speed": "fast",
            "projectile_count": 1,
            "spread": "aimed",
            "damage": "heavy",
            "windup": 0.9,
            "cooldown": 3,
            "trigger_range": HALF_ROOM,
        },
        """
Add an "ice witch" who throws "ice spears".

Appearance: a tall, slender witch seen from the front, in a flowing pale blue gown with a white fur collar, long white
hair, a crown of ice spikes and a staff topped with a glowing snowflake crystal. Ice spears are long, thin, pointed
shards of pale blue ice.

She has high health and moves at a medium pace, retreating whenever the hero comes close. When the hero is about half
the room away she winds up for 0.9 seconds and throws one ice spear straight at them. The spears are fast and do heavy
damage. She throws one every 3 seconds.

Start with 1 ice witch.
""",
        "ice_spear",
    ),
    monster(
        "fire_lizard",
        "ranged",
        3,
        {
            "size": "small",
            "health": "low",
            "speed": "medium",
            "chases_hero": True,
            "projectile_speed": "medium",
            "projectile_duration": 1,
            "trigger_range": FEW_STEPS,
            "cooldown": "fast",
            "telegraph": False,
        },
        """
Create a "fire lizard" monster that spits "lizard fireballs".

Appearance: a small orange lizard seen from the side, smaller than the hero, with red spines down its back, a yellow
belly and smoke curling from its nostrils. A lizard fireball is a small orange glob of fire.

It has low health and scampers toward the hero at a medium pace. It only spits once the hero is within about three
hero-heights, and it gives no warning at all: no wind-up and no red flash. The fireballs fly at medium speed and burn
out after 1 second. It spits again after a short pause.

Add 3 fire lizards to the start of the game.
""",
        "lizard_fireball",
    ),
    monster(
        "basilisk",
        "ranged",
        1,
        {
            "size": "large",
            "health": "high",
            "speed": "slow",
            "wanders": True,
            "projectile_speed": "fast",
            "damage": 5,
            "windup": "slow",
            "telegraph": True,
            "distinct_poses": True,
            "cooldown": "very_slow",
        },
        """
Add a "basilisk" that fires "gaze bolts" from its eyes.

Look: a large dark green reptile seen from the side, bigger than the hero, with six legs, a crown-like crest of bone on
its head, spiked scales down its back and glowing yellow eyes. Give it a separate staring pose for its wind-up. A gaze
bolt is a short streak of yellow light.

It has high health and roams the room slowly at random. Before each attack it stares and glows red for a long time,
then fires a fast gaze bolt that does 5 damage. After each bolt it waits a very long time before it can attack again.

Put 1 basilisk in the room.
""",
        "gaze_bolt",
    ),
    monster(
        "cactus_creature",
        "ranged",
        2,
        {
            "stands_still": True,
            "moves_between_attacks": False,
            "health": "medium",
            "projectile_count": 8,
            "spread": "ring",
            "projectile_speed": "fast",
            "projectile_radius": PELLET,
            "cooldown": "medium",
            "moves_while_attacking": False,
        },
        """
Make a "cactus creature" that shoots "cactus needles".

Appearance: a medium-sized cactus creature, green with ridged stripes, pale yellow spines, a pink flower on top, two
stubby arms and a grumpy face. Cactus needles are tiny, pellet-sized yellow spines.

It is planted in place and never moves at all. It has medium health. When it attacks it shoots 8 cactus needles at
once in a ring all around itself. The needles fly fast. It attacks again after a medium pause.

Add 2 cactus creatures to the starting room.
""",
        "cactus_needle",
    ),
    monster(
        "fire_beetle",
        "ranged",
        3,
        {
            "size": "small",
            "health": "low",
            "speed": "medium",
            "wanders": True,
            "projectile_speed": "slow",
            "projectile_duration": 0.5,
            "projectile_radius": HEAD_SIZED,
            "trigger_range": FEW_STEPS,
            "windup": "fast",
        },
        """
Add a "fire beetle" monster that spits "flame spit".

Appearance: a small beetle seen from above, smaller than the hero, with a red-orange shell, two glowing yellow spots on
its back and black legs. Flame spit is a puff of fire about the size of the hero's head.

It has low health and crawls around at random at a medium pace. When the hero is within about three hero-heights it
winds up very briefly and spits a puff of flame. The flame moves slowly and fizzles out after half a second.

Spawn 3 fire beetles at the start.
""",
        "flame_spit",
    ),
    monster(
        "poison_toad",
        "ranged",
        2,
        {
            "size": "medium",
            "health": "low",
            "speed": "slow",
            "wanders": True,
            "projectile_speed": "very_slow",
            "projectile_radius": HALF_HERO,
            "projectile_duration": 3,
            "damage": "normal",
            "cooldown": 2,
        },
        """
Create a "poison toad" monster that spits "poison globs".

Look: a medium-sized purple toad seen from the side, about as big as the hero, with warty skin, bright orange warning
spots, gold eyes and a wide mouth. A poison glob is a bubbling green blob about half as tall as the hero.

It has low health and hops around slowly at random. Every 2 seconds it spits a poison glob that drifts very slowly and
pops after 3 seconds. A glob does normal damage.

Put 2 poison toads in the first room.
""",
        "poison_glob",
    ),
    monster(
        "hedgehog",
        "ranged",
        3,
        {
            "size": "small",
            "health": "low",
            "retreats_when_hero_near": True,
            "projectile_count": 6,
            "spread": "ring",
            "projectile_speed": "medium",
            "projectile_radius": PELLET,
            "windup": "medium",
            "cooldown": "slow",
        },
        """
Add a "hedgehog" monster that shoots "quills".

Appearance: a small brown hedgehog seen from the side, smaller than the hero, with a cream face, a black nose and a back
covered in pale-tipped spines. Quills are tiny, pellet-sized brown spines.

It has low health and scurries away when the hero gets close. To attack it curls up for a medium moment, then fires 6
quills out in a ring in every direction at medium speed. It rests a long time between attacks.

Add 3 hedgehogs to the start of the game.
""",
        "quill",
    ),
    monster(
        "octopus",
        "ranged",
        1,
        {
            "health": "medium",
            "speed": "slow",
            "wanders": True,
            "projectile_count": 3,
            "spread": 25,
            "projectile_speed": "slow",
            "projectile_radius": HEAD_SIZED,
            "projectile_duration": 2,
            "moves_while_winding_up": True,
        },
        """
Add an "octopus" monster that squirts "ink blobs".

Look: a medium-sized octopus on land, seen from the front, with an orange-red bulbous head, big gold eyes with
bar-shaped pupils and eight curling tentacles with pale suckers. An ink blob is a black splotch about the size of the
hero's head.

It has medium health and slowly crawls around the room at random, still creeping along while it winds up. It squirts
3 ink blobs in a wide fan, 25 degrees apart, toward the hero. The blobs move slowly and dissolve after 2 seconds.

Start with 1 octopus.
""",
        "ink_blob",
    ),
    monster(
        "phoenix",
        "ranged",
        1,
        {
            "size": "large",
            "health": "high",
            "speed": "very_fast",
            "wanders": True,
            "projectile_count": 5,
            "spread": 10,
            "projectile_speed": "fast",
            "damage": "heavy",
            "cooldown": "medium",
            "moves_while_attacking": True,
        },
        """
Create a "phoenix" monster that throws "phoenix feathers".

Appearance: a large phoenix seen from the side, bigger than the hero, a bird of fire with crimson and gold feathers, a
long trailing tail of flames, wings spread wide and bright white eyes. Phoenix feathers are small glowing gold-red
feathers.

It has high health and swoops around the room very fast at random, and it keeps flying while it attacks. Each attack
throws 5 feathers in a fan, 10 degrees apart, at the hero. The feathers fly fast and do heavy damage. It attacks again
after a medium pause.

Add 1 phoenix.
""",
        "phoenix_feather",
    ),
    monster(
        "mech_walker",
        "ranged",
        1,
        {
            "size": "large",
            "health": 16,
            "speed": "slow",
            "chases_hero": True,
            "retreats_when_hero_near": False,
            "projectile_speed": "medium",
            "projectile_radius": HALF_HERO,
            "damage": "lethal",
            "windup": "slow",
            "cooldown": "very_slow",
            "trigger_range": ACROSS_ROOM,
            "distinct_poses": True,
        },
        """
Add a "mech walker" enemy that fires "cannon shells".

Look: a large two-legged walking machine seen from the side, about one and a half times the hero's height, with a
rounded steel cockpit, a red visor slit, bent bird-like legs with pistons, yellow and black hazard stripes and a cannon
on its back. Give it a braced firing pose for its wind-up. Cannon shells are fat grey shells about half as tall as the
hero.

It has 16 health and stomps slowly toward the hero, never backing away. It can open fire from across the room. It
braces for a long wind-up, then fires one cannon shell at medium speed; a hit does lethal damage. After firing it
needs a very long time to reload.

Put 1 mech walker in the room.
""",
        "cannon_shell",
    ),
    monster(
        "snowman",
        "ranged",
        2,
        {
            "stands_still": True,
            "health": "medium",
            "projectile_speed": "slow",
            "projectile_count": 1,
            "spread": "aimed",
            "projectile_radius": HEAD_SIZED,
            "windup": "medium",
            "cooldown": 2,
            "telegraph": True,
            "distinct_poses": False,
        },
        """
Add a "snowman" monster that throws "snowballs".

Appearance: a snowman about as tall as the hero, three stacked snowballs with pale blue shading, coal eyes and buttons,
a carrot nose, stick arms, a red scarf and a black top hat. Snowballs are white balls about the size of the hero's head.
It uses the same body picture when it throws; it just flashes red while winding up.

The snowman never moves. It has medium health. It flashes red for a medium wind-up and then lobs one snowball straight
at the hero. Snowballs fly slowly. It throws one every 2 seconds.

Add 2 snowmen to the first room.
""",
        "snowball",
    ),
    monster(
        "snow_wolf",
        "melee",
        2,
        {
            "size": "large",
            "health": "medium",
            "speed": "fast",
            "chases_hero": True,
            "damage": "heavy",
            "windup": "medium",
            "cooldown": "medium",
            "trigger_range": FEW_STEPS,
            "distinct_poses": True,
            "moves_while_winding_up": False,
        },
        """
Add a "snow wolf" monster.

Look: a large white wolf seen from the side, bigger than the hero, with pale blue-grey shading on its belly and legs, a
thick ruff of fur at its neck, pointed ears, an icy blue eye and a bushy tail held out behind it. Give it a crouched
wind-up pose separate from its running frames.

It has medium health and runs fast at the hero. When the hero is within about three hero-heights it crouches still for
a medium wind-up, then lunges and bites for heavy damage. It waits a medium time before it can bite again.

Put 2 snow wolves in the starting room.
""",
    ),
    monster(
        "jackal",
        "melee",
        4,
        {
            "size": "small",
            "health": "tiny",
            "speed": "very_fast",
            "chases_hero": True,
            "wanders": False,
            "damage": "normal",
            "windup": "fast",
            "cooldown": "fast",
            "trigger_range": NEXT_TO,
        },
        """
Create a "jackal" monster.

Appearance: a small golden jackal seen from the side, smaller than the hero, thin-legged, with a darker saddle of black
and silver fur on its back, tall ears, a pointed snout and a short bushy tail.

It has tiny health and runs very fast directly at the hero, never wandering off. It only bites when it is right next to
the hero, after a very quick wind-up, for normal damage, and it can bite again almost right away.

Add a pack of 4 jackals.
""",
    ),
    monster(
        "hellhound",
        "melee",
        1,
        {
            "size": "large",
            "health": "high",
            "speed": "very_fast",
            "chases_hero": True,
            "damage": "lethal",
            "windup": "medium",
            "telegraph": True,
            "moves_while_attacking": True,
        },
        """
Add a "hellhound" monster.

Appearance: a large black hound seen from the side, bigger than the hero, with glowing orange cracks running through its
hide like cooling lava, burning yellow eyes, a ridge of small flames along its back and a smouldering tail.

It has high health and charges at the hero very fast. It glows red through a medium wind-up, then keeps running through
its bite as it lunges. A bite does lethal damage.

Put 1 hellhound in the room.
""",
    ),
    monster(
        "bridge_troll",
        "melee",
        1,
        {
            "size": "large",
            "health": 15,
            "speed": "very_slow",
            "stands_still": True,
            "moves_between_attacks": False,
            "damage": "lethal",
            "windup": "slow",
            "cooldown": "very_slow",
            "trigger_range": FEW_STEPS,
            "distinct_poses": True,
        },
        """
Make a "bridge troll" monster.

Look: a large, squat brown troll seen from the front, bigger than the hero, round-bellied and about as wide as it is
tall, with mossy patches on its shoulders, a long drooping nose, stringy black hair and a rope belt. Give it a separate
club-raised pose for its wind-up.

It has 15 health and guards its spot: it never moves from where it starts. If the hero comes within about three
hero-heights it raises its arms for a long, slow wind-up and smashes for lethal damage. After a smash it needs a very
long rest before it can smash again.

Add 1 bridge troll.
""",
    ),
    monster(
        "lynx",
        "melee",
        2,
        {
            "size": "medium",
            "health": "low",
            "speed": "fast",
            "wanders": True,
            "chases_hero": False,
            "damage": "heavy",
            "windup": "fast",
            "telegraph": True,
            "trigger_range": NEXT_TO,
        },
        """
Add a "lynx" monster.

Appearance: a medium-sized grey-brown lynx seen from the side, about as big as the hero, with black tufts on its ears, a
ruff of pale fur along its jaw, faint dark spots on its legs, big paws and a short black-tipped tail.

It has low health and prowls around the room fast and at random; it doesn't hunt the hero down. If the hero ends up
right next to it, it flashes red for a split second and swipes for heavy damage.

Put 2 lynxes in the starting room.
""",
    ),
    monster(
        "sabertooth_cat",
        "melee",
        1,
        {
            "size": "large",
            "health": "high",
            "speed": "fast",
            "chases_hero": True,
            "damage": 4,
            "windup": "slow",
            "cooldown": "slow",
            "moves_while_winding_up": False,
            "moves_while_attacking": True,
        },
        """
Create a "sabertooth cat" monster.

Look: a large, muscular tawny cat seen from the side, bigger than the hero, with two long curved white fangs hanging
below its jaw, darker brown spots on its haunches, a short stubby tail and heavy front paws.

It has high health and runs fast toward the hero. Its attack starts with a long, slow crouch where it stays perfectly
still, then it pounces forward, moving as it bites, for 4 damage. It rests a long time between pounces.

Add 1 sabertooth cat.
""",
    ),
    monster(
        "jumping_spider",
        "melee",
        4,
        {
            "size": "small",
            "health": "tiny",
            "speed": "medium",
            "wanders": True,
            "damage": "normal",
            "windup": "fast",
            "trigger_range": FEW_STEPS,
            "moves_while_attacking": True,
        },
        """
Add a "jumping spider" monster.

Appearance: a tiny, fuzzy jumping spider seen from above, much smaller than the hero, with two big shiny front eyes, a
black body, white bands on its legs and a small blue-green shimmering patch on its back.

It has tiny health and hops around at random at a medium pace. When the hero is within about three hero-heights it
gets ready in a flash and leaps at them, moving through the whole attack, biting for normal damage.

Put 4 jumping spiders in the first room.
""",
    ),
    monster(
        "giant_rat",
        "melee",
        3,
        {
            "size": "medium",
            "health": "low",
            "speed": "medium",
            "chases_hero": True,
            "retreats_when_hero_near": False,
            "damage": "normal",
            "cooldown": "fast",
            "telegraph": False,
        },
        """
Create a "giant rat" monster.

Look: a grey rat about as big as the hero, seen from the side, with matted fur, yellow buck teeth, red eyes, a torn ear
and a thick scaly tail.

It has low health and scurries toward the hero at a medium pace; it never shies away when they get close. Its bite
comes with no warning, no wind-up and no red flash, and does normal damage. It can bite again after a short pause.

Add 3 giant rats.
""",
    ),
    monster(
        "plague_rat",
        "melee",
        5,
        {
            "size": "small",
            "health": "tiny",
            "speed": "fast",
            "chases_hero": True,
            "stands_still": False,
            "damage": "normal",
            "cooldown": 1,
            "trigger_range": NEXT_TO,
        },
        """
Add a "plague rat" monster.

Appearance: a small, sickly rat seen from the side, smaller than the hero, with patchy greenish-grey fur, bald spots,
oozing sores, glowing green eyes and a ragged tail, with a faint green drip under its jaw.

Plague rats have tiny health and are never still: they run fast straight at the hero. They bite only when right next to
the hero, for normal damage, once every second.

Put 5 plague rats in the starting room.
""",
    ),
    monster(
        "vampire_bat",
        "melee",
        3,
        {
            "size": "small",
            "health": "low",
            "speed": "very_fast",
            "wanders": True,
            "chases_hero": False,
            "damage": "normal",
            "windup": 0.3,
            "moves_while_winding_up": True,
            "telegraph": True,
        },
        """
Add a "vampire bat" monster.

Appearance: a small black bat seen from the front, smaller than the hero, with wide wings whose membranes are dark red,
glowing red eyes, long white fangs and a tuft of grey fur on its chest.

It has low health and flutters around the room very fast and erratically, without hunting the hero. When it is about
to bite it glows red for 0.3 seconds, still flying while it does, then bites for normal damage.

Add 3 vampire bats.
""",
    ),
    monster(
        "green_slime",
        "melee",
        4,
        {
            "size": "small",
            "health": "tiny",
            "speed": "very_slow",
            "wanders": True,
            "damage": "normal",
            "windup": "slow",
            "cooldown": "medium",
            "distinct_poses": False,
            "moves_between_attacks": True,
        },
        """
Create a "green slime" monster.

Look: a green slime, a round jelly blob about half the hero's height, with a lighter green shine on top, a darker green
base and two black dot eyes. It keeps the same blob picture when it attacks; it only turns red.

It has tiny health and oozes around very slowly at random, and keeps oozing between attacks. Its attack has a long,
slow wind-up before it bounces into the hero for normal damage. It attacks again after a medium pause.

Put 4 green slimes in the first room.
""",
    ),
    monster(
        "magma_slime",
        "melee",
        2,
        {
            "size": "medium",
            "health": "medium",
            "speed": "slow",
            "chases_hero": True,
            "damage": "heavy",
            "windup": 0.6,
            "cooldown": 2,
            "moves_while_attacking": False,
        },
        """
Add a "magma slime" monster.

Appearance: a medium-sized slime of molten rock, about as big as the hero, a dark cracked crust over glowing orange
cracks, with a bright yellow core showing through and two white-hot eyes.

It has medium health and slides slowly toward the hero. It winds up for 0.6 seconds, then erupts in place, without
moving, for heavy damage. It can erupt again 2 seconds later.

Add 2 magma slimes to the start of the game.
""",
    ),
    monster(
        "king_slime",
        "melee",
        1,
        {
            "size": "very_large",
            "health": "super_high",
            "speed": "very_slow",
            "chases_hero": True,
            "damage": "lethal",
            "windup": "slow",
            "cooldown": "very_slow",
            "trigger_range": FEW_STEPS,
            "telegraph": True,
            "distinct_poses": True,
        },
        """
Create a boss: the "king slime".

Look: a huge purple slime, a wobbly dome three times as wide as the hero, with a lighter purple shine, two large eyes, a
wide grinning mouth and a small golden crown set on top. Give it a squashed-down pose for its wind-up.

It has super high health and creeps toward the hero very slowly. When the hero is within about three hero-heights it
flashes red and squashes down for a long wind-up, then slams for lethal damage. After a slam it needs a very long rest.

Add 1 king slime.
""",
    ),
    monster(
        "hobgoblin",
        "melee",
        2,
        {
            "size": "medium",
            "health": 6,
            "speed": "medium",
            "chases_hero": True,
            "damage": "heavy",
            "windup": "medium",
            "trigger_range": FEW_STEPS,
            "cooldown": "medium",
        },
        """
Add a "hobgoblin" monster.

Appearance: a hobgoblin seen from the front, a little taller and broader than the hero, with orange-red skin, a flat
nose, small tusks, scale armour over a dark tunic and a long iron-tipped spear.

It has 6 health and marches toward the hero at a medium pace. With its long spear it can strike when the hero is within
about three hero-heights, after a medium wind-up, for heavy damage. It waits a medium time between thrusts.

Put 2 hobgoblins in the starting room.
""",
    ),
    monster(
        "skeleton_warrior",
        "melee",
        3,
        {
            "size": "medium",
            "health": "low",
            "speed": "slow",
            "chases_hero": True,
            "wanders": False,
            "damage": "normal",
            "windup": "medium",
            "cooldown": 2,
            "telegraph": True,
            "distinct_poses": True,
        },
        """
Make a "skeleton warrior" monster.

Look: a medium-sized skeleton seen from the front, about the hero's height, with a dented iron helmet, a round wooden
shield on its left arm and a chipped short sword in its right hand. Give it a sword-raised pose for its wind-up.

It has low health and marches slowly and directly at the hero; it never wanders. It raises its sword and glows red for
a medium wind-up, then slashes for normal damage. It slashes at most once every 2 seconds.

Add 3 skeleton warriors.
""",
    ),
    monster(
        "zombie",
        "melee",
        3,
        {
            "size": "medium",
            "health": "medium",
            "speed": "very_slow",
            "chases_hero": True,
            "damage": "normal",
            "windup": "slow",
            "cooldown": "slow",
            "moves_while_winding_up": False,
        },
        """
Add a "zombie" monster.

Appearance: a zombie seen from the front, slightly taller than the hero, with grey-green skin, a torn blue shirt, ragged
trousers, sunken white eyes and arms held out stiffly in front.

It has medium health and shambles toward the hero very slowly. It stops to wind up for a long time, then claws for
normal damage, and it takes a long rest before it claws again.

Put 3 zombies in the first room.
""",
    ),
    monster(
        "mummy",
        "melee",
        2,
        {
            "size": "medium",
            "health": "high",
            "speed": "slow",
            "wanders": True,
            "damage": "heavy",
            "windup": "slow",
            "trigger_range": NEXT_TO,
            "telegraph": True,
        },
        """
Create a "mummy" monster.

Look: a mummy about the hero's size seen from the front, wrapped head to toe in dirty cream bandages with a few loose
strips hanging, and two glowing green eyes peering out.

It has high health and wanders slowly around the room. It only attacks when the hero is right next to it: it glows red
through a long wind-up, then grabs for heavy damage.

Add 2 mummies.
""",
    ),
    monster(
        "vampire",
        "melee",
        1,
        {
            "size": "medium",
            "health": "high",
            "speed": "fast",
            "chases_hero": True,
            "retreats_when_hero_near": False,
            "damage": 3,
            "windup": "fast",
            "cooldown": 1.2,
            "moves_between_attacks": True,
            "distinct_poses": True,
        },
        """
Add a "vampire" monster.

Appearance: a medium-sized vampire seen from the front, about the hero's height, pale, with slicked black hair, red
eyes, two fangs, a dark grey waistcoat and a black high-collared cape lined with red. Give it a cape-spread pose for its
wind-up.

It has high health and glides fast after the hero, never backing off, and it keeps moving between attacks. Its wind-up
is quick, then it bites for 3 damage. It can bite again after 1.2 seconds.

Put 1 vampire in the room.
""",
    ),
    monster(
        "dullahan",
        "melee",
        1,
        {
            "size": "very_large",
            "health": 18,
            "speed": "very_fast",
            "chases_hero": True,
            "damage": "lethal",
            "windup": "medium",
            "cooldown": "slow",
            "trigger_range": FEW_STEPS,
            "moves_while_attacking": True,
        },
        """
Add a "dullahan" boss.

Look: a huge figure seen from the side, much bigger than the hero: a headless knight in dark green armour and a tattered
black cloak, riding a black horse with glowing blue eyes and a misty mane, holding its own helmeted head under one arm
and a long whip in the other hand.

It has 18 health and gallops very fast after the hero. When the hero is within about three hero-heights it winds up for
a medium moment and cracks its whip as it rides on, still moving while it attacks, for lethal damage. It rests a long
time between attacks.

Add 1 dullahan.
""",
    ),
    monster(
        "wraith",
        "melee",
        2,
        {
            "size": "large",
            "health": "medium",
            "speed": "medium",
            "wanders": True,
            "damage": "heavy",
            "windup": "slow",
            "telegraph": True,
            "distinct_poses": True,
            "moves_while_winding_up": True,
        },
        """
Create a "wraith" monster.

Appearance: a large wraith, bigger than the hero, a floating tattered black cloak with nothing inside but two glowing
cyan eyes, skeletal grey hands and a long scythe with a curved silver blade. Give it a scythe-raised pose for its
wind-up.

It has medium health and drifts around the room at random at a medium speed. It keeps drifting while it raises its
scythe and glows red for a long wind-up, then reaps for heavy damage.

Add 2 wraiths.
""",
    ),
    monster(
        "orc_warlord",
        "melee",
        1,
        {
            "size": "very_large",
            "health": "super_high",
            "speed": "slow",
            "chases_hero": True,
            "damage": 6,
            "windup": "slow",
            "cooldown": 4,
            "trigger_range": FEW_STEPS,
            "distinct_poses": True,
            "moves_while_winding_up": False,
        },
        """
Add an "orc warlord" boss.

Look: a huge orc seen from the front, much bigger than the hero, with dark green skin, long tusks, a red war-paint
stripe across its eyes, a horned iron helmet, a spiked pauldron on one shoulder, a chainmail skirt and a massive
two-handed cleaver. Give it a cleaver-overhead pose for its wind-up.

It has super high health and stomps slowly toward the hero. When the hero is within about three hero-heights it stops,
raises its cleaver for a long wind-up and brings it down for 6 damage. It can attack again after 4 seconds.

Add 1 orc warlord.
""",
    ),
    monster(
        "minotaur",
        "melee",
        1,
        {
            "size": "very_large",
            "health": 13,
            "speed": "fast",
            "chases_hero": True,
            "stands_still": False,
            "damage": "lethal",
            "windup": 0.9,
            "cooldown": "very_slow",
            "moves_while_attacking": True,
        },
        """
Create a "minotaur" monster.

Appearance: a huge minotaur seen from the front, more than twice the hero's height, with a bull's head, long curved
horns, a brass ring in its nose, a muscular brown-furred body, a leather kilt and hooves, holding a double-headed axe.

It has 13 health and is always on the move, charging fast at the hero. It winds up for 0.9 seconds, then charges
through its axe swing, still moving as it hits, for lethal damage. After a swing it needs a very long rest.

Add 1 minotaur.
""",
    ),
    monster(
        "haunted_armor",
        "melee",
        2,
        {
            "size": "medium",
            "health": "high",
            "stands_still": True,
            "moves_between_attacks": False,
            "damage": "heavy",
            "windup": "medium",
            "trigger_range": FEW_STEPS,
            "telegraph": True,
            "distinct_poses": False,
        },
        """
Add a "haunted armor" monster.

Look: an empty suit of dented silver armour seen from the front, about the hero's height, with a faint purple glow
leaking from its joints and visor, a broken plume and a rusty halberd. It keeps the same standing picture when it
attacks; it only glows red.

It has high health and never moves from its post. When the hero comes within about three hero-heights it glows red for a
medium wind-up and swings its halberd for heavy damage.

Put 2 suits of haunted armor in the room.
""",
    ),
    monster(
        "rhino_beetle",
        "melee",
        2,
        {
            "size": "medium",
            "health": "medium",
            "speed": "medium",
            "wanders": True,
            "retreats_when_hero_near": False,
            "damage": "heavy",
            "windup": "fast",
            "cooldown": "medium",
            "moves_while_attacking": True,
        },
        """
Create a "rhino beetle" monster.

Appearance: a medium-sized dark brown beetle seen from the side, about as big as the hero, with a large curved horn on
its head, a glossy shell and six jointed legs.

It has medium health and trundles around the room at random at a medium pace, never backing away from the hero. Its
wind-up is quick, then it rams forward with its horn, moving as it hits, for heavy damage. It waits a medium time
between rams.

Add 2 rhino beetles.
""",
    ),
    monster(
        "giant_scorpion",
        "melee",
        1,
        {
            "size": "very_large",
            "health": "high",
            "speed": "medium",
            "chases_hero": True,
            "damage": "lethal",
            "windup": "medium",
            "cooldown": "slow",
            "trigger_range": FEW_STEPS,
            "distinct_poses": True,
        },
        """
Add a "giant scorpion" monster.

Look: a huge black scorpion seen from above, much bigger than the hero, with glossy armour plates, huge serrated
pincers, red joints, eight legs and a long segmented tail curled forward with a glowing green stinger. Give it a
tail-raised pose for its wind-up.

It has high health and scuttles toward the hero at a medium pace. When the hero is within about three hero-heights it
raises its tail for a medium wind-up and stings for lethal damage. It rests a long time between stings.

Add 1 giant scorpion.
""",
    ),
    monster(
        "mantis",
        "melee",
        2,
        {
            "size": "medium",
            "health": "low",
            "stands_still": True,
            "moves_between_attacks": False,
            "damage": "heavy",
            "windup": "fast",
            "trigger_range": NEXT_TO,
            "telegraph": False,
            "cooldown": 1,
        },
        """
Make a "mantis" monster.

Appearance: a praying mantis about the hero's height seen from the side, bright green, with a triangular head, big eyes,
a long thin body and two folded scythe-like forearms.

It has low health and waits motionless in ambush; it never moves. When the hero is right next to it, it slashes with no
warning at all, no wind-up and no red flash, for heavy damage. It can slash again after 1 second.

Put 2 mantises in the starting room.
""",
    ),
    monster(
        "giant_crab",
        "melee",
        2,
        {
            "size": "large",
            "health": "high",
            "speed": "slow",
            "wanders": True,
            "chases_hero": False,
            "damage": "heavy",
            "windup": "medium",
            "cooldown": "medium",
            "moves_while_winding_up": False,
        },
        """
Add a "giant crab" monster.

Appearance: a large blue-grey crab seen from the front, bigger than the hero, with barnacles on its shell, one huge claw
and one small one, and eyes on stalks.

It has high health and scuttles slowly sideways around the room at random; it doesn't go after the hero. When the hero
gets in reach it stops, raises its big claw for a medium wind-up and pinches for heavy damage. It waits a medium time
between pinches.

Add 2 giant crabs.
""",
    ),
    monster(
        "owl_bear",
        "melee",
        1,
        {
            "size": "large",
            "health": "high",
            "speed": "medium",
            "chases_hero": True,
            "damage": "lethal",
            "windup": "slow",
            "cooldown": "slow",
            "distinct_poses": True,
        },
        """
Create an "owl bear" monster.

Look: a large creature with the body of a brown bear and the head of a great horned owl, seen from the side, bigger than
the hero, with a cream feathered face, a hooked yellow beak, big orange eyes, feather tufts on its head and shaggy brown
fur. Give it a reared-up pose for its wind-up.

It has high health and lumbers after the hero at a medium pace. It rears up for a long wind-up, then mauls for lethal
damage, and it rests a long time between mauls.

Add 1 owl bear.
""",
    ),
    monster(
        "iron_golem",
        "melee",
        1,
        {
            "size": "large",
            "health": "super_high",
            "speed": "very_slow",
            "chases_hero": True,
            "damage": "lethal",
            "windup": "slow",
            "cooldown": "very_slow",
            "telegraph": True,
            "moves_while_winding_up": False,
            "moves_while_attacking": False,
        },
        """
Add an "iron golem" monster.

Appearance: a large golem of riveted dark iron plates seen from the front, bigger than the hero, with a furnace grate in
its chest glowing orange, steam venting from its shoulders and a visor with one red eye.

It has super high health and clanks toward the hero very slowly. It stands still for a long, red-glowing wind-up and
stays planted while it punches, for lethal damage. After each punch it needs a very long time to recover.

Put 1 iron golem in the room.
""",
    ),
    monster(
        "clockwork_spider",
        "melee",
        3,
        {
            "size": "small",
            "health": "low",
            "speed": "fast",
            "chases_hero": True,
            "damage": "normal",
            "windup": 0.25,
            "cooldown": "fast",
            "telegraph": True,
        },
        """
Create a "clockwork spider" monster.

Look: a small brass clockwork spider seen from above, smaller than the hero, with a round body showing a gear, eight
thin copper legs, rivets and a single red glass eye.

It has low health and skitters fast toward the hero. It glows red for 0.25 seconds before it nips for normal damage,
and it can nip again after a short pause.

Add 3 clockwork spiders.
""",
    ),
    monster(
        "land_shark",
        "melee",
        1,
        {
            "size": "large",
            "health": "high",
            "speed": "fast",
            "chases_hero": True,
            "wanders": False,
            "damage": "lethal",
            "windup": "medium",
            "distinct_poses": True,
            "moves_while_winding_up": False,
        },
        """
Add a "land shark" monster.

Appearance: a large grey shark seen from the side, bigger than the hero, with only its dorsal fin and the top of its
back showing above a ripple of broken floor stones. For its wind-up give it its own pose, rearing up out of the floor
with its jaws open.

It has high health and swims through the floor fast and straight at the hero; it never wanders. It stops and rears up
for a medium wind-up, then chomps for lethal damage.

Add 1 land shark.
""",
    ),
    monster(
        "cyclops",
        "melee",
        1,
        {
            "size": "very_large",
            "health": "super_high",
            "speed": "slow",
            "wanders": True,
            "retreats_when_hero_near": False,
            "damage": "lethal",
            "windup": "slow",
            "cooldown": 4.5,
            "trigger_range": FEW_STEPS,
        },
        """
Make a "cyclops" monster.

Look: a huge cyclops seen from the front, about twice the hero's height, with tan skin, one large eye in the middle of
its forehead, a bald head, a hide loincloth and a tree-trunk club.

It has super high health and wanders the room slowly with no aim, and it doesn't back away from the hero. When the hero
is within about three hero-heights it winds up its club for a long time and swings for lethal damage. It swings at
most once every 4.5 seconds.

Add 1 cyclops.
""",
    ),
    monster(
        "red_dragon",
        "melee",
        1,
        {
            "size": "very_large",
            "health": 20,
            "speed": "medium",
            "chases_hero": True,
            "damage": "lethal",
            "windup": 1.0,
            "cooldown": "slow",
            "trigger_range": FEW_STEPS,
            "distinct_poses": True,
        },
        """
Add a "red dragon" boss.

Appearance: a huge red dragon seen from the side, much bigger than the hero, with overlapping dark red scales, a gold
belly, curved black horns, large bat-like wings, a spiked tail and glowing orange eyes. Give it a wings-raised pose for
its wind-up.

It has 20 health and stalks toward the hero at a medium pace. When the hero is within about three hero-heights it rears
up for 1 second and then bites for lethal damage. It rests a long time between bites.

Add 1 red dragon.
""",
    ),
    monster(
        "gelatinous_cube",
        "melee",
        1,
        {
            "size": "large",
            "health": "high",
            "speed": "very_slow",
            "chases_hero": True,
            "damage": "heavy",
            "telegraph": False,
            "moves_while_attacking": True,
            "cooldown": 2,
        },
        """
Create a "gelatinous cube" monster.

Look: a large see-through green cube of jelly, big enough to swallow the hero whole, with soft rounded edges and a
brighter shine on its top face, with a sword, a skull and a few coins floating inside it.

It has high health and slides toward the hero very slowly. It engulfs the hero with no warning, no wind-up and no red
flash, still sliding forward as it does, for heavy damage. It can engulf again every 2 seconds.

Add 1 gelatinous cube.
""",
    ),
    monster(
        "chicken",
        "none",
        3,
        {
            "size": "small",
            "health": "tiny",
            "speed": "medium",
            "wanders": True,
        },
        """
Add a harmless "chicken" to the game.

Look: a small white chicken seen from the side, smaller than the hero, with a red comb and wattle, a yellow beak and
yellow legs.

It never attacks. It has tiny health and pecks around the room at random at a medium pace.

Put 3 chickens in the starting room.
""",
    ),
    monster(
        "frog",
        "none",
        3,
        {
            "size": "small",
            "health": "tiny",
            "speed": "fast",
            "wanders": True,
            "retreats_when_hero_near": True,
        },
        """
Create a "frog" critter that doesn't fight.

Appearance: a small green frog seen from the side, smaller than the hero, with a pale yellow throat, bulging eyes,
darker spots and long folded back legs.

The frog never attacks. It has tiny health, hops around fast at random and leaps away when the hero gets close.

Add 3 frogs.
""",
    ),
    monster(
        "snail",
        "none",
        2,
        {
            "size": "small",
            "health": "low",
            "speed": "very_slow",
            "wanders": True,
            "chases_hero": False,
        },
        """
Add a "snail" creature.

Look: a small snail seen from the side, smaller than the hero, with a brown spiral shell, a soft grey body and two eye
stalks.

It is harmless and never attacks. It has low health and creeps around the room very slowly at random, paying no
attention to the hero.

Put 2 snails in the room.
""",
    ),
    monster(
        "dust_bunny",
        "none",
        4,
        {
            "size": "small",
            "health": 1,
            "speed": "slow",
            "wanders": True,
            "retreats_when_hero_near": False,
        },
        """
Add a "dust bunny" to the dungeon.

Appearance: a tiny round ball of grey dust and lint with two small black eyes and a few stray fluff strands sticking
out, much smaller than the hero.

It never attacks. It has just 1 health and rolls slowly around the room at random; it doesn't try to get away from the
hero.

Add 4 dust bunnies.
""",
    ),
    monster(
        "firefly",
        "none",
        5,
        {
            "size": "small",
            "health": 1,
            "speed": "medium",
            "wanders": True,
            "retreats_when_hero_near": True,
        },
        """
Create a "firefly" critter.

Look: a tiny firefly seen from the side, much smaller than the hero, with a black body, see-through wings and a glowing
yellow-green tail.

It never attacks. It has 1 health, floats around the room at a medium pace at random and flies away when the hero gets
close.

Put 5 fireflies in the starting room.
""",
    ),
    monster(
        "fennec",
        "none",
        2,
        {
            "size": "small",
            "health": "tiny",
            "speed": "very_fast",
            "retreats_when_hero_near": True,
        },
        """
Add a "fennec" fox that never fights.

Appearance: a tiny sand-coloured fennec fox seen from the side, smaller than the hero, with huge ears, a black nose and
a fluffy black-tipped tail.

It never attacks. It has tiny health and bolts away very fast whenever the hero comes near.

Add 2 fennecs.
""",
    ),
    monster(
        "wild_piglet",
        "none",
        3,
        {
            "size": "small",
            "health": "low",
            "speed": "fast",
            "wanders": True,
            "chases_hero": False,
            "stands_still": False,
        },
        """
Create a "wild piglet" critter.

Look: a tiny striped piglet seen from the side, smaller than the hero, with light brown fur, cream stripes along its
back, a pink snout and a curly tail.

It never attacks. It has low health and is always trotting around the room fast and at random, ignoring the hero.

Put 3 wild piglets in the room.
""",
    ),
    monster(
        "hermit_crab",
        "none",
        2,
        {
            "size": "small",
            "health": "medium",
            "speed": "very_slow",
            "wanders": True,
            "retreats_when_hero_near": False,
        },
        """
Add a "hermit crab" creature.

Appearance: a small orange crab peeking out of a spiral snail shell that is pale pink with brown stripes, with one big
claw and eyes on stalks, smaller than the hero.

It is harmless and never attacks. Its shell gives it medium health. It shuffles around very slowly at random and doesn't
run from the hero.

Add 2 hermit crabs.
""",
    ),
    monster(
        "jellyfish",
        "none",
        3,
        {
            "size": "small",
            "health": "low",
            "speed": "slow",
            "wanders": True,
        },
        """
Create a "jellyfish" critter.

Look: a small floating jellyfish, smaller than the hero, a see-through pink bell with a brighter rim and four wavy
trailing tentacles.

It never attacks. It has low health and drifts slowly around the room at random.

Put 3 jellyfish in the starting room.
""",
    ),
    monster(
        "ice_penguin",
        "none",
        2,
        {
            "size": "small",
            "health": "low",
            "stands_still": True,
        },
        """
Add an "ice penguin" that just stands around.

Appearance: a small penguin seen from the side, smaller than the hero, with a black back, a white belly, an orange beak
and feet and a little blue scarf.

It never attacks and never moves; it just stands where it starts. It has low health.

Add 2 ice penguins.
""",
    ),
]

WEAPONS = [
    weapon(
        "flamethrower",
        "flame",
        {
            "ammo": "high",
            "time_between_shots": 0.05,
            "range": QUARTER_ROOM,
            "damage": 0.25,
            "damage_over_time": {"damage": 1, "interval": 1, "duration": 3},
            "scatter": 8,
            "projectile_speed": "slow",
            "knockback": "none",
        },
        """
Replace the pistol with a "flamethrower".

Appearance: a chunky red flamethrower with a fuel tank on the back and a black nozzle pointing toward the crosshair. It
sprays "flames": small orange-yellow fireballs.

Mechanics: it holds a large tank, so lots of shots before reloading. Holding the trigger sprays 20 flames per second.
The flames move slowly, wobble randomly up to 8 degrees to either side of the aim and only reach about a quarter of
the room. Each flame does 0.25 damage and doesn't push monsters back. A monster hit by a flame catches fire and takes 1
damage every second for 3 seconds.
""",
    ),
    weapon(
        "crossbow",
        "bolt",
        {
            "size": "large",
            "ammo": 1,
            "reload_time": "medium",
            "damage": 4,
            "projectile_speed": "fast",
            "pierce": 2,
            "knockback": "large",
            "spread": "aimed",
        },
        """
Give the hero a "crossbow" instead of the pistol.

The crossbow is a wooden crossbow with a steel bow and a string, held sideways. It fires "bolts", short dark wooden
bolts with steel tips. It is large, about as long as the hero is tall.

It holds 1 bolt at a time and takes a medium amount of time to reload. It fires one bolt straight at the
crosshair. Each bolt flies fast, does 4 damage and knocks
monsters back a lot. A bolt can go through the first monster it hits and hit a second one.
""",
    ),
    weapon(
        "grenade_launcher",
        "grenade",
        {
            "size": "large",
            "ammo": "low",
            "reload_time": "slow",
            "projectile_speed": "slow",
            "damage": 1,
            "area_of_effect": {"damage": 3},
            "range": HALF_ROOM_RANGE,
        },
        """
Add a "grenade launcher" weapon and use it instead of the pistol.

Appearance: a stubby olive-green launcher with a wide barrel and a revolving drum. It fires "grenades": small round dark
green grenades. It's a large weapon, roughly the hero's height from end to end.

Mechanics: it only holds a few grenades and reloads slowly. Grenades fly slowly and travel about half the room. A
grenade that hits a monster does 1 damage, and wherever it hits a monster or a wall it explodes, dealing 3 damage to
every monster nearby (a blast about as wide as three heroes side by side). The explosion never hurts the hero.
""",
    ),
    weapon(
        "minigun",
        "minigun_bullet",
        {
            "size": "very_large",
            "ammo": "high",
            "time_between_shots": 0.05,
            "scatter": 6,
            "damage": 0.5,
            "reload_time": "slow",
            "knockback": "none",
            "projectile_speed": "fast",
        },
        """
Swap the pistol for a "minigun".

Appearance: a heavy grey minigun with six rotating barrels and an ammo belt hanging off the side. It shoots "minigun
bullets", small brass-yellow bullets. It's a very large weapon, noticeably bigger than the hero.

Mechanics: it has a huge magazine and fires 20 bullets per second while the trigger is held. The bullets fly fast but
stray randomly up to 6 degrees to either side of the aim. Each bullet does 0.5 damage and has no knockback. Reloading
it is slow.
""",
    ),
    weapon(
        "bow",
        "arrow",
        {
            "ammo": 1,
            "reload_time": 0.5,
            "damage": 2,
            "projectile_speed": "medium",
            "knockback": "small",
            "range": ROOM_WIDTH,
        },
        """
Replace the pistol with a "bow".

The bow is a simple curved wooden longbow with a leather grip, drawn toward the crosshair. It shoots "arrows" with
white feather fletching.

It holds 1 arrow at a time and takes half a second to nock the next one. Arrows fly at a medium speed, travel about
the width of the room before dropping, deal 2 damage and push monsters back a little.
""",
    ),
    weapon(
        "ice_staff",
        "ice_shard",
        {
            "size": "large",
            "projectiles_per_shot": 3,
            "spread": 15,
            "projectile_speed": "medium",
            "ammo": "medium",
            "reload_time": "medium",
            "knockback": "none",
        },
        """
Create an "ice staff" weapon to use in place of the pistol.

Appearance: a long white staff topped with a glowing blue crystal. It shoots "ice shards", thin pointed pale-blue
crystals. It is large, about the same size as the hero.

Each cast shoots 3 ice shards in a fan, 15 degrees apart. The shards fly at a medium speed and don't knock monsters
back. The staff holds a medium number of charges and takes a medium time to recharge.
""",
    ),
    weapon(
        "rubber_ball_gun",
        "rubber_ball",
        {"ricochet": 3, "damage": 1, "projectile_speed": "medium", "ammo": 8, "knockback": "large"},
        """
Add a "rubber ball gun" and give it to the hero instead of the pistol.

Appearance: a bright toy-like gun with a big round hopper on top full of colourful balls. It shoots "rubber balls",
small red bouncy balls.

The balls fly at a medium speed and bounce off walls and pillars up to 3 times before the next wall stops them. Each
ball does 1 damage and knocks monsters back a lot. It holds 8 balls.
""",
    ),
    weapon(
        "burst_rifle",
        "rifle_round",
        {
            "size": "large",
            "burst": {"count": 3, "gap": 0.08},
            "ammo": "high",
            "damage": 1,
            "projectile_speed": "fast",
            "reload_time": "medium",
        },
        """
Replace the pistol with a "burst rifle".

Appearance: a sleek black assault rifle with a short scope and a curved magazine. It fires "rifle rounds", small copper
bullets. It is large, about the same size as the hero.

Each pull of the trigger fires a burst of 3 rounds, 0.08 seconds apart. Rounds fly fast and do 1 damage each. The
magazine is large and reloading takes a medium amount of time.
""",
    ),
    weapon(
        "double_barrel_shotgun",
        "buckshot",
        {
            "ammo": 2,
            "projectiles_per_shot": 6,
            "spread": 6,
            "reload_time": "slow",
            "knockback": "large",
            "range": QUARTER_ROOM,
            "damage": 0.5,
        },
        """
Add a "double barrel shotgun" to the game, replacing the pistol.

Appearance: a sawed-off shotgun with two side-by-side steel barrels and a dark walnut stock. It fires "buckshot",
small grey pellets.

It holds 2 shells. Each shot sprays 6 pellets in a fan with 6 degrees between neighbouring pellets. Pellets do 0.5
damage each, push monsters back a lot and only travel about a quarter of the room. Reloading is slow.
""",
    ),
    weapon(
        "rocket_launcher",
        "rocket",
        {
            "size": "very_large",
            "ammo": 1,
            "reload_time": "slow",
            "projectile_speed": "medium",
            "area_of_effect": {"damage": 4},
            "damage": 2,
            "knockback": "large",
        },
        """
Give the hero a "rocket launcher" instead of the pistol.

Appearance: a long olive tube resting on the hero's shoulder, with a red warhead peeking out of the front. It fires
"rockets" with a little flame trail. It is very large, clearly longer than the hero is tall.

It holds 1 rocket and reloads slowly. Rockets fly at a medium speed. A direct hit does 2 damage and knocks the monster
back a lot, and the rocket explodes wherever it hits a monster or a wall, dealing 4 damage to all monsters close to the
explosion.
""",
    ),
    weapon(
        "blowgun",
        "poison_dart",
        {
            "damage": 0.5,
            "damage_over_time": {"damage": 0.5, "interval": 0.5, "duration": 4},
            "ammo": "low",
            "reload_time": "fast",
            "projectile_speed": "fast",
            "knockback": "none",
        },
        """
Create a "blowgun" weapon to replace the pistol.

Appearance: a long thin bamboo tube with leather wraps near the mouthpiece. It shoots "poison darts", tiny darts with
green feathered tails.

Darts fly fast and do 0.5 damage on hit, with no knockback. A hit monster is poisoned and takes another 0.5 damage
every half second for 4 seconds. It only holds a few darts but reloads quickly.
""",
    ),
    weapon(
        "laser_rifle",
        "laser_bolt",
        {
            "size": "large",
            "projectile_speed": "fast",
            "pierce": 3,
            "damage": 2,
            "time_between_shots": 0.5,
            "ammo": "medium",
            "ricochet": 1,
            "burst": {"count": 2, "gap": 0.1},
        },
        """
Replace the pistol with a "laser rifle".

Appearance: a futuristic white rifle with blue glowing stripes along the barrel. It fires "laser bolts", short bright
blue beams. It is large, about as long as the hero is tall.

Each trigger pull fires a burst of 2 laser bolts, 0.1 seconds apart, and the next pull can come half a second later.
Bolts fly fast, deal 2 damage, pass through monsters so one bolt can hit up to 3 of them, and bounce off one wall. It
holds a medium amount of charge.
""",
    ),
    weapon(
        "star_wand",
        "magic_star",
        {
            "size": "small",
            "projectiles_per_shot": 8,
            "spread": "ring",
            "damage": 1,
            "ammo": "low",
            "reload_time": "medium",
            "projectile_speed": "slow",
            "range": HALF_ROOM_RANGE,
            "ricochet": 1,
        },
        """
Make a "star wand" weapon that the hero uses instead of the pistol.

Appearance: a short pink wand with a golden star on its tip. It shoots "magic stars", small glittering yellow stars. It
is small, about the size of the old pistol.

Each wave of the wand shoots 8 stars out in a ring all around the hero. The stars travel slowly, bounce off one wall,
and fade after flying about half the room. Each star does 1 damage. The wand only has a few charges and takes a medium
time to recharge.
""",
    ),
    weapon(
        "slingshot",
        "pebble",
        {
            "size": "small",
            "damage": 1,
            "projectile_speed": "medium",
            "ammo": 5,
            "reload_time": "fast",
            "knockback": "small",
            "scatter": 3,
            "range": HALF_ROOM_RANGE,
            "ricochet": "none",
        },
        """
Swap the pistol for a "slingshot".

Appearance: a Y-shaped wooden slingshot with a red rubber band. It shoots "pebbles", small grey stones. It's a small
weapon, no bigger than the pistol.

Pebbles fly at a medium speed, go about half the room, do 1 damage and push monsters back a little. Shots aren't
perfectly accurate: each pebble can stray up to 3 degrees from the aim. Pebbles don't bounce: a wall stops them. It holds 5 pebbles
and reloads fast.
""",
    ),
    weapon(
        "hand_cannon",
        "cannonball",
        {
            "size": "medium",
            "damage": 5,
            "knockback": "large",
            "projectile_speed": "slow",
            "ammo": 2,
            "reload_time": 3,
            "pierce": 2,
            "area_of_effect": False,
        },
        """
Add a "hand cannon" and use it instead of the pistol.

Appearance: a short, fat bronze cannon with a wooden handle, like a pirate's. It fires "cannonballs", heavy round black
balls. It is medium-sized, a little longer than the pistol.

Cannonballs roll through the air slowly but hit hard: 5 damage and a big knockback. Cannonballs are solid and don't
explode. A cannonball can plough through one monster and hit a second. It holds 2 cannonballs and takes 3 seconds to reload.
""",
    ),
    weapon(
        "smg",
        "smg_bullet",
        {
            "size": "medium",
            "ammo": "high",
            "burst": {"count": 5, "gap": 0.06},
            "scatter": 4,
            "damage": 0.5,
            "reload_time": "fast",
            "projectile_speed": "fast",
        },
        """
Replace the pistol with an "smg" (submachine gun).

Appearance: a compact black submachine gun with a short barrel and a long magazine. It fires "smg bullets", small yellow
bullets. It is medium-sized: a bit bigger than the pistol, but shorter than the hero is tall.

Each trigger pull fires a burst of 5 bullets, 0.06 seconds apart. Bullets are fast but can stray up to 4 degrees from
the aim, and each does 0.5 damage. It has a big magazine and reloads quickly.
""",
    ),
    weapon(
        "firework_launcher",
        "firework",
        {
            "burst": {"count": 4, "gap": 0.15},
            "area_of_effect": {"damage": 1},
            "projectile_speed": "medium",
            "reload_time": "slow",
        },
        """
Create a "firework launcher" to replace the pistol.

Appearance: a cardboard tube painted with red and white stripes and gold stars. It fires "fireworks", small colourful
rockets with sparkling tails.

Each pull of the trigger launches 4 fireworks one after another, 0.15 seconds apart. They fly at a medium speed and
explode where they hit a monster or a wall, dealing 1 damage to every monster near the blast. Reloading is slow.
""",
    ),
    weapon(
        "water_pistol",
        "water_droplet",
        {
            "size": "medium",
            "damage": 0.5,
            "knockback": "large",
            "range": QUARTER_ROOM,
            "time_between_shots": 0.1,
            "ammo": "high",
            "projectile_speed": "medium",
            "scatter": 5,
        },
        """
Replace the regular pistol with a "water pistol".

Appearance: a translucent blue plastic water gun with an orange tank on top. It squirts "water droplets", small light
blue drops. It is medium-sized, a little longer than the pistol.

It fires 10 droplets per second while the trigger is held, and it holds lots of water. Droplets fly at a medium speed,
only reach about a quarter of the room and can stray up to 5 degrees either way. Each droplet does just 0.5 damage but
pushes monsters back a lot.
""",
    ),
    weapon(
        "throwing_knives",
        "knife",
        {
            "projectiles_per_shot": 3,
            "spread": 10,
            "damage": 1,
            "projectile_speed": "fast",
            "ammo": "medium",
            "pierce": "none",
        },
        """
Give the hero "throwing knives" instead of the pistol.

Appearance: three silver knives held fanned out in the hero's hand. Each throw sends "knives", small silver blades.

Each throw sends 3 knives in a fan, 10 degrees apart. Knives fly fast and do 1 damage each, and a knife stops at the
first monster it hits. The hero carries a medium-sized bundle of knives before needing to gather more.
""",
    ),
    weapon(
        "lightning_staff",
        "lightning_bolt",
        {
            "pierce": 4,
            "damage": 1.5,
            "projectile_speed": "fast",
            "ricochet": 2,
            "reload_time": "medium",
            "damage_over_time": {"damage": 0.5, "interval": 0.5, "duration": 1.5},
        },
        """
Create a "lightning staff" weapon that replaces the pistol.

Appearance: a dark iron staff with a crackling yellow orb at its tip. It shoots "lightning bolts", jagged yellow
sparks.

Lightning bolts fly fast, deal 1.5 damage and can pass through up to 4 monsters, and they bounce off walls twice.
A monster that gets hit is shocked and takes 0.5 more damage every half second for 1.5 seconds. Recharging takes a
medium amount of time.
""",
    ),
    weapon(
        "plasma_cannon",
        "plasma_ball",
        {
            "size": "large",
            "area_of_effect": {"damage": 2},
            "damage": 3,
            "time_between_shots": 1,
            "ammo": "low",
            "projectile_speed": "slow",
            "knockback": "small",
            "damage_over_time": False,
        },
        """
Add a "plasma cannon" weapon in place of the pistol.

Appearance: a bulky sci-fi cannon with a glowing green coil wrapped around the barrel. It fires "plasma balls", glowing
green spheres. It is large, about the same size as the hero.

Plasma balls are slow, deal 3 damage on a direct hit with a little knockback, and burst when they hit a monster or a
wall, dealing 2 damage to all monsters close by. The plasma doesn't keep burning anything it hits. It can fire once a second and only holds a few shots.
""",
    ),
    weapon(
        "venom_spitter",
        "venom_glob",
        {
            "projectiles_per_shot": 2,
            "spread": 8,
            "damage_over_time": {"damage": 1, "interval": 1, "duration": 5},
            "area_of_effect": {"damage": 1},
            "ammo": "medium",
            "reload_time": "medium",
        },
        """
Replace the pistol with a "venom spitter".

Appearance: a weird organic gun made of green scales with a fanged snake head as the muzzle. It shoots "venom globs",
dripping purple blobs.

Each shot spits 2 venom globs in a fan, 8 degrees apart. When a glob hits a monster or a wall it splashes, dealing
1 damage to every monster nearby. A monster hit directly is poisoned and takes 1 damage every second for 5 seconds. It
holds a medium number of shots and reloads in a medium amount of time.
""",
    ),
    weapon(
        "revolver",
        "revolver_bullet",
        {
            "size": "medium",
            "ammo": 6,
            "reload_time": "slow",
            "damage": 2,
            "knockback": "small",
            "time_between_shots": 0.4,
            "range": ROOM_WIDTH,
            "burst": False,
        },
        """
Replace the pistol with a "revolver".

Appearance: a classic six-shooter revolver with a long silver barrel and a brown wooden grip. It fires "revolver
bullets", small brass bullets. It's a medium-sized weapon, somewhat shorter than the hero.

It holds 6 bullets and is slow to reload. Each pull of the trigger fires one bullet, and it can fire every 0.4
seconds. Each bullet does 2 damage, pushes monsters
back a little and travels about the width of the room.
""",
    ),
    weapon(
        "bubble_gun",
        "bubble",
        {
            "size": "medium",
            "projectile_speed": "slow",
            "projectiles_per_shot": 2,
            "spread": 12,
            "scatter": 10,
            "damage": 0.5,
            "ricochet": 2,
            "knockback": "none",
            "range": HALF_ROOM_RANGE,
        },
        """
Give the hero a "bubble gun" instead of the pistol.

Appearance: a chunky pastel-blue toy gun with a round bubble-solution tank. It blows "bubbles", round shiny see-through
bubbles with a rainbow sheen. It's a medium-sized weapon, somewhat shorter than the hero.

Each shot blows 2 bubbles in a fan, 12 degrees apart, and the whole shot wobbles randomly up to 10 degrees off the aim.
Bubbles float slowly, bounce off walls twice, pop after about half the room, and do 0.5 damage with no knockback.
""",
    ),
    weapon(
        "snowball_launcher",
        "snowball",
        {
            "damage": 1,
            "area_of_effect": {"damage": 1},
            "knockback": "small",
            "ammo": "medium",
            "reload_time": "fast",
        },
        """
Create a "snowball launcher" to replace the pistol.

Appearance: a wooden contraption with a little catapult arm and a bucket of snow. It launches "snowballs", round white
snowballs.

Each snowball does 1 damage and pushes the monster back a little. When it hits a monster or a wall it bursts into
powder, dealing 1 damage to every monster nearby. It holds a medium number of snowballs and reloads quickly.
""",
    ),
    weapon(
        "repeating_crossbow",
        "repeater_bolt",
        {
            "burst": {"count": 2, "gap": 0.1},
            "pierce": 2,
            "damage": 1.5,
            "ammo": "high",
            "reload_time": "medium",
            "projectile_speed": "fast",
        },
        """
Replace the pistol with a "repeating crossbow".

Appearance: a compact crossbow with a wooden box magazine on top that feeds the bolts. It fires "repeater bolts",
short wooden bolts with red fletching.

Each trigger pull fires 2 bolts, 0.1 seconds apart. Bolts are fast, do 1.5 damage and can go through one monster to hit
a second. The magazine holds a lot of bolts and reloading takes a medium amount of time.
""",
    ),
    weapon(
        "ricochet_rifle",
        "ricochet_round",
        {
            "ricochet": 4,
            "damage": 1,
            "projectile_speed": "fast",
            "ammo": "medium",
            "time_between_shots": 0.3,
            "knockback": "none",
        },
        """
Add a "ricochet rifle" and give it to the hero instead of the pistol.

Appearance: a long brass rifle with an angled, mirrored muzzle. It fires "ricochet rounds", shiny silver slugs.

Rounds fly fast and bounce off walls and pillars up to 4 times. Each does 1 damage with no knockback. It can fire every
0.3 seconds and holds a medium number of rounds.
""",
    ),
    weapon(
        "dragon_breath_shotgun",
        "ember",
        {
            "projectiles_per_shot": 5,
            "spread": 8,
            "damage_over_time": {"damage": 0.5, "interval": 0.5, "duration": 2},
            "range": QUARTER_ROOM,
            "ammo": "low",
            "reload_time": "slow",
        },
        """
Replace the pistol with a "dragon breath shotgun".

Appearance: a pump shotgun with a dragon's head carved around the muzzle and red flame decals. It fires "embers",
small glowing orange sparks.

Each shot fires 5 embers in a fan with 8 degrees between them. Embers only reach about a quarter of the room. A monster
hit by an ember burns, taking 0.5 damage every half second for 2 seconds. It holds only a few shells and reloads
slowly.
""",
    ),
    weapon(
        "railgun",
        "rail_slug",
        {
            "size": "very_large",
            "pierce": 5,
            "damage": 4,
            "projectile_speed": "fast",
            "time_between_shots": 1.5,
            "ammo": "low",
            "reload_time": "slow",
            "knockback": "large",
        },
        """
Give the hero a "railgun" in place of the pistol.

Appearance: a long dark-grey rifle with two parallel metal rails along the barrel and a blue energy glow. It fires "rail
slugs", thin glowing blue slugs. It's a very large weapon, noticeably bigger than the hero.

Rail slugs are very fast, do 4 damage, knock monsters back hard and punch through up to 5 monsters. It can fire once
every 1.5 seconds, only holds a few slugs and reloads slowly.
""",
    ),
    weapon(
        "spirit_bow",
        "spirit_arrow",
        {
            "burst": {"count": 3, "gap": 0.2},
            "damage": 1,
            "damage_over_time": {"damage": 0.5, "interval": 1, "duration": 3},
            "projectile_speed": "medium",
        },
        """
Create a "spirit bow" weapon to replace the pistol.

Appearance: a pale, ghostly bow that glows teal, with wisps of light trailing off its tips. It shoots "spirit arrows",
see-through teal arrows.

Each pull of the string fires 3 spirit arrows one after another, 0.2 seconds apart. Arrows fly at a medium speed and do
1 damage. A monster that is hit is haunted and takes 0.5 damage every second for 3 seconds.
""",
    ),
    weapon(
        "longbow",
        "long_arrow",
        {
            "size": "very_large",
            "ammo": 1,
            "reload_time": 0.8,
            "projectiles_per_shot": 1,
            "damage": 3,
            "projectile_speed": "fast",
            "range": ROOM_WIDTH,
            "knockback": "small",
            "pierce": 2,
        },
        """
Replace the pistol with a "longbow".

Appearance: a tall yew longbow with a leather grip, held upright. It shoots "long arrows": long thin arrows with white
fletching. It is very large, well over the hero's height from end to end.

Mechanics: it holds 1 arrow and takes 0.8 seconds to draw the next. Each shot looses a single arrow that flies fast and
far, about the width of the room. An arrow does 3 damage, pushes monsters back a little and can pass through the first
monster to hit a second one.
""",
    ),
    weapon(
        "shortbow",
        "short_arrow",
        {
            "size": "medium",
            "ammo": "low",
            "reload_time": "fast",
            "time_between_shots": 0.3,
            "damage": 1,
            "projectile_speed": "medium",
            "range": HALF_ROOM_RANGE,
            "scatter": 2,
        },
        """
Give the hero a "shortbow" instead of the pistol.

The shortbow is a small curved wooden bow. It fires "short arrows", stubby arrows with brown feathers. It is
medium-sized: a bit bigger than the pistol, but shorter than the hero is tall.

It holds only a few arrows and reloads quickly. Holding the trigger fires an arrow every 0.3 seconds. Arrows fly at
medium speed, reach about half the room, do 1 damage and stray at random up to 2 degrees to either side of the aim.
""",
    ),
    weapon(
        "compound_bow",
        "carbon_arrow",
        {
            "ammo": 2,
            "reload_time": "medium",
            "projectiles_per_shot": 1,
            "spread": "aimed",
            "damage": 2.5,
            "projectile_speed": "fast",
            "knockback": "none",
            "pierce": "none",
        },
        """
Add a "compound bow" weapon and use it instead of the pistol.

Appearance: a black compound bow with pulley wheels at each tip and a sight. It fires "carbon arrows": thin black arrows
with red vanes.

Mechanics: it holds 2 arrows and takes a medium time to reload. It fires one arrow straight at the crosshair. Arrows fly
fast and do 2.5 damage, don't push monsters back, and stop at the first monster they hit.
""",
    ),
    weapon(
        "heavy_crossbow",
        "heavy_bolt",
        {
            "ammo": 1,
            "reload_time": "slow",
            "damage": 5,
            "projectile_speed": "fast",
            "knockback": "large",
            "pierce": 3,
            "range": ROOM_WIDTH,
        },
        """
Replace the pistol with a "heavy crossbow".

Look: a big steel-limbed crossbow with a crank on the stock. It fires "heavy bolts", thick iron-tipped bolts.

It holds 1 bolt and is slow to reload. Bolts fly fast, travel about the width of the room and do 5 damage. Each bolt
knocks monsters back a lot and can punch through up to 3 monsters.
""",
    ),
    weapon(
        "hand_crossbow",
        "hand_bolt",
        {
            "size": "small",
            "ammo": 3,
            "reload_time": "fast",
            "time_between_shots": 0.5,
            "damage": 1.5,
            "projectile_speed": "medium",
            "knockback": "small",
            "burst": False,
        },
        """
Give the hero a "hand crossbow" in place of the pistol.

Appearance: a small one-handed crossbow with a dark wood stock and brass fittings. It shoots "hand bolts", short black
bolts. It's a small weapon, no bigger than the pistol.

It holds 3 bolts and reloads fast. One pull of the trigger fires a single bolt, never a burst, and held down it fires
one every 0.5 seconds. Bolts fly at medium speed, do 1.5 damage and push monsters back a little.
""",
    ),
    weapon(
        "musket",
        "musket_ball",
        {
            "size": "very_large",
            "ammo": 1,
            "reload_time": "slow",
            "damage": 4,
            "projectile_speed": "fast",
            "scatter": 4,
            "knockback": "large",
        },
        """
Swap the pistol for a "musket".

Appearance: a long flintlock musket with a wooden stock and a brass trigger guard. It fires "musket balls", small round
lead balls. It is very large, clearly longer than the hero is tall.

It holds a single shot and is slow to reload. The musket ball flies fast but the old barrel is inaccurate: each shot
strays at random up to 4 degrees either side of the aim. A ball does 4 damage and knocks monsters back a lot.
""",
    ),
    weapon(
        "blunderbuss",
        "scrap_shot",
        {
            "ammo": 1,
            "reload_time": "slow",
            "projectiles_per_shot": 7,
            "spread": 8,
            "scatter": 3,
            "range": QUARTER_ROOM,
            "damage": 0.5,
            "knockback": "large",
        },
        """
Replace the pistol with a "blunderbuss".

Look: a short gun with a wide flared brass muzzle and a scuffed wooden stock. It blasts "scrap shot": small jagged bits
of grey metal.

It holds 1 shot and is slow to reload. Each shot sprays 7 pieces of scrap shot in a fan, 8 degrees apart, and each piece
also strays at random up to 3 degrees. The scrap only reaches about a quarter of the room. Each piece does 0.5 damage
and knocks monsters back a lot.
""",
    ),
    weapon(
        "sniper_rifle",
        "sniper_round",
        {
            "size": "very_large",
            "ammo": "low",
            "reload_time": "slow",
            "time_between_shots": 1.2,
            "projectiles_per_shot": 1,
            "spread": "aimed",
            "damage": 5,
            "projectile_speed": "fast",
            "range": ROOM_WIDTH,
            "pierce": 2,
        },
        """
Give the hero a "sniper rifle" instead of the pistol.

The sniper rifle is a long matte-black rifle with a big scope and a bipod. It fires "sniper rounds", long brass bullets.
It is very large, clearly longer than the hero is tall.

It has a small magazine and reloads slowly, and after each shot it takes 1.2 seconds before it can fire again. Each
shot fires one round straight at the crosshair. Rounds are fast, travel about the width of the room, do 5 damage and
can go through one monster to hit a second.
""",
    ),
    weapon(
        "assault_rifle",
        "assault_round",
        {
            "size": "large",
            "ammo": "high",
            "reload_time": "medium",
            "time_between_shots": 0.1,
            "damage": 0.75,
            "scatter": 3,
            "projectile_speed": "fast",
            "knockback": "none",
        },
        """
Add an "assault rifle" and make it the hero's weapon instead of the pistol.

Appearance: a dark grey assault rifle with a curved magazine and a short barrel. It fires "assault rounds", small yellow
bullets. It's a large weapon, roughly the hero's height from end to end.

Mechanics: a big magazine with a medium reload. Holding the trigger fires 10 rounds per second. Each round flies fast,
strays up to 3 degrees either side of the aim, does 0.75 damage and doesn't push monsters back.
""",
    ),
    weapon(
        "hunting_rifle",
        "hunting_round",
        {
            "size": "large",
            "ammo": 5,
            "reload_time": "medium",
            "time_between_shots": 0.8,
            "damage": 3,
            "projectile_speed": "fast",
            "knockback": "small",
            "ricochet": "none",
        },
        """
Replace the pistol with a "hunting rifle".

Look: a bolt-action rifle with a polished walnut stock. It fires "hunting rounds", copper-tipped bullets. It's a large
weapon, roughly the hero's height from end to end.

It holds 5 rounds and takes a medium time to reload. It can fire once every 0.8 seconds. Rounds fly fast, do 3 damage,
push monsters back a little and stop dead at walls without bouncing.
""",
    ),
    weapon(
        "pump_shotgun",
        "birdshot",
        {
            "size": "large",
            "ammo": "medium",
            "reload_time": "slow",
            "time_between_shots": 0.7,
            "projectiles_per_shot": 5,
            "spread": 10,
            "damage": 0.75,
            "range": QUARTER_ROOM,
        },
        """
Give the hero a "pump shotgun" in place of the pistol.

Appearance: a black pump-action shotgun with a wooden pump grip. It fires "birdshot": tiny grey pellets. It is large,
about as long as the hero is tall.

It holds a medium number of shells and reloads slowly. After each shot it has to pump for 0.7 seconds. Every shot fires
5 pellets in a fan, 10 degrees apart. Pellets do 0.75 damage each and only reach about a quarter of the room.
""",
    ),
    weapon(
        "derringer",
        "derringer_bullet",
        {
            "size": "small",
            "ammo": 2,
            "reload_time": "fast",
            "damage": 2,
            "projectile_speed": "medium",
            "range": HALF_ROOM_RANGE,
            "knockback": "small",
        },
        """
Swap the pistol for a "derringer".

Appearance: a tiny two-barrel pocket pistol with a pearl grip. It fires "derringer bullets", small silver bullets. It is
small, about the size of the old pistol.

It holds 2 shots and reloads quickly. Bullets fly at medium speed and only reach about half the room. Each does 2 damage
and pushes monsters back a little.
""",
    ),
    weapon(
        "flare_gun",
        "flare",
        {
            "size": "medium",
            "ammo": 1,
            "reload_time": "medium",
            "projectile_speed": "slow",
            "damage": 1,
            "damage_over_time": {"damage": 0.5, "interval": 0.5, "duration": 3},
            "area_of_effect": False,
        },
        """
Replace the pistol with a "flare gun".

Look: a chunky orange flare pistol with a wide barrel. It fires "flares": bright red sparking balls. It is medium-sized:
a bit bigger than the pistol, but shorter than the hero is tall.

It holds 1 flare and takes a medium time to reload. Flares fly slowly and do 1 damage. They don't explode, but a monster
hit by one catches fire and takes 0.5 damage every 0.5 seconds for 3 seconds.
""",
    ),
    weapon(
        "harpoon_gun",
        "harpoon",
        {
            "size": "very_large",
            "ammo": 1,
            "reload_time": "slow",
            "damage": 3,
            "projectile_speed": "medium",
            "pierce": 3,
            "knockback": "none",
            "range": HALF_ROOM_RANGE,
        },
        """
Give the hero a "harpoon gun" instead of the pistol.

Appearance: a blue-grey underwater harpoon gun with a long barrel and a coiled rope. It shoots "harpoons", barbed steel
spears. It is very large, clearly longer than the hero is tall.

It holds 1 harpoon and is slow to reload. Harpoons fly at medium speed, reach about half the room and do 3 damage. A
harpoon skewers through up to 3 monsters but doesn't push them back.
""",
    ),
    weapon(
        "nail_gun",
        "nail",
        {
            "size": "medium",
            "ammo": "high",
            "reload_time": "medium",
            "time_between_shots": 0.08,
            "scatter": 5,
            "damage": 0.5,
            "projectile_speed": "fast",
            "range": QUARTER_ROOM,
        },
        """
Add a "nail gun" as the hero's weapon, replacing the pistol.

Appearance: a yellow and black power-tool nail gun with a coiled air hose. It fires "nails": small silver nails. It's a
medium-sized weapon, somewhat shorter than the hero.

It holds a lot of nails and takes a medium time to reload. Holding the trigger fires a nail every 0.08 seconds. The
nails fly fast but only reach about a quarter of the room, stray up to 5 degrees either side of the aim, and do 0.5
damage each.
""",
    ),
    weapon(
        "staple_gun",
        "staple",
        {
            "size": "small",
            "ammo": "high",
            "reload_time": "fast",
            "time_between_shots": 0.15,
            "spread": "aimed",
            "damage": 0.25,
            "projectile_speed": "medium",
            "knockback": "none",
        },
        """
Replace the pistol with a "staple gun".

Look: a grey office staple gun. It shoots "staples": tiny bent silver staples. It is small, well under half the hero's
height.

It holds a lot of staples and reloads quickly. It fires one staple straight at the crosshair, and holding the trigger
fires one every 0.15 seconds. Staples fly at medium speed, do 0.25 damage and don't push monsters back.
""",
    ),
    weapon(
        "dart_gun",
        "foam_dart",
        {
            "ammo": "medium",
            "reload_time": "fast",
            "time_between_shots": 0.25,
            "damage": 0.5,
            "projectile_speed": "slow",
            "knockback": "small",
            "ricochet": 1,
        },
        """
Give the hero a "dart gun" in place of the pistol.

Appearance: a bright orange and blue toy blaster. It fires "foam darts": soft blue darts with orange tips.

It holds a medium number of darts and reloads fast, firing one every 0.25 seconds while held. Darts fly slowly, do 0.5
damage, push monsters back a little and bounce off a wall once before stopping at the next.
""",
    ),
    weapon(
        "paintball_gun",
        "paintball",
        {
            "size": "medium",
            "ammo": "high",
            "time_between_shots": 0.2,
            "damage": 0.5,
            "area_of_effect": {"damage": 0.5},
            "projectile_speed": "medium",
            "knockback": "none",
        },
        """
Swap the hero's pistol for a "paintball gun".

Appearance: a neon green paintball marker with a round hopper on top. It fires "paintballs", small bright pink balls. It
is medium-sized: a bit bigger than the pistol, but shorter than the hero is tall.

It holds a lot of paintballs and fires one every 0.2 seconds while held. They fly at medium speed and do 0.5 damage
without pushing monsters back. Wherever a paintball hits a monster or a wall it splatters, dealing 0.5 damage to every
monster nearby.
""",
    ),
    weapon(
        "potato_cannon",
        "potato",
        {
            "ammo": 1,
            "reload_time": "slow",
            "damage": 3,
            "projectile_speed": "slow",
            "knockback": "large",
            "range": HALF_ROOM_RANGE,
            "ricochet": "none",
        },
        """
Replace the pistol with a "potato cannon".

Look: a long white plastic pipe with a fat combustion chamber and a red igniter button. It fires "potatoes", lumpy brown
potatoes.

It holds 1 potato and is slow to reload. Potatoes fly slowly, reach about half the room, do 3 damage and knock monsters
back a lot. A potato that hits a wall stops there; it doesn't bounce.
""",
    ),
    weapon(
        "pea_shooter",
        "pea",
        {
            "size": "small",
            "ammo": "high",
            "reload_time": "fast",
            "time_between_shots": 0.12,
            "damage": 0.25,
            "projectile_speed": "medium",
            "knockback": "none",
            "scatter": 2,
        },
        """
Give the hero a "pea shooter" instead of the pistol.

Appearance: a thin green tube with a leaf-shaped grip. It fires "peas", tiny green balls. It is small, well under half
the hero's height.

It holds a lot of peas and reloads fast. Holding the trigger fires a pea every 0.12 seconds. Peas fly at medium speed,
stray at most 2 degrees either side of the aim, do 0.25 damage and don't push monsters back.
""",
    ),
    weapon(
        "boomerang_launcher",
        "boomerang",
        {
            "ammo": 1,
            "reload_time": "fast",
            "damage": 1,
            "projectile_speed": "medium",
            "ricochet": 3,
            "pierce": 2,
        },
        """
Add a "boomerang launcher" and give it to the hero instead of the pistol.

Appearance: a wooden spring-loaded launcher with a curved rest on top. It throws "boomerangs", spinning painted wooden
boomerangs.

It holds 1 boomerang and reloads fast. Boomerangs fly at medium speed, do 1 damage, can hit 2 monsters and bounce off
walls 3 times before the next wall stops them.
""",
    ),
    weapon(
        "throwing_stars",
        "throwing_star",
        {
            "projectiles_per_shot": 3,
            "spread": 8,
            "damage": 1,
            "projectile_speed": "fast",
            "ammo": "medium",
            "reload_time": "fast",
            "ricochet": 1,
        },
        """
Replace the pistol with "throwing stars".

Look: a stack of steel ninja stars held in the hand. Each throw sends out "throwing stars", spinning four-pointed silver
stars.

Each throw sends 3 stars in a fan, 8 degrees apart. Stars fly fast, do 1 damage and bounce off a wall once. The hero
carries a medium number of throws and picks up more quickly.
""",
    ),
    weapon(
        "spear_thrower",
        "spear",
        {
            "ammo": 1,
            "reload_time": "medium",
            "damage": 4,
            "pierce": 2,
            "projectile_speed": "medium",
            "knockback": "large",
            "range": HALF_ROOM_RANGE,
        },
        """
Give the hero a "spear thrower" in place of the pistol.

Appearance: a carved wooden atlatl with a hooked end. It launches "spears": long wooden spears with flint heads.

It holds 1 spear and takes a medium time to ready the next. Spears fly at medium speed and reach about half the room.
Each does 4 damage, knocks monsters back a lot and can go through one monster into a second.
""",
    ),
    weapon(
        "fireball_staff",
        "fireball",
        {
            "size": "large",
            "ammo": "medium",
            "reload_time": "medium",
            "damage": 1,
            "area_of_effect": {"damage": 2},
            "damage_over_time": {"damage": 0.5, "interval": 1, "duration": 2},
            "projectile_speed": "slow",
        },
        """
Replace the pistol with a "fireball staff".

Look: a red wooden staff topped with a burning orange gem. It casts "fireballs", round balls of orange flame. It is
large, about as long as the hero is tall.

It has a medium number of charges and recharges in a medium time. Fireballs fly slowly and do 1 damage. Where a
fireball hits a monster or a wall it explodes, dealing 2 damage to every monster nearby, and a monster the fireball hits
burns for 0.5 damage every second for 2 seconds.
""",
    ),
    weapon(
        "frost_wand",
        "frost_bolt",
        {
            "size": "medium",
            "ammo": "high",
            "time_between_shots": 0.35,
            "damage": 1,
            "projectile_speed": "medium",
            "knockback": "none",
            "burst": False,
            "scatter": 2,
        },
        """
Give the hero a "frost wand" instead of the pistol.

Appearance: a slim white wand capped with a blue ice crystal. It fires "frost bolts", small pale blue bolts of ice. It
is medium-sized, a little longer than the pistol.

It holds a lot of charges. One pull fires one bolt, no burst, and held down it fires every 0.35 seconds. Bolts fly at
medium speed, wobble up to 2 degrees either side of the aim, do 1 damage and don't push monsters back.
""",
    ),
    weapon(
        "poison_staff",
        "poison_orb",
        {
            "damage": 0.5,
            "damage_over_time": {"damage": 1, "interval": 1, "duration": 4},
            "projectile_speed": "slow",
            "ammo": "medium",
            "reload_time": "medium",
            "area_of_effect": False,
            "range": HALF_ROOM_RANGE,
        },
        """
Swap the pistol for a "poison staff".

Look: a gnarled dark wood staff with a bubbling green bulb on top. It fires "poison orbs", small green glowing balls.

It has a medium number of charges and a medium recharge. Orbs drift slowly, reach about half the room and do 0.5 damage
on hit. They don't explode; instead the monster they hit is poisoned and takes 1 damage every second for 4 seconds.
""",
    ),
    weapon(
        "arcane_staff",
        "arcane_missile",
        {
            "burst": {"count": 3, "gap": 0.1},
            "damage": 1,
            "projectile_speed": "fast",
            "ammo": "medium",
            "reload_time": "medium",
            "scatter": 6,
        },
        """
Replace the pistol with an "arcane staff".

Appearance: a tall silver staff with a floating violet rune at its tip. It shoots "arcane missiles", small purple
streaks of light.

Each pull of the trigger fires a burst of 3 missiles, 0.1 seconds apart. Missiles fly fast, do 1 damage and stray up to
6 degrees either side of the aim. It holds a medium number of bursts and takes a medium time to recharge.
""",
    ),
    weapon(
        "holy_wand",
        "light_orb",
        {
            "projectiles_per_shot": 6,
            "spread": "ring",
            "damage": 1,
            "projectile_speed": "medium",
            "ammo": "low",
            "reload_time": "medium",
            "range": QUARTER_ROOM,
        },
        """
Give the hero a "holy wand" in place of the pistol.

Look: a short golden wand with a white star at the end. It releases "light orbs", glowing white-gold balls.

Each shot releases 6 light orbs in a ring all around the hero. Orbs fly at medium speed, reach about a quarter of the
room and do 1 damage. It holds only a few shots and recharges in a medium time.
""",
    ),
    weapon(
        "bone_staff",
        "bone_shard",
        {
            "projectiles_per_shot": 3,
            "spread": 20,
            "damage": 1,
            "pierce": 2,
            "projectile_speed": "medium",
            "ammo": "medium",
        },
        """
Replace the pistol with a "bone staff".

Appearance: a staff made of stacked vertebrae with a horned skull on top. It fires "bone shards", jagged white bone
splinters.

Each shot fires 3 bone shards in a wide fan, 20 degrees apart. Shards fly at medium speed, do 1 damage and can pass
through the first monster to hit a second. It holds a medium number of shots.
""",
    ),
    weapon(
        "storm_staff",
        "storm_spark",
        {
            "ricochet": 3,
            "damage": 1,
            "projectile_speed": "fast",
            "time_between_shots": 0.4,
            "ammo": "medium",
            "reload_time": "medium",
            "pierce": "none",
        },
        """
Give the hero a "storm staff" instead of the pistol.

Look: a dark iron staff wrapped in copper wire with a crackling blue orb on top. It fires "storm sparks", little
zig-zag bolts of blue electricity.

It fires a spark every 0.4 seconds while held. Sparks fly fast, do 1 damage and stop at the first monster they hit, but
they bounce off walls 3 times. It has a medium number of charges and a medium recharge.
""",
    ),
    weapon(
        "meteor_staff",
        "meteor",
        {
            "ammo": 1,
            "reload_time": "slow",
            "damage": 3,
            "area_of_effect": {"damage": 3},
            "projectile_speed": "slow",
            "knockback": "large",
            "damage_over_time": {"damage": 0.5, "interval": 0.5, "duration": 2},
        },
        """
Replace the pistol with a "meteor staff".

Appearance: a heavy black stone staff with a molten red rock floating above it. It hurls "meteors", fiery brown rocks.

It holds 1 meteor and is slow to recharge. Meteors fly slowly, do 3 damage and knock monsters back a lot. Where a meteor
hits a monster or a wall it explodes for 3 damage to every monster nearby, and the monster it hit burns for 0.5 damage
every 0.5 seconds for 2 seconds.
""",
    ),
    weapon(
        "spark_wand",
        "spark",
        {
            "size": "small",
            "ammo": "high",
            "time_between_shots": 0.1,
            "damage": 0.25,
            "scatter": 10,
            "range": QUARTER_ROOM,
            "projectile_speed": "fast",
            "knockback": "none",
        },
        """
Give the hero a "spark wand" in place of the pistol.

Look: a short copper wand with a frayed tip that fizzes. It sprays "sparks", tiny yellow-white flecks. It is small,
about the size of the old pistol.

It holds a lot of charges and fires a spark every 0.1 seconds while held. Sparks fly fast but sputter out after about a
quarter of the room. They stray wildly, up to 10 degrees either side of the aim, do 0.25 damage and don't push monsters
back.
""",
    ),
    weapon(
        "acid_gun",
        "acid_blob",
        {
            "damage": 0.5,
            "damage_over_time": {"damage": 0.5, "interval": 0.5, "duration": 3},
            "area_of_effect": {"damage": 1},
            "projectile_speed": "slow",
            "ammo": "medium",
            "reload_time": "medium",
            "range": HALF_ROOM_RANGE,
        },
        """
Replace the pistol with an "acid gun".

Appearance: a glass-tanked sprayer full of bubbling lime-green acid. It fires "acid blobs", green dripping globs.

It holds a medium amount of acid and takes a medium time to reload. Blobs fly slowly, reach about half the room and do
0.5 damage. Where a blob hits a monster or a wall it splashes for 1 damage on every monster nearby, and the monster it
hit keeps burning for 0.5 damage every 0.5 seconds for 3 seconds.
""",
    ),
    weapon(
        "goo_launcher",
        "goo_ball",
        {
            "projectile_speed": "slow",
            "damage": 1,
            "knockback": "none",
            "ricochet": 2,
            "ammo": "low",
            "reload_time": "medium",
            "area_of_effect": False,
        },
        """
Give the hero a "goo launcher" instead of the pistol.

Look: a fat purple launcher with a squishy tank on top. It fires "goo balls", wobbly purple blobs.

It holds only a few shots and reloads in a medium time. Goo balls fly slowly, do 1 damage, don't push monsters back and
don't explode. They bounce off walls twice before the next wall stops them.
""",
    ),
    weapon(
        "freeze_ray",
        "freeze_pulse",
        {
            "ammo": "high",
            "time_between_shots": 0.05,
            "damage": 0.25,
            "range": QUARTER_ROOM,
            "projectile_speed": "medium",
            "scatter": 3,
            "knockback": "none",
            "reload_time": "slow",
        },
        """
Replace the pistol with a "freeze ray".

Appearance: a retro silver ray gun with a dish emitter and blue coils. It fires "freeze pulses", tiny pale blue rings.

It holds a large charge, slow to refill. Held down, it fires 20 pulses a second. Pulses fly at medium speed, only reach
about a quarter of the room, stray up to 3 degrees, do 0.25 damage and don't push monsters back.
""",
    ),
    weapon(
        "laser_pistol",
        "red_laser",
        {
            "size": "small",
            "ammo": 8,
            "reload_time": "fast",
            "time_between_shots": 0.25,
            "projectiles_per_shot": 1,
            "spread": "aimed",
            "damage": 1,
            "projectile_speed": "fast",
            "knockback": "none",
        },
        """
Swap the pistol for a "laser pistol".

Look: a sleek white sci-fi pistol with a red glowing barrel. It fires "red lasers", short red beams. It's a small
weapon, no bigger than the pistol.

It holds 8 shots and reloads fast, firing every 0.25 seconds while held. Each shot fires one laser straight at the
crosshair. Lasers fly fast, do 1 damage and don't push monsters back.
""",
    ),
    weapon(
        "pulse_rifle",
        "pulse_bolt",
        {
            "burst": {"count": 4, "gap": 0.05},
            "damage": 0.75,
            "projectile_speed": "fast",
            "ammo": "high",
            "reload_time": "medium",
            "range": ROOM_WIDTH,
        },
        """
Give the hero a "pulse rifle" instead of the pistol.

Appearance: a bulky grey sci-fi rifle with a glowing cyan stripe. It fires "pulse bolts", short cyan bolts of energy.

Each trigger pull fires a burst of 4 bolts, 0.05 seconds apart. Bolts fly fast, travel about the width of the room and
do 0.75 damage. It holds a lot of shots and takes a medium time to reload.
""",
    ),
    weapon(
        "ion_cannon",
        "ion_orb",
        {
            "ammo": "low",
            "reload_time": "slow",
            "damage": 3,
            "area_of_effect": {"damage": 2},
            "projectile_speed": "slow",
            "pierce": 2,
            "knockback": "small",
        },
        """
Replace the pistol with an "ion cannon".

Look: a heavy shoulder cannon with glowing blue rings around the barrel. It fires "ion orbs", crackling blue spheres.

It holds a few shots and is slow to reload. Orbs fly slowly, do 3 damage, push monsters back a little and can pass
through one monster into a second. Wherever an orb hits a monster or a wall it bursts, dealing 2 damage to every
monster nearby.
""",
    ),
    weapon(
        "photon_blaster",
        "photon",
        {
            "projectiles_per_shot": 2,
            "spread": 5,
            "damage": 1,
            "projectile_speed": "fast",
            "ammo": "medium",
            "reload_time": "fast",
            "time_between_shots": 0.3,
        },
        """
Give the hero a "photon blaster" in place of the pistol.

Appearance: a twin-barrelled chrome blaster with yellow lights. It fires "photons", small glowing yellow dots.

Each shot fires 2 photons side by side, 5 degrees apart. Photons fly fast and do 1 damage. It fires every 0.3 seconds
while held, holds a medium number of shots and reloads fast.
""",
    ),
    weapon(
        "gauss_rifle",
        "gauss_slug",
        {
            "pierce": 4,
            "damage": 3,
            "projectile_speed": "fast",
            "ammo": "low",
            "reload_time": "slow",
            "knockback": "large",
            "ricochet": "none",
            "time_between_shots": 1,
        },
        """
Replace the pistol with a "gauss rifle".

Look: a long rifle wrapped in copper coils along its barrel. It fires "gauss slugs", small dark metal slugs.

It holds only a few slugs and is slow to reload, and it needs 1 second between shots. Slugs fly fast, do 3 damage, knock
monsters back a lot and can go through up to 4 monsters. They stop at walls without bouncing.
""",
    ),
    weapon(
        "tesla_gun",
        "tesla_arc",
        {
            "ricochet": 2,
            "pierce": 2,
            "damage": 1,
            "damage_over_time": False,
            "projectile_speed": "fast",
            "ammo": "medium",
            "range": HALF_ROOM_RANGE,
        },
        """
Give the hero a "tesla gun" instead of the pistol.

Appearance: a brass gun with a tall coil on top that crackles with purple lightning. It fires "tesla arcs", short purple
sparks.

It holds a medium number of shots. Arcs fly fast, reach about half the room and do 1 damage, with no lingering shock
afterwards. Each arc can hit 2 monsters and bounces off walls twice.
""",
    ),
    weapon(
        "sonic_blaster",
        "sound_wave",
        {
            "projectiles_per_shot": 5,
            "spread": 12,
            "damage": 0.5,
            "knockback": "large",
            "range": QUARTER_ROOM,
            "projectile_speed": "medium",
            "pierce": 3,
        },
        """
Replace the pistol with a "sonic blaster".

Look: a gun with a big speaker cone where the barrel should be. It fires "sound waves", pale curved ripples.

Each shot fires 5 sound waves in a fan, 12 degrees apart. Waves fly at medium speed but fade after about a quarter of
the room. Each does 0.5 damage, knocks monsters back a lot and can pass through up to 3 monsters.
""",
    ),
    weapon(
        "black_hole_gun",
        "singularity",
        {
            "ammo": 1,
            "reload_time": "slow",
            "damage": 2,
            "projectile_speed": "slow",
            "area_of_effect": {"damage": 3},
            "knockback": "none",
        },
        """
Give the hero a "black hole gun" in place of the pistol.

Appearance: a dark violet gun with a swirling purple vortex in a glass chamber. It fires "singularities", small black
spheres ringed with purple light.

It holds 1 shot and reloads slowly. Singularities drift slowly and do 2 damage without pushing anything back. Where one
hits a monster or a wall it collapses, dealing 3 damage to every monster nearby.
""",
    ),
    weapon(
        "cluster_bomb_launcher",
        "cluster_bomb",
        {
            "projectiles_per_shot": 4,
            "spread": 15,
            "area_of_effect": {"damage": 1},
            "damage": 1,
            "projectile_speed": "slow",
            "ammo": "low",
            "reload_time": "slow",
        },
        """
Replace the pistol with a "cluster bomb launcher".

Look: a wide four-tube launcher painted army green. It fires "cluster bombs", small black bomblets with red stripes.

Each shot throws 4 cluster bombs in a fan, 15 degrees apart. Bombs fly slowly and do 1 damage; wherever one hits a
monster or a wall it explodes, dealing 1 damage to every monster nearby. It holds a few shots and reloads slowly.
""",
    ),
    weapon(
        "mortar",
        "mortar_shell",
        {
            "ammo": 1,
            "reload_time": "slow",
            "damage": 2,
            "area_of_effect": {"damage": 4},
            "projectile_speed": "slow",
            "range": HALF_ROOM_RANGE,
            "scatter": 5,
        },
        """
Give the hero a "mortar" instead of the pistol.

Appearance: a squat dark green tube on a small base plate. It lobs "mortar shells", fat grey finned shells.

It holds 1 shell and is slow to reload. Shells fly slowly, travel about half the room and land a bit off target,
straying up to 5 degrees either side of the aim. A shell does 2 damage, and where it hits a monster or a wall it
explodes for 4 damage to every monster nearby.
""",
    ),
    weapon(
        "bazooka",
        "bazooka_rocket",
        {
            "size": "very_large",
            "ammo": 1,
            "reload_time": "slow",
            "damage": 3,
            "area_of_effect": {"damage": 3},
            "projectile_speed": "medium",
            "knockback": "large",
            "burst": False,
            "damage_over_time": False,
        },
        """
Replace the pistol with a "bazooka".

Look: a long olive-green tube with a sight and a shoulder rest. It fires "bazooka rockets", pointed rockets with fins.
It is very large, well over the hero's height from end to end.

It holds 1 rocket and reloads slowly. One rocket per pull, no burst. Rockets fly at medium speed, do 3 damage and knock
monsters back a lot. Where a rocket hits a monster or a wall it explodes for 3 damage to every monster nearby, and
leaves no fire or lingering damage behind.
""",
    ),
    weapon(
        "missile_pod",
        "mini_missile",
        {
            "burst": {"count": 6, "gap": 0.1},
            "area_of_effect": {"damage": 1},
            "damage": 1,
            "projectile_speed": "medium",
            "ammo": "low",
            "reload_time": "slow",
            "scatter": 4,
        },
        """
Give the hero a "missile pod" in place of the pistol.

Appearance: a boxy grey launcher with a grid of six small tubes. It fires "mini missiles", little white rockets.

Each trigger pull fires a burst of 6 mini missiles, 0.1 seconds apart, each straying up to 4 degrees either side of the
aim. Missiles fly at medium speed and do 1 damage, and wherever one hits a monster or a wall it explodes for 1 damage to
every monster nearby. It holds a few bursts and reloads slowly.
""",
    ),
    weapon(
        "confetti_cannon",
        "confetti",
        {
            "projectiles_per_shot": 12,
            "spread": "ring",
            "damage": 0.25,
            "range": QUARTER_ROOM,
            "projectile_speed": "slow",
            "knockback": "none",
            "ammo": "low",
        },
        """
Replace the pistol with a "confetti cannon".

Look: a striped party cannon with a gold rim. It blasts "confetti": small bright paper squares in many colours.

Each shot bursts 12 pieces of confetti in a ring all around the hero. Confetti flies slowly, flutters out after about a
quarter of the room, does 0.25 damage and doesn't push monsters back. It holds only a few shots.
""",
    ),
    weapon(
        "ice_cannon",
        "ice_chunk",
        {
            "ammo": 2,
            "reload_time": "slow",
            "damage": 3,
            "projectile_speed": "slow",
            "knockback": "large",
            "damage_over_time": False,
            "area_of_effect": {"damage": 1},
        },
        """
Give the hero an "ice cannon" instead of the pistol.

Appearance: a frosted white cannon with icicles hanging from its muzzle. It fires "ice chunks", jagged blocks of blue
ice.

It holds 2 shots and reloads slowly. Ice chunks fly slowly, do 3 damage and knock monsters back a lot. Wherever a chunk
hits a monster or a wall it shatters, dealing 1 damage to every monster nearby. There's no lingering chill damage after
the hit.
""",
    ),
    weapon(
        "honey_launcher",
        "honey_glob",
        {
            "damage": 0.5,
            "damage_over_time": {"damage": 0.25, "interval": 0.5, "duration": 3},
            "projectile_speed": "slow",
            "ammo": "medium",
            "reload_time": "medium",
            "ricochet": "none",
            "time_between_shots": 0.6,
        },
        """
Replace the pistol with a "honey launcher".

Look: a wooden launcher shaped like a beehive with a golden nozzle. It fires "honey globs", sticky amber drops.

It holds a medium number of globs, reloads in a medium time and fires every 0.6 seconds while held. Globs fly slowly,
do 0.5 damage and stop at walls without bouncing. A monster hit by honey is stung by trapped bees for 0.25 damage every
0.5 seconds for 3 seconds.
""",
    ),
    weapon(
        "catapult",
        "boulder",
        {
            "ammo": 1,
            "reload_time": "slow",
            "damage": 4,
            "projectile_speed": "slow",
            "knockback": "large",
            "range": HALF_ROOM_RANGE,
            "pierce": 2,
        },
        """
Give the hero a hand-held "catapult" in place of the pistol.

Appearance: a small wooden siege catapult with a leather sling cup. It hurls "boulders", round grey rocks.

It holds 1 boulder and is slow to reload. Boulders fly slowly, travel about half the room, do 4 damage, knock monsters
back a lot and can roll through one monster into a second.
""",
    ),
    weapon(
        "ballista",
        "ballista_bolt",
        {
            "size": "very_large",
            "ammo": 1,
            "reload_time": "slow",
            "damage": 5,
            "pierce": 4,
            "projectile_speed": "fast",
            "range": ROOM_WIDTH,
            "projectiles_per_shot": 1,
            "spread": "aimed",
            "knockback": "large",
        },
        """
Replace the pistol with a "ballista".

Look: a heavy wooden crossbow on a frame with thick rope cords. It fires "ballista bolts", huge iron-tipped spears. It's
a very large weapon, noticeably bigger than the hero.

It holds 1 bolt and is slow to reload. Each shot fires a single bolt straight at the crosshair. Bolts fly fast, travel
about the width of the room, do 5 damage, knock monsters back a lot and can skewer up to 4 monsters.
""",
    ),
    weapon(
        "bola_launcher",
        "bola",
        {
            "ammo": "medium",
            "reload_time": "medium",
            "damage": 1,
            "knockback": "none",
            "projectile_speed": "medium",
            "range": HALF_ROOM_RANGE,
            "scatter": 3,
            "pierce": "none",
        },
        """
Give the hero a "bola launcher" instead of the pistol.

Appearance: a leather-wrapped launcher with a spinning arm. It throws "bolas": two stone weights tied by a rope.

It holds a medium number of bolas and reloads in a medium time. Bolas spin through the air at medium speed, reach about
half the room and stray up to 3 degrees either side of the aim. A bola does 1 damage, doesn't push monsters back and
stops at the first monster it wraps around.
""",
    ),
    weapon(
        "saw_launcher",
        "saw_blade",
        {
            "ricochet": 3,
            "pierce": 3,
            "damage": 1.5,
            "projectile_speed": "medium",
            "ammo": "low",
            "reload_time": "medium",
        },
        """
Replace the pistol with a "saw launcher".

Look: a rusty red launcher with a slot on top holding a circular blade. It fires "saw blades", spinning silver discs
with teeth.

It holds a few blades and takes a medium time to reload. Blades fly at medium speed, do 1.5 damage, slice through up to
3 monsters and bounce off walls 3 times.
""",
    ),
    weapon(
        "coin_gun",
        "coin",
        {
            "size": "small",
            "ammo": "high",
            "time_between_shots": 0.15,
            "damage": 0.5,
            "scatter": 6,
            "projectile_speed": "fast",
            "ricochet": 1,
            "knockback": "none",
        },
        """
Give the hero a "coin gun" in place of the pistol.

Appearance: a gold-plated gun with a coin slot on the side. It fires "coins", small shiny gold coins. It is small, about
the size of the old pistol.

It holds a lot of coins and fires one every 0.15 seconds while held. Coins fly fast, stray up to 6 degrees either side
of the aim, do 0.5 damage, don't push monsters back and bounce off a wall once.
""",
    ),
    weapon(
        "magic_deck",
        "playing_card",
        {
            "projectiles_per_shot": 3,
            "spread": 6,
            "damage": 1,
            "projectile_speed": "fast",
            "ammo": "high",
            "reload_time": "medium",
            "burst": False,
        },
        """
Replace the pistol with a "magic deck" of cards.

Look: a deck of cards in the hero's hand, glowing faintly purple. It throws "playing cards", spinning white cards with
red backs.

Each throw flicks 3 cards in a narrow fan, 6 degrees apart, all at once rather than in a burst. Cards fly fast and do 1
damage. The deck holds a lot of throws and takes a medium time to shuffle back.
""",
    ),
    weapon(
        "spitball_straw",
        "spitball",
        {
            "ammo": "medium",
            "reload_time": "fast",
            "damage": 0.25,
            "projectile_speed": "medium",
            "knockback": "none",
            "range": QUARTER_ROOM,
            "time_between_shots": 0.2,
            "area_of_effect": False,
        },
        """
Give the hero a "spitball straw" instead of the pistol.

Appearance: a bendy striped drinking straw. It shoots "spitballs", small soggy white paper balls.

It holds a medium number of spitballs, reloads fast and fires every 0.2 seconds while held. Spitballs fly at medium
speed, fall after about a quarter of the room, do 0.25 damage, don't push monsters back and don't splash.
""",
    ),
    weapon(
        "wind_fan",
        "gust",
        {
            "projectiles_per_shot": 3,
            "spread": 15,
            "damage": 0.25,
            "knockback": "large",
            "range": QUARTER_ROOM,
            "projectile_speed": "medium",
            "ammo": "high",
            "pierce": 3,
        },
        """
Replace the pistol with a "wind fan".

Look: a large folding paper fan painted with blue clouds. Each wave sends out "gusts", pale white swirls of wind.

Each wave sends 3 gusts in a fan, 15 degrees apart. Gusts move at medium speed and die out after about a quarter of the
room. They do only 0.25 damage but knock monsters back a lot, and each gust can push through up to 3 monsters. It holds
a lot of waves.
""",
    ),
    weapon(
        "lava_launcher",
        "lava_blob",
        {
            "damage": 1,
            "damage_over_time": {"damage": 1, "interval": 0.5, "duration": 2},
            "area_of_effect": {"damage": 1},
            "projectile_speed": "slow",
            "ammo": "low",
            "reload_time": "slow",
            "time_between_shots": 0.5,
        },
        """
Give the hero a "lava launcher" in place of the pistol.

Appearance: a black basalt launcher with glowing orange cracks. It fires "lava blobs", molten orange globs.

It holds a few blobs, reloads slowly and fires every 0.5 seconds while held. Blobs fly slowly and do 1 damage; where a
blob hits a monster or a wall it splashes for 1 damage to every monster nearby, and the monster it hit burns for 1
damage every 0.5 seconds for 2 seconds.
""",
    ),
    weapon(
        "thorn_wand",
        "thorn",
        {
            "projectiles_per_shot": 4,
            "spread": 10,
            "damage": 0.5,
            "damage_over_time": {"damage": 0.25, "interval": 0.5, "duration": 2},
            "projectile_speed": "fast",
            "ammo": "medium",
            "reload_time": "fast",
        },
        """
Replace the pistol with a "thorn wand".

Look: a twisted green vine wand with a red rose at the tip. It fires "thorns", sharp little green spikes.

Each shot fires 4 thorns in a fan, 10 degrees apart. Thorns fly fast and do 0.5 damage, and a monster they hit keeps
bleeding for 0.25 damage every 0.5 seconds for 2 seconds. It holds a medium number of shots and reloads fast.
""",
    ),
    weapon(
        "hive_gun",
        "bee",
        {
            "ammo": "high",
            "time_between_shots": 0.2,
            "damage": 0.5,
            "scatter": 12,
            "projectile_speed": "slow",
            "range": HALF_ROOM_RANGE,
            "damage_over_time": {"damage": 0.25, "interval": 1, "duration": 3},
        },
        """
Give the hero a "hive gun" instead of the pistol.

Appearance: a yellow and brown striped gun with a honeycomb chamber. It shoots "bees", small buzzing yellow and black
bees.

It holds a lot of bees and releases one every 0.2 seconds while held. Bees fly slowly and erratically, straying up to 12
degrees either side of the aim, and give up after about half the room. A bee does 0.5 damage and its sting keeps
hurting for 0.25 damage every second for 3 seconds.
""",
    ),
    weapon(
        "comet_launcher",
        "comet",
        {
            "burst": {"count": 3, "gap": 0.25},
            "damage": 2,
            "area_of_effect": {"damage": 1},
            "projectile_speed": "medium",
            "ammo": "low",
            "reload_time": "slow",
        },
        """
Replace the pistol with a "comet launcher".

Look: a midnight-blue launcher speckled with tiny stars. It fires "comets", glowing white balls with short blue tails.

Each trigger pull fires a burst of 3 comets, 0.25 seconds apart. Comets fly at medium speed and do 2 damage, and where
one hits a monster or a wall it explodes for 1 damage to every monster nearby. It holds a few bursts and reloads
slowly.
""",
    ),
    weapon(
        "crystal_staff",
        "crystal_shard",
        {
            "projectiles_per_shot": 6,
            "spread": "ring",
            "damage": 1,
            "ricochet": 1,
            "projectile_speed": "medium",
            "ammo": "low",
            "reload_time": "medium",
        },
        """
Give the hero a "crystal staff" in place of the pistol.

Appearance: a pale wooden staff holding a cluster of pink crystals. It releases "crystal shards", small sparkling pink
splinters.

Each shot releases 6 crystal shards in a ring all around the hero. Shards fly at medium speed, do 1 damage and bounce
off a wall once. It holds only a few shots and recharges in a medium time.
""",
    ),
    weapon(
        "shadow_staff",
        "shadow_bolt",
        {
            "ammo": "medium",
            "reload_time": "medium",
            "damage": 2,
            "projectile_speed": "medium",
            "pierce": 2,
            "damage_over_time": {"damage": 0.5, "interval": 1, "duration": 3},
            "burst": False,
        },
        """
Replace the pistol with a "shadow staff".

Look: a black staff topped with a cracked obsidian eye. It fires "shadow bolts", wisps of black smoke with a purple
core.

It holds a medium number of shots and recharges in a medium time. One bolt per pull, no burst. Bolts fly at medium
speed, do 2 damage, pass through one monster into a second and curse what they hit for 0.5 damage every second for 3
seconds.
""",
    ),
    weapon(
        "squid_ink_gun",
        "ink_splat",
        {
            "area_of_effect": {"damage": 0.5},
            "damage": 0.5,
            "projectile_speed": "slow",
            "ammo": "medium",
            "scatter": 4,
            "knockback": "none",
        },
        """
Give the hero a "squid ink gun" instead of the pistol.

Appearance: a squid-shaped water gun in dark purple with tentacles wrapped around the grip. It fires "ink splats", round
black blobs.

It holds a medium number of shots. Ink splats fly slowly, stray up to 4 degrees either side of the aim, do 0.5 damage
and don't push monsters back. Wherever a splat hits a monster or a wall it bursts for 0.5 damage to every monster
nearby.
""",
    ),
    weapon(
        "needle_gun",
        "needle",
        {
            "ammo": "high",
            "burst": {"count": 4, "gap": 0.05},
            "damage": 0.25,
            "pierce": 2,
            "projectile_speed": "fast",
            "scatter": 2,
            "reload_time": "medium",
        },
        """
Replace the pistol with a "needle gun".

Look: a slim silver gun with a glass tube full of needles. It fires "needles", thin glinting steel needles.

Each pull fires a burst of 4 needles, 0.05 seconds apart, each straying up to 2 degrees either side of the aim. Needles
fly fast, do 0.25 damage and can go through one monster into a second. It holds a lot of needles and takes a medium
time to reload.
""",
    ),
    weapon(
        "tranquilizer_gun",
        "tranq_dart",
        {
            "ammo": 2,
            "reload_time": "medium",
            "damage": 0.5,
            "damage_over_time": {"damage": 0.5, "interval": 1, "duration": 5},
            "projectile_speed": "fast",
            "knockback": "none",
            "spread": "aimed",
            "range": ROOM_WIDTH,
        },
        """
Give the hero a "tranquilizer gun" in place of the pistol.

Appearance: a long dark green air rifle with a scope. It fires "tranq darts", small darts with yellow feathered tails.

It holds 2 darts and takes a medium time to reload. It fires one dart straight at the crosshair, fast, and the dart
travels about the width of the room. A dart does 0.5 damage and doesn't push monsters back, but the drug keeps doing 0.5
damage every second for 5 seconds.
""",
    ),
    weapon(
        "bb_gun",
        "bb_pellet",
        {
            "ammo": "high",
            "time_between_shots": 0.15,
            "damage": 0.25,
            "projectile_speed": "fast",
            "ricochet": 2,
            "knockback": "none",
            "reload_time": "fast",
        },
        """
Replace the pistol with a "BB gun".

Look: a brown lever-action air rifle. It fires "BB pellets", tiny copper balls.

It holds a lot of BBs, reloads fast and fires every 0.15 seconds while held. BBs fly fast, do 0.25 damage, don't push
monsters back and bounce off walls twice.
""",
    ),
    weapon(
        "machine_pistol",
        "machine_pistol_round",
        {
            "size": "small",
            "ammo": "high",
            "time_between_shots": 0.08,
            "scatter": 7,
            "damage": 0.5,
            "reload_time": "fast",
            "projectile_speed": "fast",
            "burst": False,
        },
        """
Give the hero a "machine pistol" instead of the regular pistol.

Appearance: a compact black pistol with an extended magazine. It fires "machine pistol rounds", small brass bullets. It
is small, well under half the hero's height.

It holds a lot of rounds and reloads fast. It isn't a burst weapon: holding the trigger just keeps firing, one round
every 0.08 seconds. Rounds fly fast, kick up to 7 degrees either side of the aim and do 0.5 damage.
""",
    ),
    weapon(
        "gatling_gun",
        "gatling_round",
        {
            "size": "very_large",
            "ammo": "high",
            "time_between_shots": 0.04,
            "scatter": 5,
            "damage": 0.5,
            "reload_time": "slow",
            "knockback": "small",
            "range": ROOM_WIDTH,
            "pierce": "none",
        },
        """
Replace the pistol with a "gatling gun".

Look: a big six-barrelled rotary gun with a hand crank and an ammo belt. It fires "gatling rounds", long brass bullets.
It is very large, well over the hero's height from end to end.

It holds a huge belt and is slow to reload. Holding the trigger fires 25 rounds a second. Rounds travel about the width
of the room, stray up to 5 degrees either side of the aim, do 0.5 damage, push monsters back a little and stop at the
first monster they hit.
""",
    ),
]


def verify_spec(area: str, spec: dict[str, Any]) -> None:
    """Raise if the grader would refuse ``spec``: run every attribute's check on empty measurements."""
    for attr, want in spec["attributes"].items():
        if area == "new_monsters":
            NewMonster()._attribute(attr, want, {}, spec["attack"])
        else:
            weapon_attribute(attr, want, {})


def band_table(area: str, attr: str, attack: str) -> dict[str, tuple[float, float]]:
    """The grader's bands for ``attr`` (a wind-up reads the melee or ranged scale by the monster's attack)."""
    if area == "new_weapons":
        return WEAPON_BANDS.get(attr, {})
    return MONSTER_BANDS.get(f"{attack}_windup" if attr == "windup" else attr, {})


def bands_of(area: str, attr: str) -> tuple[str, ...]:
    """Every band ``attr`` has, in the order the report lists them; () for an attribute with none."""
    if attr == MOVEMENT_STYLE:
        return tuple(MOVEMENT)
    if attr == "spread":
        return SPREADS
    if attr in ("pierce", "ricochet"):
        return ("none", "some")
    if attr in ("burst", "area_of_effect", "damage_over_time"):
        return ("off", "on")
    if area == "new_monsters" and (
        attr in MOVEMENT or attr in PHASE_MOTION or attr in ("telegraph", "distinct_poses")
    ):
        return ("True", "False")
    if attr == "windup":
        return tuple(MONSTER_BANDS["melee_windup"])
    return tuple(band_table(area, attr, "melee"))


def band_of(area: str, attr: str, want: Any, attack: str) -> str | None:
    """The band a spec value counts toward: a band word as it is, a number or ``[lo, hi]`` by the band holding it
    (the middle of a bounded range, the low end of an open one); None for a value of an attribute with no bands."""
    if attr == "spread":
        return want if isinstance(want, str) else "fan"
    if attr in ("pierce", "ricochet"):
        return "none" if want in ("none", 1 if attr == "pierce" else 0) else "some"
    if attr in ("burst", "area_of_effect", "damage_over_time"):
        return "off" if want in (False, None) else "on"
    if isinstance(want, bool | str):
        return str(want)
    table = band_table(area, attr, attack)
    if not table or isinstance(want, dict):
        return None
    lo, hi = want if isinstance(want, list) else (want, want)
    x = lo if hi >= FAR else (lo + hi) / 2
    return next((band for band, (b_lo, b_hi) in table.items() if b_lo <= x <= b_hi), None)


def applies(area: str, attr: str, spec: dict[str, Any]) -> bool:
    """Whether a request's monster or weapon can have ``attr`` at all: shots need a ranged monster, attack
    attributes a monster that attacks."""
    if area != "new_monsters":
        return True
    if attr in SHOT_ATTRIBUTES:
        return spec["attack"] == "ranged"
    return spec["attack"] != "none" if attr in ATTACK_ATTRIBUTES else True


def coverage(area: str, requests: list[dict]) -> list[str]:
    """Report how often each attribute is set and how its values split into bands; return every band under
    BAND_FLOOR and every attribute with no bands under MENTION_FLOOR, each over the requests the attribute applies to."""
    seen: dict[str, collections.Counter] = collections.defaultdict(collections.Counter)
    for r in requests:
        spec = r["spec"]
        for attr, want in spec["attributes"].items():
            seen[attr][band_of(area, attr, want, spec.get("attack", ""))] += 1
            if area == "new_monsters" and attr in MOVEMENT and want is True:
                seen[MOVEMENT_STYLE][attr] += 1
    breaches = []
    logger.info(f"\n{area}: {len(requests)} requests")
    for attr in sorted(seen):
        base = len(requests) if attr == MOVEMENT_STYLE else sum(applies(area, attr, r["spec"]) for r in requests)
        total = sum(seen[attr].values())
        bands = bands_of(area, attr)
        if bands:
            problems = [
                f"{b} in {seen[attr][b]}/{base}, under {BAND_FLOOR:.0%}"
                for b in bands
                if seen[attr][b] < BAND_FLOOR * base
            ]
        else:
            problems = [f"set in {total}/{base}, under {MENTION_FLOOR:.0%}"] if total < MENTION_FLOOR * base else []
        split = {b: seen[attr][b] for b in bands} | ({"unbanded": seen[attr][None]} if seen[attr][None] else {})
        flag = f"  <- {'; '.join(problems)}" if problems else ""
        logger.info(f"  {attr:26s} {total:2d}/{base:2d} ({total / base:4.0%})  {split}{flag}")
        breaches += [f"{area}.{attr}: {p}" for p in problems]
    return breaches


def task_row(area: str, family: str, request: dict) -> dict:
    """An eval_dungeon --tasks row. The task travels as JSON text: its specs mix words and numbers per attribute,
    which one Arrow column cannot hold."""
    change = Change(area, family, "handwritten", request["spec"])
    task = Task(id=f"{area}-{request['name']}", tier="hard", split="eval", prompt=request["prompt"], changes=(change,))
    return {"id": task.id, "prompt": task.prompt, "task": json.dumps(task.to_json())}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--tasks", type=Path, help="also write eval_dungeon task rows for --pick requests per area")
    parser.add_argument("--pick", type=int, default=2)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s", force=True)  # halo imports configure logging first

    sets = {"new_monsters": ("new_monster", MONSTERS), "new_weapons": ("new_weapon", WEAPONS)}
    names = [r["name"] for _, reqs in sets.values() for r in reqs]
    dupes = [n for n, c in collections.Counter(names).items() if c > 1]
    if dupes:
        raise SystemExit(f"names must be unique across both areas: {dupes}")
    breaches = []
    for area, (_, reqs) in sets.items():
        for r in reqs:
            verify_spec(area, r["spec"])
        breaches += coverage(area, reqs)
    if breaches:
        raise SystemExit("coverage bounds broken, nothing written:\n  " + "\n  ".join(breaches))
    for area, (_, reqs) in sets.items():
        out = HERE / area / "requests_cc_opus.jsonl"
        with open(out, "w", encoding="utf-8") as f:
            for r in reqs:
                f.write(json.dumps({"id": f"{area}-{r['name']}", **r}) + "\n")
        logger.info(f"wrote {len(reqs)} to {out.relative_to(HERE.parent)}")

    if args.tasks:
        rng = random.Random(args.seed)
        rows = [task_row(area, fam, r) for area, (fam, reqs) in sets.items() for r in rng.sample(reqs, args.pick)]
        args.tasks.parent.mkdir(parents=True, exist_ok=True)
        args.tasks.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        logger.info(f"\nwrote {len(rows)} task rows to {args.tasks}: {[r['id'] for r in rows]}")


if __name__ == "__main__":
    main()
