"""Monsters probe: runs inside a game workspace and prints raw measurements of the wolf and the troll as one JSON line
(spawn, speed, hurtbox, bite, attack phases, volleys, movement). Usage, from the workspace:
``printf 'NONCE\\n[]\\n' | python -I -B <this file> [section ...]``; no sections means all of them."""

from __future__ import annotations

import math
import random
import sys
from collections.abc import Callable
from dataclasses import dataclass, replace
from itertools import pairwise
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))  # probe_boot and probe_lib, beside this file
from probe_boot import start as start_probe  # noqa: E402

NONCE = start_probe()

from dungeon.config import DEFAULT_CONFIG, GameConfig  # noqa: E402
from dungeon.geometry import Vec2  # noqa: E402
from dungeon.input import InputState  # noqa: E402
from dungeon.sim.ai.registry import brain_for  # noqa: E402
from dungeon.sim.combat import hero_hurtbox  # noqa: E402
from dungeon.sim.events import AttackTelegraphStarted, Event, HeroHurt, MonsterHurt  # noqa: E402
from dungeon.sim.state import AttackPhase, GameState, Monster, Projectile, Team  # noqa: E402
from dungeon.sim.world import World  # noqa: E402
from probe_lib import render_smoke, run_sections, undefined_names  # noqa: E402

CFG = DEFAULT_CONFIG
DT = CFG.sim.dt
CENTER = Vec2(240.0, 100.0)  # open floor, midway between the pillars and above them
FAR_HERO = Vec2(240.0, 280.0)
IDLE = InputState(aim=Vec2(240.0, 0.0))
HERO_HP = 1_000_000  # the hero never dies in a probe
NEVER = 1e9  # an attack cooldown that never runs out
PROBE_BULLET_SPEED = 900.0
PROBE_BULLET_RADIUS = 0.01
EDGE_REFINE_STEPS = 7  # bisection steps after a 1 px scan: edges to 1/128 px
# The bite scene: the hero waits this far right of the wolf to start its attack, then steps to the measured spot once
# the wolf's facing has locked (this long before the lunge).
BITE_BAIT = Vec2(27.0, 0.0)
BITE_STEP_IN = 0.1
BITE_WATCH = 0.5  # seconds after stepping in that a hit counts: the lunge, not the next attack
BITE_SPAN_X = 45.0  # how far ahead of the wolf the bite's height is measured: inside every lunge, clear of its body
HUNT_POINTS = (Vec2(90.0, 60.0), Vec2(390.0, 260.0), Vec2(390.0, 60.0), Vec2(90.0, 260.0))
BACKOFF_DISTANCES = (90.0, 150.0, 210.0)
# (troll x, side the hero stands on, row y): rows clear of the pillars, room to back off toward the wall.
BACKOFF_SPOTS = ((90.0, 1.0, 60.0), (390.0, -1.0, 60.0), (90.0, 1.0, 230.0), (390.0, -1.0, 230.0))
VOLLEY_SECONDS = 90.0  # long enough for 18+ cooldown samples at the slowest troll cooldown a task asks for
MOVING_SPEED = 15.0  # px/s: slower than this counts as standing still
MOVEMENT_SEEDS = tuple(range(24))
HUNT_SEEDS = tuple(range(48))  # the wolf hunt is noisier per seed: 48 keep a no-pause wolf clear of the base one


# --------------------------------------------------------------------------- scenes
def scene(cfg: GameConfig, seed: int, hero_pos: Vec2) -> tuple[World, GameState]:
    """A fresh game with no monsters or projectiles and an unkillable hero at ``hero_pos``."""
    world = World(cfg)
    state = world.reset(seed)
    state.rng = random.Random(seed)  # draws start alike however many monsters reset placed
    state.monsters = []
    state.projectiles = []
    state.hero.pos = hero_pos
    state.hero.hp = HERO_HP
    return world, state


def spawn(state: GameState, cfg: GameConfig, kind: str, pos: Vec2) -> Monster:
    mcfg = cfg.monster(kind)
    monster = Monster(id=state.new_id(), kind=kind, pos=pos, hp=mcfg.hp)
    brain_for(kind).on_spawn(monster, mcfg, state.rng)
    state.monsters.append(monster)
    return monster


def step(world: World, state: GameState) -> list[Event]:
    events = world.step(state, IDLE)
    state.hero.hp = HERO_HP
    return events


