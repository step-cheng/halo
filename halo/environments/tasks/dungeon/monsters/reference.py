"""Reference solutions for the monsters families: exact edits to the base game, parametrised by a task's params."""

from __future__ import annotations

import re
from typing import Any

from halo.environments.tasks.dungeon.edits import CONFIG, add_config, replace_once, set_config
from halo.environments.tasks.dungeon.task import Files

TROLL = "src/dungeon/sim/ai/troll.py"
STATE = "src/dungeon/sim/state.py"
BLOCKS = {"wolf": "WOLF = MonsterConfig(", "troll": "TROLL = MonsterConfig("}


def _in_block(files: Files, kind: str, old: str, new: str) -> None:
    """Replace ``old``, which must occur exactly once in config.py's MonsterConfig for ``kind``."""
    text = files[CONFIG]
    start = text.index(BLOCKS[kind])
    end = text.index("\n)\n", start)
    body = text[start:end]
    if body.count(old) != 1:
        raise ValueError(
            f"reference edit expects exactly one {old!r} in {kind}'s MonsterConfig, found {body.count(old)}"
        )
    files[CONFIG] = text[:start] + body.replace(old, new) + text[end:]


def _field(files: Files, kind: str, field: str, value: str) -> None:
    """Set a ``field=...,`` line of ``kind``'s MonsterConfig."""
    text = files[CONFIG]
    start = text.index(BLOCKS[kind])
    end = text.index("\n)\n", start)
    body = text[start:end]
    pattern = re.compile(rf"^(    {field}=)(.+),$", re.M)
    if len(pattern.findall(body)) != 1:
        raise ValueError(f"{kind}'s MonsterConfig sets {field} other than once in {CONFIG}")
    files[CONFIG] = text[:start] + pattern.sub(lambda m: f"{m.group(1)}{value},", body) + text[end:]


def speed(files: Files, kind: str, value: float) -> None:
    _field(files, kind, "speed", repr(float(value)))


def hurtbox(files: Files, kind: str, width: float, height: float) -> None:
    """A hurtbox of the given size, centred left to right with its bottom edge at the monster's feet."""
    _field(files, kind, "hurt", f"BoxDef({width!r}, {height!r}, 0, {-height / 2!r})")


def attack(files: Files, kind: str, field: str, value: Any) -> None:
    set_config(files, {"wolf": "WolfAttackConfig", "troll": "TrollAttackConfig"}[kind], field, value)


def bite_size(files: Files, width: float, height: float) -> None:
    replace_once(
        files,
        CONFIG,
        "    bite: BoxDef = BoxDef(15, 12)  # size of the bite hitbox\n",
        f"    bite: BoxDef = BoxDef({width!r}, {height!r})  # size of the bite hitbox\n",
    )


def troll_cooldown(files: Files, lo: float, hi: float) -> None:
    replace_once(
        files,
        CONFIG,
        "    cooldown: tuple[float, float] = (1.8, 2.5)  # uniform random after firing\n",
        f"    cooldown: tuple[float, float] = ({lo!r}, {hi!r})  # uniform random after firing\n",
    )


# --------------------------------------------------------------------------- behaviour tables
WOLF_STOP = "                    IntentOption(IntentKind.STOP, 15, duration=(0.3, 0.8)),\n"
WOLF_OPTIONS = (
    "                    IntentOption(IntentKind.CHASE, 55, jitter_deg=40),\n"
    "                    IntentOption(IntentKind.STRAFE, 20),\n"
    "                    IntentOption(IntentKind.WANDER, 10),\n" + WOLF_STOP
)


def wolf_no_pause(files: Files) -> None:
    """The wolf's hunt without its stop option; the others keep their weights."""
    _in_block(files, "wolf", WOLF_STOP, "")


def wolf_direct(files: Files) -> None:
    """The wolf's hunt as a single straight chase."""
    _in_block(
        files, "wolf", WOLF_OPTIONS, "                    IntentOption(IntentKind.CHASE, 1.0, jitter_deg=0.0),\n"
    )


def troll_range(files: Files, shift: float) -> None:
    """Every distance band edge of the troll moved by ``shift`` pixels."""
    near, far = 180.0 + shift, 330.0 + shift
    for name, lo, hi in (("close", "0.0", "180.0"), ("preferred", "180.0", "330.0"), ("far", "330.0", 'float("inf")')):
        new_lo = {"close": "0.0", "preferred": repr(near), "far": repr(far)}[name]
        new_hi = {"close": repr(near), "preferred": repr(far), "far": 'float("inf")'}[name]
        _in_block(
            files,
            "troll",
            f'                "{name}",\n                {lo},\n                {hi},\n',
            f'                "{name}",\n                {new_lo},\n                {new_hi},\n',
        )


