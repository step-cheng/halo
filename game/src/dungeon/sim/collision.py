"""Collision resolution: bodies vs static geometry, body vs body, projectile sweeps."""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from dungeon.config import BoxDef
from dungeon.geometry import AABB, Vec2, aabb_mtv, aabb_overlap, axis_pushes, segment_vs_aabb
from dungeon.sim.state import Room, box_at

_TOUCH_EPS = 1e-9  # overlaps below this are treated as touching


def move_and_slide(pos: Vec2, delta: Vec2, body: BoxDef, statics: Sequence[AABB]) -> Vec2:
    """Move a body by ``delta``: along x and resolve, then along y and resolve.

    Blocked axes stop at the obstacle's face, so bodies slide along walls.
    """
    x, y = pos.x, pos.y
    if delta.x != 0.0:
        x += delta.x
        box = box_at(Vec2(x, y), body)
        for s in statics:
            if aabb_overlap(box, s):
                x += (s.x0 - box.x1) if delta.x > 0 else (s.x1 - box.x0)
                box = box_at(Vec2(x, y), body)
    if delta.y != 0.0:
        y += delta.y
        box = box_at(Vec2(x, y), body)
        for s in statics:
            if aabb_overlap(box, s):
                y += (s.y0 - box.y1) if delta.y > 0 else (s.y1 - box.y0)
                box = box_at(Vec2(x, y), body)
    return Vec2(x, y)


def push_out_of_statics(pos: Vec2, body: BoxDef, statics: Sequence[AABB]) -> Vec2:
    """Push a body out of any static boxes it overlaps, using minimum translation vectors."""
    for _ in range(4):
        box = box_at(pos, body)
        moved = False
        for s in statics:
            mtv = aabb_mtv(box, s)
            if mtv.x != 0.0 or mtv.y != 0.0:
                pos = pos + mtv
                box = box.moved(mtv.x, mtv.y)
                moved = True
        if not moved:
            break
    return pos


def body_is_clear(box: AABB, room: Room) -> bool:
    """True if ``box`` is inside the floor and doesn't overlap a pillar."""
    if not room.floor.contains_box(box, _TOUCH_EPS):
        return False
    return not any(_overlaps(box, p) for p in room.pillars)


def _overlaps(a: AABB, b: AABB) -> bool:
    return (
        min(a.x1, b.x1) - max(a.x0, b.x0) > _TOUCH_EPS
        and min(a.y1, b.y1) - max(a.y0, b.y0) > _TOUCH_EPS
    )


@dataclass(slots=True)
class Body:
    """A movable body taking part in relaxation. ``pushable`` is False for the hero."""

    id: int
    pos: Vec2
    box_def: BoxDef
    pushable: bool

    @property
    def box(self) -> AABB:
        return box_at(self.pos, self.box_def)


def relax_bodies(bodies: list[Body], room: Room, passes: int) -> None:
    """Separate overlapping body boxes in place, in list order, for ``passes`` passes.

    Non-pushable bodies (the hero) never move. Two pushable bodies split the push
    50/50. A push is only applied if it leaves every moved body clear of walls and
    pillars; of the four axis-aligned separations, the shortest acceptable one wins,
    preferring one that creates no new body overlap.
    """
    for _ in range(passes):
        changed = False
        for i in range(len(bodies)):
            for j in range(i + 1, len(bodies)):
                a, b = bodies[i], bodies[j]
                if not _overlaps(a.box, b.box):
                    continue
                if not a.pushable and not b.pushable:
                    continue
                _separate(a, b, bodies, room)
                changed = True
        if not changed:
            return


def _separate(a: Body, b: Body, bodies: list[Body], room: Room) -> None:
    # Candidate moves (move_a, move_b) for each axis push of b out of a.
    candidates: list[tuple[Vec2, Vec2]] = []
    for push in axis_pushes(b.box, a.box):
        if a.pushable and b.pushable:
            half = push * 0.5
            candidates.append((-half, half))
            candidates.append((Vec2(0.0, 0.0), push))
            candidates.append((-push, Vec2(0.0, 0.0)))
        elif b.pushable:
            candidates.append((Vec2(0.0, 0.0), push))
        else:
            candidates.append((-push, Vec2(0.0, 0.0)))

    fallback: tuple[Vec2, Vec2] | None = None
    for move_a, move_b in candidates:
        box_a = a.box.moved(move_a.x, move_a.y)
        box_b = b.box.moved(move_b.x, move_b.y)
        if not (body_is_clear(box_a, room) and body_is_clear(box_b, room)):
            continue
        if fallback is None:
            fallback = (move_a, move_b)
        others = [o.box for o in bodies if o is not a and o is not b]
        if not any(_overlaps(box_a, o) or _overlaps(box_b, o) for o in others):
            a.pos = a.pos + move_a
            b.pos = b.pos + move_b
            return
    if fallback is not None:
        a.pos = a.pos + fallback[0]
        b.pos = b.pos + fallback[1]
        return
    # Nothing is clear: take the shortest push and re-resolve against static geometry.
    move_a, move_b = candidates[0]
    statics = room.statics
    a.pos = push_out_of_statics(a.pos + move_a, a.box_def, statics)
    b.pos = push_out_of_statics(b.pos + move_b, b.box_def, statics)


@dataclass(frozen=True, slots=True)
class SweepHit:
    t: float  # fraction of the segment at first contact
    target_id: int | None  # None for a wall or pillar


def sweep_circle(
    p0: Vec2,
    p1: Vec2,
    radius: float,
    statics: Sequence[AABB],
    targets: Sequence[tuple[int, AABB]],
) -> SweepHit | None:
    """First contact of a circle moving p0->p1 against statics and target boxes.

    Boxes are grown by the radius, so nothing can be tunnelled through. On a tie a
    static box wins, then the lower target id (targets are passed in id order).
    """
    best: SweepHit | None = None
    for s in statics:
        t = segment_vs_aabb(p0, p1, s.expanded(radius))
        if t is not None and (best is None or t < best.t):
            best = SweepHit(t, None)
    for tid, box in targets:
        t = segment_vs_aabb(p0, p1, box.expanded(radius))
        if t is not None and (best is None or t < best.t):
            best = SweepHit(t, tid)
    return best


def segment_clear(p0: Vec2, p1: Vec2, statics: Sequence[AABB]) -> bool:
    """True if the segment doesn't touch any static box (line of sight)."""
    return all(segment_vs_aabb(p0, p1, s) is None for s in statics)