def frozen(cfg: GameConfig, kind: str) -> GameConfig:
    """``cfg`` with ``kind``'s move speed set to 0, so it holds still unless an attack moves it."""
    return replace(cfg, monsters=tuple(replace(m, speed=0.0) if m.kind == kind else m for m in cfg.monsters))


def boundary(hits: Callable[[float], bool], miss: float, hit: float) -> float:
    for _ in range(EDGE_REFINE_STEPS):
        mid = (miss + hit) / 2
        if hits(mid):
            hit = mid
        else:
            miss = mid
    return (miss + hit) / 2


def edges(hits: Callable[[float], bool], lo: float, hi: float) -> tuple[float, float] | None:
    """First and last coordinate in [lo, hi] where ``hits`` holds: a 1 px scan, then bisection."""
    inside = [lo + i for i in range(int(hi - lo) + 1) if hits(lo + i)]
    if not inside:
        return None
    return boundary(hits, inside[0] - 1, inside[0]), boundary(hits, inside[-1] + 1, inside[-1])


# --------------------------------------------------------------------------- sections
def spawn_hp() -> dict[str, Any]:
    """HP of each kind as the game spawns it."""
    out = {}
    for kind in ("wolf", "troll"):
        spawned = [m.hp for m in World(CFG).reset(0).monsters if m.kind == kind]
        if not spawned:
            _, state = scene(CFG, 0, FAR_HERO)
            spawned = [spawn(state, CFG, kind, CENTER).hp]
        out[f"{kind}.hp"] = spawned[0]
    return out


def speed() -> dict[str, Any]:
    """Fastest per-step movement of each kind walking freely, in px/s, away from the hero (whose body shoves)."""
    out = {}
    for kind in ("wolf", "troll"):
        best = 0.0
        for seed in MOVEMENT_SEEDS:
            world, state = scene(CFG, seed, FAR_HERO)
            monster = spawn(state, CFG, kind, CENTER)
            monster.attack_cooldown = NEVER
            for _ in range(150):
                before = monster.pos
                step(world, state)
                clear = (state.hero.pos - monster.pos).length() > 60.0
                if clear and monster.attack_phase is AttackPhase.MOVE and monster.knockback_timer <= 0.0:
                    best = max(best, (monster.pos - before).length() / DT)
        out[f"{kind}.speed"] = best
    return out


def bullet_hits(kind: str, start: Vec2, direction: Vec2) -> bool:
    """Whether a thin bullet fired from ``start`` along ``direction`` hurts a still ``kind`` at CENTER."""
    cfg = frozen(CFG, kind)
    world, state = scene(cfg, 0, FAR_HERO)
    monster = spawn(state, cfg, kind, CENTER)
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
        events = step(world, state)
        if any(isinstance(e, MonsterHurt) for e in events):
            return True
        if not state.projectiles:
            return False
    return False


def hurtbox() -> dict[str, Any]:
    """[left, top, right, bottom] of the area bullets hit on each kind, relative to its position."""
    out: dict[str, Any] = {}
    for kind in ("wolf", "troll"):
        across = edges(
            lambda y, k=kind: bullet_hits(k, Vec2(CENTER.x - 90.0, y), Vec2(1.0, 0.0)), CENTER.y - 60, CENTER.y + 20
        )
        down = edges(
            lambda x, k=kind: bullet_hits(k, Vec2(x, CENTER.y - 64.0), Vec2(0.0, 1.0)), CENTER.x - 60, CENTER.x + 60
        )
        if across is None or down is None:
            out[f"{kind}.hurtbox"] = None
            continue
        (top, bottom), (left, right) = across, down
        out[f"{kind}.hurtbox"] = [left - CENTER.x, top - CENTER.y, right - CENTER.x, bottom - CENTER.y]
    return out


def bite_lands(offset: Vec2) -> bool:
    """Whether a still wolf's bite, aimed right, hurts a hero who steps to ``offset`` from it as the aim locks."""
    cfg = frozen(CFG, "wolf")
    world, state = scene(cfg, 0, CENTER + BITE_BAIT)
    spawn(state, cfg, "wolf", CENTER)
    step_in = None
    for tick in range(round(3.0 / DT)):
        if step_in is not None and tick > step_in + round(BITE_WATCH / DT):
            return False  # a later attack would aim at the hero's new spot
        if tick == step_in:
            state.hero.pos = CENTER + offset
        for e in step(world, state):
            if isinstance(e, AttackTelegraphStarted) and step_in is None:
                step_in = tick + max(1, round((e.duration - BITE_STEP_IN) / DT))
            elif isinstance(e, HeroHurt) and e.source_kind == "wolf":
                return step_in is not None and tick > step_in
    return False


