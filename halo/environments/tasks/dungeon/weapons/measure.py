"""Turns the weapons probe's raw output into summary measurements, and says when two of them count as the same."""

from __future__ import annotations

import math
import statistics
from itertools import pairwise
from typing import Any

from halo.environments.tasks.dungeon.task import Check

SATURATED = 0.35  # bullet pixels below this HSV saturation (white cores, dark trails) say nothing about its hue
FLASH_WINDOW = 0.6  # seconds after impact in which an explosion flash is looked for
FLASH_GONE_AFTER = 1.2  # seconds after impact by which it must have faded


def section(raw: dict[str, Any], name: str) -> dict[str, Any] | None:
    """A probe section's output, or None when it errored or was skipped."""
    v = raw.get(name)
    if not isinstance(v, dict) or "error" in v or "skipped" in v:
        return None
    return v


def hue_of(rgb: list[int]) -> tuple[float, float]:
    r, g, b = (c / 255 for c in rgb[:3])
    hi, lo = max(r, g, b), min(r, g, b)
    if hi == lo:
        return 0.0, 0.0
    d = hi - lo
    if hi == r:
        h = ((g - b) / d) % 6
    elif hi == g:
        h = (b - r) / d + 2
    else:
        h = (r - g) / d + 4
    return h * 60.0, d / hi


def hue_distance(a: float, b: float) -> float:
    d = abs(a - b) % 360
    return min(d, 360 - d)


def summarize(raw: dict[str, Any]) -> dict[str, Any]:
    """Summary keys (None where unmeasurable); ``raw`` is kept under ``"raw"`` for checks that need detail."""
    s: dict[str, Any] = {"raw": raw}
    static = section(raw, "static") or {}
    dt = static.get("dt", 1 / 60)
    s["dt"] = dt
    for k, v in static.items():
        if k != "dt":
            s[f"static.{k}"] = v

    stream = section(raw, "stream")
    shots = stream["shots"] if stream else []
    if shots:
        first = shots[0]["projectiles"][0]
        s["speed"] = first["speed"]
        s["radius"] = first["radius"]
        s["damage_attr"] = first["damage"]
        s["lifetime"] = first["lifetime"]
        s["pellets"] = len(shots[0]["projectiles"])
        s["fan"] = sorted(p["angle"] for p in shots[0]["projectiles"])
        gaps = [(b["step"] - a["step"]) * dt for a, b in pairwise(shots)]
        s["shot_gaps"] = gaps
        s["cooldown"] = statistics.median(gaps) if gaps else None
        singles = [sh["projectiles"][0]["angle"] for sh in shots if len(sh["projectiles"]) == 1]
        s["spread"] = max((abs(a) for a in singles), default=None)
        s["spread_distinct"] = len({round(a, 2) for a in singles})
    for k in ("speed", "radius", "damage_attr", "lifetime", "pellets", "fan", "shot_gaps", "cooldown", "spread"):
        s.setdefault(k, None)

    cycle = section(raw, "magazine_cycle")
    s["magazine"] = s["reload_time"] = None
    if cycle and cycle["reload_started"]:
        first_reload = cycle["reload_started"][0]
        s["magazine"] = sum(1 for sh in cycle["shots"] if sh["step"] < first_reload)
        if cycle["reload_finished"]:
            s["reload_time"] = (cycle["reload_finished"][0] - first_reload) * dt

    tap = section(raw, "tap")
    s["tap_shots"] = len(tap["shots"]) if tap else None
    s["tap_gaps"] = [(b["step"] - a["step"]) * dt for a, b in pairwise(tap["shots"])] if tap else None

    reach = section(raw, "reach")
    hit = reach and reach["first_hit_offset"]
    # how far from a bullet's centre it hits: the furthest point target hit, less the target's half size
    s["hit_radius"] = None if hit is None else hit - reach["target_half_size"]

    travel = section(raw, "travel")
    s["travel"] = travel["travel"] if travel else None

    bounce = section(raw, "bounce")
    s["bounces"] = bounce["direction_flips"] if bounce else None

    lane = section(raw, "lane")
    if lane:
        s["damage"] = lane["targets"][0]["damage"]
        s["pierce"] = sum(1 for t in lane["targets"] if t["damage"] > 0)
        s["knockback"] = lane["targets"][0]["moved"]
    else:
        s["damage"] = s["pierce"] = s["knockback"] = None

    for name in ("aoe_monster", "aoe_wall"):
        sec = section(raw, name)
        s[f"splash_{name.split('_')[1]}"] = sum(1 for t in sec["satellites"] if t["damage"] > 0) if sec else None

    s["hero_hp_lost"] = sum(v.get("hero_hp_lost", 0) for v in raw.values() if isinstance(v, dict) and "error" not in v)

    vis = section(raw, "bullet_visual")
    s["bullet_height"] = vis.get("height") if vis else None
    hues = [h for h, sat in (hue_of(c) for c in (vis or {}).get("colors", [])) if sat >= SATURATED]
    s["bullet_hue"] = _circular_median(hues) if hues else None

    flash = section(raw, "wall_flash")
    if flash and flash["frames"]:
        s["flash_extent"] = max((f["extent"] for f in flash["frames"] if f["t"] <= FLASH_WINDOW), default=0.0)
        s["flash_late"] = max((f["pixels"] for f in flash["frames"] if f["t"] >= FLASH_GONE_AFTER), default=0)
    else:
        s["flash_extent"] = s["flash_late"] = None
    return s


