"""The new-monsters family: a hand-written prompt asks for a new monster and its spec says what to check, each
attribute as a word of ``BANDS`` (``game/src/monster_design.md``), a ``[lo, hi]`` range or a number; the ``NORMS``
apply unless the spec lists its own. Example: ``{"names": ["winged_snake"], "attack": "ranged", "attributes":
{"health": "medium", "retreats_when_hero_near": true}}``. Any change to the hero, room, wolves or trolls fails it."""

from __future__ import annotations

import random
from collections.abc import Callable
from pathlib import Path
from typing import Any, ClassVar

from halo.environments.tasks.dungeon.new_monsters.measure import RULES, TICK_S, close, collateral, sprites, summarize
from halo.environments.tasks.dungeon.spec_checks import (
    INF,
    SPREADS,
    band_range,
    dig,
    fits_sprite,
    spread_shape,
    within,
)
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

# The scales of monster_design.md, as inclusive ranges.
BANDS: dict[str, dict[str, tuple[float, float]]] = {
    "health": {"tiny": (1, 2), "low": (3, 4), "medium": (5, 8), "high": (9, 13), "super_high": (14, INF)},
    "speed": {
        "very_slow": (0, 60),
        "slow": (60, 112.5),
        "medium": (112.5, 165),
        "fast": (165, 225),
        "very_fast": (225, INF),
    },
    "size": {"small": (0, 18), "medium": (19, 27), "large": (28, 39), "very_large": (40, INF)},
    "damage": {"normal": (1, 1), "heavy": (2, 3), "lethal": (4, 6)},
    "melee_windup": {"fast": (0, 0.35), "medium": (0.35, 0.7), "slow": (0.7, INF)},
    "ranged_windup": {"fast": (0, 0.5), "medium": (0.5, 0.8), "slow": (0.8, INF)},
    "cooldown": {"fast": (0.25, 1.5), "medium": (1.5, 3), "slow": (3, 5), "very_slow": (5, INF)},
    "projectile_speed": {"very_slow": (0, 150), "slow": (150, 300), "medium": (300, 450), "fast": (450, INF)},
}
# How far a measurement may sit outside its expected range and still pass.
TOLERANCE: dict[str, tuple[float, float]] = {  # (absolute, relative)
    "health": (0, 0),
    "speed": (0, 0.02),
    "size": (0, 0),
    "damage": (0, 0),
    "windup": (1.5 * TICK_S, 0),
    "cooldown": (1.5 * TICK_S, 0),
    "trigger_range": (2.25, 0),
    "projectile_speed": (0, 0.02),
    "projectile_count": (0, 0),
    "projectile_duration": (1.5 * TICK_S, 0),
    "projectile_radius": (0.05, 0),
    "spread": (2.0, 0),
}
PHASE_MOTION = {
    "moves_between_attacks": "MOVE",
    "moves_while_winding_up": "WINDUP",
    "moves_while_attacking": "ACTIVE",
}
MOVING, STILL = 0.3, 0.05  # share of steps moving: above MOVING it moves, below STILL it stands still
MOVING_SPEED = 15.0  # px/s: the probe's own cut-off between moving and standing still
RETREAT = 0.25  # mean speed away from a hero 75 px off, as a share of top speed: above it, it backs away
CHASE = 0.15  # mean cosine between its heading and the hero 225 px off: above it, it heads for the hero
HURTBOX_SLACK = 1.0 + 0.05  # px, plus the probe's edge precision
NORMS = (
    "hurtbox_matches_body",
    "red_only_in_windup",
    "white_flash_on_hit",
    "aims_at_hero",
    "projectile_hitbox_matches_sprite",
)
SHIPPED_SPAWNS = {"troll": 3, "wolf": 3}
BASE_HERO = {"hero.hp": 6, "hero.speed": 180.0, "hero.hurtbox": [-6.0, -21.0, 6.0, -2.0]}