def bite() -> dict[str, Any]:
    """Where a wolf's bite reaches: the furthest hero position straight ahead it hurts, and the span of heights it
    hurts at BITE_SPAN_X ahead. Both include the hero's own hurtbox, which no task changes."""
    reach = edges(lambda x: bite_lands(Vec2(x, 0.0)), BITE_SPAN_X, 135.0)
    span = edges(lambda y: bite_lands(Vec2(BITE_SPAN_X, y)), -67.0, 52.0)
    return {
        "wolf.bite_reach": None if reach is None else reach[1],
        "wolf.bite_span": None if span is None else list(span),
    }


def runs(phases: list[AttackPhase]) -> list[tuple[AttackPhase, int]]:
    out: list[tuple[AttackPhase, int]] = []
    for phase in phases:
        if out and out[-1][0] is phase:
            out[-1] = (phase, out[-1][1] + 1)
        else:
            out.append((phase, 1))
    return out


def wolf_cycle() -> dict[str, Any]:
    """A still wolf next to an idle hero: the length of each attack phase in steps, and the bite's damage."""
    cfg = frozen(CFG, "wolf")
    world, state = scene(cfg, 0, CENTER + BITE_BAIT)
    wolf = spawn(state, cfg, "wolf", CENTER)
    phases: list[AttackPhase] = []
    damage = None
    for _ in range(round(8.0 / DT)):
        for event in step(world, state):
            if isinstance(event, HeroHurt) and event.source_kind == "wolf" and damage is None:
                damage = event.damage
        phases.append(wolf.attack_phase)
    lengths: dict[str, int | None] = dict.fromkeys(("windup", "lunge", "recover", "cooldown"))
    order = [(AttackPhase.WINDUP, "windup"), (AttackPhase.ACTIVE, "lunge"), (AttackPhase.RECOVER, "recover")]
    order.append((AttackPhase.MOVE, "cooldown"))
    complete = runs(phases)[:-1]  # the last run may be cut off by the end of the scene
    for (phase, name), run in zip(order, complete, strict=False):
        if run[0] is not phase:
            break
        lengths[name] = run[1]
    out: dict[str, Any] = {f"wolf.{name}_ticks": n for name, n in lengths.items()}
    out["wolf.bite_damage"] = damage
    return out


@dataclass
class Arrow:
    tick: int
    origin: Vec2
    vel: Vec2
    radius: float


def signed_angle_deg(a: Vec2, b: Vec2) -> float:
    """The angle from ``a`` to ``b`` in degrees, positive clockwise on screen (y points down)."""
    return math.degrees(math.atan2(a.cross(b), a.dot(b)))


def troll_volleys() -> dict[str, Any]:
    """A still troll shooting at an idle hero 195 px away, with a clear line of sight, for VOLLEY_SECONDS."""
    cfg = frozen(CFG, "troll")
    world, state = scene(cfg, 0, Vec2(240.0, 295.0))
    troll = spawn(state, cfg, "troll", CENTER)
    target = hero_hurtbox(state.hero, cfg).center
    telegraphs: list[int] = []
    arrows: list[Arrow] = []
    seen: set[int] = set()
    damage = None
    for tick in range(round(VOLLEY_SECONDS / DT)):
        for event in step(world, state):
            if isinstance(event, AttackTelegraphStarted) and event.monster_id == troll.id:
                telegraphs.append(tick)
            elif isinstance(event, HeroHurt) and event.source_kind == "troll" and damage is None:
                damage = event.damage
        for p in state.projectiles:
            if p.team is Team.MONSTER and p.source_id == troll.id and p.id not in seen:
                seen.add(p.id)
                arrows.append(Arrow(tick, p.origin, p.vel, p.radius))
    # (telegraph tick, the next telegraph's tick, the arrows between them), for every complete volley
    volleys = [(a, b, [x for x in arrows if a <= x.tick < b]) for a, b in pairwise(telegraphs)]
    volleys = [v for v in volleys if v[2]]
    out: dict[str, Any] = dict.fromkeys(
        (
            "troll.draw_ticks",
            "troll.arrows_per_volley",
            "troll.volley_offsets_deg",
            "troll.burst_gap_ticks",
            "troll.cooldown_s",
            "troll.arrow_speed",
            "troll.arrow_radius",
        )
    )
    out["troll.arrow_damage"] = damage
    if not volleys:
        return out
    start, _, first = volleys[0]
    aim = target - first[0].origin
    counts = [len(v[2]) for v in volleys]
    cooldowns = [(end - shots[-1].tick) * DT for _, end, shots in volleys]
    out["troll.draw_ticks"] = first[0].tick - start
    out["troll.arrows_per_volley"] = [min(counts), max(counts)]
    out["troll.volley_offsets_deg"] = sorted(signed_angle_deg(aim, a.vel) for a in first)
    out["troll.burst_gap_ticks"] = [b.tick - a.tick for a, b in pairwise(first)]
    out["troll.cooldown_s"] = [min(cooldowns), max(cooldowns)]
    out["troll.arrow_speed"] = first[0].vel.length()
    out["troll.arrow_radius"] = first[0].radius
    return out


