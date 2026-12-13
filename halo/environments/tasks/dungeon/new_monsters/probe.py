"""New-monsters probe: runs inside a game workspace and prints, as one JSON line, the hero, the room, the starting
spawns and every monster kind beyond the wolf and the troll, measured through the simulation and its view's draw calls.
Usage: ``printf 'NONCE\\n[]\\n' | python -I -B <this file> [kind ...]``; named kinds are measured instead of the new
ones (``wolf troll`` calibrates on the shipped monsters)."""

from __future__ import annotations

import math
import random
import string
import sys
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))  # probe_boot and probe_lib, beside this file
from probe_boot import start as start_probe  # noqa: E402

NONCE = start_probe()

from dungeon.config import DEFAULT_CONFIG, GameConfig  # noqa: E402
from dungeon.geometry import Vec2  # noqa: E402
from dungeon.input import InputState  # noqa: E402
from dungeon.render.assets.base import DrawContext  # noqa: E402
from dungeon.render.assets.registry import MONSTER_VIEWS, PROJECTILE_VIEWS  # noqa: E402
from dungeon.render.pixels import grid_pixels  # noqa: E402
from dungeon.sim.ai.registry import brain_for  # noqa: E402
from dungeon.sim.combat import hero_hurtbox  # noqa: E402
from dungeon.sim.events import AttackTelegraphStarted, Event, HeroHurt, MonsterHurt  # noqa: E402
from dungeon.sim.state import AttackPhase, GameState, Monster, Projectile, Team  # noqa: E402
from dungeon.sim.world import World  # noqa: E402
from probe_lib import (  # noqa: E402
    Drawn,
    FakeCanvas,
    drawn_extent,
    fake_frames,
    painted,
    render_smoke,
    run_sections,
    undefined_names,
)

CFG = DEFAULT_CONFIG
DT = CFG.sim.dt
SHIPPED = ("wolf", "troll")
SHIPPED_PROJECTILES = ("bullet", "arrow")  # a new monster firing these drew none of them
# One character per distinct colour of a sprite, for its frames' lines in the ``sprites`` measurement.
PIXEL_KEYS = string.digits + string.ascii_letters + "!#$%&()*+,-./:;<=>?@[]^_{|}~"
KINDS = sys.argv[1:] or [m.kind for m in CFG.monsters if m.kind not in SHIPPED]
CENTER = Vec2(240.0, 100.0)  # open floor, midway between the pillars and above them
FAR_HERO = Vec2(240.0, 280.0)
IDLE = InputState(aim=Vec2(240.0, 0.0))
HERO_HP = 1_000_000  # the hero never dies in a probe
NEVER = 1e9  # an attack cooldown that never runs out
MOVING_SPEED = 15.0  # px/s: slower than this counts as standing still
EDGE_REFINE_STEPS = 7  # bisection steps after a 1 px scan: edges to 1/128 px
SEEDS = tuple(range(12))
# The trigger scan: the monster stands at LANE_START facing right and the hero waits d px to its right on the same
# row, clear of both pillars, for up to TRIGGER_WAIT seconds.
LANE_START = Vec2(45.0, 100.0)
LANE_MAX = 375.0
TRIGGER_WAIT = 3.0
KILL_SHOTS_MAX = 60
NEAR_HERO = 75.0  # px between the hero and the monster in the retreat scene
CYCLE_SECONDS = 45.0  # attack cycles watched: enough for 15+ cooldown samples at a 3 s cooldown
# The chase scene: the monster starts here with the hero CHASE_DISTANCE px straight below it, between the pillars.
CHASE_START = Vec2(240.0, 70.0)
CHASE_DISTANCE = 225.0
# Hero positions around the monster for the aim test: right, left, below, above.
AIM_OFFSETS = (Vec2(1.0, 0.0), Vec2(-1.0, 0.0), Vec2(0.0, 1.0), Vec2(0.0, -1.0))
ANIM_TIMES = (0.0, 0.05, 0.13, 0.37, 0.71, 1.9)


# --------------------------------------------------------------------------- scenes
def frozen(cfg: GameConfig, kind: str) -> GameConfig:
    """``cfg`` with ``kind``'s move speed set to 0, so it holds still unless its attack moves it."""
    return replace(cfg, monsters=tuple(replace(m, speed=0.0) if m.kind == kind else m for m in cfg.monsters))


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


