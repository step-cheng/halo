"""New-monster and new-weapon requests: a spec the task grader reads and a prompt a player might write for it.

    python prompts/build_requests_cc_sonnet.py                      # check every spec and its coverage, write requests_cc_sonnet.jsonl
    python prompts/build_requests_cc_sonnet.py --tasks runs/x.jsonl --pick 2 --seed 0   # also: task rows for eval_dungeon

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
        "cutlass_pirate",
        "melee",
        2,
        {
            "health": "medium",
            "speed": "medium",
            "size": "medium",
            "chases_hero": True,
            "damage": "heavy",
            "windup": "medium",
            "trigger_range": NEXT_TO,
            "distinct_poses": True,
        },
        """
Add a "cutlass pirate" monster.

Look: a pirate about the hero's size with a red bandana, an eyepatch, a striped shirt and a curved silver cutlass. He
gets his own pose with the cutlass raised before he slashes.

He has medium health and charges after the hero at a medium speed. Once he is right next to the hero he raises the
cutlass for a medium wind-up and slashes for heavy damage.

Start with 2 cutlass pirates.
""",
    ),
    monster(
        "frankenstein_monster",
        "melee",
        1,
        {
            "health": "super_high",
            "speed": "slow",
            "size": "large",
            "chases_hero": True,
            "damage": "heavy",
            "windup": "slow",
            "cooldown": "slow",
            "moves_while_winding_up": False,
        },
        """
Create a "frankenstein monster" that swings a big hammer.

He is a hulking green man, about one and a half times the hero's height, with a flat head, neck bolts, a ragged black
jacket and a heavy iron sledgehammer.

He has super high health and trudges slowly toward the hero. To attack he stops dead, takes a slow wind-up and brings
the hammer down for heavy damage. It takes him a long while before he can swing again.

Put one in the starting room.
""",
    ),
    monster(
        "grumpy_old_man",
        "melee",
        2,
        {
            "health": "low",
            "speed": "very_slow",
            "chases_hero": True,
            "damage": "normal",
            "windup": 0.5,
            "cooldown": "fast",
            "moves_while_winding_up": True,
        },
        """
I want a "grumpy old man" enemy: bald, white moustache, brown cardigan, slippers and a wooden cane he waves around.

He shuffles very slowly after the hero and has low health. When he gets close he shakes his cane for half a second,
still shuffling forward while he does it, then whacks for normal damage. He is relentless and can whack again very
quickly.

Add 2 grumpy old men.
""",
    ),
    monster(
        "disco_vampire",
        "melee",
        1,
        {
            "health": "high",
            "speed": "fast",
            "chases_hero": True,
            "damage": 2,
            "windup": "fast",
            "moves_while_attacking": True,
        },
        """
Add a "disco vampire".

A vampire in a white disco suit with a huge collar, a black pompadour, pale skin and fangs.

High health and fast: he glides straight at the hero. He has a fast wind-up, then lunges in to bite for 2 damage, moving
forward as he bites.

One at the start of the game.
""",
    ),
    monster(
        "angry_chef",
        "melee",
        2,
        {
            "health": "medium",
            "size": "medium",
            "damage": "normal",
            "telegraph": True,
            "cooldown": 1,
            "trigger_range": NEXT_TO,
            "chases_hero": True,
        },
        """
Add an "angry chef" monster: a red-faced chef about as big as the hero, with a tall white hat, a white apron and a
rolling pin.

Medium health. He chases the hero, and when he is right next to them he flashes a warning and bonks them with the
rolling pin for normal damage, ready to bonk again 1 second later.

Start with 2.
""",
    ),
    monster(
        "hockey_goalie",
        "melee",
        1,
        {
            "health": "high",
            "speed": "medium",
            "size": "large",
            "damage": "heavy",
            "trigger_range": FEW_STEPS,
            "moves_while_attacking": True,
            "distinct_poses": True,
        },
        """
Create a "hockey goalie" monster.

Look: a bulky goalie bigger than the hero, in a white mask with black slits, a blue jersey, fat leg pads and a hockey
stick. He crouches with the stick drawn back as a separate wind-up pose.

He has high health and skates around at a medium speed. When the hero comes within about three hero-heights he winds up
and then slides forward, swinging, for heavy damage.

Add 1 hockey goalie.
""",
    ),
    monster(
        "lumberjack",
        "melee",
        1,
        {
            "moves_between_attacks": True,
            "health": "high",
            "damage": 3,
            "windup": 0.8,
            "cooldown": "medium",
            "moves_while_winding_up": False,
            "moves_while_attacking": False,
        },
        """
Add a "lumberjack": a bearded man in a red plaid shirt holding a big axe.

He has high health. He plants his feet, lifts the axe for 0.8 seconds, and chops without taking a step, doing 3 damage.
Medium time between chops.

Add one to the starting room.

Between attacks, keep walking around rather than standing in place.
""",
    ),
    monster(
        "samurai",
        "melee",
        1,
        {
            "stands_still": False,
            "health": "medium",
            "speed": "fast",
            "damage": "lethal",
            "windup": "slow",
            "cooldown": "very_slow",
            "moves_while_attacking": True,
            "trigger_range": FEW_STEPS,
            "distinct_poses": True,
        },
        """
Create a "samurai" monster.

He wears red lacquered armor, a horned helmet and carries a katana. Show a separate stance with the blade sheathed and
his body low before the strike.

Medium health, fast on his feet. When the hero is within about three hero-heights he takes a slow, deliberate stance,
then dashes forward with a lethal cut. After that he needs a very long time before he can do it again.

Add 1 samurai.

He should not stand around: he is always on the move between strikes.
""",
    ),
    monster(
        "boxing_kangaroo",
        "melee",
        2,
        {
            "speed": "very_fast",
            "health": "low",
            "chases_hero": True,
            "damage": "normal",
            "windup": 0.15,
            "cooldown": 0.5,
        },
        """
Add a "boxing kangaroo": a tan kangaroo with big red boxing gloves.

It bounds after the hero very fast. It has low health. Its jabs come out after only 0.15 seconds of warning, do normal
damage, and it can jab again half a second later.

2 of them at the start.
""",
    ),
    monster(
        "mall_santa",
        "melee",
        1,
        {
            "health": 14,
            "speed": "slow",
            "size": "large",
            "wanders": True,
            "damage": 2,
            "windup": "medium",
            "trigger_range": NEXT_TO,
        },
        """
Add a "mall santa" who has had enough. Red suit, big white beard, black belt, a sack over one shoulder, and quite a bit
bigger than the hero.

He has 14 health and wanders slowly around the room, not really going after anyone. If the hero gets right next to him
he swings the sack after a medium wind-up for 2 damage.

Just one.
""",
    ),
    monster(
        "viking_berserker",
        "melee",
        2,
        {
            "health": "high",
            "speed": "fast",
            "chases_hero": True,
            "damage": "heavy",
            "telegraph": False,
            "cooldown": "medium",
        },
        """
Add a "viking berserker" monster: horned helmet, braided orange beard, fur cloak and an axe in each hand.

High health and a fast runner who charges straight at the hero. He attacks with no warning at all (no wind-up, no red
flash), for heavy damage, with a medium gap between attacks.

Add 2.
""",
    ),
    monster(
        "caveman",
        "melee",
        3,
        {
            "health": 5,
            "speed": "medium",
            "damage": "normal",
            "windup": "medium",
            "wanders": True,
            "distinct_poses": False,
        },
        """
Add 3 "caveman" monsters to the game. Shaggy brown hair, a spotted fur tunic and a knobbly wooden club.

They have 5 health and roam around randomly at a medium speed. A caveman swings his club after a medium wind-up for
normal damage. No separate attack pose is needed; the walking sprite is fine.
""",
    ),
    monster(
        "ninja",
        "melee",
        2,
        {
            "stands_still": False,
            "health": "tiny",
            "speed": "very_fast",
            "size": "medium",
            "chases_hero": True,
            "telegraph": False,
            "damage": "normal",
            "cooldown": "slow",
            "trigger_range": NEXT_TO,
        },
        """
Create a "ninja": a hero-sized figure all in black with only the eyes showing and a short sword.

Tiny health but very fast, running right at the hero. The ninja strikes the instant they are next to the hero, without
any wind-up or flash, for normal damage, and then has to wait a long time to strike again.

Add 2 ninjas.

Never let the ninja just stand there.
""",
    ),
    monster(
        "sumo_wrestler",
        "melee",
        1,
        {
            "health": "super_high",
            "speed": "slow",
            "size": "very_large",
            "damage": "heavy",
            "windup": 1.0,
            "moves_while_attacking": True,
        },
        """
Add a "sumo wrestler" monster, enormous, twice the hero's height and just as wide, with a topknot and a purple belt.

He has super high health and moves slowly. He stomps for a full second, then belly-charges forward, doing heavy damage.

Add one.
""",
    ),
    monster(
        "mad_barber",
        "melee",
        1,
        {"damage": 1, "windup": "fast", "cooldown": 0.25, "speed": "medium", "chases_hero": True},
        """
Add a "mad barber" with a slicked-back hairdo, a striped vest and a giant pair of scissors.

He follows the hero at medium speed. His snips are quick to wind up, do 1 damage, and he can snip again after just a
quarter of a second.

One in the starting room.
""",
    ),
    monster(
        "gym_bro",
        "melee",
        2,
        {
            "health": "high",
            "size": "large",
            "speed": "medium",
            "damage": 2,
            "windup": "medium",
            "cooldown": "slow",
            "distinct_poses": True,
        },
        """
Add a "gym bro" monster.

Appearance: a big, muscly guy taller than the hero in a tiny tank top, headband and sweatpants, holding a dumbbell.
Before attacking he flexes both arms, and that flex should be its own pose.

High health, medium speed. He flexes (a medium wind-up), slams the dumbbell for 2 damage and then needs a long rest
before the next rep.

Start with 2 gym bros.
""",
    ),
    monster(
        "fencer",
        "melee",
        2,
        {
            "health": 3,
            "speed": "fast",
            "retreats_when_hero_near": True,
            "damage": "normal",
            "windup": 0.3,
            "moves_while_attacking": True,
            "trigger_range": FEW_STEPS,
        },
        """
Add a "fencer": white fencing suit, black mesh mask, thin silver foil.

He has 3 health and is quick, backing off when the hero crowds him. From about three hero-heights away he pauses for 0.3
seconds and then lunges forward with the foil for normal damage.

Two fencers at the start.
""",
    ),
    monster(
        "executioner",
        "melee",
        1,
        {
            "health": "high",
            "speed": "very_slow",
            "damage": 6,
            "windup": 1.2,
            "cooldown": 6,
            "chases_hero": True,
            "moves_while_winding_up": False,
            "telegraph": True,
        },
        """
Create an "executioner" monster: a broad man in a black hood with a huge double-bladed axe.

High health. He walks very slowly but never stops coming. His chop does 6 damage, which kills the hero outright, so make
it very readable: he stands still and flashes red for 1.2 seconds first. He can only chop every 6 seconds.

Add 1.
""",
    ),
    monster(
        "gladiator",
        "melee",
        2,
        {
            "health": "medium",
            "chases_hero": False,
            "wanders": True,
            "damage": "heavy",
            "windup": "medium",
            "trigger_range": FEW_STEPS,
            "moves_while_winding_up": True,
        },
        """
Add a "gladiator" with a crested bronze helmet, a round shield and a short sword.

Medium health. He doesn't hunt the hero: he paces around the arena at random. If the hero comes within about three
hero-heights he attacks with a medium wind-up, still walking while he winds up, for heavy damage.

2 gladiators.
""",
    ),
    monster(
        "pumpkin_head",
        "melee",
        3,
        {
            "health": "low",
            "size": "small",
            "speed": "slow",
            "chases_hero": True,
            "damage": "normal",
            "cooldown": "medium",
        },
        """
Add 3 "pumpkin head" monsters: little guys, smaller than the hero, with a carved glowing jack-o-lantern for a head.

Low health, slow, they toddle after the hero and headbutt for normal damage every so often (medium cooldown).
""",
    ),
    monster(
        "angry_goose",
        "melee",
        3,
        {
            "wanders": False,
            "health": "tiny",
            "speed": "very_fast",
            "size": "small",
            "chases_hero": True,
            "damage": "normal",
            "windup": "fast",
            "cooldown": "fast",
        },
        """
Add an "angry goose".

It's a small white goose with an orange beak, wings out, honking.

Tiny health, very fast, and it chases the hero relentlessly. Quick wind-up, normal damage peck, and it pecks again
quickly.

Put 3 angry geese in the room. HONK.

No aimless wandering: the goose only ever heads for the hero.
""",
    ),
    monster(
        "rabid_poodle",
        "melee",
        2,
        {"size": "small", "speed": "fast", "damage": 1, "windup": 0.25, "wanders": False, "chases_hero": True},
        """
Add 2 "rabid poodle" monsters: small pink poodles with puffy fur balls and foam at the mouth.

They run fast, straight for the hero with no wandering off, and bite for 1 damage after a 0.25 second wind-up.
""",
    ),
    monster(
        "possessed_chair",
        "melee",
        2,
        {
            "stands_still": True,
            "moves_between_attacks": False,
            "health": "medium",
            "damage": "heavy",
            "telegraph": False,
            "trigger_range": NEXT_TO,
        },
        """