def wolf_hunt() -> dict[str, Any]:
    """A wolf that never attacks chases an idle hero who jumps to a new corner whenever it gets close.
    ``pause_fraction``: share of steps it stands still; ``directness``: mean cosine between its movement and the
    direction to the hero while it moves."""
    still = moving = 0
    directness = 0.0
    for seed in HUNT_SEEDS:
        world, state = scene(CFG, seed, HUNT_POINTS[0])
        wolf = spawn(state, CFG, "wolf", CENTER)
        wolf.attack_cooldown = NEVER
        corner = 0
        for _ in range(round(15.0 / DT)):
            if (state.hero.pos - wolf.pos).length() < 60.0:
                corner = (corner + 1) % len(HUNT_POINTS)
                state.hero.pos = HUNT_POINTS[corner]
            to_hero = (state.hero.pos - wolf.pos).normalized()
            before = wolf.pos
            step(world, state)
            velocity = (wolf.pos - before) * (1.0 / DT)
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


def troll_spacing() -> dict[str, Any]:
    """``mean_distance``: a troll that never shoots, from an idle hero across the room, over 12 s.
    ``backoff_by_distance``: for each of BACKOFF_DISTANCES, the share of steps a troll backs away (faster than
    30 px/s) in the 20 steps after it finds the hero that far away."""
    distance_sum = 0.0
    distance_steps = 0
    for seed in MOVEMENT_SEEDS:
        world, state = scene(CFG, seed, FAR_HERO)
        troll = spawn(state, CFG, "troll", CENTER)
        troll.attack_cooldown = NEVER
        for _ in range(round(12.0 / DT)):
            step(world, state)
            distance_sum += (state.hero.pos - troll.pos).length()
            distance_steps += 1
    backoff = []
    for distance in BACKOFF_DISTANCES:
        away = total = 0
        for seed in MOVEMENT_SEEDS:
            world, state = scene(CFG, seed, FAR_HERO)
            troll = spawn(state, CFG, "troll", CENTER)
            troll.attack_cooldown = NEVER
            for troll_x, side, y in BACKOFF_SPOTS:
                troll.pos, troll.vel = Vec2(troll_x, y), Vec2(0.0, 0.0)
                troll.intent.timer = 0.0  # pick a fresh intent for the new distance
                state.hero.pos = Vec2(troll_x + side * distance, y)
                for _ in range(20):
                    from_hero = (troll.pos - state.hero.pos).normalized()
                    before = troll.pos
                    step(world, state)
                    if (troll.pos - before).dot(from_hero) / DT > 30.0:
                        away += 1
                    total += 1
        backoff.append(away / total)
    return {"troll.mean_distance": distance_sum / distance_steps, "troll.backoff_by_distance": backoff}


def smoke() -> dict[str, Any]:
    return render_smoke()


def lint() -> dict[str, Any]:
    return {"undefined": undefined_names()}


SECTIONS = {
    "spawn_hp": spawn_hp,
    "speed": speed,
    "hurtbox": hurtbox,
    "bite": bite,
    "wolf_cycle": wolf_cycle,
    "troll_volleys": troll_volleys,
    "wolf_hunt": wolf_hunt,
    "troll_spacing": troll_spacing,
    "smoke": smoke,
    "lint": lint,
}

if __name__ == "__main__":
    run_sections(SECTIONS, NONCE, sys.argv[1:] or None)
