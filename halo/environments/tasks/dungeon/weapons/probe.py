"""Weapons probe: runs inside a game workspace and prints raw measurements of the hero's gun as one JSON line. Every
scene shoots right along y = 209.5, a row no pillar crosses. Usage, from the workspace:
``printf 'NONCE\\n[]\\n' | python -I -B <this file> [section ...]``; no sections means all of them. The result line
starts with NONCE, read by ``probe_boot`` before any game code is imported, so game code cannot forge it."""

from __future__ import annotations

import dataclasses
import math
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent))  # probe_boot and probe_lib, beside this file
from probe_boot import start as start_probe  # noqa: E402

NONCE = start_probe()

from dungeon.config import DEFAULT_CONFIG, BoxDef  # noqa: E402
from dungeon.geometry import Vec2  # noqa: E402
from dungeon.input import InputState  # noqa: E402
from probe_lib import (  # noqa: E402
    DT,
    Player,
    add_monster,
    build_renderer,
    diff_points,
    draw,
    empty_scene,
    event_name,
    frozen,
    hero_projectiles,
    pygame_or_none,
    remove_walls,
    render_smoke,
    replace_field,
    run_sections,
    tough,
    undefined_names,
)

HERO_POS = Vec2(52, 220)
LANE_Y = 209.5  # the gun pivot's height for HERO_POS
AIM = Vec2(450, LANE_Y)
FIRE = InputState(aim=AIM, fire=True)
IDLE = InputState(aim=AIM)
TARGET_HP = 1_000_000
LANE_X = (142.0, 217.0, 292.0, 367.0)
# Satellites: 2 px wolves in a column across the shot line, every 7.5 px from 15 to 120 px either side (those that
# would stand off the floor left out), so the distance from a blast to each is exact whichever point of a monster a
# blast measures to.
SATELLITE_OFFSETS = tuple(15.0 + 7.5 * i for i in range(15))
FLOOR_Y = (16.0, 304.0)  # the floor's top and bottom edges
POINT = BoxDef(2, 2)
AOE_TARGET_X = 292.0
AOE_SATELLITE_X = 275.5  # where a bullet meets the target's hurtbox
WALL_SATELLITE_X = 455.0
# Reach: 2 px wolves along the shot line, ever closer to it; the first one hit tells how far from its centre a
# bullet hits.
REACH_OFFSETS = tuple(float(d) for d in range(18, -1, -1))
BOUNCE_AIM = Vec2(450, LANE_Y + 104)  # down and right: off the bottom wall, clear of the pillars
SELF_BLAST_POS = Vec2(416, 220)  # the hero 48 px from where its shot meets the right wall
# A held trigger this long past the last shot ends a recording: longer than any pause weapons/measure.py reads as
# a reload (RELOAD_GAP), shorter than the pistol's 1.2 s reload.
QUIET_SECONDS = 1.0


def aimed() -> Any:
    """A tough hero whose shots go exactly where aimed, so single-shot scenes are not at the mercy of spread."""
    return replace_field(tough(), "gun", spread_deg=0.0)


def steps(seconds: float) -> int:
    return round(seconds / DT)


def vec(v: Vec2) -> list[float]:
    return [round(v.x, 3), round(v.y, 3)]


def projectile_record(p: Any) -> dict[str, Any]:
    return {
        "speed": round(p.vel.length(), 3),
        "angle": round(math.degrees(math.atan2(p.vel.y, p.vel.x)), 3),
        "radius": float(p.radius),
        "damage": p.damage,
        "lifetime": round(getattr(p, "lifetime", 0.0) + getattr(p, "age", 0.0), 4),
    }


