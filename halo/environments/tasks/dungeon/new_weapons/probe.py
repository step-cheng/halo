"""New-weapons probe: runs inside a game workspace and prints, as one JSON line, how the hero's weapon fires, what it
fires and what a hit does. Range is measured first and every other scene is placed within it; the hero shoots right
along y = 209.5. Usage: ``printf 'NONCE\\n[]\\n' | python -I -B <this file>``."""

from __future__ import annotations

import dataclasses
import math
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))  # probe_boot and probe_lib, beside this file
from probe_boot import start as start_probe  # noqa: E402

NONCE = start_probe()

from dungeon.config import DEFAULT_CONFIG, BoxDef, GameConfig  # noqa: E402
from dungeon.geometry import AABB, Vec2  # noqa: E402
from dungeon.input import InputState  # noqa: E402
from dungeon.render.assets.base import DrawContext  # noqa: E402
from dungeon.render.assets.registry import PROJECTILE_VIEWS, WEAPON_VIEWS  # noqa: E402
from dungeon.sim.state import GameState, Monster, Projectile, Team  # noqa: E402
from dungeon.sim.world import World  # noqa: E402
from probe_lib import (  # noqa: E402
    DT,
    SHIPPED_PROJECTILES,
    FakeCanvas,
    add_monster,
    drawn_extent,
    empty_scene,
    event_name,
    fake_frames,
    frozen,
    hero_projectiles,
    remove_walls,
    render_smoke,
    replace_field,
    run_sections,
    sprite_rows,
    tough,
    undefined_names,
)

CFG = DEFAULT_CONFIG
SHIPPED_GUN = "pistol"
HERO_Y = 220.0
LANE_Y = 209.5  # the gun pivot's height for a hero at HERO_Y
LEFT_X = 52.0
AIM = Vec2(450.0, LANE_Y)
FIRE = InputState(aim=AIM, fire=True)
IDLE = InputState(aim=AIM)
TARGET_HP = 1_000_000
POINT = BoxDef(2, 2)
SLAB = BoxDef(6, 60)  # a thin, tall target: a shot that strays a little still meets it
FLOOR_X = (16.0, 464.0)  # the floor's left and right edges
FLOOR_Y = (16.0, 304.0)  # the floor's top and bottom edges
CYCLE_SECONDS = 40.0  # long enough to empty a large magazine at a slow rate and reload it
STREAM_SECONDS = 8.0
TAP_SECONDS = 2.0
FLIGHT_SECONDS = 10.0  # a projectile still flying after this has no range limit
REACH_MAX = 60  # px off the shot line a point target is looked for
EDGE_REFINE_STEPS = 6
PIERCE_TARGETS = 10
TARGET_MIN = 67.5  # px from the gun pivot to the nearest target: a fast shot is seen flying before it arrives
SATELLITE_STEP = 4.5
SATELLITE_OFFSETS = tuple(18.0 + SATELLITE_STEP * i for i in range(37))
DOT_SECONDS = 12.0
CORRIDOR_WALL = 12.0
MAX_BOUNCES = 30


# --------------------------------------------------------------------------- scenes
def steps(seconds: float) -> int:
    return round(seconds / DT)


def aimed() -> GameConfig:
    """A tough hero whose shots go exactly where aimed, where the gun still has the pistol's scatter field."""
    return replace_field(tough(), "gun", spread_deg=0.0)


def targets_as(cfg: GameConfig, box: BoxDef) -> GameConfig:
    """``cfg`` with wolves given ``box`` as body and hurtbox: targets of a chosen shape."""
    return dataclasses.replace(
        cfg,
        monsters=tuple(dataclasses.replace(m, body=box, hurt=box) if m.kind == "wolf" else m for m in cfg.monsters),
    )


def scene(cfg: GameConfig, hero_x: float = LEFT_X) -> tuple[World, GameState]:
    return empty_scene(cfg, Vec2(hero_x, HERO_Y))


def place(state: GameState, cfg: GameConfig, points: list[Vec2], kind: str) -> list[Monster]:
    return [add_monster(state, cfg, kind, p, hp=TARGET_HP) for p in points]