def hero_scene(seed: int = 0) -> tuple[World, GameState]:
    """``scene`` with the hero at CENTER and a still troll that never attacks in the top-left corner: a room with
    no monsters is a Victory, which stops the hero."""
    cfg = frozen(CFG, "troll")
    world, state = scene(cfg, seed, CENTER)
    spawn(state, cfg, "troll", Vec2(40.0, 40.0)).attack_cooldown = NEVER
    return world, state


def spawn(state: GameState, cfg: GameConfig, kind: str, pos: Vec2) -> Monster:
    mcfg = cfg.monster(kind)
    monster = Monster(id=state.new_id(), kind=kind, pos=pos, hp=mcfg.hp)
    brain_for(kind).on_spawn(monster, mcfg, state.rng)
    state.monsters.append(monster)
    return monster


def step(world: World, state: GameState, inp: InputState = IDLE) -> list[Event]:
    events = world.step(state, inp)
    state.hero.hp = HERO_HP
    return events


def edges(hits: Any, lo: float, hi: float) -> tuple[float, float] | None:
    """First and last coordinate in [lo, hi] where ``hits`` holds: a 1 px scan, then bisection."""
    inside = [lo + i for i in range(int(hi - lo) + 1) if hits(lo + i)]
    if not inside:
        return None

    def boundary(miss: float, hit: float) -> float:
        for _ in range(EDGE_REFINE_STEPS):
            mid = (miss + hit) / 2
            miss, hit = (miss, mid) if hits(mid) else (mid, hit)
        return (miss + hit) / 2

    return boundary(inside[0] - 1, inside[0]), boundary(inside[-1] + 1, inside[-1])


def percentile(values: list[float], q: float) -> float | None:
    if not values:
        return None
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(q * len(ordered)))]


def probe_shot(pos: Vec2, direction: Vec2, team: Team, source: int, source_kind: str) -> Projectile:
    """A thin, fast projectile, for finding where things can be hit."""
    return Projectile(
        id=0,
        kind="bullet",
        team=team,
        pos=pos,
        vel=direction * 900.0,
        radius=0.01,
        damage=1,
        lifetime=1.0,
        origin=pos,
        source_id=source,
        source_kind=source_kind,
    )


# --------------------------------------------------------------------------- what must stay as it was
def hero() -> dict[str, Any]:
    """The hero's health, speed, hurtbox, invincibility after a hit, and dodge roll."""
    out: dict[str, Any] = {"hero.hp": World(CFG).reset(0).hero.hp}
    world, state = hero_scene()
    start = state.hero.pos
    for _ in range(30):
        step(world, state, InputState(move=Vec2(1.0, 0.0), aim=Vec2(480.0, 100.0)))
    out["hero.speed"] = round((state.hero.pos - start).length() / (30 * DT), 3)

    def hit(start: Vec2, direction: Vec2) -> bool:
        world, state = hero_scene()
        shot = probe_shot(start, direction, Team.MONSTER, -1, "probe")
        shot.id = state.new_id()
        state.projectiles.append(shot)
        for _ in range(40):
            if any(isinstance(e, HeroHurt) for e in step(world, state)):
                return True
            if not state.projectiles:
                return False
        return False

    across = edges(lambda y: hit(Vec2(CENTER.x - 90.0, y), Vec2(1.0, 0.0)), CENTER.y - 60, CENTER.y + 30)
    down = edges(lambda x: hit(Vec2(x, CENTER.y - 64.0), Vec2(0.0, 1.0)), CENTER.x - 45, CENTER.x + 45)
    out["hero.hurtbox"] = (
        None
        if across is None or down is None
        else [down[0] - CENTER.x, across[0] - CENTER.y, down[1] - CENTER.x, across[1] - CENTER.y]
    )

    world, state = hero_scene()
    shot = probe_shot(CENTER + Vec2(-30.0, -9.0), Vec2(1.0, 0.0), Team.MONSTER, -1, "probe")
    shot.id = state.new_id()
    state.projectiles.append(shot)
    out["hero.iframes"] = None
    for _ in range(20):
        if any(isinstance(e, HeroHurt) for e in step(world, state)):
            out["hero.iframes"] = round(state.hero.hurt_timer, 4)
            break

    world, state = hero_scene()
    step(world, state, InputState(move=Vec2(1.0, 0.0), aim=Vec2(480.0, 100.0), roll_pressed=True))
    start, ticks = state.hero.pos, 1
    while state.hero.roll.active and ticks < 600:
        step(world, state, InputState(move=Vec2(1.0, 0.0), aim=Vec2(480.0, 100.0)))
        ticks += 1
    out["hero.roll_ticks"] = ticks
    return out