Add a "possessed chair". It looks like an ordinary wooden chair with two faint red eyes on the backrest.

It sits perfectly still, never moving between attacks, with medium health. The moment the hero is right next to it, it
snaps out and kicks with a leg, with no warning at all, for heavy damage.

Place 2.
""",
    ),
    monster(
        "rogue_vacuum",
        "melee",
        1,
        {
            "health": "medium",
            "size": "medium",
            "speed": "medium",
            "wanders": True,
            "damage": "normal",
            "windup": "slow",
            "distinct_poses": False,
        },
        """
Add a "rogue vacuum": a red upright vacuum cleaner with angry headlights, roughly the hero's size.

It trundles around randomly at medium speed and has medium health. When the hero is close it revs for a long moment and
then slurps forward for normal damage. Same sprite the whole time is fine.

One of them.
""",
    ),
    monster(
        "riding_lawnmower",
        "melee",
        1,
        {
            "health": "high",
            "speed": "fast",
            "size": "large",
            "damage": "heavy",
            "windup": "slow",
            "moves_while_winding_up": False,
            "moves_while_attacking": True,
        },
        """
Create a "riding lawnmower" monster: a big green mower, longer than one and a half heroes, with spinning blades and
nobody driving.

High health and fast. It stops and revs its engine for a long wind-up, then rams forward, doing heavy damage.

Add 1.
""",
    ),
    monster(
        "shopping_cart",
        "melee",
        2,
        {
            "speed": "very_fast",
            "health": 4,
            "damage": "normal",
            "moves_while_winding_up": True,
            "moves_while_attacking": True,
            "wanders": True,
        },
        """
Add a "shopping cart" enemy with one wobbly wheel.

It careens around the room at random, very fast, with 4 health. When it rams the hero it keeps rolling through both the
warning and the hit. Normal damage.

2 carts.
""",
    ),
    monster(
        "traffic_cone",
        "melee",
        4,
        {
            "health": "tiny",
            "size": "small",
            "speed": "very_slow",
            "damage": "normal",
            "telegraph": True,
            "chases_hero": True,
        },
        """
Add 4 "traffic cone" monsters. Small orange cones with white stripes and tiny feet.

They have tiny health and waddle very slowly toward the hero. Up close they flash red and bonk for normal damage.
""",
    ),
    monster(
        "sandwich_golem",
        "melee",
        1,
        {
            "health": "high",
            "size": "very_large",
            "speed": "slow",
            "damage": 2,
            "windup": "medium",
            "cooldown": "medium",
            "distinct_poses": True,
        },
        """
Create a "sandwich golem".

Appearance: a towering monster made of a giant stacked sandwich (bread, lettuce, tomato, cheese), at least twice the
hero's height, with olive eyes on toothpicks. It has a distinct pose where the top slice opens like a mouth before it
chomps.

High health and slow. Medium wind-up, 2 damage chomp, medium cooldown.

One sandwich golem.
""",
    ),
    monster(
        "rolling_cheese",
        "melee",
        3,
        {
            "speed": "fast",
            "health": "low",
            "damage": "normal",
            "telegraph": False,
            "moves_while_attacking": True,
            "chases_hero": True,
        },
        """
Add a "rolling cheese" monster: a yellow wheel of cheese with a face.

It rolls quickly at the hero, has low health, and just bumps into them while still rolling, for normal damage, with no
wind-up or red flash.

3 of them.
""",
    ),
    monster(
        "gingerbread_brawler",
        "melee",
        2,
        {
            "health": 4,
            "size": "medium",
            "damage": "normal",
            "windup": 0.4,
            "cooldown": 1.5,
            "chases_hero": True,
            "distinct_poses": False,
        },
        """
Add "gingerbread brawler" monsters: hero-sized gingerbread men with white icing trim and fists up.

4 health. They go after the hero and punch (0.4 second wind-up, normal damage, 1.5 seconds between punches). One sprite
pose is enough.

Add 2.
""",
    ),
    monster(
        "chainsaw_robot",
        "melee",
        1,
        {
            "health": "super_high",
            "speed": "medium",
            "damage": "heavy",
            "windup": "medium",
            "cooldown": "fast",
            "moves_while_attacking": True,
            "size": "large",
        },
        """
Create a "chainsaw robot": a boxy grey robot noticeably bigger than the hero with a chainsaw for one arm and a single
red eye.

It has super high health and moves at medium speed. After a medium wind-up it saws forward for heavy damage, and it can
start again quickly.

Add one.
""",
    ),
    monster(
        "night_nurse",
        "melee",
        2,
        {
            "moves_between_attacks": True,
            "health": "low",
            "speed": "slow",
            "damage": "normal",
            "trigger_range": NEXT_TO,
            "windup": "medium",
            "chases_hero": True,
        },
        """
Add a "night nurse" monster with a white cap, a teal uniform and an oversized syringe.

Low health, slow walk toward the hero. She only jabs when almost touching them, after a medium wind-up, for normal
damage.

Two nurses.

Between attacks, keep walking around rather than standing in place.
""",
    ),
    monster(
        "tax_collector",
        "melee",
        1,
        {
            "wanders": False,
            "health": "medium",
            "speed": "medium",
            "chases_hero": True,
            "damage": 2,
            "cooldown": 5,
            "windup": "slow",
        },
        """
Add a "tax collector": grey suit, round glasses, a bulging briefcase.

You can't escape him: he follows the hero at medium speed. Medium health. He slowly winds up his briefcase and swings
for 2 damage, then spends 5 seconds on paperwork before he can swing again.

Just one.

He never wanders off course.
""",
    ),
    monster(
        "mallet_clown",
        "melee",
        2,
        {
            "health": "medium",
            "speed": "medium",
            "damage": "heavy",
            "windup": "slow",
            "cooldown": "medium",
            "trigger_range": FEW_STEPS,
            "distinct_poses": True,
            "moves_while_attacking": False,
        },
        """
Create a "mallet clown".

A clown with a rainbow wig, red nose, polka dot suit and a comically big mallet, which he holds high over his head in a
separate wind-up pose.

Medium health and speed. When the hero is within a few hero-heights he does a slow wind-up and slams the mallet from
where he stands, without moving, for heavy damage. Medium cooldown.

Add 2 mallet clowns.
""",
    ),
    monster(
        "handbag_granny",
        "melee",
        2,
        {
            "health": "low",
            "speed": "medium",
            "retreats_when_hero_near": False,
            "chases_hero": True,
            "damage": "normal",
            "windup": "fast",
        },
        """
Add a "handbag granny": small hunched lady, purple hat, floral dress, giant handbag.

She marches at the hero at a medium pace and never backs down. Low health. Her handbag swing has a fast wind-up and does
normal damage.

2 of them.
""",
    ),
    monster(
        "fishmonger",
        "melee",
        1,
        {"damage": "normal", "windup": "medium", "health": 8, "wanders": True, "trigger_range": NEXT_TO},
        """
Add a "fishmonger" who slaps people with a big fish. Rubber apron, flat cap, rubber boots.

8 health. He ambles around at random, and if the hero is right next to him he slaps them (medium wind-up, normal
damage).

One.
""",
    ),
    monster(
        "gravedigger",
        "melee",
        1,
        {
            "health": "high",
            "speed": "very_slow",
            "damage": 3,
            "windup": "slow",
            "cooldown": "very_slow",
            "retreats_when_hero_near": False,
            "wanders": True,
        },
        """
Add a "gravedigger" with a long dark coat, a wide-brimmed hat, a lantern on his belt and a rusty shovel.

High health. He wanders the room very slowly and doesn't back away from anyone. His shovel swing is slow to wind up,
does 3 damage, and then takes a very long time to be ready again.

Add one gravedigger.
""",
    ),
    monster(
        "blacksmith",
        "melee",
        1,
        {
            "health": "high",
            "stands_still": True,
            "moves_between_attacks": False,
            "damage": "heavy",
            "windup": "medium",
            "cooldown": "fast",
            "trigger_range": NEXT_TO,
            "size": "large",
        },
        """
Add a "blacksmith" monster, a big soot-covered man (bigger than the hero) with a leather apron, standing at a small
anvil with a hammer.

He never leaves his anvil: he stands still the whole time. High health. If the hero walks right up to him he swings the
hammer with a medium wind-up for heavy damage, and can swing again quickly.

One blacksmith.
""",
    ),
    monster(
        "snapping_turtle",
        "melee",
        2,
        {
            "health": "super_high",
            "speed": "very_slow",
            "damage": "heavy",
            "windup": "fast",
            "wanders": True,
            "trigger_range": NEXT_TO,
        },
        """
Add 2 "snapping turtle" monsters with mossy dark green shells and hooked beaks.

Super high health and very slow, wandering aimlessly. Get right next to one and it snaps quickly for heavy damage.
""",
    ),
    monster(
        "jousting_knight",
        "melee",
        1,
        {
            "health": "high",
            "speed": "fast",
            "size": "very_large",
            "damage": "lethal",
            "windup": 1.5,
            "cooldown": "very_slow",
            "moves_while_winding_up": False,
            "moves_while_attacking": True,
            "trigger_range": HALF_ROOM,
            "distinct_poses": True,
        },
        """
Create a "jousting knight".

An armored knight riding a horse with a red caparison, the whole thing over twice the hero's height. Give it a separate
pose with the lance lowered for when it is about to charge.

High health and fast. When the hero is about half the room away or closer, it halts, lowers the lance for 1.5 seconds,
then charges forward for lethal damage. It takes a very long time to line up another charge.

One knight.
""",
    ),
    monster(
        "mummy_cat",
        "melee",
        3,
        {
            "size": "small",
            "health": 2,
            "speed": "fast",
            "damage": "normal",
            "cooldown": "fast",
            "retreats_when_hero_near": False,
            "chases_hero": True,
        },
        """
Add a "mummy cat": a small cat wrapped in loose bandages with glowing yellow eyes.

2 health, fast, goes straight for the hero. Scratches for normal damage with only a short wait between scratches.

Add 3 mummy cats.
""",
    ),
    monster(
        "bouncer",
        "melee",
        1,
        {
            "health": "high",
            "size": "large",
            "stands_still": True,
            "damage": 2,
            "windup": "slow",
            "trigger_range": FEW_STEPS,
            "moves_while_attacking": True,
        },
        """
Add a "bouncer": a huge bald man in a black suit and sunglasses, much bigger than the hero.

High health. He stands in one spot and doesn't budge until the hero comes within about three hero-heights. Then, after a
slow wind-up, he shoves forward for 2 damage.

One bouncer.
""",
    ),
    monster(
        "pogo_jester",
        "melee",
        2,
        {
            "speed": "medium",
            "health": "low",
            "wanders": True,
            "damage": "normal",
            "moves_while_winding_up": True,
            "windup": "slow",
        },
        """
Add a "pogo jester": a jester in purple and gold with a belled hat, bouncing on a pogo stick.

It bounces around unpredictably at medium speed, low health. Its attack has a long wind-up during which it keeps
bouncing, then it stomps for normal damage.

2.
""",
    ),
    monster(
        "candle_man",
        "melee",
        2,
        {
            "health": "medium",
            "speed": "slow",
            "damage": "normal",
            "cooldown": "slow",
            "chases_hero": True,
            "distinct_poses": False,
        },
        """
Add a "candle man": a walking wax candle with a flame on his head and drippy arms.

Medium health, slow, follows the hero and swats for normal damage, with a long pause between swats. He keeps the same
look while attacking.

Start with 2.
""",
    ),
    monster(
        "cowboy_bandit",
        "ranged",
        2,
        {
            "moves_between_attacks": True,
            "health": "medium",
            "speed": "medium",
            "projectile_speed": "fast",
            "projectile_count": 1,
            "spread": "aimed",
            "projectile_radius": PELLET,
            "windup": "medium",
            "trigger_range": ACROSS_ROOM,
        },
        """
Add a "cowboy bandit" who fires "lead slugs".

Brown stetson, red kerchief over his face, a poncho and a six-shooter. The slugs are tiny, pellet-sized grey dots.

Medium health and speed. He will shoot from right across the room: one slug straight at the hero, flying fast, after a
medium wind-up.

Add 2 cowboy bandits.

Between attacks, keep walking around rather than standing in place.
""",
        "lead_slug",
    ),
    monster(
        "pizza_chef",
        "ranged",
        1,
        {
            "health": "medium",
            "projectile_speed": "slow",
            "projectile_radius": NEAR_HERO,
            "damage": "heavy",
            "cooldown": "slow",
            "stands_still": True,
        },
        """
Add a "pizza chef" with a twirly moustache and flour on his apron who throws "pizzas", round pepperoni pizzas nearly as
big as the hero.

He stands still behind the counter, medium health. His pizzas float over slowly and do heavy damage. It takes him a long
time to bake the next one.

One chef.
""",
        "pizza",
    ),
    monster(
        "paperboy",
        "ranged",
        2,
        {
            "stands_still": False,
            "health": "tiny",
            "speed": "very_fast",
            "wanders": True,
            "projectile_speed": "medium",
            "moves_while_attacking": True,
            "moves_while_winding_up": True,
            "cooldown": "fast",
        },
        """