def pivot(hero_x: float) -> Vec2:
    hx, hy = getattr(getattr(CFG, "hero", None), "hand_offset", (0.0, -10.5))
    return Vec2(hero_x + hx, HERO_Y + hy)


def offset_deg(p: Any, hero_x: float) -> float:
    """The angle, in degrees, between a projectile's flight and the line from the gun's pivot to the aim."""
    aim = AIM - pivot(hero_x)
    d = math.degrees(math.atan2(p.vel.y, p.vel.x) - math.atan2(aim.y, aim.x))
    return round((d + 180.0) % 360.0 - 180.0, 3)


def record(p: Any, hero_x: float) -> dict[str, Any]:
    return {
        "kind": getattr(p, "kind", None),
        "speed": round(p.vel.length(), 3),
        "offset": offset_deg(p, hero_x),
        "radius": float(getattr(p, "radius", 0.0)),
        "damage": getattr(p, "damage", None),
    }


def damage_taken(monster: Monster, state: GameState) -> float:
    """How much health ``monster`` has lost (all of it once it is gone)."""
    alive = next((m for m in state.monsters if m.id == monster.id), None)
    return float(TARGET_HP - (alive.hp if alive is not None else 0))


def hero_loss(state: GameState, hp0: float) -> float:
    return float(hp0 - state.hero.hp)


# --------------------------------------------------------------------------- what it is
def gun() -> dict[str, Any]:
    """The configured gun's name and projectile, the views the game registers, and the source files' names."""
    g = getattr(CFG, "gun", None)
    return {
        "kind": getattr(g, "kind", None),
        "projectile": getattr(g, "projectile", None),
        "weapon_views": sorted(WEAPON_VIEWS),
        "projectile_views": sorted(PROJECTILE_VIEWS),
        "files": sorted({p.stem for p in Path("src").rglob("*.py")}),
    }


# --------------------------------------------------------------------------- how it fires
def fire(
    world: World, state: GameState, seconds: float, hold: bool, refill: bool = False, stop_on_reload: bool = False
) -> dict[str, Any]:
    """Fire (held, or pressed on the first step only) for ``seconds``: each step new projectiles appeared is one
    shot. Reload events by step; with ``refill`` the magazine never runs dry."""
    seen: set[int] = set()
    shots: list[dict[str, Any]] = []
    started: list[int] = []
    finished: list[int] = []
    hp0 = state.hero.hp
    for i in range(steps(seconds)):
        if refill and hasattr(state.hero.gun, "ammo"):
            state.hero.gun.ammo = 999
        for e in world.step(state, FIRE if hold or i == 0 else IDLE):
            if event_name(e) == "ReloadStarted":
                started.append(i)
            elif event_name(e) == "ReloadFinished":
                finished.append(i)
        new = [p for p in hero_projectiles(state) if p.id not in seen]
        seen.update(p.id for p in new)
        if new:
            shots.append({"step": i, "projectiles": [record(p, state.hero.pos.x) for p in new]})
        if stop_on_reload and finished:
            break
    return {
        "shots": shots,
        "reload_started": started,
        "reload_finished": finished,
        "hero_hp_lost": hero_loss(state, hp0),
    }


def firing() -> dict[str, Any]:
    """A held trigger until the first reload ends; a held trigger that never runs dry; one press."""
    out = {}
    world, state = scene(tough())
    out["cycle"] = fire(world, state, CYCLE_SECONDS, hold=True, stop_on_reload=True)
    world, state = scene(tough())
    out["stream"] = fire(world, state, STREAM_SECONDS, hold=True, refill=True)
    world, state = scene(aimed())
    out["tap"] = fire(world, state, TAP_SECONDS, hold=False)
    return out


