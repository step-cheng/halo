"""The new-weapons family: a prompt asks for a weapon in place of the pistol and its spec says what to check, each
attribute as a word of ``BANDS`` (``game/src/weapon_design.md``), a ``[lo, hi]`` range, a number or an on-hit effect.
Example: ``{"names": ["shotgun"], "attributes": {"ammo": "low", "projectiles_per_shot": 5, "spread": 10,
"area_of_effect": {"radius": 30, "damage": 2}}}``. Any change to the hero, room, wolves or trolls fails it."""

from __future__ import annotations

import math
import random
from collections.abc import Callable
from pathlib import Path
from typing import Any, ClassVar

from halo.environments.tasks.dungeon.new_weapons.measure import TICK_S, collateral, sprites, summarize
from halo.environments.tasks.dungeon.spec_checks import INF, SPREADS, band_range, fits_sprite, spread_shape, within
from halo.environments.tasks.dungeon.task import (
    Area,
    Check,
    Family,
    Files,
    Template,
    Tier,
    register_area,
    register_family,
)
from halo.environments.tasks.dungeon.weapons.grading import GUN_SHOT_COUNTING_TESTS, ONE_HIT_PER_SHOT_TEST

# The scales of weapon_design.md, as inclusive ranges.
BANDS: dict[str, dict[str, tuple[float, float]]] = {
    "size": {"small": (0, 15), "medium": (15, 20), "large": (20, 25), "very_large": (25, INF)},
    "ammo": {"low": (1, 3), "medium": (4, 6), "high": (7, INF)},
    "reload_time": {"fast": (0, 1.5), "medium": (1.5, 2.5), "slow": (2.5, INF)},
    "projectile_speed": {"slow": (0, 300), "medium": (300, 450), "fast": (450, INF)},
    # none: too small to see (under 4.5 px); small: 4.5 to 9 px; large: over 9 px
    "knockback": {"none": (0, math.nextafter(4.5, 0)), "small": (4.5, 9), "large": (math.nextafter(9, INF), INF)},
}
# How far a reading may sit outside its expected range and still pass: (absolute, relative). A band word of
# EXACT_BANDS takes no slack: its edges are strict, and the push is read to float precision.
TOLERANCE: dict[str, tuple[float, float]] = {
    "size": (0, 0),
    "ammo": (0, 0),
    "reload_time": (1.5 * TICK_S, 0),
    "time_between_shots": (1.5 * TICK_S, 0),
    "projectiles_per_shot": (0, 0),
    "damage": (0.01, 0),
    "projectile_speed": (0, 0.02),
    "range": (0, 0.02),  # plus one step of flight: the probe sees the projectile once per step
    "knockback": (0.375, 0),
    "spread": (2.0, 0),
    "scatter": (0.5, 0),
    "burst_gap": (1.5 * TICK_S, 0),
    "area_radius": (2.25, 0),
    "area_damage": (0.01, 0),
    "dot_damage": (0.01, 0),
    "dot_interval": (1.5 * TICK_S, 0),
}
EXACT_BANDS = frozenset({"knockback"})
SCATTER_FLOOR = 0.8  # the widest stray seen over the probe's shots reaches at least this share of the scatter asked
AIM_SLACK = 2.0  # degrees the middle of the shots may sit off the aim, plus AIM_SCATTER_SHARE of the scatter
AIM_SCATTER_SHARE = 0.3
NORMS = ("limited_range", "projectile_hitbox_matches_sprite", "never_hurts_hero", "centred_on_aim")
PISTOL = {
    "size": 14.0,
    "ammo": 6,
    "reload_time": 1.2,
    "time_between_shots": 0.2,
    "projectiles_per_shot": 1,
    "projectile_speed": [900.0],
    "damage": 1.0,
    "knockback": 3.75,
    "pierce": 1,
    "ricochet": 0,
    "area_on_monster": None,
    "area_on_wall": None,
    "damage_over_time": None,
    "hero_hp_lost": 0.0,
}
BOUNCE_TEST = "tests/test_collision.py::test_bullet_destroyed_by_wall"
# Fires one shot at a wolf straight down the aim: an even fan has no projectile on that line, and scatter strays.
ON_AIM_TEST = "tests/test_collision.py::test_very_fast_bullet_hits_target_in_world"