Add a "paperboy" who throws "newspapers" (rolled up, with a rubber band).

A kid in a flat cap on a little red bicycle.

He zips around the room at random, very fast, with tiny health. He never stops pedalling, not while winding up and not
while throwing. Newspapers fly at a medium speed and he throws them often.

Add 2.

The bike never comes to a stop.
""",
        "newspaper",
    ),
    monster(
        "angry_mailman",
        "ranged",
        1,
        {
            "health": "medium",
            "speed": "medium",
            "projectile_count": 3,
            "spread": 20,
            "projectile_speed": "slow",
            "windup": "medium",
            "cooldown": "medium",
        },
        """
Create an "angry mailman" that flings "letters".

Blue uniform, peaked cap, an overstuffed mail satchel. Letters are white envelopes with a red stamp.

Medium health, medium walk. He winds up for a moment and throws 3 letters in a fan, 20 degrees apart. The letters drift
slowly. Medium cooldown.

One mailman.
""",
        "letter",
    ),
    monster(
        "mime",
        "ranged",
        2,
        {
            "health": "low",
            "retreats_when_hero_near": True,
            "projectile_speed": "very_slow",
            "projectile_radius": HEAD_SIZED,
            "projectile_duration": 4,
            "telegraph": True,
            "distinct_poses": True,
        },
        """
Add a "mime" that pushes "invisible boxes" at the hero.

White face, striped shirt, black beret, white gloves. Show a separate pose with both palms flat out when it is about to
attack. The invisible box is a faint dashed white square about the size of the hero's head.

Low health, backs away when approached. It flashes red before each push. The boxes creep along very slowly and last 4
seconds.

2 mimes.
""",
        "invisible_box",
    ),
    monster(
        "juggler",
        "ranged",
        1,
        {
            "health": "medium",
            "wanders": True,
            "projectile_count": 6,
            "spread": "ring",
            "projectile_speed": "slow",
            "cooldown": 3,
        },
        """
Add a "juggler" throwing "juggling balls" (bright red, blue and yellow).

He wears a harlequin vest. Medium health, strolls around randomly. Every 3 seconds he loses control and sends 6 balls
out in a ring all around himself, rolling slowly.

One juggler.
""",
        "juggling_ball",
    ),
    monster(
        "baseball_pitcher",
        "ranged",
        2,
        {
            "health": 4,
            "projectile_speed": "fast",
            "projectile_radius": PELLET,
            "windup": 1.0,
            "moves_while_winding_up": False,
            "distinct_poses": True,
            "damage": 2,
        },
        """
Add a "baseball pitcher" who throws "baseballs".

Pinstripe uniform and cap. He needs his own wind-up pose with one leg kicked up. The baseball is a tiny white pellet
with red stitching.

4 health. He stands still for a full second winding up, then fires a fastball (fast projectile) that does 2 damage.

Add 2 pitchers.
""",
        "baseball",
    ),
    monster(
        "retired_golfer",
        "ranged",
        1,
        {
            "health": "low",
            "speed": "slow",
            "projectile_speed": "fast",
            "trigger_range": ACROSS_ROOM,
            "cooldown": "very_slow",
            "damage": 3,
        },
        """
Add a "retired golfer" who drives "golf balls". Plaid trousers, visor, a club.

Low health, slow. He can hit the hero from the far side of the room with a fast golf ball for 3 damage, but he takes
forever to line up the next shot (very long cooldown).

One golfer.
""",
        "golf_ball",
    ),
    monster(
        "stage_magician",
        "ranged",
        1,
        {
            "health": "medium",
            "retreats_when_hero_near": True,
            "projectile_count": 5,
            "spread": 10,
            "projectile_speed": "medium",
            "windup": "slow",
            "distinct_poses": True,
        },
        """
Create a "stage magician" who conjures "doves".

Black top hat, tailcoat, red-lined cape and a wand. When casting he lifts his hat as a separate pose. Doves are small
white birds.

Medium health, keeps away from the hero. After a slow, showy wind-up he releases 5 doves in a fan, 10 degrees apart, at
medium speed.

Add 1.
""",
        "dove",
    ),
    monster(
        "flying_saucer",
        "ranged",
        1,
        {
            "health": "high",
            "speed": "fast",
            "size": "large",
            "wanders": True,
            "projectile_count": 8,
            "spread": "ring",
            "projectile_speed": "medium",
            "moves_while_attacking": True,
        },
        """
Add a "flying saucer" that emits "alien orbs": a silver disc bigger than the hero with a green dome and blinking lights.

High health, zips around randomly at a fast speed and keeps moving as it fires. Each attack is a ring of 8 green orbs at
medium speed.

One saucer.
""",
        "alien_orb",
    ),
    monster(
        "security_drone",
        "ranged",
        3,
        {
            "size": "small",
            "health": "tiny",
            "speed": "fast",
            "projectile_speed": "fast",
            "projectile_duration": 0.6,
            "windup": "fast",
            "cooldown": "fast",
        },
        """
Add 3 "security drone" monsters that fire "zaps".

Small grey quadcopters with a red camera eye.

Tiny health, fast. Quick wind-up, fast zaps that fizzle after 0.6 seconds, quick cooldown.
""",
        "zap",
    ),
    monster(
        "popcorn_machine",
        "ranged",
        1,
        {
            "stands_still": True,
            "moves_between_attacks": False,
            "health": "high",
            "size": "large",
            "projectile_count": 7,
            "spread": "ring",
            "projectile_radius": PELLET,
            "projectile_speed": "slow",
            "cooldown": 2,
        },
        """
Create a "popcorn machine" monster that bursts out "kernels".

A red and gold cinema popcorn cart, bigger than the hero, with angry eyes on the glass. Kernels are tiny pellet-sized
yellow puffs.

It never moves. High health. Every 2 seconds it pops 7 kernels in a ring around itself, drifting slowly.

Add one.
""",
        "kernel",
    ),
    monster(
        "vending_machine",
        "ranged",
        1,
        {
            "stands_still": True,
            "health": 16,
            "size": "very_large",
            "projectile_speed": "medium",
            "projectile_radius": HEAD_SIZED,
            "windup": "slow",
            "damage": "heavy",
        },
        """
Add a "vending machine" enemy that launches "soda cans".

A tall blue vending machine, about twice the hero's height, with a grumpy face in the display. Soda cans are about the
size of the hero's head.

16 health, doesn't move. It rattles for a long wind-up and spits a can at medium speed for heavy damage.

One.
""",
        "soda_can",
    ),
    monster(
        "lunch_lady",
        "ranged",
        1,
        {
            "health": "medium",
            "speed": "slow",
            "projectile_count": 3,
            "spread": 25,
            "projectile_duration": 0.8,
            "projectile_speed": "slow",
            "trigger_range": [90, 180],
        },
        """
Add a "lunch lady" slinging "mystery meat". Hairnet, pink smock, big ladle. The mystery meat is a greyish-brown lump.

Medium health, slow. She only bothers serving once the hero is fairly close (somewhere between 90 and 180 pixels). She
slings 3 lumps in a fan 25 degrees apart; they fly slowly and splat out of existence after 0.8 seconds.

One lunch lady.
""",
        "mystery_meat",
    ),
    monster(
        "wedding_dj",
        "ranged",
        1,
        {
            "health": "medium",
            "projectile_count": 12,
            "spread": "ring",
            "projectile_speed": "very_slow",
            "cooldown": "slow",
            "windup": "slow",
        },
        """
Add a "wedding dj" with big headphones and a shiny shirt behind a tiny turntable. He drops "music notes".

Medium health. After a long build-up he drops the beat: 12 music notes in a ring, floating outward very slowly. Long
cooldown between drops.

Add 1.
""",
        "music_note",
    ),
    monster(
        "bagpiper",
        "ranged",
        1,
        {
            "health": "high",
            "speed": "very_slow",
            "projectile_count": 5,
            "spread": 30,
            "projectile_speed": "very_slow",
            "moves_while_winding_up": True,
            "moves_while_attacking": True,
        },
        """
Add a "bagpiper" in a green kilt who blows "drone notes".

High health. He marches very slowly and never breaks stride, even while puffing up and while playing. Each blast is 5
notes in a wide fan, 30 degrees apart, moving very slowly.

One.
""",
        "drone_note",
    ),
    monster(
        "opera_singer",
        "ranged",
        1,
        {
            "health": "high",
            "size": "large",
            "stands_still": True,
            "projectile_radius": NEAR_HERO,
            "projectile_speed": "medium",
            "windup": 1.2,
            "distinct_poses": True,
            "damage": 2,
        },
        """
Create an "opera singer" with a horned helmet and golden braids, noticeably bigger than the hero. Show a separate
deep-breath pose before she sings. She belts out "sound rings", pale circles nearly as big as the hero.

High health, stays in place. Takes 1.2 seconds to inhale, then sends one sound ring at medium speed for 2 damage.

One singer.
""",
        "sound_ring",
    ),
    monster(
        "tennis_pro",
        "ranged",
        2,
        {
            "health": "low",
            "speed": "fast",
            "retreats_when_hero_near": True,
            "projectile_speed": "medium",
            "projectile_radius": PELLET,
            "cooldown": 1,
        },
        """
Add a "tennis pro" who serves "tennis balls" (tiny fuzzy yellow pellets).

White polo, sweatband, racket.

Low health, quick on their feet, backs away when the hero closes in. Serves a ball at medium speed every second.

2 of them.
""",
        "tennis_ball",
    ),
    monster(
        "wicked_dentist",
        "ranged",
        1,
        {
            "health": "medium",
            "speed": "medium",
            "projectile_speed": "fast",
            "projectile_count": 2,
            "spread": 8,
            "windup": "fast",
            "trigger_range": HALF_ROOM,
        },
        """
Add a "wicked dentist": white coat, face mask, head mirror. He throws "drill bits".

Medium health and speed. Starts attacking once the hero is within about half the room, with a fast wind-up, throwing 2
drill bits 8 degrees apart at high speed.

One dentist.
""",
        "drill_bit",
    ),
    monster(
        "mad_scientist",
        "ranged",
        1,
        {
            "health": "low",
            "wanders": True,
            "projectile_speed": "slow",
            "projectile_duration": 1,
            "projectile_radius": HALF_HERO,
            "damage": 2,
            "cooldown": "medium",
        },
        """
Add a "mad scientist" with wild white hair, goggles and a green-stained lab coat who lobs "flasks" of bubbling liquid,
about half as tall as the hero.

Low health, potters around randomly. Flasks fly slowly, break after 1 second if they hit nothing and do 2 damage. Medium
cooldown.

1 of them.
""",
        "flask",
    ),
    monster(
        "angry_barista",
        "ranged",
        2,
        {
            "moves_between_attacks": True,
            "projectile_speed": "medium",
            "projectile_count": 1,
            "damage": "normal",
            "windup": "medium",
            "cooldown": "fast",
        },
        """
Add 2 "angry barista" monsters who toss "coffee cups".

Green apron, messy bun.

One cup at a time at medium speed, normal damage, medium wind-up, and they're back at it quickly.

Between attacks, keep walking around rather than standing in place.
""",
        "coffee_cup",
    ),
    monster(
        "beekeeper",
        "ranged",
        1,
        {
            "health": "high",
            "speed": "slow",
            "projectile_count": 10,
            "spread": "ring",
            "projectile_radius": PELLET,
            "projectile_duration": 2.5,
            "projectile_speed": "very_slow",
            "telegraph": False,
        },
        """
Add a "beekeeper" in a white suit with a mesh veil, carrying a hive box. His attack releases "stray bees", tiny
pellet-sized dots.

High health, slow. With no warning at all (no wind-up, no flashing) he lets out 10 bees in a ring that crawl outward
very slowly and die after 2.5 seconds.

One beekeeper.
""",
        "stray_bee",
    ),
    monster(
        "sneezing_giant",
        "ranged",
        1,
        {
            "health": "super_high",
            "size": "very_large",
            "speed": "very_slow",
            "chases_hero": True,
            "projectile_count": 9,
            "spread": 7,
            "projectile_speed": "medium",
            "windup": 1.5,
            "cooldown": 6,
        },
        """
Create a "sneezing giant" with a red nose and a handkerchief, more than twice the hero's height. His sneeze sprays
"boogers" (green blobs).

Super high health. Lumbers very slowly toward the hero. The sneeze builds for 1.5 seconds, then sprays 9 boogers in a
fan 7 degrees apart at medium speed. He can only sneeze every 6 seconds.

One giant.
""",
        "booger",
    ),
    monster(
        "grumpy_llama",
        "ranged",
        2,
        {
            "health": "medium",
            "size": "medium",
            "wanders": True,
            "projectile_speed": "slow",
            "projectile_radius": PELLET,
            "windup": "slow",
            "trigger_range": [90, 180],
        },
        """
Add a "grumpy llama" that spits "spit globs" (tiny pale pellets).

Cream-coloured llama about the hero's size.