def verify_base(base: dict[str, Any]) -> None:
    """Raise if the unchanged game already has a new monster, or its hero or starting spawns differ from what
    monster_design.md describes."""
    new = (base.get("new") or {}).get("kinds")
    wrong = {} if new == [] else {"new kinds": new}
    if base.get("spawns.shipped") != [SHIPPED_SPAWNS] * len(base.get("spawns.shipped") or [None]):
        wrong["spawns.shipped"] = base.get("spawns.shipped")
    for key, want in BASE_HERO.items():
        if not close(base.get(key), want, RULES[key]):
            wrong[key] = base.get(key)
    if wrong:
        raise ValueError(f"the base game moved from what monster_design.md describes: {wrong}")


AREA = register_area(
    Area(
        "new_monsters",
        Path(__file__).with_name("probe.py"),
        summarize,
        collateral,
        verify_base,
        guards=("monsters", "weapons"),
        collateral_gates=True,
        sprites=sprites,
    )
).name


# --------------------------------------------------------------------------- reading measurements
def size(meas: dict[str, Any]) -> float | None:
    edges = dig(meas, "art", "body_edges")
    return max(max(right - left, bottom - top) for left, top, right, bottom in edges) if edges else None


def damage(meas: dict[str, Any]) -> list[int] | None:
    values = sorted(set(dig(meas, "cycle", "damage") or []) | set(dig(meas, "cycle", "shot_damage") or []))
    return values or None


def attacked(meas: dict[str, Any]) -> bool:
    """Whether the probe saw it start an attack, land a hit or fire a shot."""
    return bool(dig(meas, "cycle", "attacks") or damage(meas) or dig(meas, "cycle", "shot_kinds"))


def windup_s(meas: dict[str, Any]) -> list[float] | None:
    """Each wind-up's length; 0 for a monster that attacks with none ("no wind-up at all" is the fastest wind-up)."""
    ticks = dig(meas, "cycle", "phase_ticks", "WINDUP")
    if ticks:
        return [n * TICK_S for n in ticks]
    return [0.0] if attacked(meas) else None


READERS: dict[str, Callable[[dict[str, Any]], Any]] = {
    "health": lambda m: dig(m, "bullets_to_kill"),
    "speed": lambda m: dig(m, "movement", "speed"),
    "size": size,
    "damage": damage,
    "windup": windup_s,
    "cooldown": lambda m: dig(m, "cycle", "cooldown_s"),
    "trigger_range": lambda m: dig(m, "trigger_range"),
    "projectile_speed": lambda m: dig(m, "cycle", "shot_speed") or None,
    "projectile_count": lambda m: dig(m, "cycle", "shots_per_attack"),
    "projectile_duration": lambda m: dig(m, "cycle", "shot_lifetime") or None,
    "projectile_radius": lambda m: dig(m, "cycle", "shot_radius") or None,
}


def expected_range(attr: str, want: Any, attack: str | None) -> tuple[float, float]:
    """``want`` (a band word, ``[lo, hi]`` or a number) as an inclusive range, widened by the attribute's slack; a
    wind-up's words read the melee or ranged scale by the monster's attack."""
    table = f"{attack}_windup" if attr == "windup" else attr
    return band_range(BANDS.get(table, {}), want, TOLERANCE[attr], attr)


# --------------------------------------------------------------------------- categorical attributes
def moving(meas: dict[str, Any]) -> bool | None:
    """Whether it moves at all with the hero 225 px off and its attack held back (None between the two cut-offs)."""
    share = dig(meas, "movement", "moving_fraction")
    if share is None:
        return None
    return True if share >= MOVING else False if share <= STILL else None


def chases(meas: dict[str, Any]) -> bool | None:
    """Whether it heads for a hero 225 px away."""
    moves, heading = moving(meas), dig(meas, "movement", "directness")
    return False if moves is False else None if moves is None or heading is None else heading >= CHASE


def wanders(meas: dict[str, Any]) -> bool | None:
    """Whether it moves about without heading for or away from a hero 225 px away."""
    moves, heading = moving(meas), dig(meas, "movement", "directness")
    return False if moves is False else None if moves is None or heading is None else abs(heading) < CHASE


def retreats(meas: dict[str, Any]) -> bool | None:
    """Whether it backs away from a hero put 75 px from it (on each side in turn)."""
    if moving(meas) is False:
        return False
    share = dig(meas, "movement", "retreat_near")
    return None if share is None else share >= RETREAT