def shoot(world: Any, state: Any, n: int, hold: bool, infinite_ammo: bool = False) -> dict[str, Any]:
    """Fire (held, or tapped on the first step only) for ``n`` steps; record every new hero projectile by step,
    plus reload events and the hero's hp."""
    seen: set[int] = set()
    shots: list[dict[str, Any]] = []
    reload_started: list[int] = []
    reload_finished: list[int] = []
    hp0 = state.hero.hp
    for i in range(n):
        if infinite_ammo:
            state.hero.gun.ammo = 999
        events = world.step(state, FIRE if hold or i == 0 else IDLE)
        for e in events:
            if event_name(e) == "ReloadStarted":
                reload_started.append(i)
            elif event_name(e) == "ReloadFinished":
                reload_finished.append(i)
        new = [p for p in hero_projectiles(state) if p.id not in seen]
        seen.update(p.id for p in new)
        if new:
            shots.append({"step": i, "projectiles": [projectile_record(p) for p in new]})
    return {
        "shots": shots,
        "reload_started": reload_started,
        "reload_finished": reload_finished,
        "hero_hp_lost": hp0 - state.hero.hp,
    }


def follow_first_projectile(world: Any, state: Any, n: int, after_step: Any = None) -> dict[str, Any]:
    """Tap fire and run ``n`` steps, following the first hero projectile until it vanishes: its path's turns,
    speeds and end."""
    tracked = None
    origin = None
    last = None
    flips = 0
    speeds: list[float] = []
    velocities: list[list[float]] = []  # the first few distinct velocities, in order
    vanished_step = None
    life_left = None
    for i in range(n):
        events = world.step(state, FIRE if i == 0 else IDLE)
        if after_step is not None:
            after_step(i, events)
        ps = {p.id: p for p in hero_projectiles(state)}
        if tracked is None and ps:
            tracked = min(ps)
            origin = Vec2(ps[tracked].origin.x, ps[tracked].origin.y) if hasattr(ps[tracked], "origin") else HERO_POS
        if tracked is None or vanished_step is not None:
            continue
        p = ps.get(tracked)
        if p is None:
            vanished_step = i
            continue
        if last is not None and (p.vel.x > 0) != (last["vx"] > 0):
            flips += 1
        speeds.append(round(p.vel.length(), 3))
        if len(velocities) < 3 and (not velocities or vec(p.vel) != velocities[-1]):
            velocities.append(vec(p.vel))
        last = {"pos": p.pos, "vx": p.vel.x}
        life_left = getattr(p, "lifetime", None)
    max_dist = None
    if last is not None and origin is not None:
        max_dist = round(last["pos"].distance_to(origin), 3)
    return {
        "fired": tracked is not None,
        "direction_flips": flips,
        "speeds": sorted(set(speeds)),
        "velocities": velocities,
        "last_pos": vec(last["pos"]) if last else None,
        "travel": max_dist,
        "vanished_step": vanished_step,
        "life_left_at_vanish": None if life_left is None else round(life_left, 4),
    }


def static() -> dict[str, Any]:
    c = DEFAULT_CONFIG
    out: dict[str, Any] = {"dt": c.sim.dt, "hero_hp": c.hero.hp, "hero_speed": c.hero.speed}
    for m in c.monsters:
        out[f"{m.kind}_hp"] = m.hp
        out[f"{m.kind}_speed"] = m.speed
        for name in ("arrow_speed", "arrow_damage", "damage"):
            if hasattr(m.attack, name):
                out[f"{m.kind}_attack_{name}"] = getattr(m.attack, name)
    return out


def magazine_cycle() -> dict[str, Any]:
    world, state = empty_scene(tough(), HERO_POS)
    return shoot(world, state, steps(9.0), hold=True)


def stream() -> dict[str, Any]:
    world, state = empty_scene(tough(), HERO_POS)
    return shoot(world, state, steps(12.0), hold=True, infinite_ammo=True)


def tap() -> dict[str, Any]:
    world, state = empty_scene(aimed(), HERO_POS)
    return shoot(world, state, steps(1.5), hold=False)


def travel() -> dict[str, Any]:
    world, state = empty_scene(aimed(), HERO_POS)
    remove_walls(state)
    return follow_first_projectile(world, state, steps(8.0))


def bounce() -> dict[str, Any]:
    world, state = empty_scene(replace_field(aimed(), "gun", bullet_lifetime=6.0), HERO_POS)
    return follow_first_projectile(world, state, steps(6.5))