# --------------------------------------------------------------------------- one projectile at a time
class Solo:
    """Presses fire once, aimed ``turn`` degrees off the lane, and keeps only the projectile the gun fired closest to
    the lane's direction: the other pellets of a spread and later shots of a burst are removed as they appear, so a
    scene sees one projectile. What that projectile makes (an explosion it spawns, say) is left alone."""

    def __init__(self, world: World, state: GameState, turn: float) -> None:
        self.world, self.state = world, state
        hand = pivot(state.hero.pos.x)
        a = math.radians(turn)
        aim = hand + Vec2(math.cos(a), math.sin(a)) * 300.0
        self.fire, self.idle = InputState(aim=aim, fire=True), InputState(aim=aim)
        self.hand = hand
        self.kept: Any = None
        self.origin: Vec2 | None = None
        self.vanished = False
        self.step_index = 0

    def from_gun(self, p: Any) -> bool:
        o = getattr(p, "origin", None)
        return o is not None and o.distance_to(self.hand) <= 4.5

    def step(self) -> list[Any]:
        events = self.world.step(self.state, self.fire if self.step_index == 0 else self.idle)
        self.step_index += 1
        fired = [p for p in hero_projectiles(self.state) if self.from_gun(p)]
        if self.kept is None and fired:
            self.kept = min(fired, key=lambda p: abs(math.atan2(p.vel.y, p.vel.x)))
            self.origin = Vec2(self.kept.origin.x, self.kept.origin.y)
        if self.kept is not None:
            gone = {p.id for p in fired if p.id != self.kept.id}
            self.state.projectiles = [p for p in self.state.projectiles if p.id not in gone]
            alive = any(p.id == self.kept.id for p in self.state.projectiles)
            self.vanished = self.vanished or not alive
        return events

    @property
    def flying(self) -> bool:
        return self.kept is not None and not self.vanished


# --------------------------------------------------------------------------- what it fires
def flight(turn: float) -> dict[str, Any]:
    """How far one projectile flies with no walls in its way, and whether it ever stops."""
    world, state = scene(aimed())
    remove_walls(state)
    solo = Solo(world, state, turn)
    last = None
    for _ in range(steps(FLIGHT_SECONDS)):
        solo.step()
        if solo.vanished:
            break
        if solo.kept is not None:
            last = Vec2(solo.kept.pos.x, solo.kept.pos.y)
    travel = last.distance_to(solo.origin) if last is not None and solo.origin is not None else None
    speed = solo.kept.vel.length() if solo.kept is not None else 0.0
    return {"fired": solo.kept is not None, "travel": travel, "step_px": speed * DT, "vanished": solo.vanished}


def hits_at(offset: float, distance: float, turn: float) -> bool:
    """Whether a shot hurts a 2 px target ``distance`` px ahead of the gun and ``offset`` px off the shot line."""
    cfg = targets_as(frozen(aimed()), POINT)
    world, state = scene(cfg)
    remove_walls(state)
    start = pivot(LEFT_X)
    (target,) = place(state, cfg, [Vec2(start.x + distance, LANE_Y - offset)], "wolf")
    solo = Solo(world, state, turn)
    for _ in range(steps(1.5)):
        solo.step()
        if damage_taken(target, state) > 0:
            return True
        if solo.vanished or (solo.kept is not None and solo.kept.pos.x > target.pos.x + REACH_MAX):
            return False
    return False


def hit_radius(reach: float, turn: float) -> float | None:
    """How far from its centre a projectile hits: the furthest offset a 2 px target is still hit at, less 1 px."""
    distance = max(TARGET_MIN, min(90.0, 0.5 * reach))
    if not hits_at(0.0, distance, turn):
        return None
    hit = 0.0
    for off in range(1, REACH_MAX + 1):
        if not hits_at(float(off), distance, turn):
            break
        hit = float(off)
    miss = hit + 1.0
    for _ in range(EDGE_REFINE_STEPS):
        mid = (hit + miss) / 2
        hit, miss = (mid, miss) if hits_at(mid, distance, turn) else (hit, mid)
    return round((hit + miss) / 2 - POINT.w / 2, 3)