def room() -> dict[str, Any]:
    """The room's floor, walls, pillars and where the hero starts."""

    def box(b: Any) -> list[float]:
        return [round(b.x0, 3), round(b.y0, 3), round(b.x1, 3), round(b.y1, 3)]

    state = World(CFG).reset(0)
    return {
        "room.floor": box(state.room.floor),
        "room.walls": sorted(box(w) for w in state.room.walls),
        "room.pillars": sorted(box(p) for p in state.room.pillars),
        "room.hero_spawn": [state.hero.pos.x, state.hero.pos.y],
    }


def spawns() -> dict[str, Any]:
    """How many of each kind a new game starts with, on several seeds."""
    counts = []
    for seed in range(4):
        tally: dict[str, int] = {}
        for m in World(CFG).reset(seed).monsters:
            tally[m.kind] = tally.get(m.kind, 0) + 1
        counts.append(tally)
    return {
        "spawns.shipped": [{k: n for k, n in sorted(c.items()) if k in SHIPPED} for c in counts],
        "spawns.all": counts,
    }


# --------------------------------------------------------------------------- what a view draws (no pygame)
def draws(kind: str, **monster: Any) -> list[tuple[Drawn, Vec2, tuple[float, float]]]:
    """What ``kind``'s view draws for one monster state; ``time`` sets the game clock, ``flashing`` the hit flash."""
    time, flashing = monster.pop("time", 0.0), monster.pop("flashing", False)
    anim_time = monster.pop("anim_time", 0.0)
    view = MONSTER_VIEWS[kind](fake_frames(MONSTER_VIEWS[kind]))
    state = World(CFG).reset(0)
    state.time = time
    m = Monster(id=999_999, kind=kind, pos=Vec2(240.0, 160.0), hp=CFG.monster(kind).hp, **monster)
    canvas = FakeCanvas()
    view.draw(canvas, m, DrawContext(CFG, state, anim_time, {m.id} if flashing else ()))
    return canvas.blits


def art(kind: str) -> dict[str, Any]:
    """The body (what the view draws while the monster moves or stands between attacks): each frame's painted
    edges for both facings, and its size; which poses each attack phase shows; when the red pulse and the white
    hit flash appear."""
    body_edges, body_poses = [], set()
    for facing in (Vec2(1.0, 0.0), Vec2(-1.0, 0.0)):
        for vel in (Vec2(0.0, 0.0), facing * 90.0):
            for anim_time in ANIM_TIMES:
                for drawn, pos, anchor in draws(kind, facing=facing, vel=vel, anim_time=anim_time):
                    body_poses.add((drawn.name, drawn.index))
                    edges_ = painted(drawn, pos, anchor)
                    if edges_ is not None:
                        body_edges.append(edges_)
    union = (
        [
            min(e[0] for e in body_edges),
            min(e[1] for e in body_edges),
            max(e[2] for e in body_edges),
            max(e[3] for e in body_edges),
        ]
        if body_edges
        else None
    )
    poses: dict[str, list[list[Any]]] = {}
    red: dict[str, bool] = {}
    for phase in AttackPhase:
        shown, reds = set(), False
        for timer in (0.01, 0.1, 0.3, 0.6, 1.0, 2.0):
            for time in (0.0, 0.05, 0.1, 0.15):
                for drawn, _, _ in draws(kind, attack_phase=phase, attack_timer=timer, time=time):
                    shown.add((drawn.name, drawn.index))
                    reds |= drawn.red
        poses[phase.name] = sorted([n, i] for n, i in shown)
        red[phase.name] = reds
    white = [d.white for d, _, _ in draws(kind, flashing=True)]
    return {
        "body_edges": body_edges,
        "body_box": union,
        "body_poses": sorted([n, i] for n, i in body_poses),
        "poses": poses,
        "red": red,
        "white_on_hit": bool(white) and all(white),
    }