def bounce_angled() -> dict[str, Any]:
    """A shot down and to the right meets the bottom wall at an angle; a mirror bounce keeps its sideways speed."""
    world, state = empty_scene(replace_field(aimed(), "gun", bullet_lifetime=6.0), HERO_POS)
    fire, idle = InputState(aim=BOUNCE_AIM, fire=True), InputState(aim=BOUNCE_AIM)
    velocities: list[list[float]] = []
    for i in range(steps(2.0)):
        world.step(state, fire if i == 0 else idle)
        ps = hero_projectiles(state)
        if not ps:
            if velocities:
                break
            continue
        v = vec(ps[0].vel)
        if not velocities or v != velocities[-1]:
            velocities.append(v)
        if len(velocities) == 2:
            break
    return {"velocities": velocities}


def hits(state: Any, monsters: list[Any], starts: list[Vec2]) -> list[dict[str, Any]]:
    by_id = {m.id: m for m in state.monsters}
    out = []
    for m, start in zip(monsters, starts, strict=True):
        now = by_id.get(m.id, m)
        out.append(
            {
                "pos": vec(start),
                "damage": TARGET_HP - now.hp,
                "moved": round(now.pos.distance_to(start), 3),
            }
        )
    return out


def place(state: Any, cfg: Any, points: list[Vec2], kind: str = "troll") -> list[Any]:
    return [add_monster(state, cfg, kind, Vec2(p.x, p.y), hp=TARGET_HP) for p in points]


def with_point_wolves(cfg: Any) -> Any:
    """``cfg`` with wolves shrunk to 2 px body and hurtbox centred on their position: point-like targets."""
    return dataclasses.replace(
        cfg,
        monsters=tuple(
            dataclasses.replace(m, body=POINT, hurt=POINT) if m.kind == "wolf" else m for m in cfg.monsters
        ),
    )


def lane() -> dict[str, Any]:
    cfg = frozen(aimed())
    world, state = empty_scene(cfg, HERO_POS)
    starts = [Vec2(x, LANE_Y + 15) for x in LANE_X]
    targets = place(state, cfg, starts)
    hurt_events: dict[int, int] = {}
    shot = shoot_and_watch(world, state, steps(1.0), hurt_events)
    out = {"targets": hits(state, targets, starts), **shot}
    for t, m in zip(out["targets"], targets, strict=True):
        t["hurt_events"] = hurt_events.get(m.id, 0)
    return out


def shoot_and_watch(world: Any, state: Any, n: int, hurt_events: dict[int, int]) -> dict[str, Any]:
    def count(_: int, events: list[Any]) -> None:
        for e in events:
            if event_name(e) == "MonsterHurt":
                hurt_events[e.monster_id] = hurt_events.get(e.monster_id, 0) + 1

    hp0 = state.hero.hp
    path = follow_first_projectile(world, state, n, after_step=count)
    return {"bullet": path, "hero_hp_lost": hp0 - state.hero.hp}


def satellites(x: float) -> list[Vec2]:
    points = [Vec2(x, LANE_Y + d) for d in SATELLITE_OFFSETS] + [Vec2(x, LANE_Y - d) for d in SATELLITE_OFFSETS]
    return [p for p in points if FLOOR_Y[0] + 1 < p.y < FLOOR_Y[1] - 1]


def aoe_monster() -> dict[str, Any]:
    cfg = with_point_wolves(frozen(aimed()))
    world, state = empty_scene(cfg, HERO_POS)
    target_start = Vec2(AOE_TARGET_X, LANE_Y + 15)
    sat_starts = satellites(AOE_SATELLITE_X)
    target = place(state, cfg, [target_start])
    sats = place(state, cfg, sat_starts, "wolf")
    shot = shoot_and_watch(world, state, steps(1.5), {})
    return {
        "target": hits(state, target, [target_start])[0],
        "satellites": hits(state, sats, sat_starts),
        **shot,
    }


def aoe_wall() -> dict[str, Any]:
    cfg = with_point_wolves(frozen(aimed()))
    world, state = empty_scene(cfg, HERO_POS)
    sat_starts = satellites(WALL_SATELLITE_X)
    sats = place(state, cfg, sat_starts, "wolf")
    shot = shoot_and_watch(world, state, steps(1.5), {})
    return {"satellites": hits(state, sats, sat_starts), **shot}