Medium health, wanders. It starts spitting only once the hero comes within a set distance, somewhere between 90 and 180
pixels, with a long gurgling wind-up. Slow spit.

2 llamas.
""",
        "spit_glob",
    ),
    monster(
        "skunk",
        "ranged",
        2,
        {
            "size": "small",
            "retreats_when_hero_near": True,
            "speed": "medium",
            "projectile_count": 4,
            "spread": 18,
            "projectile_duration": 0.5,
            "projectile_speed": "slow",
            "cooldown": "very_slow",
        },
        """
Add 2 "skunk" monsters that spray "stink puffs".

Small black skunks with a white stripe.

They scurry away when the hero gets near, medium speed. The spray is 4 puffs in a fan, 18 degrees apart, slow and gone
after half a second. It takes them a very long time to recharge.
""",
        "stink_puff",
    ),
    monster(
        "pufferfish",
        "ranged",
        2,
        {
            "health": "low",
            "speed": "very_slow",
            "wanders": True,
            "projectile_count": 10,
            "spread": "ring",
            "projectile_speed": "medium",
            "distinct_poses": True,
            "windup": "medium",
        },
        """
Add a "pufferfish" that floats through the air and shoots "spines".

Yellow-brown fish with big eyes. It puffs up into a spiky ball as its wind-up pose.

Low health, drifts randomly and very slowly. After puffing up (medium wind-up) it shoots 10 spines in a ring at medium
speed.

2 pufferfish.
""",
        "spine",
    ),
    monster(
        "lawn_sprinkler",
        "ranged",
        2,
        {
            "stands_still": True,
            "moves_between_attacks": False,
            "size": "small",
            "health": "low",
            "projectile_count": 4,
            "spread": "ring",
            "projectile_speed": "slow",
            "cooldown": 0.8,
            "telegraph": False,
        },
        """
Add a "lawn sprinkler" monster: a small metal sprinkler on a spike. It shoots "water jets".

Doesn't move at all. Low health. Every 0.8 seconds it sprays 4 jets in a ring, slowly, with no wind-up and no red
warning.

Add 2.
""",
        "water_jet",
    ),
    monster(
        "toy_soldier",
        "ranged",
        3,
        {
            "size": "small",
            "health": 2,
            "speed": "slow",
            "projectile_speed": "fast",
            "projectile_radius": PELLET,
            "moves_while_winding_up": False,
            "cooldown": "medium",
        },
        """
Add "toy soldier" monsters: little green plastic army men with rifles, firing "plastic pellets".

2 health, slow. They stop to aim, then fire a fast tiny pellet. Medium cooldown.

3 of them.
""",
        "plastic_pellet",
    ),
    monster(
        "jack_in_the_box",
        "ranged",
        2,
        {
            "stands_still": True,
            "health": "medium",
            "projectile_radius": HEAD_SIZED,
            "projectile_speed": "medium",
            "distinct_poses": True,
            "trigger_range": HALF_ROOM,
            "windup": 1.0,
        },
        """
Add a "jack in the box" that fires "spring heads".

A colourful wooden box with a crank. Its wind-up pose has the lid popped open and a grinning clown head sticking out.
The spring head is about the size of the hero's head.

It sits still, medium health. When the hero is within about half the room, it cranks for 1 second and launches a head at
medium speed.

2 boxes.
""",
        "spring_head",
    ),
    monster(
        "haunted_piano",
        "ranged",
        1,
        {
            "health": "super_high",
            "speed": "very_slow",
            "size": "very_large",
            "projectile_count": 8,
            "spread": 8,
            "projectile_speed": "slow",
            "cooldown": "slow",
        },
        """
Create a "haunted piano" that flings its own "piano keys".

A big black grand piano, twice the hero's height or more, with teeth for keys.

Super high health, creeps very slowly. It flings 8 keys in a fan, 8 degrees apart, flying slowly. Long cooldown.

One piano.
""",
        "piano_key",
    ),
    monster(
        "gargoyle",
        "ranged",
        2,
        {
            "health": "high",
            "stands_still": True,
            "projectile_speed": "medium",
            "projectile_duration": 2,
            "windup": "slow",
            "cooldown": "slow",
            "distinct_poses": False,
        },
        """
Add 2 "gargoyle" statues that spit "pebble shots".

Grey stone, folded wings, horns.

High health. They never move and never change pose. Slow wind-up, medium-speed shot that lasts 2 seconds, long cooldown.
""",
        "pebble_shot",
    ),
    monster(
        "sunflower_sniper",
        "ranged",
        1,
        {
            "stands_still": True,
            "health": "low",
            "projectile_speed": "fast",
            "projectile_radius": PELLET,
            "trigger_range": ACROSS_ROOM,
            "windup": 1.4,
            "damage": 3,
            "cooldown": 5,
        },
        """
Add a "sunflower sniper": a tall sunflower with a monocle, rooted in a pot. It snipes with "seeds" (tiny pellets).

It can't move. Low health. It can see you from across the room, takes aim for 1.4 seconds, and fires a fast seed for 3
damage. 5 seconds between shots.

One.
""",
        "seed",
    ),
    monster(
        "puppet_master",
        "ranged",
        1,
        {
            "health": "medium",
            "retreats_when_hero_near": True,
            "speed": "slow",
            "projectile_count": 2,
            "spread": 40,
            "projectile_speed": "slow",
            "projectile_duration": 3,
        },
        """
Add a "puppet master" in a dark cloak with a wooden control bar and dangling strings. He sends out "puppet dolls".

Medium health, slow, retreats when you approach. He throws 2 dolls at a time, 40 degrees apart. They travel slowly and
collapse after 3 seconds.

1.
""",
        "puppet_doll",
    ),
    monster(
        "t_rex_costume_guy",
        "ranged",
        2,
        {
            "health": "medium",
            "speed": "medium",
            "size": "large",
            "chases_hero": True,
            "projectile_speed": "slow",
            "projectile_radius": HALF_HERO,
            "moves_while_attacking": False,
        },
        """
Add a "t rex costume guy": someone in a wobbly inflatable green dinosaur suit, bigger than the hero, who throws "foam
rocks" about half as tall as the hero.

Medium health, runs after the hero at medium speed, but has to stand still while throwing. The rocks are slow.

Add 2.
""",
        "foam_rock",
    ),
    monster(
        "angry_printer",
        "ranged",
        1,
        {
            "health": "medium",
            "stands_still": True,
            "projectile_speed": "fast",
            "projectile_count": 1,
            "cooldown": 0.3,
            "projectile_duration": 0.7,
            "windup": 0.2,
        },
        """
Add an "angry printer" that spits "paper sheets".

Beige office printer with a blinking red error light.

Medium health, stationary. It spits one sheet after a 0.2 second warning, again every 0.3 seconds. Sheets fly fast and
fall after 0.7 seconds.

One printer.
""",
        "paper_sheet",
    ),
    monster(
        "ice_cream_vendor",
        "ranged",
        1,
        {
            "health": "high",
            "speed": "medium",
            "wanders": True,
            "projectile_speed": "medium",
            "projectile_count": 3,
            "spread": "aimed",
            "projectile_radius": HEAD_SIZED,
            "damage": "normal",
        },
        """
Add an "ice cream vendor" with a striped paper hat and a cooler on a strap. He hurls "ice cream scoops" about the size
of the hero's head.

High health, medium speed, wandering about. Each attack is 3 scoops all aimed straight at the hero, at medium speed,
normal damage each.

One vendor.
""",
        "ice_cream_scoop",
    ),
    monster(
        "pigeon",
        "ranged",
        4,
        {
            "health": "tiny",
            "size": "small",
            "speed": "fast",
            "wanders": True,
            "projectile_speed": "very_slow",
            "projectile_duration": 1.2,
        },
        """
Add 4 "pigeon" monsters. Small grey city pigeons that drop "droppings".

Tiny health, fast, flapping around at random. Their droppings move very slowly and vanish after 1.2 seconds.
""",
        "dropping",
    ),
    monster(
        "space_marine_intern",
        "ranged",
        2,
        {
            "health": "medium",
            "speed": "fast",
            "chases_hero": False,
            "retreats_when_hero_near": True,
            "projectile_count": 3,
            "spread": "aimed",
            "projectile_speed": "medium",
            "moves_while_winding_up": True,
        },
        """
Add a "space marine intern": an oversized white helmet, ill-fitting armor, a blaster. It fires "blaster bolts".

Medium health, fast. Doesn't chase; backs away when the hero is near, and keeps moving while winding up. Fires 3 bolts
straight at the hero at medium speed.

2 interns.
""",
        "blaster_bolt",
    ),
    monster(
        "tumbleweed_witch",
        "ranged",
        1,
        {
            "health": "low",
            "speed": "medium",
            "projectile_speed": "slow",
            "projectile_radius": NEAR_HERO,
            "windup": "slow",
            "cooldown": "very_slow",
            "damage": 4,
            "trigger_range": ACROSS_ROOM,
        },
        """
Add a "tumbleweed witch": a desert witch with a tattered brown hat. She conjures "tumbleweeds" nearly as big as the
hero.

Low health, medium speed. From across the room she slowly conjures a tumbleweed that rolls slowly and does 4 damage.
After that she needs a very long break.

One witch.
""",
        "tumbleweed",
    ),
    monster(
        "knife_thrower",
        "ranged",
        1,
        {
            "health": "medium",
            "damage": 2,
            "projectile_count": 1,
            "spread": "aimed",
            "projectile_speed": "fast",
            "telegraph": True,
            "windup": 0.6,
            "distinct_poses": False,
        },
        """
Add a circus "knife thrower" with a sequined vest who throws "daggers".

Medium health. He flashes red for 0.6 seconds, then throws one fast dagger straight at the hero for 2 damage. No special
throwing sprite needed.

One.
""",
        "dagger",
    ),
    monster(
        "fire_juggling_imposter",
        "ranged",
        1,
        {
            "health": "medium",
            "speed": "slow",
            "chases_hero": True,
            "projectile_count": 3,
            "spread": 45,
            "projectile_speed": "slow",
            "damage": "normal",
            "telegraph": False,
        },
        """
Add a "fire juggling imposter": a guy who clearly can't juggle, singed eyebrows, holding torches. He fumbles "torches".

Medium health, stumbles slowly toward the hero. He fumbles 3 torches in a wide fan, 45 degrees apart, with no warning at
all. Slow torches, normal damage.

1.
""",
        "torch",
    ),
    monster(
        "lost_tourist",
        "none",
        2,
        {"health": "low", "speed": "slow", "wanders": True, "size": "medium"},
        """
Add 2 "lost tourist" characters. Harmless: they never attack.

Hawaiian shirt, sun hat, a camera and an unfolded map. About the hero's size.

They wander around slowly, clueless. Low health.
""",
    ),
    monster(
        "sleepy_sloth",
        "none",
        1,
        {"health": "high", "stands_still": True},
        """
Add a "sleepy sloth" that never attacks. Brown, with dark eye patches, eyes closed.

It has high health and doesn't move at all. Just one.
""",
    ),
    monster(
        "dairy_cow",
        "none",
        2,
        {"health": "super_high", "speed": "very_slow", "size": "very_large", "wanders": True, "chases_hero": False},
        """