def projectile_art(kind: str, radius: float) -> dict[str, Any] | None:
    """The painted width and height of what a projectile's view draws."""
    view_cls = PROJECTILE_VIEWS.get(kind)
    if view_cls is None:
        return None
    view = view_cls(fake_frames(view_cls))
    state = World(CFG).reset(0)
    p = Projectile(
        id=1,
        kind=kind,
        team=Team.MONSTER,
        pos=Vec2(240.0, 160.0),
        vel=Vec2(150.0, 0.0),
        radius=radius,
        damage=1,
        lifetime=1.0,
        origin=Vec2(240.0, 160.0),
        source_id=0,
        source_kind="probe",
    )
    canvas = FakeCanvas()
    view.draw(canvas, p, DrawContext(CFG, state, 0.0, ()))
    return drawn_extent(canvas)


# --------------------------------------------------------------------------- one monster kind
def bullet_hits(kind: str, start: Vec2, direction: Vec2) -> bool:
    """Whether a thin bullet fired from ``start`` along ``direction`` hurts a still ``kind`` at CENTER."""
    cfg = frozen(CFG, kind)
    world, state = scene(cfg, 0, FAR_HERO)
    monster = spawn(state, cfg, kind, CENTER)
    monster.attack_cooldown = NEVER
    shot = probe_shot(start, direction, Team.HERO, state.hero.id, "hero")
    shot.id = state.new_id()
    state.projectiles.append(shot)
    for _ in range(40):
        if any(isinstance(e, MonsterHurt) for e in step(world, state)):
            return True
        if not state.projectiles:
            return False
    return False


def hurtbox(kind: str) -> list[float] | None:
    """[left, top, right, bottom] of where bullets hit ``kind``, relative to its position."""
    across = edges(
        lambda y: bullet_hits(kind, Vec2(CENTER.x - 105.0, y), Vec2(1.0, 0.0)), CENTER.y - 82, CENTER.y + 30
    )
    down = edges(lambda x: bullet_hits(kind, Vec2(x, CENTER.y - 80.0), Vec2(0.0, 1.0)), CENTER.x - 75, CENTER.x + 75)
    if across is None or down is None:
        return None
    return [down[0] - CENTER.x, across[0] - CENTER.y, down[1] - CENTER.x, across[1] - CENTER.y]


def bullets_to_kill(kind: str, box: list[float]) -> int | None:
    """How many of the hero's bullets a still ``kind`` takes before it dies, each fired at its hurtbox's middle once
    the last has landed and 0.5 s has passed; None if it outlives KILL_SHOTS_MAX of them."""
    cfg = frozen(CFG, kind)
    world, state = scene(cfg, 0, FAR_HERO)
    monster = spawn(state, cfg, kind, CENTER)
    middle_y = CENTER.y + (box[1] + box[3]) / 2
    for shots in range(1, KILL_SHOTS_MAX + 1):
        monster.attack_cooldown, monster.pos = NEVER, CENTER
        shot = probe_shot(Vec2(CENTER.x - 105.0, middle_y), Vec2(1.0, 0.0), Team.HERO, state.hero.id, "hero")
        shot.id, shot.damage = state.new_id(), CFG.gun.bullet_damage
        state.projectiles.append(shot)
        for _ in range(round(0.5 / DT)):
            step(world, state)
            if monster not in state.monsters or monster.hp <= 0:
                return shots
    return None


def is_mine(p: Projectile, monster: Monster) -> bool:
    return p.team is Team.MONSTER and p.source_id == monster.id


def attack_started(monster: Monster, events: list[Event], state: GameState, seen: set[int]) -> bool:
    """Whether ``monster`` started an attack this step: a telegraph, an attack phase or a new projectile. (A hit
    is not one: an earlier projectile can land any time.)"""
    return (
        monster.attack_phase is not AttackPhase.MOVE
        or any(isinstance(e, AttackTelegraphStarted) and e.monster_id == monster.id for e in events)
        or any(is_mine(p, monster) and p.id not in seen for p in state.projectiles)
    )


def attacks_at(kind: str, distance: float) -> bool:
    """Whether a still ``kind`` with its attack ready starts one at a still hero ``distance`` px to its right."""
    cfg = frozen(CFG, kind)
    world, state = scene(cfg, 0, LANE_START + Vec2(distance, 0.0))
    monster = spawn(state, cfg, kind, LANE_START)
    monster.attack_cooldown = 0.0
    return any(attack_started(monster, step(world, state), state, set()) for _ in range(round(TRIGGER_WAIT / DT)))