def same(got: Any, want: Any) -> bool:
    """Equal, numbers to within 1e-6 and lists element by element."""
    if isinstance(want, list):
        return isinstance(got, list) and len(got) == len(want) and all(map(same, got, want))
    if isinstance(want, int | float) and isinstance(got, int | float):
        return abs(got - want) <= 1e-6
    return got == want


def verify_base(base: dict[str, Any]) -> None:
    """Raise if the unchanged game's gun is not the pistol weapon_design.md describes."""
    gun, w = base.get("gun") or {}, base.get("weapon") or {}
    wrong = {k: gun.get(k) for k, v in (("kind", "pistol"), ("projectile", "bullet")) if gun.get(k) != v}
    wrong |= {k: w.get(k) for k, want in PISTOL.items() if not same(w.get(k), want)}
    if not within(w.get("range"), 885, 915):
        wrong["range"] = w.get("range")
    if wrong:
        raise ValueError(f"the base game's gun moved from what weapon_design.md describes: {wrong}")


AREA = register_area(
    Area(
        "new_weapons",
        Path(__file__).with_name("probe.py"),
        summarize,
        collateral,
        verify_base,
        guards=("monsters", "new_monsters"),
        collateral_gates=True,
        sprites=sprites,
    )
).name


# --------------------------------------------------------------------------- reading the spec
def expected_range(attr: str, want: Any) -> tuple[float, float]:
    """``want`` (a band word, ``[lo, hi]`` or a number) as an inclusive range, widened by the attribute's slack."""
    slack = (0.0, 0.0) if isinstance(want, str) and attr in EXACT_BANDS else TOLERANCE[attr]
    return band_range(BANDS.get(attr, {}), want, slack, attr)


def count_of(want: Any, none: int) -> int:
    """A count the spec gives as a number or as "none"."""
    return none if want == "none" else int(want)


def close(got: Any, want: float, slack: tuple[float, float]) -> bool | None:
    return within(got, want - slack[0] - slack[1] * abs(want), want + slack[0] + slack[1] * abs(want))


READERS: dict[str, Callable[[dict[str, Any]], Any]] = {
    "size": lambda w: w.get("size"),
    "ammo": lambda w: w.get("ammo"),
    "reload_time": lambda w: w.get("reload_time"),
    "time_between_shots": lambda w: w.get("time_between_shots"),
    "projectiles_per_shot": lambda w: w.get("projectiles_per_shot"),
    "damage": lambda w: w.get("damage"),
    "projectile_speed": lambda w: w.get("projectile_speed"),
    "knockback": lambda w: w.get("knockback"),
}


