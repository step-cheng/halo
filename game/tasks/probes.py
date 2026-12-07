"""Behaviour probes: fixed scenes in the headless simulation, each measuring one property of the
game.

``fingerprint(cfg)`` runs every probe on the importable game code with ``cfg``. The generator
fingerprints a task's reference config on the original game; the verifier fingerprints the edited
game's ``DEFAULT_CONFIG``, and
``compare`` checks the two key by key. Probes only use the APIs the game's own tests pin.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from dataclasses import dataclass, replace
from itertools import pairwise
from typing import Any

from dungeon.config import GameConfig
from dungeon.geometry import Vec2
from dungeon.input import InputState
from dungeon.sim.ai.registry import brain_for
from dungeon.sim.ai.wolf import bite_hitbox
from dungeon.sim.combat import hero_hurtbox
from dungeon.sim.events import AttackTelegraphStarted, Event, HeroHurt, MonsterHurt
from dungeon.sim.state import AttackPhase, GameState, Monster, Projectile, Team
from dungeon.sim.world import World

CENTER = Vec2(160.0, 100.0)  # open floor: no wall or pillar within 60 px
FAR_HERO = Vec2(160.0, 280.0)
IDLE = InputState(aim=Vec2(160.0, 0.0))
HERO_HP = 1_000_000  # the hero never dies in a probe
NEVER = 1e9  # an attack cooldown that never runs out
PROBE_BULLET_SPEED = 600.0
PROBE_BULLET_RADIUS = 0.01
EDGE_REFINE_STEPS = 7  # bisection steps after a 1 px scan: edges to 1/128 px
HUNT_POINTS = (Vec2(60.0, 60.0), Vec2(260.0, 260.0), Vec2(260.0, 60.0), Vec2(60.0, 260.0))
BACKOFF_DISTANCES = (60.0, 100.0, 140.0)
# (troll x, side the hero stands on, row y): rows clear of the pillars, room to back off toward the
# wall.
BACKOFF_SPOTS = ((70.0, 1.0, 60.0), (250.0, -1.0, 60.0), (70.0, 1.0, 230.0), (250.0, -1.0, 230.0))
# Long enough for 18+ cooldown samples at the slowest troll cooldown a task asks for.
VOLLEY_SECONDS = 90.0
MOVING_SPEED = 10.0  # px/s: slower than this counts as standing still
MOVEMENT_SEEDS = tuple(range(24))


# ---------------------------------------------------------------------------- scenes


def _scene(cfg: GameConfig, seed: int, hero_pos: Vec2) -> tuple[World, GameState]:
    """A fresh game with no monsters or projectiles and the hero at ``hero_pos``."""
    world = World(cfg)
    state = world.reset(seed)
    state.monsters = []
    state.projectiles = []
    state.hero.pos = hero_pos
    state.hero.hp = HERO_HP
    return world, state


def _spawn(state: GameState, cfg: GameConfig, kind: str, pos: Vec2) -> Monster:
    mcfg = cfg.monster(kind)
    monster = Monster(id=state.new_id(), kind=kind, pos=pos, hp=mcfg.hp)
    brain_for(kind).on_spawn(monster, mcfg, state.rng)
    state.monsters.append(monster)
    return monster


def _step(world: World, state: GameState) -> list[Event]:
    events = world.step(state, IDLE)
    state.hero.hp = HERO_HP
    return events


def _frozen(cfg: GameConfig, kind: str) -> GameConfig:
    """``cfg`` with ``kind``'s move speed set to 0, so it holds still unless an attack moves it."""
    return replace(
        cfg, monsters=tuple(replace(m, speed=0.0) if m.kind == kind else m for m in cfg.monsters)
    )


# ---------------------------------------------------------------------------- probes


def _spawned_hp(cfg: GameConfig, kind: str) -> int:
    """HP of a ``kind`` as the game spawns it."""
    for monster in World(cfg).reset(0).monsters:
        if monster.kind == kind:
            return monster.hp
    _world, state = _scene(cfg, 0, FAR_HERO)
    return _spawn(state, cfg, kind, CENTER).hp