def trigger_range(kind: str) -> float | None:
    """The farthest hero distance (centre to centre) at which ``kind`` starts an attack."""
    hits = [d for d in range(6, int(LANE_MAX) + 1, 9) if attacks_at(kind, float(d))]
    if not hits:
        return None
    hit, miss = float(hits[-1]), float(hits[-1] + 9)
    if miss > LANE_MAX:
        return hit
    for _ in range(EDGE_REFINE_STEPS + 2):
        mid = (hit + miss) / 2
        hit, miss = (mid, miss) if attacks_at(kind, mid) else (hit, mid)
    return hit


@dataclass
class Shot:
    tick: int
    kind: str
    origin: Vec2
    vel: Vec2
    radius: float
    lifetime: float
    damage: int


def signed_angle_deg(a: Vec2, b: Vec2) -> float:
    """The angle from ``a`` to ``b`` in degrees, positive clockwise on screen (y points down)."""
    return math.degrees(math.atan2(a.cross(b), a.dot(b)))


def runs(phases: list[str]) -> list[list[Any]]:
    out: list[list[Any]] = []
    for phase in phases:
        if out and out[-1][0] == phase:
            out[-1][1] += 1
        else:
            out.append([phase, 1])
    return out


def cycle(kind: str, distance: float) -> dict[str, Any]:
    """A still ``kind`` attacking a still hero ``distance`` px to its right for CYCLE_SECONDS; it is put back on
    its spot whenever an attack ends. Phase lengths, telegraphs, damage, cooldowns and every projectile."""
    cfg = frozen(CFG, kind)
    home = LANE_START
    world, state = scene(cfg, 0, home + Vec2(distance, 0.0))
    monster = spawn(state, cfg, kind, home)
    monster.attack_cooldown = 0.0
    target = hero_hurtbox(state.hero, cfg).center
    phases: list[str] = []
    starts: list[int] = []  # ticks an attack started
    ends: list[int] = []  # ticks the monster was back in MOVE with nothing in flight from that attack
    telegraphs: list[float] = []
    damage: list[int] = []
    shots: list[Shot] = []
    seen: set[int] = set()
    busy = False
    for tick in range(round(CYCLE_SECONDS / DT)):
        events = step(world, state)
        started = attack_started(monster, events, state, seen)
        for e in events:
            if isinstance(e, AttackTelegraphStarted) and e.monster_id == monster.id:
                telegraphs.append(round(e.duration, 4))
            elif isinstance(e, HeroHurt) and e.source_id == monster.id:
                damage.append(e.damage)
        for p in state.projectiles:
            if is_mine(p, monster) and p.id not in seen:
                seen.add(p.id)
                shots.append(Shot(tick, p.kind, p.origin, p.vel, p.radius, p.lifetime, p.damage))
        phases.append(monster.attack_phase.name)
        if started and not busy:
            busy = True
            starts.append(tick)
        elif busy and monster.attack_phase is AttackPhase.MOVE:
            busy = False
            ends.append(tick)
            monster.pos, monster.vel = home, Vec2(0.0, 0.0)
    volleys = []  # the shots of each attack that finished; the last may be cut off by the end of the scene
    for i, start in enumerate(starts[: len(ends)]):
        stop = starts[i + 1] if i + 1 < len(starts) else len(phases)
        volleys.append([s for s in shots if start <= s.tick < stop])
    cooldowns = [(starts[i + 1] - end) * DT for i, end in enumerate(ends) if i + 1 < len(starts)]
    phase_runs = runs(phases)
    lengths: dict[str, list[int]] = {}
    for phase, n in phase_runs[1:-1]:  # the first and last runs may be cut off
        lengths.setdefault(phase, []).append(n)
    first = next((v for v in volleys if v), [])
    aim = (target - first[0].origin) if first else None
    return {
        "attacks": len(starts),
        "phase_ticks": {k: [min(v), max(v)] for k, v in lengths.items()},
        "telegraphs": sorted(set(telegraphs)),
        "damage": sorted(set(damage)),
        "cooldown_s": [round(min(cooldowns), 4), round(max(cooldowns), 4)] if cooldowns else None,
        "shots_per_attack": [min(map(len, volleys)), max(map(len, volleys))] if volleys else None,
        "shot_kinds": sorted({s.kind for s in shots}),
        "shot_speed": sorted({round(s.vel.length(), 2) for s in shots}),
        "shot_radius": sorted({s.radius for s in shots}),
        "radius_by_kind": {s.kind: s.radius for s in shots},
        "shot_lifetime": sorted({round(s.lifetime + DT, 4) for s in shots}),  # it has flown one step when first seen
        "shot_damage": sorted({s.damage for s in shots}),
        "volley_offsets_deg": sorted(round(signed_angle_deg(aim, s.vel), 2) for s in first) if aim else [],
        "volley_gap_ticks": [b.tick - a.tick for a, b in zip(first, first[1:], strict=False)],
    }