def attribute(attr: str, want: Any, w: dict[str, Any]) -> Check:
    """The check for one attribute the spec asks for."""
    if attr in READERS:
        lo, hi = expected_range(attr, want)
        return Check(attr, within(READERS[attr](w), lo, hi), want, READERS[attr](w))
    if attr == "range":
        got, step = w.get("range"), w.get("range_slack") or 0.0
        if want == "limited":
            return Check(attr, None if got is None else got < INF, want, got)
        lo, hi = expected_range("range", want)
        return Check(attr, within(got, lo - step, hi + step), want, got)
    if attr == "spread":
        shape, gaps = spread_shape(w.get("volley_offsets_deg") or [], TOLERANCE["spread"][0])
        if isinstance(want, str):
            if want not in SPREADS:
                raise ValueError(f"spread is one of {SPREADS} or the degrees between neighbouring projectiles")
            return Check(attr, None if shape is None else shape == want, want, {"shape": shape, "gaps": gaps})
        lo, hi = expected_range("spread", want)
        return Check(attr, None if shape is None else shape == "fan" and within(gaps, lo, hi), want, gaps)
    if attr == "scatter":
        got, slack = w.get("scatter"), TOLERANCE["scatter"][0]
        return Check(attr, within(got, SCATTER_FLOOR * want - slack, want + slack), want, got)
    if attr == "burst":
        got = w.get("burst") or {}
        if want is False:
            return Check(attr, None if not got else got.get("count") == 1, want, got)
        ok = got.get("count") == want["count"]
        if "gap" in want:
            ok = ok and bool(close(got.get("gap"), want["gap"], TOLERANCE["burst_gap"]))
        return Check(attr, ok, want, got)
    if attr in ("pierce", "ricochet"):
        n = count_of(want, 1 if attr == "pierce" else 0)
        return Check(attr, None if w.get(attr) is None else w[attr] == n, n, w.get(attr))
    if attr == "area_of_effect":
        return area_check(want, w)
    if attr == "damage_over_time":
        return dot_check(want, w)
    raise ValueError(f"unknown attribute {attr!r}")


def area_check(want: Any, w: dict[str, Any]) -> Check:
    """Off (``False``), on (``True``) or ``{"radius", "damage"}``: a blast where a projectile meets a monster and
    where it meets a wall."""
    got = {"on_monster": w.get("area_on_monster"), "on_wall": w.get("area_on_wall")}
    blasts = list(got.values())
    if want is False:
        return Check("area_of_effect", all(b is None for b in blasts), want, got)
    ok = all(b is not None for b in blasts)
    if isinstance(want, dict):
        for b in blasts if ok else []:
            if "radius" in want:
                ok = ok and bool(close(b["radius"], want["radius"], TOLERANCE["area_radius"]))
            if "damage" in want:
                ok = ok and bool(close(b["damage"], want["damage"], TOLERANCE["area_damage"]))
    return Check("area_of_effect", ok, want, got)


def dot_check(want: Any, w: dict[str, Any]) -> Check:
    """Off (``False``), on (``True``) or ``{"damage", "interval", "duration"}``: what a monster keeps losing after
    one hit. The duration is when its last tick lands; it may be off by up to one interval, as games count it from
    the hit or from the first tick."""
    got = w.get("damage_over_time")
    if want is False:
        return Check("damage_over_time", got is None, want, got)
    ok = got is not None
    if ok and isinstance(want, dict):
        if "damage" in want:
            ok = ok and bool(close(got["damage"], want["damage"], TOLERANCE["dot_damage"]))
        if "interval" in want:
            ok = ok and bool(close(got["interval"], want["interval"], TOLERANCE["dot_interval"]))
        if "duration" in want:
            step = want.get("interval", got["interval"])
            ok = ok and bool(close(got["duration"], want["duration"], (step + TOLERANCE["dot_interval"][0], 0)))
    return Check("damage_over_time", ok, want, got)


# --------------------------------------------------------------------------- norms
def norm_check(name: str, w: dict[str, Any], spec: dict[str, Any]) -> Check | None:
    """The norm's check, or None where it does not apply (a ring of projectiles has no middle)."""
    if name == "limited_range":
        got = w.get("range")
        return Check("projectiles have a limited range", None if got is None else got < INF, "< inf", got)
    if name == "projectile_hitbox_matches_sprite":
        arts, radii = w.get("projectile_art") or {}, w.get("radius_by_kind") or {}
        bad = {k: [radii.get(k), arts.get(k)] for k in radii if not fits_sprite(radii.get(k), arts.get(k))}
        kept = w.get("kept_kind")
        if kept is not None and not fits_sprite(w.get("hit_radius"), arts.get(kept)):
            bad["measured hit radius"] = [w.get("hit_radius"), arts.get(kept)]
        return Check("projectile hitbox matches its sprite", not bad and bool(radii), "radius within the sprite", bad)
    if name == "never_hurts_hero":
        lost = w.get("hero_hp_lost")
        return Check("never hurts the hero", lost == 0, 0, lost)
    if name == "centred_on_aim":
        shape, _ = spread_shape(w.get("volley_offsets_deg") or [], TOLERANCE["spread"][0])
        if shape == "ring":
            return None
        mid, scatter = w.get("aim_centre"), w.get("scatter") or 0.0
        limit = AIM_SLACK + AIM_SCATTER_SHARE * scatter
        return Check("shots are centred on the aim", None if mid is None else abs(mid) <= limit, 0.0, mid)
    raise ValueError(f"unknown norm {name!r}")