MOVEMENT: dict[str, Callable[[dict[str, Any]], bool | None]] = {
    "chases_hero": chases,
    "retreats_when_hero_near": retreats,
    "wanders": wanders,
    "stands_still": lambda m: None if moving(m) is None else not moving(m),
}


def spread(meas: dict[str, Any]) -> tuple[str | None, list[float]]:
    """The shape of the first attack's volley (``spread_shape``), read from the angle of each shot's flight to the
    line from the monster to the hero."""
    return spread_shape(dig(meas, "cycle", "volley_offsets_deg") or [], TOLERANCE["spread"][0])


def phase_moves(meas: dict[str, Any], phase: str) -> bool | None:
    """Whether its median speed in ``phase`` is a walking speed: a short hop within the phase does not count. An attack
    fired straight from the wind-up (the troll's shot) is judged by the wind-up; any other phase it never enters though
    it attacks: False. None when the probe failed or never saw it attack."""
    medians = dig(meas, "phase_moving")
    if not isinstance(medians, dict):
        return None
    if medians.get(phase) is not None:
        return medians[phase] >= MOVING_SPEED
    if not attacked(meas):
        return None
    if phase == "ACTIVE" and medians.get("WINDUP") is not None:
        # The attack lands at the wind-up's end (the troll's shot): it moves while attacking if it moves up to it.
        return medians["WINDUP"] >= MOVING_SPEED
    return False


# --------------------------------------------------------------------------- norms
def hurtbox_offset(meas: dict[str, Any]) -> float | None:
    """The largest gap, over the body's frames and both facings, between the hurtbox and the painted edge."""
    box, edges = dig(meas, "hurtbox"), dig(meas, "art", "body_edges")
    if not box or not edges:
        return None
    return max(abs(h - e) for frame in edges for h, e in zip(box, frame, strict=True))


def norm_check(name: str, meas: dict[str, Any], spec: dict[str, Any]) -> Check | None:
    """The norm's check, or None where it does not apply (no projectiles, a ring of shots)."""
    shots = bool(dig(meas, "cycle", "shot_kinds"))
    if name == "hurtbox_matches_body":
        gap = hurtbox_offset(meas)
        return Check("hurtbox within 1 px of the body", None if gap is None else gap <= HURTBOX_SLACK, "<= 1", gap)
    if name == "red_only_in_windup":
        red = dig(meas, "art", "red")
        if not red:
            return Check("pulses red only while winding up", None)
        ok = not any(v for phase, v in red.items() if phase != "WINDUP")
        if dig(meas, "cycle", "phase_ticks", "WINDUP"):
            ok = ok and red.get("WINDUP", False)
        return Check("pulses red only while winding up", ok, "WINDUP", red)
    if name == "white_flash_on_hit":
        white = dig(meas, "art", "white_on_hit")
        return Check("flashes white when hit", white, True, white)
    if name == "aims_at_hero":
        kind, _ = spread(meas)
        if not shots or kind == "ring":
            return None
        if kind == "fan":  # an even fan has no shot on the aim line, so check it is centred there instead
            offsets = dig(meas, "cycle", "volley_offsets_deg")
            mid = (min(offsets) + max(offsets)) / 2
            return Check("its shots are aimed at the hero", abs(mid) <= TOLERANCE["spread"][0], 0.0, mid)
        hits = dig(meas, "aim", "hit")
        ok = None if not isinstance(hits, list) else bool(hits) and all(hits)
        return Check("its shots hit a still hero on every side", ok, True, dig(meas, "aim"))
    if name == "projectile_hitbox_matches_sprite":
        if not shots:
            return None
        arts, radii = dig(meas, "projectile_art") or {}, dig(meas, "cycle", "radius_by_kind") or {}
        bad = {k: [radii.get(k), a] for k, a in arts.items() if not fits_sprite(radii.get(k), a)}
        return Check("projectile hitbox matches its sprite", not bad and bool(arts), "radius within the sprite", bad)
    raise ValueError(f"unknown norm {name!r}")