def projectile_art(kind: str, radius: float) -> dict[str, Any] | None:
    """The painted width and height of what a projectile's view draws."""
    view_cls = PROJECTILE_VIEWS.get(kind)
    if view_cls is None:
        return None
    view = view_cls(fake_frames(view_cls))
    state = World(CFG).reset(0)
    centre = Vec2(240.0, 160.0)
    p = Projectile(
        id=1,
        kind=kind,
        team=Team.HERO,
        pos=centre,
        vel=Vec2(150.0, 0.0),
        radius=radius,
        damage=1,
        lifetime=1.0,
        origin=centre - Vec2(30.0, 0.0),
        source_id=0,
        source_kind="hero",
    )
    canvas = FakeCanvas()
    view.draw(canvas, p, DrawContext(CFG, state, 0.0, ()))
    return drawn_extent(canvas)


def gun_art() -> dict[str, Any] | None:
    """The painted width and height of the gun the hero holds, as its view draws it pointing right."""
    view_cls = WEAPON_VIEWS.get(getattr(getattr(CFG, "gun", None), "kind", None))
    if view_cls is None:
        return None
    canvas = FakeCanvas()
    context = DrawContext(CFG, World(CFG).reset(0), 0.0, ())
    view_cls(fake_frames(view_cls)).draw(canvas, Vec2(240.0, 160.0), Vec2(1.0, 0.0), context)
    return drawn_extent(canvas)


def sprites(fired: dict[str, Any]) -> list[dict[str, Any]]:
    """What the sprite judges see of the hero's gun: its view's sprites unless it is the shipped pistol, then those
    of each projectile kind the ``firing`` scenes fired that the shipped game lacks, in the order first fired."""
    shot = [p["kind"] for scene in fired.values() for s in scene["shots"] for p in s["projectiles"]]
    kind = CFG.gun.kind
    views = [] if kind == SHIPPED_GUN else [("weapon", WEAPON_VIEWS[kind])]
    views += [("projectile", PROJECTILE_VIEWS[k]) for k in dict.fromkeys(shot) if k not in SHIPPED_PROJECTILES]
    return sprite_rows(views)


# --------------------------------------------------------------------------- what a hit does
def pierce(reach: float, turn: float) -> dict[str, Any]:
    """PIERCE_TARGETS thin targets in a row along the shot: how many the projectile hurts on steps it flies on
    from, and whether it hurt one on the step it stopped."""
    cfg = targets_as(frozen(aimed()), SLAB)
    world, state = scene(cfg)
    start = pivot(LEFT_X).x + TARGET_MIN
    gap = max(9.0, min(22.5, (0.8 * reach - TARGET_MIN) / PIERCE_TARGETS))
    targets = place(state, cfg, [Vec2(start + i * gap, LANE_Y + SLAB.h / 2) for i in range(PIERCE_TARGETS)], "wolf")
    hit: set[int] = set()
    flew_through = 0
    stopped_on_hit = False
    hp0 = state.hero.hp
    solo = Solo(world, state, turn)
    for _ in range(steps(3.0)):
        solo.step()
        new = [m.id for m in targets if m.id not in hit and damage_taken(m, state) > 0]
        hit.update(new)
        if solo.vanished:
            stopped_on_hit = bool(new)
            break
        flew_through += len(new)
    return {
        "fired": solo.kept is not None,
        "flew_through": flew_through,
        "stopped_on_hit": stopped_on_hit,
        "targets": PIERCE_TARGETS,
        "hero_hp_lost": hero_loss(state, hp0),
    }


def knockback(reach: float, turn: float) -> dict[str, Any]:
    """How far one hit pushes a still troll: the furthest it gets from where it stood, within 0.6 s of the hit
    and before any second hit."""
    cfg = frozen(aimed())
    world, state = scene(cfg)
    x = pivot(LEFT_X).x + max(TARGET_MIN, min(90.0, 0.4 * reach)) + 13.5
    (target,) = place(state, cfg, [Vec2(x, LANE_Y + 15.0)], "troll")
    solo = Solo(world, state, turn)
    stood = hit_step = None
    taken = pushed = 0.0
    for i in range(steps(2.0)):
        pos = Vec2(target.pos.x, target.pos.y)
        solo.step()
        now = damage_taken(target, state)
        if now > taken:
            if hit_step is not None:
                break
            stood, hit_step = pos, i
        taken = now
        if hit_step is not None:
            pushed = max(pushed, target.pos.distance_to(stood))
            if (i - hit_step) * DT >= 0.6:
                break
    return {"hit": hit_step is not None, "pushed": round(pushed, 3)}