Add a "dairy cow": black and white, pink udder, very big (about twice the hero's height or more). It's completely
harmless and never attacks.

It has super high health and ambles very slowly wherever it likes, never following the hero. Put 2 in the room.
""",
    ),
    monster(
        "balloon_dog",
        "none",
        3,
        {"health": 1, "size": "small", "speed": "medium", "chases_hero": True},
        """
Add 3 "balloon dog" pets: small, shiny, twisted balloons. They never attack.

1 health. They trot after the hero at medium speed like puppies.
""",
    ),
    monster(
        "robot_butler",
        "none",
        1,
        {"health": "medium", "speed": "medium", "chases_hero": True, "wanders": False},
        """
Add a "robot butler" with a bow tie and a silver tray. It never attacks.

Medium health. It follows the hero around at medium speed and never strays off. One butler.
""",
    ),
    monster(
        "rubber_duck",
        "none",
        4,
        {"health": "tiny", "size": "small", "stands_still": True},
        """
Add 4 "rubber duck" decorations: little yellow ducks. They just sit there, never move, never attack, and pop easily
(tiny health).
""",
    ),
    monster(
        "shy_accountant",
        "none",
        1,
        {"health": "low", "speed": "very_fast", "retreats_when_hero_near": True},
        """
Add a "shy accountant": sweater vest, thick glasses, clutching a calculator. He never attacks.

Low health. When the hero comes near he bolts away, very fast. One.
""",
    ),
    monster(
        "disco_ball_golem",
        "none",
        1,
        {"health": 20, "size": "large", "speed": "slow", "wanders": True},
        """
Add a "disco ball golem": a mirrored, sparkly body bigger than the hero. It's friendly and never attacks.

20 health, slowly grooving around at random. Just one.
""",
    ),
    monster(
        "yeti_hunter",
        "melee",
        1,
        {
            "health": "high",
            "damage": 2,
            "windup": "slow",
            "trigger_range": FEW_STEPS,
            "chases_hero": True,
            "speed": "medium",
        },
        """
Add a "yeti hunter" with a fur-lined parka, snow goggles and a big net on a pole.

High health, medium speed, tracks the hero. Swings the net from a few hero-heights away after a slow wind-up, for 2
damage.

One.
""",
    ),
    monster(
        "evil_twin_mascot",
        "melee",
        2,
        {
            "health": "medium",
            "size": "large",
            "speed": "slow",
            "damage": "normal",
            "windup": "medium",
            "cooldown": 2,
            "wanders": True,
        },
        """
Add 2 "evil twin mascot" monsters: giant-headed sports mascot costumes (bigger than the hero) with a creepy fixed grin.

Medium health, slow, wandering aimlessly. Medium wind-up hug that does normal damage, every 2 seconds.
""",
    ),
    monster(
        "swordfish_swordsman",
        "melee",
        1,
        {
            "health": "medium",
            "damage": "heavy",
            "windup": "fast",
            "cooldown": "medium",
            "retreats_when_hero_near": False,
            "moves_while_attacking": False,
        },
        """
Add a "swordfish swordsman": a man in a diving suit wielding a swordfish as a sword.

Medium health. He never backs off. Fast wind-up, heavy damage stab without stepping forward, medium cooldown.

1.
""",
    ),
    monster(
        "bubble_wizard",
        "ranged",
        2,
        {
            "health": "low",
            "speed": "slow",
            "projectile_speed": "very_slow",
            "projectile_radius": HALF_HERO,
            "projectile_duration": 5,
            "cooldown": "medium",
        },
        """
Add a "bubble wizard" in a light blue robe who blows "trap bubbles", about half as tall as the hero.

Low health, slow. The bubbles float very slowly and linger for 5 seconds. Medium cooldown.

2 wizards.
""",
        "trap_bubble",
    ),
    monster(
        "angry_scarecrow",
        "ranged",
        2,
        {
            "stands_still": True,
            "health": "medium",
            "projectile_count": 3,
            "spread": 12,
            "projectile_speed": "medium",
            "windup": "medium",
            "cooldown": "medium",
        },
        """
Add an "angry scarecrow" on a post, straw poking out, floppy hat. It flings "straw darts".

It can't move. Medium health. 3 darts in a fan 12 degrees apart, medium speed, medium wind-up and cooldown.

2.
""",
        "straw_dart",
    ),
    monster(
        "pirate_parrot",
        "ranged",
        2,
        {
            "size": "small",
            "health": "tiny",
            "speed": "very_fast",
            "retreats_when_hero_near": True,
            "projectile_speed": "medium",
            "windup": "fast",
        },
        """
Add 2 "pirate parrot" monsters, small red and blue parrots with tiny eyepatches that spit "crackers".

Tiny health, very fast, flit away if you get close. Fast wind-up, medium-speed crackers.
""",
        "cracker",
    ),
    monster(
        "mortar_gnome",
        "ranged",
        2,
        {
            "size": "small",
            "health": "low",
            "speed": "slow",
            "projectile_speed": "very_slow",
            "projectile_radius": HALF_HERO,
            "damage": "heavy",
            "windup": "slow",
            "telegraph": True,
        },
        """
Add a "mortar gnome": a small garden gnome with a red pointy hat and a tiny cannon, firing "gnome bombs" about half as
tall as the hero.

Low health, slow. A long, flashing red wind-up, then a very slow bomb that does heavy damage.

2 gnomes.
""",
        "gnome_bomb",
    ),
]

WEAPONS = [
    weapon(
        "t_shirt_cannon",
        "t_shirt",
        {
            "size": "large",
            "ammo": "low",
            "reload_time": "medium",
            "projectile_speed": "slow",
            "knockback": "large",
            "range": HALF_ROOM_RANGE,
        },
        """
Replace the pistol with a "t shirt cannon": a big silver tube painted in team colours, about as long as the hero is
tall. It fires rolled-up "t shirts".

It holds only a few, with a medium reload. Shirts fly slowly, go about half the room and knock monsters back a lot.
""",
    ),
    weapon(
        "leaf_blower",
        "leaf",
        {
            "ammo": "high",
            "time_between_shots": 0.08,
            "scatter": 12,
            "damage": 0.25,
            "knockback": "small",
            "range": QUARTER_ROOM,
        },
        """
Swap the pistol for a "leaf blower". Orange body, black tube. It spews "leaves".

Big tank, so lots of shots. A leaf every 0.08 seconds, straying up to 12 degrees either side of the aim. Each does 0.25
damage, pushes a little, and only reaches about a quarter of the room.
""",
    ),
    weapon(
        "pie_launcher",
        "pie",
        {"size": "large", "damage": 2, "area_of_effect": {"damage": 1}, "projectile_speed": "slow", "ammo": "medium"},
        """
Give the hero a "pie launcher" instead of the pistol. A wooden contraption with a spring plate, large (roughly hero
height). It throws "pies" with whipped cream on top.

A medium number of pies. They fly slowly, do 2 damage to what they hit, and splatter, dealing 1 damage to monsters
nearby.
""",
    ),
    weapon(
        "fish_cannon",
        "fish",
        {
            "area_of_effect": False,
            "size": "very_large",
            "damage": 3,
            "knockback": "large",
            "ammo": "low",
            "reload_time": "slow",
            "pierce": "none",
        },
        """
Add a "fish cannon" in place of the pistol. A very large barnacled cannon, longer than the hero is tall, that launches
whole "fish".

Few shots and a slow reload. Each fish does 3 damage, shoves monsters way back and stops at the first one it hits.

No explosion: only what it actually hits takes damage.
""",
    ),
    weapon(
        "rubber_chicken_launcher",
        "rubber_chicken",
        {"ammo": "medium", "projectile_speed": "medium", "ricochet": 2, "damage": 1},
        """
Replace the pistol with a "rubber chicken launcher": a red plastic launcher that fires yellow "rubber chickens".

Medium magazine, medium speed, 1 damage. The chickens bounce off walls twice before they stop.
""",
    ),
    weapon(
        "accordion",
        "polka_note",
        {
            "burst": False,
            "projectiles_per_shot": 5,
            "spread": 12,
            "projectile_speed": "slow",
            "time_between_shots": 0.5,
            "ammo": "high",
        },
        """
The hero now fights with an "accordion". Red with white keys. Each squeeze releases "polka notes".

5 notes per squeeze, fanned 12 degrees apart, drifting slowly. A squeeze every 0.5 seconds, and lots of squeezes before
it needs a breather.

One squeeze is one volley, not a burst.
""",
    ),
    weapon(
        "tuba",
        "honk",
        {
            "size": "very_large",
            "projectiles_per_shot": 1,
            "knockback": "large",
            "ammo": "low",
            "reload_time": "slow",
            "pierce": 3,
            "projectile_speed": "medium",
        },
        """
Replace the pistol with a "tuba", a huge brass tuba bigger than the hero. It blasts "honks": pale golden shockwaves.

One honk per shot, few shots, slow to reload. A honk travels at medium speed, passes through up to 3 monsters and blows
them far back.
""",
    ),
    weapon(
        "hair_dryer",
        "hot_puff",
        {
            "size": "small",
            "ammo": "high",
            "time_between_shots": 0.1,
            "range": QUARTER_ROOM,
            "damage_over_time": {"damage": 0.5, "interval": 0.5, "duration": 2},
            "damage": 0.25,
        },
        """
Give the hero a "hair dryer". Small pink dryer, no bigger than the old pistol. It blows "hot puffs".

Lots of puffs, one every 0.1 seconds, reaching about a quarter of the room. A puff does 0.25 damage and leaves the
monster scorched, losing 0.5 health every 0.5 seconds for 2 seconds.
""",
    ),
    weapon(
        "frying_pan",
        "fried_egg",
        {
            "size": "medium",
            "ammo": 4,
            "time_between_shots": 0.6,
            "damage": 1.5,
            "projectile_speed": "slow",
            "knockback": "small",
        },
        """
Replace the pistol with a "frying pan" that flips "fried eggs". A black skillet, a bit bigger than the pistol but
shorter than the hero.

4 eggs per carton, one flip every 0.6 seconds. Eggs fly slowly, do 1.5 damage and push a little.
""",
    ),
    weapon(
        "meatball_mortar",
        "meatball",
        {
            "scatter": 6,
            "ammo": 3,
            "reload_time": 2,
            "area_of_effect": {"damage": 2},
            "damage": 1,
            "range": HALF_ROOM_RANGE,
            "projectile_speed": "slow",
        },
        """
Add a "meatball mortar": a dented saucepan on a tripod that lobs "meatballs".

3 meatballs, 2 second reload. They travel slowly for about half the room. A hit does 1, and the sauce explosion does 2
to everything nearby.

Shots are not perfectly accurate: each strays randomly up to 6 degrees to either side.
""",
    ),
    weapon(
        "pizza_flinger",
        "pizza_slice",
        {
            "projectiles_per_shot": 8,
            "spread": "ring",
            "ammo": "low",
            "reload_time": "medium",
            "projectile_speed": "medium",
            "damage": 1,
        },
        """
Replace the pistol with a "pizza flinger", a wooden pizza paddle that sends out "pizza slices".

Each fling throws 8 slices in a ring all around the hero. Medium speed, 1 damage each. Only a few flings per pie, medium
reload.
""",
    ),
    weapon(
        "taco_launcher",
        "taco",
        {"ammo": "medium", "reload_time": "fast", "damage": 1, "scatter": 4, "projectile_speed": "medium"},
        """
Give the hero a "taco launcher" that shoots "tacos".

Medium capacity, quick reload. 1 damage, medium speed, and the shots stray up to 4 degrees off the aim.
""",
    ),
    weapon(
        "popcorn_gun",
        "popcorn",
        {
            "ammo": "high",
            "projectiles_per_shot": 4,
            "spread": 6,
            "damage": 0.25,
            "range": QUARTER_ROOM,
            "knockback": "none",
        },
        """
Swap the pistol for a "popcorn gun" with a striped red and white hopper. It fires fluffy "popcorn".

Lots of shots. Each shot is 4 pieces fanned 6 degrees apart, 0.25 damage each, no pushback, reaching about a quarter of
the room.
""",
    ),
    weapon(
        "ketchup_squirter",
        "ketchup_blob",
        {
            "damage_over_time": False,
            "size": "small",
            "damage": 0.5,
            "time_between_shots": 0.15,
            "projectile_speed": "slow",
            "ammo": "high",
            "reload_time": "fast",
            "range": HALF_ROOM_RANGE,
        },
        """
Replace the pistol with a "ketchup squirter": a small red squeeze bottle. It squirts "ketchup blobs".

Lots of squirts, one every 0.15 seconds, quick to refill. Slow blobs, 0.5 damage, about half the room of reach.

Ketchup does no damage over time.
""",
    ),
    weapon(
        "soda_shaker",
        "soda_burst",
        {
            "ammo": 1,
            "reload_time": "slow",
            "projectiles_per_shot": 12,
            "spread": 5,
            "projectile_speed": "fast",
            "knockback": "small",
        },
        """
Add a "soda shaker": a dented soda can the hero shakes and pops, spraying "soda bursts".

It's one big shot and then a slow reload. The pop sprays 12 bursts in a fan, 5 degrees apart, fast, with a small
knockback.
""",
    ),
    weapon(
        "champagne_bottle",
        "cork",
        {
            "size": "medium",
            "ammo": 1,
            "reload_time": "medium",
            "projectile_speed": "fast",
            "ricochet": 3,
            "damage": 3,
            "knockback": "large",
        },
        """
Replace the pistol with a "champagne bottle" (medium-sized, dark green with a gold label) that pops "corks".

One cork per bottle, medium time to grab the next. Corks are fast, hit for 3, knock back a lot and ricochet 3 times.
""",
    ),
    weapon(
        "glitter_gun",
        "glitter",
        {"ammo": "high", "scatter": 15, "time_between_shots": 0.05, "damage": 0.25, "projectile_speed": "medium"},
        """
Give the hero a "glitter gun" that is purple and very sparkly. It fires "glitter" flecks.

Holding the trigger fires every 0.05 seconds, spraying up to 15 degrees to either side. 0.25 damage, medium speed, huge
capacity.
""",
    ),
    weapon(
        "crayon_launcher",
        "crayon",
        {
            "ammo": "medium",
            "projectiles_per_shot": 3,
            "spread": 25,
            "damage": 1,
            "projectile_speed": "medium",
            "reload_time": "fast",
        },
        """
Replace the pistol with a "crayon launcher" shaped like a giant crayon box. It shoots "crayons".

3 crayons at once, 25 degrees apart. Medium magazine, fast reload, medium speed, 1 damage.
""",
    ),
    weapon(
        "paper_plane_launcher",
        "paper_plane",
        {"projectile_speed": "slow", "range": ROOM_WIDTH, "pierce": 2, "ammo": "medium", "time_between_shots": 0.4},
        """
Swap the pistol for a "paper plane launcher". It launches folded white "paper planes".

Planes glide slowly but a long way, about the width of the room, and can go through one monster into a second. Medium
stack, one plane every 0.4 seconds.
""",
    ),
    weapon(
        "rubber_band_gun",
        "rubber_band",
        {
            "scatter": 7,
            "size": "small",
            "damage": 0.5,
            "knockback": "none",
            "ammo": "high",
            "reload_time": "slow",
            "range": HALF_ROOM_RANGE,
        },
        """
Give the hero a "rubber band gun", a small wooden toy no bigger than the old pistol, firing "rubber bands".

It holds lots of bands but loading them back is slow. 0.5 damage, no knockback, about half the room of range.

Shots are not perfectly accurate: each strays randomly up to 7 degrees to either side.
""",
    ),
    weapon(
        "tennis_ball_machine",
        "serve_ball",
        {
            "size": "large",
            "ammo": "high",
            "time_between_shots": 0.3,
            "projectile_speed": "fast",
            "ricochet": 1,
            "damage": 0.75,
        },
        """
Replace the pistol with a "tennis ball machine", a large hopper on wheels about the hero's height. It launches fuzzy
yellow "serve balls".

Lots of balls, one every 0.3 seconds, fast. Each does 0.75 damage and bounces off one wall.
""",
    ),
    weapon(
        "golf_driver",
        "golf_shot",
        {
            "area_of_effect": False,
            "ammo": 1,
            "reload_time": 1.5,
            "projectile_speed": 700,
            "damage": 4,
            "range": ROOM_WIDTH,
        },
        """
Add a "golf driver" that whacks "golf shots".

1 ball on the tee, 1.5 seconds to set the next. The ball flies at 700 pixels per second for about the width of the room
and does 4 damage.

No explosion: only what it actually hits takes damage.
""",
    ),
    weapon(
        "hockey_stick",
        "puck",
        {
            "size": "very_large",
            "ricochet": 4,
            "pierce": "none",
            "projectile_speed": "fast",
            "ammo": "low",
            "knockback": "small",
        },
        """
Replace the pistol with a "hockey stick" that slaps "pucks". The stick is very long, well over the hero's height.

Only a few pucks. They're fast, bounce off walls 4 times, stop at the first monster and give it a small push.
""",
    ),
    weapon(
        "bowling_cannon",
        "bowling_ball",
        {
            "area_of_effect": False,
            "size": "very_large",
            "pierce": 6,
            "damage": 2,
            "projectile_speed": "slow",
            "knockback": "large",
            "ammo": 2,
            "reload_time": "slow",
        },
        """
Give the hero a "bowling cannon". A very large black cannon, longer than the hero is tall, that rolls "bowling balls".

2 balls and a slow reload. A ball rolls slowly, plows through up to 6 monsters, does 2 damage to each and sends them
flying.

No explosion: only what it actually hits takes damage.
""",
    ),
    weapon(
        "dodgeball_cannon",
        "dodgeball",
        {
            "ammo": "medium",
            "ricochet": 2,
            "knockback": "large",
            "projectile_speed": "medium",
            "time_between_shots": 0.5,
        },
        """
Replace the pistol with a "dodgeball cannon" painted like a gym mat. It fires red "dodgeballs".

Medium capacity, 0.5 seconds between throws, medium speed. Balls bounce off 2 walls and knock monsters back hard.
""",
    ),
    weapon(
        "yarn_cannon",
        "yarn_ball",
        {
            "scatter": 6,
            "ammo": "low",
            "damage_over_time": {"damage": 0.5, "interval": 1, "duration": 4},
            "projectile_speed": "slow",
            "damage": 0.5,
        },
        """
Add a "yarn cannon": a knitted cover over a stubby barrel, firing pink "yarn balls".

Few shots, slow balls. A hit does 0.5, then the tangled monster takes another 0.5 every second for 4 seconds.

Shots are not perfectly accurate: each strays randomly up to 6 degrees to either side.
""",
    ),
    weapon(
        "sock_slingshot",
        "stinky_sock",
        {
            "scatter": 8,
            "size": "medium",
            "damage": 0.5,
            "damage_over_time": {"damage": 0.5, "interval": 0.5, "duration": 3},
            "range": HALF_ROOM_RANGE,
            "ammo": "medium",
            "reload_time": "medium",
        },
        """
Replace the pistol with a "sock slingshot", medium-sized, a bit bigger than the pistol. It fires "stinky socks".

Medium number of socks, medium reload, about half the room of range. The sock does 0.5 and the stench does 0.5 every
half second for 3 seconds.

Shots are not perfectly accurate: each strays randomly up to 8 degrees to either side.
""",
    ),
    weapon(
        "plunger_crossbow",
        "plunger",
        {
            "ammo": 1,
            "reload_time": "fast",
            "damage": 2,
            "projectile_speed": "medium",
            "knockback": "small",
            "spread": "aimed",
        },
        """
Give the hero a "plunger crossbow" that shoots toilet "plungers", straight at the crosshair.

One at a time with a fast reload. 2 damage, medium speed, small push.
""",
    ),
    weapon(
        "spoon_catapult",
        "pea_clump",
        {
            "size": "small",
            "projectiles_per_shot": 3,
            "spread": 8,
            "range": QUARTER_ROOM,
            "damage": 0.5,
            "time_between_shots": 0.35,
        },
        """
Replace the pistol with a "spoon catapult": just a tiny bent spoon, smaller than half the hero. It flings "pea clumps".

3 clumps per flick, 8 degrees apart, 0.5 damage each, short range (about a quarter of the room). A flick every 0.35
seconds.
""",
    ),
    weapon(
        "marshmallow_gun",
        "marshmallow",
        {"knockback": "none", "damage": 0.5, "projectile_speed": "slow", "ammo": "high", "burst": False},
        """
Swap the pistol for a "marshmallow gun". Fluffy white "marshmallows".

High capacity. One marshmallow per trigger pull, no bursts. Slow, 0.5 damage, no knockback at all.
""",
    ),
    weapon(
        "gumball_machine",
        "gumball",
        {"projectiles_per_shot": 6, "spread": "ring", "ricochet": 2, "ammo": "medium", "time_between_shots": 0.8},
        """
Add a "gumball machine" the hero carries around (red base, glass globe). It dispenses "gumballs".

Each crank fires 6 gumballs in a ring around the hero; they bounce off 2 walls. Medium number of cranks, 0.8 seconds
apart.
""",
    ),
    weapon(
        "jelly_bean_blaster",
        "jelly_bean",
        {
            "burst": {"count": 4, "gap": 0.08},
            "damage": 0.5,
            "ammo": "medium",
            "projectile_speed": "fast",
            "reload_time": "medium",
        },
        """
Replace the pistol with a "jelly bean blaster" in candy colours firing "jelly beans".

One trigger pull rattles off 4 beans, 0.08 seconds apart. 0.5 damage each, fast, medium magazine and medium reload.
""",
    ),
    weapon(
        "candy_cane_rifle",
        "peppermint",
        {
            "ricochet": "none",
            "size": "large",
            "ammo": "low",
            "damage": 3,
            "projectile_speed": "fast",
            "range": ROOM_WIDTH,
            "pierce": 2,
        },
        """
Give the hero a "candy cane rifle": a long red and white striped rifle, about as long as the hero is tall. It fires
"peppermints".

Few shots, 3 damage, fast, range about the width of the room, and each peppermint can pass through into a second
monster.

Nothing bounces off walls.
""",
    ),
    weapon(
        "cupcake_cannon",
        "cupcake",
        {
            "area_of_effect": {"radius": 30, "damage": 1},
            "damage": 1,
            "ammo": "low",
            "projectile_speed": "medium",
            "reload_time": "medium",
        },
        """
Replace the pistol with a "cupcake cannon" with pink frosting trim. It launches "cupcakes".

Few cupcakes, medium reload, medium speed. A hit does 1 damage and the frosting blast does 1 damage within a 30 pixel
radius.
""",
    ),
    weapon(
        "donut_launcher",
        "donut",
        {"pierce": 4, "projectile_speed": "medium", "damage": 1, "ammo": "medium"},
        """
Add a "donut launcher". It flings glazed "donuts" with sprinkles.

Medium box. Donuts spin at medium speed, deal 1 damage and thread through up to 4 monsters.
""",
    ),
    weapon(
        "waffle_iron",
        "waffle",
        {"size": "medium", "ammo": 2, "reload_time": 3, "damage": 5, "projectile_speed": "slow", "knockback": "large"},
        """
Replace the pistol with a "waffle iron", medium-sized, somewhat shorter than the hero. It fires scalding "waffles".

Only 2 waffles and it takes 3 seconds to cook more. Slow, 5 damage, big knockback.
""",
    ),
    weapon(
        "toast_launcher",
        "toast",
        {"burst": {"count": 2, "gap": 0.15}, "ammo": "low", "reload_time": "fast", "range": HALF_ROOM_RANGE},
        """
Give the hero a "toast launcher", a chrome two-slot toaster. It pops "toast".

Each press pops 2 slices 0.15 seconds apart. Few presses before reloading, fast reload, about half the room of range.
""",
    ),
    weapon(
        "blender",
        "smoothie_splash",
        {
            "projectiles_per_shot": 10,
            "spread": "ring",
            "range": QUARTER_ROOM,
            "damage": 0.5,
            "ammo": "high",
            "knockback": "small",
        },
        """
Replace the pistol with a "blender" without its lid. It flings "smoothie splashes".

Each pulse sprays 10 splashes all around the hero. Short range (a quarter of the room), 0.5 damage, a small push, and
lots of pulses.
""",
    ),
    weapon(
        "watermelon_cannon",
        "watermelon",
        {
            "size": "very_large",
            "ammo": 1,
            "reload_time": 2.8,
            "damage": 4,
            "area_of_effect": {"damage": 2},
            "projectile_speed": "slow",
        },
        """
Add a "watermelon cannon": enormous, bigger than the hero, firing whole "watermelons".

1 melon, 2.8 seconds to reload. Slow. 4 damage on a direct hit, plus the burst does 2 to everything near it.
""",
    ),
    weapon(
        "corn_gatling",
        "corn_kernel",
        {
            "size": "large",
            "ammo": "high",
            "time_between_shots": 0.04,
            "scatter": 5,
            "damage": 0.25,
            "projectile_speed": "fast",
            "reload_time": "slow",
        },
        """
Replace the pistol with a "corn gatling", a large rotating gun made of corn cobs, about the hero's height. It shoots
"corn kernels".

A kernel every 0.04 seconds, huge magazine, slow reload. Fast kernels that stray up to 5 degrees, 0.25 damage each.
""",
    ),
    weapon(
        "carrot_crossbow",
        "carrot",
        {"damage": 2, "pierce": 3, "ammo": "low", "projectile_speed": "fast", "reload_time": "medium"},
        """
Give the hero a "carrot crossbow". It fires pointy "carrots".

Few carrots, medium reload. Fast, 2 damage, and a carrot skewers up to 3 monsters.
""",
    ),
    weapon(
        "onion_bazooka",
        "onion",
        {
            "area_of_effect": True,
            "damage_over_time": {"damage": 1, "interval": 1, "duration": 2},
            "ammo": "low",
            "reload_time": "slow",
        },
        """
Replace the pistol with an "onion bazooka" that fires big "onions".

Few shots, slow reload. Onions explode where they land, and a monster that gets hit keeps crying: 1 damage each second
for 2 seconds.
""",
    ),
    weapon(
        "chili_sprayer",
        "chili_flame",
        {
            "damage": 0.5,
            "damage_over_time": {"damage": 0.5, "interval": 0.5, "duration": 4},
            "scatter": 10,
            "range": QUARTER_ROOM,
            "time_between_shots": 0.1,
            "knockback": "none",
        },
        """
Add a "chili sprayer": a green bottle with a pepper logo that spits "chili flames".

One every 0.1 seconds, wobbling up to 10 degrees, reaching a quarter of the room, no knockback. 0.5 on hit, then 0.5
every half second for 4 seconds.
""",
    ),
    weapon(
        "egg_beater",
        "whisk_wire",
        {"size": "small", "ammo": "high", "burst": {"count": 5, "gap": 0.05}, "damage": 0.25, "scatter": 8},
        """
Swap the pistol for a small hand-cranked "egg beater", about the size of the old pistol, which flings "whisk wires".

Each crank flings 5 in a quick burst, 0.05 seconds apart, straying up to 8 degrees. 0.25 damage. Lots of cranks.
""",
    ),
    weapon(
        "record_flinger",
        "vinyl_record",
        {"ricochet": 5, "projectile_speed": "medium", "ammo": "medium", "reload_time": "medium", "damage": 1},
        """
Replace the pistol with a "record flinger". It throws black "vinyl records".

Medium crate, medium reload and speed. 1 damage. Records bounce off walls 5 times.
""",
    ),
    weapon(
        "boombox",
        "bass_wave",
        {
            "size": "large",
            "projectiles_per_shot": 3,
            "spread": "aimed",
            "knockback": "large",
            "time_between_shots": 0.7,
            "pierce": 5,
            "range": HALF_ROOM_RANGE,
        },
        """
Give the hero a "boombox", a large silver one carried on the shoulder, about as wide as the hero is tall. It pumps out
"bass waves".

Every 0.7 seconds, 3 waves straight along the aim. Each passes through up to 5 monsters, pushes hard and fades after
half the room.
""",
    ),
    weapon(
        "megaphone",
        "shout",
        {
            "size": "medium",
            "range": QUARTER_ROOM,
            "knockback": "large",
            "damage": 0.5,
            "ammo": "medium",
            "reload_time": "fast",
            "pierce": 4,
        },
        """
Replace the pistol with a "megaphone", medium-sized. It yells "shouts".

Medium number of shouts, fast reload. A shout only reaches a quarter of the room, does 0.5, goes through up to 4
monsters and throws them back.
""",
    ),
    weapon(
        "kazoo",
        "buzz",
        {"size": "small", "ammo": "high", "damage": 0.5, "projectile_speed": "slow", "scatter": 3},
        """
The hero's weapon is now a "kazoo". Tiny, no bigger than the pistol. It emits "buzzes".

Lots of buzzes. Slow, 0.5 damage, wobbling up to 3 degrees.
""",
    ),
    weapon(
        "fiddle",
        "screech",
        {"projectiles_per_shot": 3, "spread": 30, "time_between_shots": 0.45, "pierce": 2, "ammo": "medium"},
        """
Replace the pistol with a "fiddle" that plays "screeches".

3 screeches per stroke, 30 degrees apart, one stroke every 0.45 seconds. Each screech can hit 2 monsters. Medium number
of strokes.
""",
    ),
    weapon(
        "drumstick_launcher",
        "drumstick",
        {
            "burst": {"count": 3, "gap": 0.12},
            "projectile_speed": "fast",
            "damage": 1,
            "ammo": "high",
            "reload_time": "medium",
        },
        """
Give the hero a "drumstick launcher" that shoots wooden "drumsticks".

Ba-dum-tss: each pull fires 3 sticks, 0.12 seconds apart. Fast, 1 damage, lots of ammo, medium reload.
""",
    ),
    weapon(
        "paparazzi_camera",
        "flash",
        {
            "size": "small",
            "ammo": 3,
            "reload_time": "slow",
            "projectile_speed": "fast",
            "damage": 2,
            "range": QUARTER_ROOM,
            "pierce": 8,
        },
        """
Replace the pistol with a small "paparazzi camera" that fires "flashes".

3 flashes, slow recharge. A flash is fast, short ranged (a quarter of the room), does 2 damage and passes through up to
8 monsters.
""",
    ),
    weapon(
        "flashlight",
        "light_beam",
        {
            "size": "small",
            "damage": 0.5,
            "time_between_shots": 0.1,
            "pierce": 10,
            "projectile_speed": "fast",
            "ammo": "high",
            "reload_time": "slow",
        },
        """
Add a "flashlight" weapon: small, black. It projects short "light beams".

A beam every 0.1 seconds, lots of battery, slow to change batteries. Fast, 0.5 damage, and a beam goes through up to 10
monsters.
""",
    ),
    weapon(
        "magnifying_glass",
        "sunbeam",
        {
            "size": "large",
            "damage": 1,
            "damage_over_time": True,
            "projectile_speed": "fast",
            "ammo": "low",
            "time_between_shots": 1.0,
        },
        """
Replace the pistol with a "magnifying glass", a large one about as tall as the hero. It focuses "sunbeams".

Few uses, at most one per second. A sunbeam is fast, does 1 damage and sets the monster alight so it keeps taking
damage.
""",
    ),
    weapon(
        "hand_mirror",
        "reflection",
        {
            "size": "medium",
            "ricochet": 6,
            "damage": 1,
            "projectile_speed": "fast",
            "ammo": "medium",
            "reload_time": "medium",
        },
        """
Give the hero a "hand mirror" (medium-sized, gold frame) that throws "reflections".

Medium charges and reload. Fast, 1 damage, bouncing off walls and pillars 6 times.
""",
    ),
    weapon(
        "snow_globe",
        "snowflake",
        {
            "projectiles_per_shot": 12,
            "spread": "ring",
            "projectile_speed": "slow",
            "damage": 0.5,
            "ammo": "low",
            "reload_time": "slow",
        },
        """
Replace the pistol with a "snow globe". Shaking it releases "snowflakes".

12 snowflakes in a ring, drifting slowly, 0.5 damage each. Few shakes, slow to settle.
""",
    ),
    weapon(
        "umbrella_gun",
        "raindrop",
        {
            "projectiles_per_shot": 4,
            "spread": 7,
            "ammo": "medium",
            "range": HALF_ROOM_RANGE,
            "damage": 0.5,
            "projectile_speed": "medium",
        },
        """
Swap the pistol for an "umbrella gun": a closed black umbrella with a barrel in the tip, firing "raindrops".

4 drops per shot, 7 degrees apart, medium speed, 0.5 damage each, about half the room of range. Medium capacity.
""",
    ),
    weapon(
        "selfie_stick",
        "like",
        {
            "size": "very_large",
            "projectile_speed": "slow",
            "ammo": "high",
            "damage": 0.5,
            "knockback": "none",
            "burst": {"count": 3, "gap": 0.2},
        },
        """
Replace the pistol with a "selfie stick", very long, longer than the hero is tall, with a phone on the end. It posts
"likes": little red hearts.

Each tap sends 3 hearts 0.2 seconds apart. Slow, 0.5 damage, no knockback, lots of battery.
""",
    ),
    weapon(
        "tv_remote",
        "static_zap",
        {
            "scatter": 3,
            "burst": False,
            "size": "small",
            "time_between_shots": 0.25,
            "damage": 1,
            "projectile_speed": "fast",
            "ammo": "medium",
            "reload_time": "fast",
        },
        """
Give the hero a "tv remote" (small) that fires "static zaps".

One every 0.25 seconds, fast, 1 damage. Medium batteries, quick swap.

Each press is a single zap, never a burst.

Shots are not perfectly accurate: each strays randomly up to 3 degrees to either side.
""",
    ),
    weapon(
        "keyboard_blaster",
        "keycap",
        {"scatter": 7, "ammo": "high", "time_between_shots": 0.07, "damage": 0.5, "knockback": "none"},
        """
Replace the pistol with a "keyboard blaster". It rage-types and shoots "keycaps".

Lots of keys, one every 0.07 seconds, up to 7 degrees of scatter, 0.5 damage, no knockback.
""",
    ),
    weapon(
        "magnet_gun",
        "horseshoe_magnet",
        {"ammo": "low", "damage": 2, "knockback": "large", "projectile_speed": "medium", "range": ROOM_WIDTH},
        """
Add a "magnet gun" that fires red "horseshoe magnets".

Few magnets, medium speed, 2 damage, large knockback, range about the width of the room.
""",
    ),
    weapon(
        "tape_measure",
        "tape_end",
        {
            "size": "small",
            "range": QUARTER_ROOM,
            "projectile_speed": "fast",
            "damage": 1.5,
            "ammo": 1,
            "reload_time": 0.4,
        },
        """
Replace the pistol with a "tape measure", small and yellow, which snaps out its "tape end".

One snap, then 0.4 seconds to retract. Fast, 1.5 damage, short reach of about a quarter of the room.
""",
    ),
    weapon(
        "rivet_driver",
        "rivet",
        {
            "ricochet": "none",
            "size": "medium",
            "damage": 1.5,
            "time_between_shots": 0.18,
            "projectile_speed": "fast",
            "pierce": 2,
            "ammo": "high",
        },
        """
Give the hero a "rivet driver", a medium-sized yellow power tool firing "rivets".

Large cartridge, one rivet every 0.18 seconds. Fast, 1.5 damage, punches through one monster into a second.

Nothing bounces off walls.
""",
    ),
    weapon(
        "glue_gun",
        "glue_blob",
        {
            "scatter": 5,
            "projectile_speed": "slow",
            "damage_over_time": {"damage": 0.25, "interval": 0.5, "duration": 2},
            "damage": 0.5,
            "ammo": "medium",
            "reload_time": "slow",
        },
        """
Swap the pistol for a hot "glue gun" that squirts "glue blobs".

Medium number of sticks, slow reload, slow blobs. 0.5 damage on hit, then burns for 0.25 every half second over 2
seconds.

Shots are not perfectly accurate: each strays randomly up to 5 degrees to either side.
""",
    ),
    weapon(
        "paint_roller",
        "paint_splat",
        {
            "size": "large",
            "projectiles_per_shot": 5,
            "spread": 4,
            "range": QUARTER_ROOM,
            "knockback": "small",
            "time_between_shots": 0.6,
        },
        """
Replace the pistol with a "paint roller" on a long pole, about the hero's height. It flicks "paint splats".

A flick every 0.6 seconds throws 5 splats, 4 degrees apart, that only reach a quarter of the room and push a little.
""",
    ),
    weapon(
        "fire_extinguisher",
        "foam_puff",
        {
            "size": "medium",
            "knockback": "large",
            "damage": 0.25,
            "time_between_shots": 0.12,
            "scatter": 9,
            "ammo": "high",
            "range": HALF_ROOM_RANGE,
        },
        """
Add a "fire extinguisher" (medium-sized, red) as a weapon. It sprays "foam puffs".

A puff every 0.12 seconds, scattering up to 9 degrees, reaching about half the room. Hardly any damage (0.25) but a
large knockback. Big tank.
""",
    ),
    weapon(
        "toothpaste_cannon",
        "toothpaste_glob",
        {
            "scatter": 4,
            "damage": 2,
            "ammo": "medium",
            "projectile_speed": "medium",
            "reload_time": "medium",
            "knockback": "small",
        },
        """
Replace the pistol with a "toothpaste cannon" firing minty "toothpaste globs".

Everything is medium: capacity, reload, speed. 2 damage, small push.

Shots are not perfectly accurate: each strays randomly up to 4 degrees to either side.
""",
    ),
    weapon(
        "anchor_cannon",
        "anchor",
        {
            "area_of_effect": False,
            "size": "very_large",
            "ammo": 1,
            "reload_time": 3.5,
            "damage": 7,
            "pierce": 3,
            "projectile_speed": "slow",
            "knockback": "large",
        },
        """
Give the hero an "anchor cannon": a huge ship's cannon, far bigger than the hero, which fires iron "anchors".

1 anchor, 3.5 second reload. It's slow, does 7 damage, goes through up to 3 monsters and hurls them back.

No explosion: only what it actually hits takes damage.
""",
    ),
    weapon(
        "gem_scepter",
        "gem",
        {
            "ricochet": "none",
            "size": "large",
            "projectiles_per_shot": 3,
            "spread": 10,
            "damage": 1.5,
            "ammo": "medium",
            "reload_time": "medium",
        },
        """
Replace the pistol with a "gem scepter", a large golden rod about as long as the hero is tall. It casts "gems".

3 gems per cast, 10 degrees apart, 1.5 damage each. Medium charges, medium recharge.

Nothing bounces off walls.
""",
    ),
    weapon(
        "spell_tome",
        "rune",
        {
            "burst": {"count": 6, "gap": 0.1},
            "ammo": "low",
            "reload_time": "slow",
            "damage": 0.75,
            "scatter": 5,
            "projectile_speed": "medium",
        },
        """
Add a "spell tome": a floating leather book that spits "runes".

One reading releases 6 runes, 0.1 seconds apart, straying up to 5 degrees. 0.75 damage, medium speed. Few readings, slow
reload.
""",
    ),
    weapon(
        "tarot_deck",
        "tarot_card",
        {"projectiles_per_shot": 3, "spread": 20, "pierce": 2, "ammo": "medium", "projectile_speed": "medium"},
        """
Swap the pistol for a "tarot deck" that deals "tarot cards".

Past, present, future: 3 cards at once, 20 degrees apart, at medium speed. Each can cut through into a second monster.
Medium deck.
""",
    ),
    weapon(
        "crystal_ball",
        "vision_orb",
        {"projectile_speed": 150, "damage": 3, "range": ROOM_WIDTH, "ammo": 2, "reload_time": "medium"},
        """
Replace the pistol with a "crystal ball" that releases "vision orbs".

2 orbs, medium reload. They drift at only 150 pixels per second but go about the width of the room and hit for 3.
""",
    ),
    weapon(
        "voodoo_doll",
        "curse_pin",
        {
            "size": "medium",
            "damage": 0.5,
            "damage_over_time": {"damage": 1, "interval": 0.5, "duration": 3},
            "ammo": "low",
            "reload_time": "slow",
        },
        """
Give the hero a "voodoo doll" (medium-sized, burlap with button eyes) that flings "curse pins".

Few pins, slow reload. A pin does 0.5, then the curse does 1 damage every half second for 3 seconds.
""",
    ),
    weapon(
        "ankh_staff",
        "sun_ring",
        {
            "size": "very_large",
            "projectiles_per_shot": 5,
            "spread": "ring",
            "pierce": 3,
            "ammo": "low",
            "projectile_speed": "slow",
        },
        """
Replace the pistol with an "ankh staff", a very tall golden staff, well over the hero's height. It releases "sun rings".

5 rings spread all around the hero. Slow, each passes through up to 3 monsters. Few charges.
""",
    ),
    weapon(
        "trident",
        "water_spike",
        {
            "damage_over_time": False,
            "size": "very_large",
            "projectiles_per_shot": 3,
            "spread": "aimed",
            "damage": 1,
            "projectile_speed": "fast",
            "time_between_shots": 0.5,
        },
        """
Add a "trident" longer than the hero, which thrusts out "water spikes".

Each thrust fires 3 spikes straight along the aim. Fast, 1 damage each, 0.5 seconds between thrusts.

No lingering effect after a hit.
""",
    ),
    weapon(
        "moon_scythe",
        "crescent",
        {
            "size": "very_large",
            "pierce": 5,
            "damage": 2,
            "range": HALF_ROOM_RANGE,
            "ammo": "medium",
            "time_between_shots": 0.7,
        },
        """
Replace the pistol with a "moon scythe" bigger than the hero. Swinging it sends "crescents".

Medium charges, a swing every 0.7 seconds. A crescent does 2 damage, slices through up to 5 monsters and fades after
half the room.
""",
    ),
    weapon(
        "chakram",
        "spinning_ring",
        {"size": "medium", "ammo": 2, "ricochet": 4, "pierce": 3, "reload_time": "fast", "damage": 1.5},
        """
Give the hero a "chakram" (medium-sized steel hoop) throwing "spinning rings".

2 in hand, fast to get more. 1.5 damage, cuts through up to 3 monsters and ricochets 4 times.
""",
    ),
    weapon(
        "tomahawk",
        "hatchet",
        {
            "damage_over_time": False,
            "size": "medium",
            "damage": 3,
            "ammo": "low",
            "reload_time": 1,
            "projectile_speed": "medium",
            "range": HALF_ROOM_RANGE,
        },
        """
Swap the pistol for a "tomahawk", medium-sized, that throws "hatchets".

Few hatchets, 1 second to rearm. 3 damage, medium speed, half the room.

No bleeding or other damage over time.
""",
    ),
    weapon(
        "kunai_belt",
        "kunai",
        {
            "ricochet": "none",
            "size": "small",
            "burst": False,
            "time_between_shots": 0.12,
            "damage": 0.75,
            "projectile_speed": "fast",
            "ammo": "high",
            "reload_time": "fast",
        },
        """
Replace the pistol with a "kunai belt", a small strip of blades held in hand, throwing "kunai".

No bursts: hold the trigger and one flies every 0.12 seconds. Fast, 0.75 damage, many kunai, fast reload.

Nothing bounces off walls.
""",
    ),
    weapon(
        "gravity_gun",
        "gravity_well",
        {
            "size": "large",
            "area_of_effect": {"radius": 45, "damage": 1},
            "damage": 1,
            "projectile_speed": "slow",
            "ammo": 2,
            "reload_time": "slow",
            "knockback": "none",
        },
        """
Add a "gravity gun", a large dark device about the hero's height, which fires "gravity wells".

2 shots, slow recharge. A well drifts slowly, does 1 damage without pushing, and implodes for 1 damage in a 45 pixel
radius.
""",
    ),
    weapon(
        "shrink_ray",
        "shrink_beam",
        {
            "size": "medium",
            "damage": 1,
            "knockback": "none",
            "projectile_speed": "medium",
            "ammo": "medium",
            "range": "limited",
        },
        """
Replace the pistol with a "shrink ray", medium-sized with concentric rings. It zaps "shrink beams".

Medium charge, medium speed, 1 damage, no push. Beams shouldn't fly forever.
""",
    ),
    weapon(
        "antimatter_rifle",
        "antimatter_bolt",
        {
            "size": "very_large",
            "ammo": 1,
            "reload_time": "slow",
            "damage": 8,
            "projectile_speed": 1200,
            "pierce": 10,
            "range": ROOM_WIDTH,
        },
        """
Give the hero an "antimatter rifle": very long, black with magenta coils, longer than the hero is tall. It fires
"antimatter bolts".

One bolt, slow reload. 1200 pixels per second, 8 damage, passes through up to 10 monsters, range about the width of the
room.
""",
    ),
    weapon(
        "nanobot_dispenser",
        "nanobot_cloud",
        {
            "projectile_speed": "slow",
            "damage": 0.25,
            "damage_over_time": {"damage": 0.25, "interval": 0.25, "duration": 2},
            "ammo": "medium",
            "reload_time": "medium",
            "range": HALF_ROOM_RANGE,
        },
        """
Replace the pistol with a "nanobot dispenser" that releases "nanobot clouds".

Slow clouds, half the room of range, medium ammo and reload. 0.25 on contact, then 0.25 every quarter second for 2
seconds.
""",
    ),
    weapon(
        "sticky_bomb_gun",
        "sticky_bomb",
        {
            "area_of_effect": {"radius": 35, "damage": 3},
            "damage": 0.5,
            "ammo": 3,
            "reload_time": "slow",
            "time_between_shots": 0.6,
        },
        """
Swap the pistol for a "sticky bomb gun" that fires "sticky bombs".

3 bombs, 0.6 seconds apart, slow reload. 0.5 damage on contact, then a blast of 3 damage within 35 pixels.
""",
    ),
    weapon(
        "dynamite_bundle",
        "dynamite",
        {
            "size": "medium",
            "area_of_effect": {"damage": 4},
            "ammo": 1,
            "reload_time": 2,
            "projectile_speed": "slow",
            "range": QUARTER_ROOM,
        },
        """
Replace the pistol with a "dynamite bundle" (medium-sized, red sticks tied with twine). The hero tosses "dynamite".

One at a time, 2 seconds to light the next. Slow and short (a quarter of the room). The explosion does 4.
""",
    ),
    weapon(
        "lantern_flinger",
        "lantern",
        {
            "area_of_effect": {"damage": 1},
            "damage_over_time": {"damage": 1, "interval": 1, "duration": 3},
            "ammo": "low",
            "reload_time": "medium",
        },
        """
Add a "lantern flinger" that throws oil "lanterns".

Few lanterns, medium reload. They burst where they hit for 1 area damage, and a monster struck keeps burning: 1 per
second for 3 seconds.
""",
    ),
    weapon(
        "pepper_grinder",
        "peppercorn",
        {
            "size": "medium",
            "projectiles_per_shot": 7,
            "spread": 5,
            "scatter": 0,
            "damage": 0.25,
            "ammo": "medium",
            "range": QUARTER_ROOM,
        },
        """
Replace the pistol with a "pepper grinder", medium-sized wood, that blasts "peppercorns".

Each twist fires 7 in an even fan, 5 degrees apart, with no random scatter. 0.25 each, a quarter of the room, medium
number of twists.
""",
    ),
    weapon(
        "denture_launcher",
        "denture",
        {"scatter": 9, "projectile_speed": "medium", "ricochet": 1, "damage": 2, "ammo": "low", "reload_time": "fast"},
        """
Give the hero a "denture launcher" that fires chattering "dentures".

Few sets, fast reload, medium speed, 2 damage, one bounce off a wall.

Shots are not perfectly accurate: each strays randomly up to 9 degrees to either side.
""",
    ),
    weapon(
        "lawn_dart_launcher",
        "lawn_dart",
        {
            "size": "large",
            "damage": 2.5,
            "ammo": "medium",
            "reload_time": "medium",
            "scatter": 2,
            "knockback": "small",
        },
        """
Replace the pistol with a "lawn dart launcher", a large green tube about the hero's height firing "lawn darts".

Medium capacity and reload, up to 2 degrees of stray, 2.5 damage, small knockback.
""",
    ),
    weapon(
        "boot_catapult",
        "old_boot",
        {
            "scatter": 10,
            "knockback": "large",
            "damage": 1.5,
            "ammo": 1,
            "reload_time": "fast",
            "projectile_speed": "slow",
        },
        """
Add a "boot catapult" that flings "old boots".

One boot, quick to load another. Slow, 1.5 damage, and a real kick: large knockback.

Shots are not perfectly accurate: each strays randomly up to 10 degrees to either side.
""",
    ),
    weapon(
        "cactus_blaster",
        "cactus_spine",
        {
            "projectiles_per_shot": 8,
            "spread": "ring",
            "ammo": "high",
            "damage": 0.5,
            "time_between_shots": 0.4,
            "projectile_speed": "fast",
        },
        """
Swap the pistol for a "cactus blaster", a potted cactus held like a gun, shooting "cactus spines".

8 spines all around the hero every 0.4 seconds. Fast, 0.5 damage, lots of spines.
""",
    ),
    weapon(
        "laser_pointer",
        "red_dot",
        {
            "damage_over_time": False,
            "size": "small",
            "damage": 0.25,
            "time_between_shots": 0.06,
            "projectile_speed": 1000,
            "ammo": "high",
            "range": ROOM_WIDTH,
            "knockback": "none",
        },
        """
Replace the pistol with a "laser pointer", tiny. It shoots "red dots".

One every 0.06 seconds at 1000 pixels per second, across the whole width of the room. 0.25 damage, no knockback, lots of
battery.

The dots don't burn: no damage over time.
""",
    ),
    weapon(
        "ghost_vacuum",
        "spirit_ball",
        {
            "size": "large",
            "pierce": "none",
            "damage": 2,
            "projectile_speed": "medium",
            "ammo": 5,
            "reload_time": 2.2,
            "spread": "aimed",
        },
        """
Give the hero a "ghost vacuum": a bulky backpack hose, large (roughly hero height), that spits out trapped "spirit
balls".

5 balls, 2.2 second reload. Medium speed, 2 damage, straight at the crosshair, stopping at the first monster.
""",
    ),
    weapon(
        "bone_boomerang",
        "bone",
        {"ricochet": 3, "ammo": 1, "reload_time": 0.8, "damage": 2, "range": ROOM_WIDTH},
        """
Replace the pistol with a "bone boomerang" that hurls a "bone".

One throw, 0.8 seconds to ready the next. 2 damage, bounces off walls 3 times, travels about the width of the room.
""",
    ),
    weapon(
        "rainbow_cannon",
        "rainbow_arc",
        {
            "size": "very_large",
            "projectiles_per_shot": 7,
            "spread": 6,
            "pierce": 2,
            "ammo": "low",
            "reload_time": "slow",
            "projectile_speed": "medium",
        },
        """
Add a "rainbow cannon", enormous and bigger than the hero, that fires "rainbow arcs".

7 arcs, one for each colour, 6 degrees apart. Medium speed, each passes into a second monster. Few shots, slow reload.
""",
    ),
    weapon(
        "clarinet_blowpipe",
        "reed_dart",
        {
            "scatter": 2,
            "damage": 1,
            "projectile_speed": "fast",
            "time_between_shots": 0.3,
            "ammo": "medium",
            "knockback": "none",
        },
        """
Replace the pistol with a "clarinet blowpipe" that puffs "reed darts".

Medium number of darts, one every 0.3 seconds. Fast, 1 damage, no knockback.

Shots are not perfectly accurate: each strays randomly up to 2 degrees to either side.
""",
    ),
    weapon(
        "bubble_wrap_shotgun",
        "air_pop",
        {
            "size": "large",
            "projectiles_per_shot": 6,
            "spread": 9,
            "range": QUARTER_ROOM,
            "knockback": "large",
            "ammo": 2,
            "reload_time": 1.8,
        },
        """
Give the hero a "bubble wrap shotgun", large (about the hero's height) and wrapped in plastic. It fires "air pops".

2 shots, 1.8 second reload. 6 pops in a fan, 9 degrees apart, short range of a quarter of the room, big knockback.
""",
    ),
    weapon(
        "beehive_staff",
        "angry_wasp",
        {
            "size": "very_large",
            "burst": {"count": 8, "gap": 0.06},
            "scatter": 20,
            "damage": 0.5,
            "ammo": "low",
            "reload_time": "slow",
        },
        """
Add a "beehive staff", a very long stick, longer than the hero is tall, with a hive on top. It releases "angry wasps".

Each pull lets out 8 wasps, 0.06 seconds apart, veering up to 20 degrees. 0.5 damage each. Few pulls, slow reload.
""",
    ),
    weapon(
        "stapler_remover",
        "claw_clip",
        {"size": "small", "damage": 1, "ammo": "low", "reload_time": "fast", "range": HALF_ROOM_RANGE},
        """
Replace the pistol with a "stapler remover", tiny, that snaps out "claw clips".

Few clips, fast reload, 1 damage, about half the room.
""",
    ),
    weapon(
        "pinball_plunger",
        "pinball",
        {"ricochet": 8, "projectile_speed": "fast", "damage": 0.5, "ammo": 3, "knockback": "small"},
        """
Swap the pistol for a "pinball plunger" that launches steel "pinballs".

3 balls. Fast, 0.5 damage, a small push, and they bounce off walls and pillars 8 times.
""",
    ),
    weapon(
        "sneeze_powder_puffer",
        "sneeze_cloud",
        {
            "projectile_speed": "slow",
            "area_of_effect": {"radius": 25, "damage": 0.5},
            "damage": 0.5,
            "ammo": "high",
            "time_between_shots": 0.4,
        },
        """
Add a "sneeze powder puffer", a squeeze bulb that puffs out "sneeze clouds".

Lots of puffs, one every 0.4 seconds. Slow. 0.5 damage on a hit and 0.5 more to anything within 25 pixels.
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
        out = HERE / area / "requests_cc_sonnet.jsonl"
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