def _top_speed(cfg: GameConfig, kind: str) -> float:
    """Fastest per-step movement of a ``kind`` walking freely, in px/s."""
    dt = cfg.sim.dt
    best = 0.0
    for seed in MOVEMENT_SEEDS:
        world, state = _scene(cfg, seed, FAR_HERO)
        monster = _spawn(state, cfg, kind, CENTER)
        monster.attack_cooldown = NEVER
        for _ in range(150):
            before = monster.pos
            _step(world, state)
            # Near the hero, the hero's body shoves the monster: that is not its own speed.
            clear = (state.hero.pos - monster.pos).length() > 40.0
            if (
                clear
                and monster.attack_phase is AttackPhase.MOVE
                and monster.knockback_timer <= 0.0
            ):
                best = max(best, (monster.pos - before).length() / dt)
    return best


def _bullet_hits(cfg: GameConfig, kind: str, start: Vec2, direction: Vec2) -> bool:
    """Whether a thin bullet fired from ``start`` along ``direction`` hits a still ``kind`` at "
    "CENTER."""
    frozen = _frozen(cfg, kind)
    world, state = _scene(frozen, 0, FAR_HERO)
    monster = _spawn(state, frozen, kind, CENTER)
    monster.attack_cooldown = NEVER
    state.projectiles.append(
        Projectile(
            id=state.new_id(),
            kind="bullet",
            team=Team.HERO,
            pos=start,
            vel=direction * PROBE_BULLET_SPEED,
            radius=PROBE_BULLET_RADIUS,
            damage=1,
            lifetime=1.0,
            origin=start,
            source_id=state.hero.id,
            source_kind="hero",
        )
    )
    for _ in range(40):
        events = _step(world, state)
        if any(isinstance(e, MonsterHurt) for e in events):
            return True
        if not state.projectiles:
            return False
    return False


def _boundary(hits: Callable[[float], bool], miss: float, hit: float) -> float:
    for _ in range(EDGE_REFINE_STEPS):
        mid = (miss + hit) / 2
        if hits(mid):
            hit = mid
        else:
            miss = mid
    return (miss + hit) / 2


def _edges(hits: Callable[[float], bool], lo: float, hi: float) -> tuple[float, float] | None:
    """First and last coordinate in [lo, hi] where ``hits`` holds: a 1 px scan, then bisection."""
    inside = [lo + i for i in range(int(hi - lo) + 1) if hits(lo + i)]
    if not inside:
        return None
    return _boundary(hits, inside[0] - 1, inside[0]), _boundary(hits, inside[-1] + 1, inside[-1])


def _hurtbox(cfg: GameConfig, kind: str) -> list[float] | None:
    """[left, top, right, bottom] of the area bullets hit, relative to the monster's position."""
    across = _edges(
        lambda y: _bullet_hits(cfg, kind, Vec2(CENTER.x - 60.0, y), Vec2(1.0, 0.0)),
        CENTER.y - 60.0,
        CENTER.y + 20.0,
    )
    down = _edges(
        lambda x: _bullet_hits(cfg, kind, Vec2(x, CENTER.y - 64.0), Vec2(0.0, 1.0)),
        CENTER.x - 40.0,
        CENTER.x + 40.0,
    )
    if across is None or down is None:
        return None
    top, bottom = across
    left, right = down
    return [left - CENTER.x, top - CENTER.y, right - CENTER.x, bottom - CENTER.y]


def _bite_box(cfg: GameConfig) -> list[float]:
    """[left, top, right, bottom] of the wolf's bite for a wolf at the origin facing right."""
    wolf = Monster(id=1, kind="wolf", pos=Vec2(0.0, 0.0), hp=1)
    box = bite_hitbox(wolf, cfg.monster("wolf").attack)  # type: ignore[arg-type]
    return [box.x0, box.y0, box.x1, box.y1]


def _runs(phases: list[AttackPhase]) -> list[tuple[AttackPhase, int]]:
    runs: list[tuple[AttackPhase, int]] = []
    for phase in phases:
        if runs and runs[-1][0] is phase:
            runs[-1] = (phase, runs[-1][1] + 1)
        else:
            runs.append((phase, 1))
    return runs