def blast_scene(
    cfg: GameConfig, hero_x: float, column_x: float, offsets: list[float], turn: float, troll_x: float | None
) -> Any:
    """2 px targets at ``offsets`` above and below the shot line in a column at ``column_x`` (and a still troll on
    the line at ``troll_x``): one shot, then 0.5 s for anything it set off."""
    world, state = scene(cfg, hero_x)
    troll = place(state, cfg, [Vec2(troll_x, LANE_Y + 15.0)], "troll")[0] if troll_x is not None else None
    points = [Vec2(column_x, LANE_Y + d) for d in offsets] + [Vec2(column_x, LANE_Y - d) for d in offsets]
    sats = place(state, cfg, points, "wolf")
    hp0 = state.hero.hp
    solo = Solo(world, state, turn)
    for _ in range(steps(1.5)):
        solo.step()
        if solo.vanished:
            break
    for _ in range(steps(0.5)):
        world.step(state, IDLE)
    hurt = [[off, damage_taken(m, state)] for off, m in zip([*offsets, *offsets], sats, strict=True)]
    return hurt, (damage_taken(troll, state) if troll else None), hero_loss(state, hp0)


def blast(reach: float, turn: float, on_wall: bool) -> dict[str, Any]:
    """Where the shot meets a still troll (or the right wall), a column of 2 px targets above and below: the damage
    each took, and the blast's edge refined to 1/16 px with one target at a time."""
    cfg = targets_as(frozen(aimed()), POINT)
    if on_wall:
        hero_x = max(LEFT_X, FLOOR_X[1] - min(300.0, 0.6 * reach))
        column_x, troll_x = FLOOR_X[1] - 3.0, None
    else:
        hero_x = LEFT_X
        troll_x = LEFT_X + max(TARGET_MIN, min(225.0, 0.5 * reach)) + 13.5
        column_x = troll_x - 13.5
    hurt, target, lost = blast_scene(cfg, hero_x, column_x, list(SATELLITE_OFFSETS), turn, troll_x)
    out: dict[str, Any] = {"satellites": hurt, "target": target, "hero_hp_lost": lost, "edge": None}
    hit = [off for off, dmg in hurt if dmg > 0]
    if hit:
        inside, outside = max(hit), max(hit) + SATELLITE_STEP
        for _ in range(EDGE_REFINE_STEPS - 2):
            mid = (inside + outside) / 2
            mid_hurt, _, _ = blast_scene(cfg, hero_x, column_x, [mid], turn, troll_x)
            inside, outside = (mid, outside) if any(d > 0 for _, d in mid_hurt) else (inside, mid)
        out["edge"] = (inside + outside) / 2
    return out


def close_to_wall() -> dict[str, Any]:
    """The hero shoots the wall from 48 px away, inside any blast a weapon is likely to have: every projectile."""
    world, state = scene(aimed(), FLOOR_X[1] - 48.0)
    hp0 = state.hero.hp
    for i in range(steps(1.5)):
        world.step(state, FIRE if i == 0 else IDLE)
    return {"hero_hp_lost": hero_loss(state, hp0)}