def aim(kind: str, distance: float) -> dict[str, list[Any]]:
    """For a still hero on each side of a still ``kind``: whether its first volley hurts the hero, and the mean
    direction of that volley relative to the hero in degrees (None: no shots, or shots spread evenly all around)."""
    cfg = frozen(CFG, kind)
    errors: list[float | None] = []
    hits: list[bool] = []
    for offset in AIM_OFFSETS:
        # the pair straddles x 240 (between the pillars) or y 100 (above them)
        middle = Vec2(240.0, 170.0) if offset.y else Vec2(240.0, 100.0)
        home = middle - offset * (distance / 2)
        world, state = scene(cfg, 0, home + offset * distance)
        monster = spawn(state, cfg, kind, home)
        monster.attack_cooldown = 0.0
        target = hero_hurtbox(state.hero, cfg).center
        volley: list[Projectile] = []
        first_tick = None
        hit = False
        for tick in range(round(12.0 / DT)):
            events = step(world, state)
            hit |= any(isinstance(e, HeroHurt) and e.source_id == monster.id for e in events)
            mine = [p for p in state.projectiles if is_mine(p, monster) and p not in volley]
            if mine and first_tick is None:
                first_tick = tick
            if first_tick is not None and tick - first_tick <= 30:
                volley += mine
            if first_tick is not None:
                monster.attack_cooldown = NEVER  # judge the first volley alone
            if hit or (first_tick is not None and tick - first_tick > round(6.0 / DT)):
                break
        hits.append(hit)
        dirs = [p.vel.normalized() for p in volley]
        mean = Vec2(sum(d.x for d in dirs), sum(d.y for d in dirs))
        if not dirs or mean.length() < 0.5 * len(dirs):
            errors.append(None)
        else:
            errors.append(round(signed_angle_deg(target - volley[0].origin, mean), 2))
    return {"error_deg": errors, "hit": hits}


def movement(kind: str) -> dict[str, Any]:
    """With its attack held back: its top cruising speed (90th percentile of moving steps away from the hero), the
    share of steps it moves, how directly it heads for a hero CHASE_DISTANCE px away, and, with a hero NEAR_HERO px away on
    each side in turn, how often it backs away and its mean speed away from the hero as a share of its top speed."""
    speeds: list[float] = []
    moving = total = 0
    directness: list[float] = []
    away = near = 0
    retreat: list[float] = []  # px/s away from a hero NEAR_HERO px off, every step
    for seed in SEEDS:
        side = AIM_OFFSETS[seed % len(AIM_OFFSETS)] * NEAR_HERO
        for start, hero_offset, far in ((CHASE_START, Vec2(0.0, CHASE_DISTANCE), True), (CENTER, side, False)):
            world, state = scene(CFG, seed, start + hero_offset)
            monster = spawn(state, CFG, kind, start)
            for _ in range(round((8.0 if far else 1.0) / DT)):
                monster.attack_cooldown = NEVER
                to_hero = (state.hero.pos - monster.pos).normalized()
                before = monster.pos
                step(world, state)
                v = (monster.pos - before) * (1.0 / DT)
                if monster.attack_phase is not AttackPhase.MOVE or monster.knockback_timer > 0.0:
                    continue
                if far:
                    total += 1
                    if v.length() >= MOVING_SPEED:
                        moving += 1
                        directness.append(v.normalized().dot(to_hero))
                        if (state.hero.pos - monster.pos).length() > 60.0:
                            speeds.append(v.length())
                else:
                    near += 1
                    away += v.dot(to_hero) < -MOVING_SPEED
                    retreat.append(-v.dot(to_hero))
    top = percentile(speeds, 0.9)
    return {
        "speed": top,
        "retreat_near": sum(retreat) / len(retreat) / top if retreat and top else None,
        "moving_fraction": moving / total if total else None,
        "directness": sum(directness) / len(directness) if directness else None,
        "backoff_near": away / near if near else None,
    }