def aoe_self() -> dict[str, Any]:
    """The hero shoots the wall from close by, standing well inside any blast a task asks for."""
    world, state = empty_scene(aimed(), SELF_BLAST_POS)
    return shoot_and_watch(world, state, steps(1.5), {})


def reach() -> dict[str, Any]:
    """Point targets along the shot, each closer to its line than the last: the first one hit is the furthest
    from a bullet's centre that it still hits. Returns that offset (None if none was hit)."""
    cfg = with_point_wolves(frozen(aimed()))
    world, state = empty_scene(cfg, HERO_POS)
    starts = [Vec2(97.0 + 18.0 * i, LANE_Y - off) for i, off in enumerate(REACH_OFFSETS)]
    targets = place(state, cfg, starts, "wolf")
    shoot_and_watch(world, state, steps(1.0), {})
    damaged = [off for off, t in zip(REACH_OFFSETS, hits(state, targets, starts), strict=True) if t["damage"] > 0]
    return {"first_hit_offset": damaged[0] if damaged else None, "target_half_size": POINT.w / 2}


def bullet_visual() -> dict[str, Any]:
    if pygame_or_none() is None:
        return {"skipped": "pygame is not installed"}
    cfg = aimed()
    world, state = empty_scene(cfg, HERO_POS)
    renderer = build_renderer(cfg)
    bullet = None
    for i in range(steps(2.0)):
        world.step(state, FIRE if i == 0 else IDLE)
        ps = hero_projectiles(state)
        if ps and ps[0].pos.x >= 225:
            bullet = ps[0]
            break
    if bullet is None:
        return {"error": "no hero bullet reached the middle of the room"}
    with_bullet = draw(renderer, state)
    state.projectiles = [p for p in state.projectiles if p not in hero_projectiles(state)]
    without = draw(renderer, state)
    cx, cy = round(bullet.pos.x), round(bullet.pos.y)
    pts = diff_points(with_bullet, without, (cx - 60, cy - 60, cx + 61, cy + 61))
    if not pts:
        return {"pixels": 0, "pos": [cx, cy]}
    ys = [y for _, y in pts]
    xs = [x for x, _ in pts]
    colors = [tuple(with_bullet.get_at(p))[:3] for p in pts]
    return {
        "pixels": len(pts),
        "pos": [cx, cy],
        "height": max(ys) - min(ys) + 1,
        "width": max(xs) - min(xs) + 1,
        "colors": colors[:400],
    }


def wall_flash() -> dict[str, Any]:
    """Shoot the right wall with the renderer consuming events like the app does; measure how far from the
    impact the frame changes, against the last frame before the bullet vanished drawn without it."""
    pygame = pygame_or_none()
    if pygame is None:
        return {"skipped": "pygame is not installed"}
    cfg = aimed()
    world, state = empty_scene(cfg, HERO_POS)
    renderer = build_renderer(cfg)
    torches = [(round(x), round(y)) for x, y in cfg.room.torches]
    reference = None
    impact = None
    frames: list[dict[str, Any]] = []
    vanished = None
    for i in range(steps(2.5)):
        renderer.advance(DT)
        events = world.step(state, FIRE if i == 0 else IDLE)
        renderer.effects.consume(events)
        frame = draw(renderer, state)
        ps = hero_projectiles(state)
        if vanished is None:
            if ps:
                # the reference frame leaves the bullet out, so only what the impact adds is compared
                kept = state.projectiles
                state.projectiles = [p for p in kept if p not in ps]
                # where the bullet meets the right wall, whatever its speed or size
                impact = Vec2(state.room.floor.x1 - ps[0].radius, ps[0].pos.y)
                reference = draw(renderer, state)
                state.projectiles = kept
            elif reference is not None:
                vanished = i
        if vanished is None or impact is None:
            continue
        cx, cy = round(impact.x), round(impact.y)
        pts = [
            (x, y)
            for x, y in diff_points(frame, reference, (cx - 165, cy - 165, cx + 166, cy + 166))
            if not any(abs(x - tx) <= 24 and abs(y - ty) <= 24 for tx, ty in torches)
        ]
        dists = sorted(math.hypot(x - impact.x, y - impact.y) for x, y in pts)
        frames.append(
            {
                "t": round((i - vanished) * DT, 4),
                "pixels": len(pts),
                "extent": round(dists[int(0.97 * (len(dists) - 1))], 2) if dists else 0.0,
            }
        )
        if (i - vanished) * DT > 1.5:
            break
    return {"impact": vec(impact) if impact else None, "frames": frames}