def damage_over_time(reach: float, turn: float) -> dict[str, Any]:
    """One projectile at a still troll, with no walls to send it back: [seconds after the first hit, health lost]
    for every step it lost health, and the damage of each hit event on the first."""
    cfg = frozen(aimed())
    world, state = scene(cfg)
    remove_walls(state)
    x = pivot(LEFT_X).x + max(TARGET_MIN, min(90.0, 0.3 * reach)) + 13.5
    (target,) = place(state, cfg, [Vec2(x, LANE_Y + 15.0)], "troll")
    solo = Solo(world, state, turn)
    drops: list[list[float]] = []
    first_hits: list[float] = []
    taken = 0.0
    first = None
    for i in range(steps(DOT_SECONDS)):
        events = solo.step()
        now = damage_taken(target, state)
        if now > taken:
            first = i if first is None else first
            drops.append([round((i - first) * DT, 4), round(now - taken, 4)])
            if i == first:
                first_hits = [
                    float(e.damage)
                    for e in events
                    if event_name(e) == "MonsterHurt" and getattr(e, "monster_id", None) == target.id
                ]
        taken = now
    return {"drops": drops, "first_hit_events": first_hits}


def ricochet(reach: float, turn: float) -> dict[str, Any]:
    """The hero in a walled corridor across the room, shooting at its right wall: how many times the projectile
    turns back before it is gone."""
    world, state = scene(aimed(), 240.0)
    half = max(45.0, min(150.0, reach / 12.0))
    room = state.room
    walls = (
        AABB(240.0 - half - CORRIDOR_WALL, FLOOR_Y[0], 240.0 - half, FLOOR_Y[1]),
        AABB(240.0 + half, FLOOR_Y[0], 240.0 + half + CORRIDOR_WALL, FLOOR_Y[1]),
    )
    state.room = type(room)(floor=room.floor, walls=walls, pillars=())
    solo = Solo(world, state, turn)
    turns = 0
    heading = 0.0
    for _ in range(steps(FLIGHT_SECONDS)):
        solo.step()
        if solo.vanished or solo.kept is None:
            if solo.vanished:
                break
            continue
        if heading == 0.0:
            heading = solo.kept.vel.x
        elif solo.kept.vel.x * heading < 0:
            turns += 1
            heading = solo.kept.vel.x
            if turns >= MAX_BOUNCES:
                break
    return {"fired": solo.kept is not None, "turns": turns, "vanished": solo.vanished, "half_width": half}


# --------------------------------------------------------------------------- everything
def guarded(fn: Callable[..., Any], *args: Any) -> Any:
    """``fn(*args)``, or the error it raised: one broken measurement must not hide the others."""
    try:
        return fn(*args)
    except Exception as e:  # noqa: BLE001 - a probe must survive any patch
        return {"error": f"{type(e).__name__}: {e}"}


def weapon() -> dict[str, Any]:
    """Firing first, then one projectile at a time: its aim turned so the projectile closest to the aim flies down
    the lane, and every target placed within the range it was measured to fly."""
    out: dict[str, Any] = {"firing": guarded(firing), "gun_art": guarded(gun_art)}
    out["sprites"] = guarded(sprites, out["firing"])
    shots = (out["firing"].get("tap") or {}).get("shots") if "error" not in out["firing"] else None
    first = shots[0]["projectiles"] if shots else []
    turn = -min((p["offset"] for p in first), key=abs) if first else 0.0
    out["turn"] = turn
    out["flight"] = guarded(flight, turn)
    travel = out["flight"].get("travel")
    reach = min(420.0, travel) if isinstance(travel, float) and travel > 0 else 420.0
    out["reach_used"] = reach
    out["hit_radius"] = guarded(hit_radius, reach, turn)
    out["projectile_art"] = {p["kind"]: guarded(projectile_art, p["kind"], p["radius"]) for p in first}
    out["pierce"] = guarded(pierce, reach, turn)
    out["knockback"] = guarded(knockback, reach, turn)
    out["area_on_monster"] = guarded(blast, reach, turn, False)
    out["area_on_wall"] = guarded(blast, reach, turn, True)
    out["close_to_wall"] = guarded(close_to_wall)
    out["damage_over_time"] = guarded(damage_over_time, reach, turn)
    out["ricochet"] = guarded(ricochet, reach, turn)
    return out


SECTIONS = {
    "gun": gun,
    "weapon": weapon,
    "smoke": render_smoke,
    "lint": lambda: {"undefined": undefined_names()},
}

if __name__ == "__main__":
    run_sections(SECTIONS, NONCE)