def _wolf_cycle(cfg: GameConfig) -> dict[str, Any]:
    """A still wolf next to an idle hero: the length of each attack phase in steps, and the bite's "
    "damage."""
    frozen = _frozen(cfg, "wolf")
    world, state = _scene(frozen, 0, CENTER + Vec2(18.0, 0.0))
    wolf = _spawn(state, frozen, "wolf", CENTER)
    phases: list[AttackPhase] = []
    damage = None
    for _ in range(round(8.0 / cfg.sim.dt)):
        for event in _step(world, state):
            if isinstance(event, HeroHurt) and event.source_kind == "wolf" and damage is None:
                damage = event.damage
        phases.append(wolf.attack_phase)
    runs = _runs(phases)
    lengths: dict[str, int | None] = {
        "windup": None,
        "lunge": None,
        "recover": None,
        "cooldown": None,
    }
    order = [
        (AttackPhase.WINDUP, "windup"),
        (AttackPhase.ACTIVE, "lunge"),
        (AttackPhase.RECOVER, "recover"),
        (AttackPhase.MOVE, "cooldown"),
    ]
    complete = runs[:-1]  # the last run may be cut off by the end of the probe
    for (phase, name), run in zip(order, complete, strict=False):
        if run[0] is not phase:
            break
        lengths[name] = run[1]
    return {
        "wolf.windup_ticks": lengths["windup"],
        "wolf.lunge_ticks": lengths["lunge"],
        "wolf.recover_ticks": lengths["recover"],
        "wolf.cooldown_ticks": lengths["cooldown"],
        "wolf.bite_damage": damage,
    }


def _signed_angle_deg(a: Vec2, b: Vec2) -> float:
    """The angle from ``a`` to ``b`` in degrees, positive clockwise on screen (y points down)."""
    return math.degrees(math.atan2(a.cross(b), a.dot(b)))


@dataclass
class _Arrow:
    tick: int
    origin: Vec2
    vel: Vec2
    radius: float


def _troll_volleys(cfg: GameConfig) -> dict[str, Any]:
    """A still troll shooting at an idle hero 130 px away, with a clear line of sight, for "
    "VOLLEY_SECONDS."""
    dt = cfg.sim.dt
    frozen = _frozen(cfg, "troll")
    world, state = _scene(frozen, 0, Vec2(160.0, 230.0))
    troll = _spawn(state, frozen, "troll", CENTER)
    target = hero_hurtbox(state.hero, frozen).center
    telegraphs: list[int] = []
    arrows: list[_Arrow] = []
    seen: set[int] = set()
    damage = None
    for tick in range(round(VOLLEY_SECONDS / dt)):
        for event in _step(world, state):
            if isinstance(event, AttackTelegraphStarted) and event.monster_id == troll.id:
                telegraphs.append(tick)
            elif isinstance(event, HeroHurt) and event.source_kind == "troll" and damage is None:
                damage = event.damage
        for p in state.projectiles:
            if p.team is Team.MONSTER and p.source_id == troll.id and p.id not in seen:
                seen.add(p.id)
                arrows.append(_Arrow(tick, p.origin, p.vel, p.radius))

    # (telegraph tick, the next telegraph's tick, the arrows between them), for every complete
    # volley.
    volleys = [
        (start, end, [a for a in arrows if start <= a.tick < end])
        for start, end in pairwise(telegraphs)
    ]
    volleys = [v for v in volleys if v[2]]
    result: dict[str, Any] = {
        "troll.draw_ticks": None,
        "troll.arrows_per_volley": None,
        "troll.volley_offsets_deg": None,
        "troll.burst_gap_ticks": None,
        "troll.cooldown_s": None,
        "troll.arrow_speed": None,
        "troll.arrow_radius": None,
        "troll.arrow_damage": damage,
    }
    if not volleys:
        return result
    start, _, first = volleys[0]
    aim = target - first[0].origin
    counts = [len(v[2]) for v in volleys]
    cooldowns = [(end - shots[-1].tick) * dt for _, end, shots in volleys]
    result["troll.draw_ticks"] = first[0].tick - start
    result["troll.arrows_per_volley"] = [min(counts), max(counts)]
    result["troll.volley_offsets_deg"] = sorted(_signed_angle_deg(aim, a.vel) for a in first)
    result["troll.burst_gap_ticks"] = [b.tick - a.tick for a, b in pairwise(first)]
    result["troll.cooldown_s"] = [min(cooldowns), max(cooldowns)]
    result["troll.arrow_speed"] = first[0].vel.length()
    result["troll.arrow_radius"] = first[0].radius
    return result