def troll_no_retreat(files: Files) -> None:
    """The troll strafes where it would have retreated, with the same odds."""
    _in_block(
        files,
        "troll",
        "                    IntentOption(IntentKind.RETREAT, 60, jitter_deg=35),\n",
        "                    IntentOption(IntentKind.STRAFE, 60),\n",
    )


# --------------------------------------------------------------------------- more arrows (code)
SPREAD_FIRE = """def _fire_arrow(
    state: GameState, monster: Monster, a: TrollAttackConfig, bow: Vec2, events: list[Event]
) -> None:
    count = a.arrow_count
    for i in range(count):
        offset = 0.0 if count == 1 else -a.spread_deg / 2 + i * a.spread_deg / (count - 1)
        direction = monster.facing.rotated(math.radians(offset))
        pid = state.new_id()
        state.projectiles.append(
            Projectile(
                id=pid,
                kind="arrow",
                team=Team.MONSTER,
                pos=bow,
                vel=direction * a.arrow_speed,
                radius=a.arrow_radius,
                damage=a.arrow_damage,
                lifetime=a.arrow_lifetime,
                origin=bow,
                source_id=monster.id,
                source_kind=monster.kind,
            )
        )
        events.append(ArrowFired(monster.id, pid, bow, direction))
"""


def spread(files: Files, count: int, angle: float) -> None:
    """Each shot is ``count`` arrows fanned evenly over ``angle`` degrees around the aim."""
    add_config(files, "TrollAttackConfig", f"arrow_count: int = {count}  # arrows per shot, fanned around the aim")
    add_config(files, "TrollAttackConfig", f"spread_deg: float = {float(angle)!r}  # first to last arrow of a shot")
    text = files[TROLL]
    files[TROLL] = text[: text.index("def _fire_arrow(")] + SPREAD_FIRE
    replace_once(files, TROLL, "import random\n", "import math\nimport random\n")


BURST_THINK = """        # ACTIVE: waiting between the arrows of a burst
        if monster.attack_phase is AttackPhase.ACTIVE:
            monster.vel = ZERO
            monster.attack_timer = tick(monster.attack_timer, dt, eps)
            if monster.attack_timer <= 0.0:
                if aim.length_sq() > 0.0:
                    monster.facing = aim
                _fire_arrow(state, monster, a, bow, events)
                _next_shot(state, monster, a)
            return

        # DRAW
        monster.vel = ZERO
        monster.attack_timer = tick(monster.attack_timer, dt, eps)
        if monster.attack_timer > a.aim_lock + eps and aim.length_sq() > 0.0:
            monster.facing = aim
        if monster.attack_timer <= 0.0:
            _fire_arrow(state, monster, a, bow, events)
            monster.shots_left = a.burst_count
            _next_shot(state, monster, a)

"""
NEXT_SHOT = '''

def _next_shot(state: GameState, monster: Monster, a: TrollAttackConfig) -> None:
    """After an arrow: wait for the next one of the burst, or start the cooldown after the last."""
    monster.shots_left -= 1
    if monster.shots_left > 0:
        monster.attack_phase = AttackPhase.ACTIVE
        monster.attack_timer = a.burst_interval
        return
    lo, hi = a.cooldown
    monster.attack_cooldown = state.rng.uniform(lo, hi)
    monster.attack_phase = AttackPhase.MOVE
'''


def burst(files: Files, count: int, interval: float) -> None:
    """Each shot is ``count`` arrows, ``interval`` seconds apart, each aimed as it leaves; the cooldown starts after the
    last."""
    add_config(files, "TrollAttackConfig", f"burst_count: int = {count}  # arrows per shot, one after another")
    add_config(files, "TrollAttackConfig", f"burst_interval: float = {float(interval)!r}  # seconds between them")
    replace_once(
        files,
        STATE,
        "    knockback_timer: float = 0.0  # time left in the knockback decay\n",
        "    knockback_timer: float = 0.0  # time left in the knockback decay\n"
        "    shots_left: int = 0  # arrows left in a troll's burst\n",
    )
    text = files[TROLL]
    start = text.index("        # DRAW\n")
    end = text.index("    def after_move(")
    files[TROLL] = (text[:start] + BURST_THINK + text[end:]).rstrip("\n") + "\n" + NEXT_SHOT