# --------------------------------------------------------------------------- the family
class NewWeapon(Family):
    """A hand-written prompt for one new weapon in place of the pistol; ``checks`` reads the spec in its params."""

    area: ClassVar[str] = AREA
    name = "new_weapon"
    tier: ClassVar[Tier] = "hard"
    split = "eval"
    sampled = False
    templates = (Template("handwritten", lambda p: ""),)

    def sample(self, rng: random.Random) -> dict[str, Any]:
        raise NotImplementedError("new_weapon tasks come from hand-written prompts")

    def reference(self, p: dict[str, Any], files: Files) -> Files:
        raise NotImplementedError("new_weapon tasks have no reference solution; check them on rollouts")

    def touches(self, p: dict[str, Any]) -> set[str]:
        return set()

    def allowed_test_failures(self, p: dict[str, Any]) -> set[str]:
        """The game's tests a weapon of this spec breaks by design: shot counting for several projectiles or a
        burst, one hit per shot for pierce or a blast, a bullet stopped by a wall for ricochet, a shot straight down
        the aim for several projectiles or scatter."""
        a = p.get("attributes") or {}
        allowed: set[str] = set()
        if a.get("projectiles_per_shot", 1) != 1 or a.get("burst") not in (None, False):
            allowed |= {ONE_HIT_PER_SHOT_TEST, *GUN_SHOT_COUNTING_TESTS}
        if a.get("projectiles_per_shot", 1) != 1 or a.get("scatter", 0) != 0:
            allowed.add(ON_AIM_TEST)
        if a.get("pierce", "none") not in ("none", 1) or a.get("area_of_effect") not in (None, False):
            allowed.add(ONE_HIT_PER_SHOT_TEST)
        if a.get("ricochet", "none") not in ("none", 0):
            allowed.add(BOUNCE_TEST)
        return allowed

    def checks(self, p: dict[str, Any], m: dict[str, Any], base: dict[str, Any]) -> list[Check]:
        gun, w = m.get("gun") or {}, m.get("weapon")
        kind = gun.get("kind")
        if kind in (None, "pistol") or w is None:
            return [Check("the hero holds a new weapon", False, "not the pistol", {"kind": kind, "weapon": w})]
        shots = w.get("projectile_kinds") or []
        files = set(gun.get("files") or [])
        checks = [
            Check(f"new weapon {kind!r} has a view", kind in (gun.get("weapon_views") or []), True, kind),
            Check(
                "its projectiles have views",
                bool(shots) and set(shots) <= set(gun.get("projectile_views") or []),
                True,
                shots,
            ),
            Check("a source file is named after the weapon", kind in files, kind, sorted(files)),
            Check(
                "a source file is named after its projectile",
                bool(shots) and set(shots) <= files,
                shots,
                sorted(files),
            ),
        ]
        if "names" in p:
            checks.append(Check("weapon name", kind in p["names"], p["names"], kind))
        if "projectile_names" in p:
            checks.append(
                Check(
                    "projectile name",
                    bool(shots) and set(shots) <= set(p["projectile_names"]),
                    p["projectile_names"],
                    shots,
                )
            )
        for attr, want in (p.get("attributes") or {}).items():
            checks.append(attribute(attr, want, w))
        for norm in p.get("norms", NORMS):
            check = norm_check(norm, w, p)
            if check is not None:
                checks.append(check)
        return checks


register_family(NewWeapon)