def _wolf_hunt(cfg: GameConfig) -> dict[str, float | None]:
    """A wolf that never attacks chases an idle hero who jumps to a new corner whenever it gets
    close.

    ``pause_fraction``: share of steps it stands still. ``directness``: mean cosine between its
    movement and the direction to the hero while it moves.
    """
    dt = cfg.sim.dt
    still = moving = 0
    directness = 0.0
    for seed in MOVEMENT_SEEDS:
        world, state = _scene(cfg, seed, HUNT_POINTS[0])
        wolf = _spawn(state, cfg, "wolf", CENTER)
        wolf.attack_cooldown = NEVER
        corner = 0
        for _ in range(round(15.0 / dt)):
            if (state.hero.pos - wolf.pos).length() < 40.0:
                corner = (corner + 1) % len(HUNT_POINTS)
                state.hero.pos = HUNT_POINTS[corner]
            to_hero = (state.hero.pos - wolf.pos).normalized()
            before = wolf.pos
            _step(world, state)
            velocity = (wolf.pos - before) * (1.0 / dt)
            if velocity.length() < MOVING_SPEED:
                still += 1
            else:
                moving += 1
                directness += velocity.normalized().dot(to_hero)
    total = still + moving
    return {
        "wolf.pause_fraction": still / total if total else None,
        "wolf.directness": directness / moving if moving else None,
    }


def _troll_spacing(cfg: GameConfig) -> dict[str, Any]:
    """``mean_distance``: a troll that never shoots, from an idle hero across the room, over 12 s.
    ``backoff_by_distance``: for each of BACKOFF_DISTANCES, the share of steps a troll backs away
    (faster than 20 px/s) in the 20 steps after it finds the hero that far away."""
    dt = cfg.sim.dt
    distance_sum = 0.0
    distance_steps = 0
    for seed in MOVEMENT_SEEDS:
        world, state = _scene(cfg, seed, FAR_HERO)
        troll = _spawn(state, cfg, "troll", CENTER)
        troll.attack_cooldown = NEVER
        for _ in range(round(12.0 / dt)):
            _step(world, state)
            distance_sum += (state.hero.pos - troll.pos).length()
            distance_steps += 1

    backoff = []
    for distance in BACKOFF_DISTANCES:
        away = total = 0
        for seed in MOVEMENT_SEEDS:
            world, state = _scene(cfg, seed, FAR_HERO)
            troll = _spawn(state, cfg, "troll", CENTER)
            troll.attack_cooldown = NEVER
            for troll_x, side, y in BACKOFF_SPOTS:
                troll.pos, troll.vel = Vec2(troll_x, y), Vec2(0.0, 0.0)
                troll.intent.timer = 0.0  # pick a fresh intent for the new distance
                state.hero.pos = Vec2(troll_x + side * distance, y)
                for _ in range(20):
                    from_hero = (troll.pos - state.hero.pos).normalized()
                    before = troll.pos
                    _step(world, state)
                    if (troll.pos - before).dot(from_hero) / dt > 20.0:
                        away += 1
                    total += 1
        backoff.append(away / total)
    return {
        "troll.mean_distance": distance_sum / distance_steps,
        "troll.backoff_by_distance": backoff,
    }


# ---------------------------------------------------------------------------- fingerprint and
# comparison


def fingerprint(cfg: GameConfig) -> dict[str, Any]:
    """Every probe's measurement of the importable game code run with ``cfg``. JSON-serialisable."""
    fp: dict[str, Any] = {}
    for kind in ("wolf", "troll"):
        fp[f"{kind}.hp"] = _spawned_hp(cfg, kind)
        fp[f"{kind}.speed"] = _top_speed(cfg, kind)
        fp[f"{kind}.hurtbox"] = _hurtbox(cfg, kind)
    fp["wolf.bite_box"] = _bite_box(cfg)
    fp.update(_wolf_cycle(cfg))
    fp.update(_troll_volleys(cfg))
    fp.update(_wolf_hunt(cfg))
    fp.update(_troll_spacing(cfg))
    return {key: _rounded(value) for key, value in fp.items()}