def clear_room(state: Any, cfg: Any) -> None:
    """The scene the other probes use, in a live app: the hero at HERO_POS, only the far passive troll."""
    state.monsters, state.projectiles = [], []
    state.hero.pos = HERO_POS
    add_monster(state, cfg, "troll", Vec2(40, 40), hp=TARGET_HP)


def record_shots(player: Player, seconds: float, until: int | None = None) -> list[dict[str, Any]]:
    """Hold fire for up to ``seconds``, stopping at ``until`` trigger pulls or once the trigger has been held
    QUIET_SECONDS past the last shot (the magazine is out), then let go; each frame that new hero projectiles
    appeared is one shot, with its frame and projectiles."""
    seen = {p.id for p in hero_projectiles(player.state)}
    shots: list[dict[str, Any]] = []
    player.fire = True
    for i in range(steps(seconds)):
        player.frame()
        new = [p for p in hero_projectiles(player.state) if p.id not in seen]
        seen.update(p.id for p in new)
        if new:
            shots.append({"step": i, "projectiles": [projectile_record(p) for p in new]})
            if until is not None and len(shots) >= until:
                break
        elif shots and (i - shots[-1]["step"]) * DT >= QUIET_SECONDS:
            break
    player.fire = False
    player.frame(steps(0.3))
    return shots


def swap() -> dict[str, Any]:
    """Weapon keys, pressed in the real app: what the gun fires after 2, then after 1; and, from a fresh game, what
    each gun has left after 2 pistol shots, a switch to 2, 1 shot, and a switch back to 1."""
    pygame = pygame_or_none()
    if pygame is None:
        return {"skipped": "pygame is not installed"}
    cfg = frozen(aimed())
    out: dict[str, Any] = {}
    with Player(cfg) as player:
        clear_room(player.state, cfg)
        player.aim = AIM
        player.press(pygame.K_2)
        player.frame(steps(0.3))
        out["after_2"] = record_shots(player, 4.0)
        player.press(pygame.K_1)
        player.frame(steps(0.3))
        out["after_1"] = record_shots(player, 4.0)
    with Player(cfg) as player:
        clear_room(player.state, cfg)
        player.aim = AIM
        record_shots(player, 2.0, until=2)
        player.press(pygame.K_2)
        player.frame(steps(0.3))
        record_shots(player, 2.0, until=1)
        player.press(pygame.K_1)
        player.frame(steps(0.3))
        out["first_gun_left"] = record_shots(player, 3.0)
        player.press(pygame.K_2)
        player.frame(steps(0.3))
        out["second_gun_left"] = record_shots(player, 3.0)
    return out


def smoke() -> dict[str, Any]:
    return render_smoke()


def lint() -> dict[str, Any]:
    return {"undefined": undefined_names()}


SECTIONS = {
    "static": static,
    "magazine_cycle": magazine_cycle,
    "stream": stream,
    "tap": tap,
    "travel": travel,
    "bounce": bounce,
    "lane": lane,
    "aoe_monster": aoe_monster,
    "aoe_wall": aoe_wall,
    "aoe_self": aoe_self,
    "reach": reach,
    "bounce_angled": bounce_angled,
    "swap": swap,
    "bullet_visual": bullet_visual,
    "wall_flash": wall_flash,
    "smoke": smoke,
    "lint": lint,
}

if __name__ == "__main__":
    run_sections(SECTIONS, NONCE, sys.argv[1:] or None)