# --------------------------------------------------------------------------- the family
class NewMonster(Family):
    """A hand-written prompt for one new monster; ``checks`` reads the spec in its params."""

    area: ClassVar[str] = AREA
    name = "new_monster"
    tier: ClassVar[Tier] = "hard"
    split = "eval"
    sampled = False
    templates = (Template("handwritten", lambda p: ""),)

    def sample(self, rng: random.Random) -> dict[str, Any]:
        raise NotImplementedError("new_monster tasks come from hand-written prompts")

    def reference(self, p: dict[str, Any], files: Files) -> Files:
        raise NotImplementedError("new_monster tasks have no reference solution; check them on rollouts")

    def touches(self, p: dict[str, Any]) -> set[str]:
        return set()

    def checks(self, p: dict[str, Any], m: dict[str, Any], base: dict[str, Any]) -> list[Check]:
        new = m.get("new") or {}
        kinds = new.get("kinds") or []
        want_kinds = p.get("kinds", 1)
        if len(kinds) != want_kinds:
            return [Check(f"exactly {want_kinds} new monster kind(s)", False, want_kinds, kinds)]
        kind = kinds[0]
        meas = new.get("monsters", {}).get(kind) or {}
        attack = p.get("attack") or ("ranged" if dig(meas, "cycle", "shot_kinds") else "melee")
        checks = [Check(f"new monster {kind!r} has a view", kind in (new.get("views") or []), True, new.get("views"))]
        if "names" in p:
            checks.append(Check("monster name", kind in p["names"], p["names"], kind))
        if "projectile_names" in p:
            shot = dig(meas, "cycle", "shot_kinds")
            ok = None if shot is None else bool(shot) and set(shot) <= set(p["projectile_names"])
            checks.append(Check("projectile name", ok, p["projectile_names"], shot))
        if "count" in p:
            counts = [c.get(kind, 0) for c in m.get("spawns.all") or []]
            checks.append(
                Check("how many start in the room", bool(counts) and set(counts) == {p["count"]}, p["count"], counts)
            )
        if attack == "none":
            hits = damage(meas)
            ok = dig(meas, "trigger_range") is None and not hits
            checks.append(Check("never attacks", ok, None, {"trigger": dig(meas, "trigger_range"), "damage": hits}))
        for attr, want in (p.get("attributes") or {}).items():
            checks.append(self._attribute(attr, want, meas, attack))
        for norm in p.get("norms", NORMS):
            check = norm_check(norm, meas, p)
            if check is not None:
                checks.append(check)
        return checks

    def _attribute(self, attr: str, want: Any, meas: dict[str, Any], attack: str) -> Check:
        if attr in READERS:
            got = READERS[attr](meas)
            lo, hi = expected_range(attr, want, attack)
            return Check(attr, within(got, lo, hi), want, got)
        if attr in MOVEMENT:
            got = MOVEMENT[attr](meas)
            return Check(attr, None if got is None else got == want, want, dig(meas, "movement"))
        if attr == "spread":
            kind, gaps = spread(meas)
            if isinstance(want, str):
                if want not in SPREADS:
                    raise ValueError(f"spread is one of {SPREADS} or the degrees between neighbouring shots")
                return Check(attr, None if kind is None else kind == want, want, {"kind": kind, "gaps": gaps})
            lo, hi = expected_range(attr, want, attack)
            return Check(attr, None if kind is None else kind == "fan" and within(gaps, lo, hi), want, gaps)
        if attr in PHASE_MOTION:
            got = phase_moves(meas, PHASE_MOTION[attr])
            return Check(attr, None if got is None else got == want, want, dig(meas, "phase_moving"))
        if attr == "telegraph":
            never = "trigger_range" in meas and meas["trigger_range"] is None  # it never attacks, so never warns
            got = False if never else bool(dig(meas, "cycle", "phase_ticks", "WINDUP")) if dig(meas, "cycle") else None
            return Check(attr, None if got is None else got == want, want, got)
        if attr == "distinct_poses":
            poses = dig(meas, "art", "poses") or {}
            body = {tuple(x) for x in dig(meas, "art", "body_poses") or []}
            windup = {tuple(x) for x in poses.get("WINDUP", [])}
            got = bool(windup) and not windup & body
            return Check(attr, got == want, want, {"body": sorted(body), "windup": sorted(windup)})
        raise ValueError(f"unknown attribute {attr!r}")


register_family(NewMonster)
