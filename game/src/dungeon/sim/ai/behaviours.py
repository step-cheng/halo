"""Weighted behaviour tables (movement intents) and steering shared by all monsters."""

from __future__ import annotations

import math
import random
from collections.abc import Sequence

from dungeon.config import (
    BehaviourTable,
    DistanceBand,
    GameConfig,
    IntentKind,
    IntentOption,
    MonsterConfig,
)
from dungeon.geometry import AABB, ZERO, Vec2, aabb_mtv, aabb_overlap
from dungeon.sim.state import GameState, Monster, box_at
from dungeon.sim.timers import tick


def band_index(table: BehaviourTable, distance: float) -> int:
    """Index of the first band whose [min, max) range contains ``distance``."""
    for i, band in enumerate(table.bands):
        if band.min_dist <= distance < band.max_dist:
            return i
    return len(table.bands) - 1


def sample_option(band: DistanceBand, rng: random.Random) -> IntentOption:
    """Pick one option from a band with probability proportional to its weight."""
    total = sum(o.weight for o in band.options)
    r = rng.random() * total
    for option in band.options:
        r -= option.weight
        if r < 0.0:
            return option
    return band.options[-1]


def choose_intent(monster: Monster, mcfg: MonsterConfig, band: int, rng: random.Random) -> None:
    """Replace the monster's intent with a fresh sample from ``band``."""
    option = sample_option(mcfg.behaviour.bands[band], rng)
    lo, hi = option.duration if option.duration is not None else mcfg.intent_duration
    intent = monster.intent
    intent.kind = option.kind
    intent.band = band
    intent.timer = rng.uniform(lo, hi)
    intent.angle = 0.0
    intent.side = 1
    if option.kind in (IntentKind.CHASE, IntentKind.RETREAT):
        intent.angle = math.radians(rng.uniform(-option.jitter_deg, option.jitter_deg))
    elif option.kind is IntentKind.WANDER:
        intent.angle = rng.uniform(0.0, 2.0 * math.pi)
    elif option.kind is IntentKind.STRAFE:
        intent.side = rng.choice((-1, 1))


def update_intent(
    monster: Monster,
    mcfg: MonsterConfig,
    distance: float,
    rng: random.Random,
    dt: float,
    eps: float,
) -> None:
    """Count the intent down and re-pick it when it expires or the distance band changes."""
    monster.intent.timer = tick(monster.intent.timer, dt, eps)
    band = band_index(mcfg.behaviour, distance)
    if monster.intent.timer <= 0.0 or band != monster.intent.band:
        choose_intent(monster, mcfg, band, rng)


def intent_velocity_dir(monster: Monster, to_hero: Vec2, cfg: GameConfig) -> tuple[Vec2, float]:
    """Desired unit direction and speed factor for the current intent."""
    intent = monster.intent
    kind = intent.kind
    if kind is IntentKind.CHASE:
        return to_hero.rotated(intent.angle), 1.0
    if kind is IntentKind.RETREAT:
        return (-to_hero).rotated(intent.angle), 1.0
    if kind is IntentKind.STRAFE:
        return to_hero.perp() * float(intent.side), 1.0
    if kind is IntentKind.WANDER:
        return Vec2.from_angle(intent.angle), 1.0
    if kind is IntentKind.DRIFT_TOWARD:
        return to_hero, cfg.steering.drift_speed_factor
    return ZERO, 0.0


def separation(monster: Monster, state: GameState, radius: float) -> Vec2:
    """Sum of push-away vectors from same-type monsters closer than ``radius``."""
    total = ZERO
    for other in state.monsters:
        if other.id == monster.id or other.kind != monster.kind or other.hp <= 0:
            continue
        offset = monster.pos - other.pos
        d = offset.length()
        if d >= radius:
            continue
        away = offset.normalized()
        if away.x == 0.0 and away.y == 0.0:
            away = Vec2(1.0, 0.0) if monster.id > other.id else Vec2(-1.0, 0.0)
        total = total + away * (1.0 - d / radius)
    return total


def wall_slide(
    body: AABB,
    direction: Vec2,
    statics: Sequence[AABB],
    lookahead: float,
    tie_break: Vec2,
) -> Vec2:
    """Redirect ``direction`` along a wall if the body would hit one within ``lookahead``.

    The new direction is the wall tangent on the side that best matches the
    original direction; on a head-on tie the side closest to ``tie_break`` wins.
    Up to two walls are considered, which gets monsters out of corners.
    """
    original = direction
    for _ in range(2):
        probe = body.moved(direction.x * lookahead, direction.y * lookahead)
        blocker = next((s for s in statics if aabb_overlap(probe, s)), None)
        if blocker is None:
            return direction
        normal = aabb_mtv(probe, blocker).normalized()
        tangent = normal.perp()
        score = tangent.dot(original)
        if abs(score) < 1e-6:
            score = tangent.dot(tie_break)
        direction = tangent if score >= 0.0 else -tangent
    return direction


def steer(
    state: GameState,
    monster: Monster,
    mcfg: MonsterConfig,
    cfg: GameConfig,
    direction: Vec2,
    speed_factor: float,
    dt: float,
) -> None:
    """Move the monster's velocity toward the desired velocity with capped acceleration."""
    s = cfg.steering
    speed = mcfg.speed
    desired = direction * (speed * speed_factor)
    sep = separation(monster, state, s.separation_radius)
    desired = (desired + sep * (speed * s.separation_weight)).clamped(speed)
    magnitude = desired.length()
    if magnitude > 1e-9:
        body = box_at(monster.pos, mcfg.body)
        to_center = (state.room.floor.center - monster.pos).normalized()
        unit = desired * (1.0 / magnitude)
        slid = wall_slide(body, unit, state.room.statics, s.wall_lookahead, to_center)
        desired = slid * magnitude
    change = (desired - monster.vel).clamped(s.accel * dt)
    monster.vel = monster.vel + change
