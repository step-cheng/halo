"""Turns the new-weapons probe's raw output into one reading per attribute of weapon_design.md: how the weapon fires,
what it fires and what a hit does. The guarded areas (monsters, new_monsters) judge everything else."""

from __future__ import annotations

import math
import statistics
from itertools import pairwise
from typing import Any

from halo.environments.tasks.dungeon.spec_checks import dig
from halo.environments.tasks.dungeon.task import Check

TICK_S = 1 / 60
RELOAD_GAP = 0.8  # seconds: a pause this long while the trigger is held is a reload, not the time between shots
BURST_SLACK = 1.5 * TICK_S


def gaps_s(shots: list[dict[str, Any]]) -> list[float]:
    return [(b["step"] - a["step"]) * TICK_S for a, b in pairwise(shots)]


def centre(shot: dict[str, Any]) -> float:
    """The middle of a shot's projectiles, as an angle to the aim."""
    offsets = [p["offset"] for p in shot["projectiles"]]
    return (min(offsets) + max(offsets)) / 2


def firing(f: dict[str, Any]) -> dict[str, Any]:
    """Ammo, reload time, burst, time between shots, projectiles per shot, spread and scatter."""
    cycle, stream, tap = f.get("cycle") or {}, f.get("stream") or {}, f.get("tap") or {}
    out: dict[str, Any] = {}
    shots = cycle.get("shots") or []
    started, finished = cycle.get("reload_started") or [], cycle.get("reload_finished") or []
    pauses = [(i, g) for i, g in enumerate(gaps_s(shots)) if g >= RELOAD_GAP]
    tapped = tap.get("shots") or []
    tap_gaps = gaps_s(tapped)
    out["burst"] = {"count": len(tapped), "gap": statistics.median(tap_gaps) if tap_gaps else None}
    held = gaps_s(stream.get("shots") or [])
    between = [g for g in held if g > out["burst"]["gap"] + BURST_SLACK] if len(tapped) > 1 else held
    out["time_between_shots"] = statistics.median(between) if between else None
    if started:
        out["ammo"] = sum(1 for s in shots if s["step"] < started[0])
        out["reload_time"] = (finished[0] - started[0]) * TICK_S if finished else None
    elif pauses:  # no reload events: the first long pause in a held trigger is the reload
        index, pause = pauses[0]
        out["ammo"] = index + 1
        out["reload_time"] = pause - (out["time_between_shots"] or 0.0)
    else:
        out["ammo"] = out["reload_time"] = None
    first = tapped[0]["projectiles"] if tapped else []
    out["projectiles_per_shot"] = len(first) or None
    out["volley_offsets_deg"] = sorted(p["offset"] for p in first)
    out["projectile_speed"] = [p["speed"] for p in first] or None
    out["projectile_kinds"] = sorted(
        {p["kind"] for s in (stream.get("shots") or []) + tapped for p in s["projectiles"]}
    )
    out["radius_by_kind"] = {p["kind"]: p["radius"] for p in first}
    # the projectile the one-at-a-time scenes keep: the one flying closest to the aim
    out["kept_kind"] = min(first, key=lambda p: abs(p["offset"]))["kind"] if first else None
    centres = [centre(s) for s in stream.get("shots") or []]
    out["scatter"] = max((abs(c) for c in centres), default=None)
    out["aim_centre"] = statistics.median(centres) if centres else None
    return out


def blast(scene: dict[str, Any] | None) -> dict[str, float] | None:
    """The blast's edge (how far off the shot line it hurts) and the median damage of the targets it hurt, or None
    when it hurt none."""
    hurt = [dmg for _, dmg in (scene or {}).get("satellites") or [] if dmg > 0]
    if not hurt or scene.get("edge") is None:
        return None
    return {"radius": scene["edge"], "damage": statistics.median(hurt)}


def over_time(dot: dict[str, Any]) -> dict[str, float] | None:
    """The health lost after the first hit's step: damage per tick, the time between ticks and how long it lasts."""
    ticks = [(t, d) for t, d in dot.get("drops") or [] if t > 0]
    if not ticks:
        return None
    times = [0.0, *(t for t, _ in ticks)]
    return {
        "damage": statistics.median(d for _, d in ticks),
        "interval": statistics.median(b - a for a, b in pairwise(times)),
        "duration": ticks[-1][0],
    }


def readings(w: dict[str, Any]) -> dict[str, Any]:
    """Every attribute reading (None where its scene failed); errors are kept under ``errors``."""
    errors = {k: v["error"] for k, v in w.items() if isinstance(v, dict) and "error" in v}
    out: dict[str, Any] = {"errors": errors}
    out.update(firing(w["firing"]) if "firing" not in errors else {})
    flight = dig(w, "flight") or {}
    out["range"] = (flight.get("travel") if flight.get("vanished") else math.inf) if flight.get("fired") else None
    out["hit_radius"] = dig(w, "hit_radius")
    out["projectile_art"] = {k: v for k, v in (dig(w, "projectile_art") or {}).items() if isinstance(v, dict)}
    art = dig(w, "gun_art")
    out["size"] = max(art["width"], art["height"]) if isinstance(art, dict) and "error" not in art else None
    pierce = dig(w, "pierce")
    out["pierce"] = pierce["flew_through"] + pierce["stopped_on_hit"] if pierce and pierce["fired"] else None
    out["knockback"] = dig(w, "knockback", "pushed") if dig(w, "knockback", "hit") else None
    ricochet = dig(w, "ricochet")
    out["ricochet"] = ricochet["turns"] if ricochet and ricochet["fired"] else None
    out["area_on_monster"] = blast(dig(w, "area_on_monster"))
    out["area_on_wall"] = blast(dig(w, "area_on_wall"))
    out["range_slack"] = flight.get("step_px")
    dot = dig(w, "damage_over_time") or {}
    events, drops = dot.get("first_hit_events") or [], dot.get("drops") or []
    out["damage"] = events[0] if events else drops[0][1] if drops else None
    out["damage_over_time"] = over_time(dot) if drops else None
    lost = [dig(w, *k) for k in (("firing", "cycle"), ("firing", "stream"), ("pierce",), ("area_on_monster",))]
    lost += [dig(w, "area_on_wall"), dig(w, "close_to_wall")]
    out["hero_hp_lost"] = sum((x or {}).get("hero_hp_lost", 0.0) for x in lost)
    return out


def summarize(raw: dict[str, Any]) -> dict[str, Any]:
    """The gun section as measured, the weapon's readings (None if its section failed) and the raw output."""
    gun, weapon = raw.get("gun"), raw.get("weapon")
    return {
        "raw": raw,
        "gun": gun if isinstance(gun, dict) and "error" not in gun else None,
        "weapon": readings(weapon) if isinstance(weapon, dict) and "error" not in weapon else None,
    }


def sprites(raw: dict[str, Any]) -> dict[str, Any] | None:
    """The new weapon's sprite rows (its gun, then the new projectiles it fires), when the probe read any."""
    weapon = raw.get("weapon")
    rows = weapon.get("sprites") if isinstance(weapon, dict) else None
    return {"subject": "weapon", "rows": rows} if isinstance(rows, list) and rows else None


def collateral(m: dict[str, Any], base: dict[str, Any], touched: set[str]) -> list[Check]:
    """None: a new weapon replaces the pistol, so nothing this area measures has to stay as it was. The hero, the
    room and the monsters are held by the guarded areas."""
    return []