def phase_motion(kind: str, distance: float) -> dict[str, float | None]:
    """The median speed (px/s) of ``kind`` in each attack phase, attacking a still hero ``distance`` px away at its
    normal speed. A median, so a short hop (a rise into the air at the start of a wind-up) does not make the whole
    phase count as moving."""
    speeds: dict[str, list[float]] = {}
    for seed in SEEDS[:4]:
        world, state = scene(CFG, seed, LANE_START + Vec2(distance + 90.0, 0.0))
        monster = spawn(state, CFG, kind, LANE_START + Vec2(90.0, 0.0))
        monster.attack_cooldown = 0.0
        for _ in range(round(12.0 / DT)):
            before, phase = monster.pos, monster.attack_phase.name
            step(world, state)
            if monster.knockback_timer > 0.0:
                continue
            speeds.setdefault(phase, []).append((monster.pos - before).length() / DT)
    return {phase: percentile(v, 0.5) for phase, v in speeds.items()}


def sprites(kind: str, shot_kinds: list[str]) -> list[dict[str, Any]]:
    """What the sprite judges see of ``kind``: its view's ``SPRITES`` in order, then those of each projectile it
    fires that the shipped game lacks. Each frame is drawn as the game draws it (outline included) and written as
    lines of keys into the sprite's ``palette`` of RGBA hex colours."""
    views = [("monster", MONSTER_VIEWS[kind])]
    views += [("projectile", PROJECTILE_VIEWS[k]) for k in shot_kinds if k not in SHIPPED_PROJECTILES]
    rows = []
    for role, view in views:
        for name, spec in view.SPRITES.items():
            keys: dict[tuple[int, ...], str] = {}
            frames = []
            for i, grid in enumerate(spec.frames):
                lines = []
                for pixel_row in grid_pixels(tuple(grid), spec.palette, f"{name}[{i}]", spec.outline):
                    for px in pixel_row:
                        if px not in keys:
                            if len(keys) == len(PIXEL_KEYS):
                                raise ValueError(f"{name} has more than {len(PIXEL_KEYS)} colours")
                            keys[px] = PIXEL_KEYS[len(keys)]
                    lines.append("".join(keys[px] for px in pixel_row))
                frames.append(lines)
            palette = {key: bytes(px).hex() for px, key in keys.items()}
            rows.append({"name": name, "role": role, "palette": palette, "frames": frames})
    return rows


def guarded(fn: Any, *args: Any) -> Any:
    """``fn(*args)``, or the error it raised: one broken measurement must not hide the others."""
    try:
        return fn(*args)
    except Exception as e:  # noqa: BLE001 - a probe must survive any patch
        return {"error": f"{type(e).__name__}: {e}"}


def measure(kind: str) -> dict[str, Any]:
    out: dict[str, Any] = {
        "hp": guarded(lambda: CFG.monster(kind).hp),
        "hurtbox": guarded(hurtbox, kind),
        "art": guarded(art, kind),
        "movement": guarded(movement, kind),
        "trigger_range": guarded(trigger_range, kind),
    }
    if isinstance(out["hurtbox"], list):
        out["bullets_to_kill"] = guarded(bullets_to_kill, kind, out["hurtbox"])
    reach = out["trigger_range"]
    if isinstance(reach, float):
        distance = max(min(0.6 * reach, 180.0), min(reach, 21.0))
        out["cycle"] = guarded(cycle, kind, distance)
        out["aim"] = guarded(aim, kind, distance)
        out["phase_moving"] = guarded(phase_motion, kind, distance)
        by_kind = out["cycle"].get("radius_by_kind", {}) if isinstance(out["cycle"], dict) else {}
        out["projectile_art"] = {k: guarded(projectile_art, k, r) for k, r in by_kind.items()}
    cycle_ = out.get("cycle")
    shot_kinds = (cycle_.get("shot_kinds") or []) if isinstance(cycle_, dict) else []
    out["sprites"] = guarded(sprites, kind, shot_kinds)
    return out


def new_monsters() -> dict[str, Any]:
    out: dict[str, Any] = {"kinds": KINDS, "views": sorted(MONSTER_VIEWS), "monsters": {}}
    for kind in KINDS:
        out["monsters"][kind] = measure(kind)
    return out


SECTIONS = {
    "hero": hero,
    "room": room,
    "spawns": spawns,
    "new": new_monsters,
    "smoke": render_smoke,
    "lint": lambda: {"undefined": undefined_names()},
}

if __name__ == "__main__":
    run_sections(SECTIONS, NONCE)
