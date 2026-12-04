"""Room layout (walls, pillars) and spawn placement."""

from __future__ import annotations

import random

from dungeon.config import BoxDef, GameConfig
from dungeon.geometry import AABB, Vec2, aabb_overlap
from dungeon.sim.state import Room, box_at


class SpawnError(RuntimeError):
    """Raised when a monster can't be placed within the retry cap."""


def build_room(cfg: GameConfig) -> Room:
    """Walls around the border plus the configured pillars."""
    t = cfg.display.tile
    size = cfg.room.tiles * t
    floor = AABB(t, t, size - t, size - t)
    walls = (
        AABB(0, 0, size, t),
        AABB(0, size - t, size, size),
        AABB(0, t, t, size - t),
        AABB(size - t, t, size, size - t),
    )
    p = cfg.room.pillar_size * t
    pillars = tuple(
        AABB(tx * t, ty * t, tx * t + p, ty * t + p) for tx, ty in cfg.room.pillar_tiles
    )
    return Room(floor=floor, walls=walls, pillars=pillars)


def find_spawn(
    rng: random.Random,
    room: Room,
    body: BoxDef,
    hero_pos: Vec2,
    min_hero_dist: float,
    occupied: list[AABB],
    attempts: int,
) -> Vec2:
    """A random floor position for a body box clear of walls, pillars and ``occupied``.

    Raises ``SpawnError`` after ``attempts`` failed tries.
    """
    f = room.floor
    # Ranges for the position such that the body box stays on the floor.
    x_lo = f.x0 + body.w / 2 - body.ox
    x_hi = f.x1 - body.w / 2 - body.ox
    y_lo = f.y0 + body.h / 2 - body.oy
    y_hi = f.y1 - body.h / 2 - body.oy
    for _ in range(attempts):
        pos = Vec2(rng.uniform(x_lo, x_hi), rng.uniform(y_lo, y_hi))
        if pos.distance_to(hero_pos) < min_hero_dist:
            continue
        box = box_at(pos, body)
        if any(aabb_overlap(box, s) for s in room.pillars):
            continue
        if any(aabb_overlap(box, o) for o in occupied):
            continue
        return pos
    raise SpawnError(f"could not place a {body.w}x{body.h} body after {attempts} attempts")