def _circular_median(hues: list[float]) -> float:
    """The sample hue closest, around the colour wheel, to all the others."""
    return min(hues, key=lambda h: sum(hue_distance(h, o) for o in hues))


# Keys compared for collateral changes, with how close counts as unchanged.
_TIME_KEYS = {"cooldown", "reload_time", "lifetime"}
_ABS_TOL = {"travel": 12.0, "knockback": 0.6, "bullet_height": 1, "flash_extent": 4.0, "flash_late": 12}
COMPARED = (
    "speed",
    "hit_radius",
    "damage_attr",
    "lifetime",
    "pellets",
    "cooldown",
    "spread",
    "magazine",
    "reload_time",
    "tap_shots",
    "travel",
    "bounces",
    "damage",
    "pierce",
    "knockback",
    "splash_monster",
    "splash_wall",
    "hero_hp_lost",
    "bullet_height",
    "bullet_hue",
    "flash_extent",
    "flash_late",
)


def same(key: str, a: Any, b: Any, dt: float = 1 / 60) -> bool:
    """Is summary value ``a`` (patched game) the same as ``b`` (base game) for ``key``?"""
    if a is None or b is None:
        return a is None and b is None
    if key == "bullet_hue":
        return hue_distance(a, b) <= 25.0
    if key in _TIME_KEYS:
        return abs(a - b) <= 1.5 * dt
    if key in _ABS_TOL:
        return abs(a - b) <= _ABS_TOL[key]
    if isinstance(a, float) or isinstance(b, float):
        return math.isclose(a, b, rel_tol=0.02, abs_tol=1e-6)
    return a == b


def collateral(m: dict[str, Any], base: dict[str, Any], touched: set[str]) -> list[Check]:
    """A failed check for every compared key the task did not ask to change that moved from the base game's."""
    keys = [*COMPARED, *sorted(k for k in base if k.startswith("static."))]
    dt = base.get("dt", 1 / 60)
    return [
        Check(f"unchanged: {k}", False, base.get(k), m.get(k))
        for k in keys
        if k not in touched and not same(k, m.get(k), base.get(k), dt)
    ]


RELOAD_GAP = 0.8  # seconds: a pause this long while the trigger is held is a reload, not the fire rate


def shots_before_reload(shots: list[dict[str, Any]], dt: float) -> int:
    """Trigger pulls in a held burst before the first reload-length pause."""
    for k, (a, b) in enumerate(pairwise(shots)):
        if (b["step"] - a["step"]) * dt >= RELOAD_GAP:
            return k + 1
    return len(shots)


def gun_pattern(shots: list[dict[str, Any]], dt: float) -> dict[str, Any] | None:
    """What a held trigger shows about the gun in hand: its first shot's projectiles, rate and magazine."""
    if not shots:
        return None
    first = shots[0]["projectiles"]
    firing = [g for g in ((b["step"] - a["step"]) * dt for a, b in pairwise(shots)) if g < RELOAD_GAP]
    return {
        "pellets": len(first),
        "fan": sorted(p["angle"] for p in first),
        "speed": first[0]["speed"],
        "damage": first[0]["damage"],
        "cooldown": statistics.median(firing) if firing else None,
        "magazine": shots_before_reload(shots, dt),
    }
