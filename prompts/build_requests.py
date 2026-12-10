"""New-monster and new-weapon requests: a spec the task grader reads and a prompt a player might write for it.

    python prompts/build_requests.py                      # check every spec and its coverage, write requests.jsonl
    python prompts/build_requests.py --tasks runs/x.jsonl --pick 2 --seed 0   # also: task rows for eval_dungeon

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
            "damage": "normal",
            "telegraph": False,
            "trigger_range": NEXT_TO,
        },
        """
Add a "coyote" monster to the game.

Look: a lean sandy-brown coyote seen from the side, about as long as the hero is tall, with a cream belly, big
pointed ears and a black-tipped tail.

It has 3 health and hunts the hero down, running straight at them. It only bites when it is right next to the hero,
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

The turret never moves and has medium health. It spots the hero from across the room and fires one fast arcane bolt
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

It takes 10 shots to bring down, runs very fast and always chases the hero, never pausing between attacks. When it attacks it crouches for a medium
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

It has tiny health, flies very fast, and always zips straight at the hero, buzzing around between stings. When it is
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
            "ammo": 1,
            "reload_time": "medium",
            "damage": 4,
            "projectile_speed": "fast",
            "pierce": 2,
            "knockback": "large",
        },
        """
Give the hero a "crossbow" instead of the pistol.

The crossbow is a wooden crossbow with a steel bow and a string, held sideways. It fires "bolts", short dark wooden
bolts with steel tips.

It holds 1 bolt at a time and takes a medium amount of time to reload. Each bolt flies fast, does 4 damage and knocks
monsters back a lot. A bolt can go through the first monster it hits and hit a second one.
""",
    ),
    weapon(
        "grenade_launcher",
        "grenade",
        {
            "ammo": "low",
            "reload_time": "slow",
            "projectile_speed": "slow",
            "damage": 1,
            "area_of_effect": {"damage": 3},
            "range": HALF_ROOM_RANGE,
        },
        """
Add a "grenade launcher" weapon and use it instead of the pistol.

Appearance: a stubby olive-green launcher with a wide barrel and a revolving drum. It fires "grenades": small round
dark green grenades.

Mechanics: it only holds a few grenades and reloads slowly. Grenades fly slowly and travel about half the room. A
grenade that hits a monster does 1 damage, and wherever it hits a monster or a wall it explodes, dealing 3 damage to
every monster nearby (a blast about as wide as three heroes side by side). The explosion never hurts the hero.
""",
    ),
    weapon(
        "minigun",
        "minigun_bullet",
        {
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
bullets", small brass-yellow bullets.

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
crystals.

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
            "burst": {"count": 3, "gap": 0.08},
            "ammo": "high",
            "damage": 1,
            "projectile_speed": "fast",
            "reload_time": "medium",
        },
        """
Replace the pistol with a "burst rifle".

Appearance: a sleek black assault rifle with a short scope and a curved magazine. It fires "rifle rounds", small
copper bullets.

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
"rockets" with a little flame trail.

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
blue beams.

Each trigger pull fires a burst of 2 laser bolts, 0.1 seconds apart, and the next pull can come half a second later.
Bolts fly fast, deal 2 damage, pass through monsters so one bolt can hit up to 3 of them, and bounce off one wall. It
holds a medium amount of charge.
""",
    ),
    weapon(
        "star_wand",
        "magic_star",
        {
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

Appearance: a short pink wand with a golden star on its tip. It shoots "magic stars", small glittering yellow stars.

Each wave of the wand shoots 8 stars out in a ring all around the hero. The stars travel slowly, bounce off one wall,
and fade after flying about half the room. Each star does 1 damage. The wand only has a few charges and takes a medium
time to recharge.
""",
    ),
    weapon(
        "slingshot",
        "pebble",
        {
            "damage": 1,
            "projectile_speed": "medium",
            "ammo": 5,
            "reload_time": "fast",
            "knockback": "small",
            "scatter": 3,
            "range": HALF_ROOM_RANGE,
        },
        """
Swap the pistol for a "slingshot".

Appearance: a Y-shaped wooden slingshot with a red rubber band. It shoots "pebbles", small grey stones.

Pebbles fly at a medium speed, go about half the room, do 1 damage and push monsters back a little. Shots aren't
perfectly accurate: each pebble can stray up to 3 degrees from the aim. It holds 5 pebbles and reloads fast.
""",
    ),
    weapon(
        "hand_cannon",
        "cannonball",
        {
            "damage": 5,
            "knockback": "large",
            "projectile_speed": "slow",
            "ammo": 2,
            "reload_time": 3,
            "pierce": 2,
        },
        """
Add a "hand cannon" and use it instead of the pistol.

Appearance: a short, fat bronze cannon with a wooden handle, like a pirate's. It fires "cannonballs", heavy round
black balls.

Cannonballs roll through the air slowly but hit hard: 5 damage and a big knockback. A cannonball can plough through
one monster and hit a second. It holds 2 cannonballs and takes 3 seconds to reload.
""",
    ),
    weapon(
        "smg",
        "smg_bullet",
        {
            "ammo": "high",
            "burst": {"count": 5, "gap": 0.06},
            "scatter": 4,
            "damage": 0.5,
            "reload_time": "fast",
            "projectile_speed": "fast",
        },
        """
Replace the pistol with an "smg" (submachine gun).

Appearance: a compact black submachine gun with a short barrel and a long magazine. It fires "smg bullets", small
yellow bullets.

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
blue drops.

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
            "area_of_effect": {"damage": 2},
            "damage": 3,
            "time_between_shots": 1,
            "ammo": "low",
            "projectile_speed": "slow",
            "knockback": "small",
        },
        """
Add a "plasma cannon" weapon in place of the pistol.

Appearance: a bulky sci-fi cannon with a glowing green coil wrapped around the barrel. It fires "plasma balls",
glowing green spheres.

Plasma balls are slow, deal 3 damage on a direct hit with a little knockback, and burst when they hit a monster or a
wall, dealing 2 damage to all monsters close by. It can fire once a second and only holds a few shots.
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
            "ammo": 6,
            "reload_time": "slow",
            "damage": 2,
            "knockback": "small",
            "time_between_shots": 0.4,
            "range": ROOM_WIDTH,
        },
        """
Replace the pistol with a "revolver".

Appearance: a classic six-shooter revolver with a long silver barrel and a brown wooden grip. It fires "revolver
bullets", small brass bullets.

It holds 6 bullets and is slow to reload. It can fire every 0.4 seconds. Each bullet does 2 damage, pushes monsters
back a little and travels about the width of the room.
""",
    ),
    weapon(
        "bubble_gun",
        "bubble",
        {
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

Appearance: a chunky pastel-blue toy gun with a round bubble-solution tank. It blows "bubbles", round shiny
see-through bubbles with a rainbow sheen.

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

Appearance: a long dark-grey rifle with two parallel metal rails along the barrel and a blue energy glow. It fires
"rail slugs", thin glowing blue slugs.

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
        out = HERE / area / "requests.jsonl"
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