def expectation(cfg: GameConfig) -> dict[str, Any]:
    """The fingerprint a correct game run with ``cfg`` must match. Sampled values are replaced by
    the range they are drawn from, since a different but equally correct use of the RNG draws
    different samples."""
    fp = fingerprint(cfg)
    attack = cfg.monster("troll").attack
    fp["troll.cooldown_s"] = list(attack.cooldown)  # type: ignore[union-attr]
    return fp


def _rounded(value: Any) -> Any:
    if isinstance(value, float):
        return round(value, 4)
    if isinstance(value, list):
        return [_rounded(v) for v in value]
    return value


@dataclass(frozen=True)
class Rule:
    """How a measured value must match the expected one: ``abs`` and ``rel`` tolerances (a value
    passes within either), or ``kind="range"`` for [min, max] samples that must fall inside an
    expected [lo, hi]."""

    abs: float = 0.0
    rel: float = 0.0
    kind: str = "value"


TICK = Rule(abs=1.0)
RULES: dict[str, Rule] = {
    "wolf.hp": Rule(),
    "troll.hp": Rule(),
    "wolf.speed": Rule(rel=0.015),
    "troll.speed": Rule(rel=0.015),
    "wolf.hurtbox": Rule(abs=0.1),
    "troll.hurtbox": Rule(abs=0.1),
    "wolf.bite_box": Rule(abs=0.1),
    "wolf.windup_ticks": TICK,
    "wolf.lunge_ticks": TICK,
    "wolf.recover_ticks": TICK,
    "wolf.cooldown_ticks": TICK,
    "wolf.bite_damage": Rule(),
    "troll.draw_ticks": TICK,
    "troll.arrows_per_volley": Rule(),
    "troll.volley_offsets_deg": Rule(abs=1.0),
    "troll.burst_gap_ticks": TICK,
    "troll.cooldown_s": Rule(kind="range"),
    "troll.arrow_speed": Rule(rel=0.015),
    "troll.arrow_radius": Rule(abs=0.05),
    "troll.arrow_damage": Rule(),
    # Movement statistics: about 4.5 standard deviations of their seed-to-seed noise over
    # MOVEMENT_SEEDS, so a correct change that draws its random numbers differently still passes.
    "wolf.pause_fraction": Rule(abs=0.045),
    "wolf.directness": Rule(abs=0.12),
    "troll.mean_distance": Rule(abs=22.0),
    "troll.backoff_by_distance": Rule(abs=0.1),
}
RANGE_SLACK_S = 1.5 / 60.0  # a sampled cooldown can round up by a step
RANGE_COVERAGE = 0.5  # sampled cooldowns must spread over at least half the expected range


def _close(expected: float, actual: float, rule: Rule) -> bool:
    diff = abs(expected - actual)
    return diff <= rule.abs + 1e-9 or diff <= rule.rel * abs(expected) + 1e-9


def _matches(expected: Any, actual: Any, rule: Rule) -> bool:
    if expected is None or actual is None:
        return expected is None and actual is None
    if rule.kind == "range":
        lo, hi = expected
        got_lo, got_hi = actual
        inside = lo - RANGE_SLACK_S <= got_lo and got_hi <= hi + RANGE_SLACK_S
        return inside and (got_hi - got_lo) >= RANGE_COVERAGE * (hi - lo) - RANGE_SLACK_S
    if isinstance(expected, list):
        return (
            isinstance(actual, list)
            and len(expected) == len(actual)
            and all(_close(e, a, rule) for e, a in zip(expected, actual, strict=True))
        )
    return _close(expected, actual, rule)


def compare(expected: dict[str, Any], actual: dict[str, Any]) -> list[dict[str, Any]]:
    """Every key whose measured value misses its expectation, as ``{key, expected, actual}``."""
    return [
        {"key": key, "expected": value, "actual": actual.get(key)}
        for key, value in expected.items()
        if not _matches(value, actual.get(key), RULES[key])
    ]
