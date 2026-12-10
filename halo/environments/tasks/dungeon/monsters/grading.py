"""The monsters task families: changes to the wolf and the troll, from one number to new ways of shooting.

Prompts describe behaviour in a player's or designer's words; checks judge only what the probe measures the game
doing. Expected values follow from the task's numbers and the base game's own measurements, except the movement
statistics of a new behaviour, which are calibrated on its reference solution (``CALIBRATED``).
"""

from __future__ import annotations

import random
from pathlib import Path
from typing import Any, ClassVar

from halo.environments.tasks.dungeon.monsters import reference as ref
from halo.environments.tasks.dungeon.monsters.measure import MOVEMENT, collateral, same, summarize, within_range
from halo.environments.tasks.dungeon.task import (
    KEEP,
    Area,
    Check,
    Family,
    Files,
    Template,
    Tier,
    register_area,
    register_family,
)

DT = 1 / 60
# The base game's monsters, quoted by the prompts ("it is 0.35 seconds now") and used by the references.
BASE = {
    "wolf.speed": 142.5,
    "troll.speed": 82.5,
    "wolf.hurt": (27, 15),
    "troll.hurt": (27, 27),
    "wolf.windup": 0.35,
    "wolf.recover": 0.5,
    "wolf.cooldown": 1.2,
    "troll.draw_time": 0.7,
    "troll.cooldown": (1.8, 2.5),
    "wolf.bite": (15, 12),
    "wolf.bite_reach": 15.0,
    "troll.arrow_speed": 330.0,
    "troll.arrow_radius": 3.0,
    "troll.close": 180.0,
    "troll.far": 330.0,
}
# What the probe measures on the base game; ``verify_base`` raises if the game moved from it.
BASE_MEASURED = {
    "wolf.hp": 4,
    "troll.hp": 8,
    "wolf.speed": 142.5,
    "troll.speed": 82.5,
    "wolf.hurtbox": [-13.5, -15.0, 13.5, 0.0],
    "troll.hurtbox": [-13.5, -27.0, 13.5, 0.0],
    "wolf.bite_reach": 64.5,
    "wolf.bite_span": [-11.5, 19.5],
    "wolf.windup_ticks": 21,
    "wolf.lunge_ticks": 6,
    "wolf.recover_ticks": 30,
    "wolf.cooldown_ticks": 72,
    "wolf.bite_damage": 1,
    "troll.draw_ticks": 42,
    "troll.arrows_per_volley": [1, 1],
    "troll.volley_offsets_deg": [0.0],
    "troll.burst_gap_ticks": [],
    "troll.cooldown_s": [1.83, 2.5],
    "troll.arrow_speed": 330.0,
    "troll.arrow_radius": 3.0,
    "troll.arrow_damage": 1,
    "wolf.pause_fraction": 0.1139,
    "wolf.directness": 0.5489,
    "troll.mean_distance": 205.27,
    "troll.backoff_by_distance": [0.5917, 0.5875, 0.0484],
}
# Movement statistics of each behaviour change, measured on its reference solution.
CALIBRATED: dict[str, dict[str, Any]] = {
    "wolf_no_pause": {"wolf.pause_fraction": 0.045, "wolf.directness": 0.559},
    "wolf_direct": {"wolf.pause_fraction": 0.0011, "wolf.directness": 0.8903},
    "troll_range-60": {"troll.mean_distance": 184.35, "troll.backoff_by_distance": [0.5917, 0.0505, 0.0484]},
    "troll_range+60": {"troll.mean_distance": 240.22, "troll.backoff_by_distance": [0.5917, 0.5875, 0.5849]},
    "troll_no_retreat": {"troll.mean_distance": 203.21, "troll.backoff_by_distance": [0.0781, 0.075, 0.0484]},
}
RELATIVE = {0.5: "half as long", 0.75: "25% shorter", 1.5: "50% longer", 2.0: "twice as long"}
WOLF_TIMING_TEST = "tests/test_wolf.py::test_state_timings"
TROLL_BANDS_TEST = "tests/test_behaviours.py::test_troll_bands"
ONE_ARROW_TEST = "tests/test_troll.py::test_arrow_misses_hero_moving_perpendicular"


def verify_base(base: dict[str, Any]) -> None:
    """Raise if the unchanged game's monsters, as the probe measures them, are not ``BASE_MEASURED``."""
    wrong = {
        k: {"prompts assume": v, "measured": base.get(k)}
        for k, v in BASE_MEASURED.items()
        if not same(k, base.get(k), v)
    }
    if wrong:
        raise ValueError(f"the base game's monsters moved from what the monsters prompts quote; update BASE: {wrong}")


AREA = register_area(Area("monsters", Path(__file__).with_name("probe.py"), summarize, collateral, verify_base)).name


def num(x: float) -> str:
    """A number without trailing zeros: 3.0 -> '3', 0.2625 -> '0.263'."""
    return f"{x:.3f}".rstrip("0").rstrip(".")


def secs(x: float) -> str:
    return f"{num(x)} second" + ("" if num(x) == "1" else "s")


def expect(key: str, m: dict[str, Any], want: Any, name: str | None = None) -> Check:
    return Check(name or key, None if m.get(key) is None else same(key, m[key], want), want, m.get(key))


class MonsterFamily(Family):
    area: ClassVar[str] = AREA


# ============================================================================ hitboxes
@register_family
class Hurtbox(MonsterFamily):
    name = "hurtbox"
    tier: ClassVar[Tier] = "medium"
    templates = (
        Template(
            "hurtbox",
            lambda p: (
                f"Make the {p['kind']}'s hurtbox (the area your bullets can hit) {num(p['width'])} pixels wide and "
                f"{num(p['height'])} pixels tall; it is {p['base_w']}x{p['base_h']} now. Keep its bottom edge at the "
                f"{p['kind']}'s feet and keep it centred left to right, like it is now." + KEEP
            ),
        ),
        Template(
            "hittable",
            lambda p: (
                f"The area of the {p['kind']} that the hero's bullets can hit should be {num(p['width'])} by "
                f"{num(p['height'])} pixels instead of {p['base_w']} by {p['base_h']}, still standing on its feet "
                "and centred on it." + KEEP
            ),
        ),
    )

    def sample(self, rng: random.Random) -> dict[str, Any]:
        kind = rng.choice(("wolf", "troll"))
        w, h = BASE[f"{kind}.hurt"]
        axis, scale = rng.choice(("both", "width", "height")), rng.choice((0.5, 0.75, 1.25, 1.5, 2.0))
        return {
            "kind": kind,
            "width": round(w * scale) if axis != "height" else w,
            "height": round(h * scale) if axis != "width" else h,
            "base_w": w,
            "base_h": h,
        }

    def checks(self, p, m, base):
        b = base[f"{p['kind']}.hurtbox"]
        cx, bottom = (b[0] + b[2]) / 2, b[3]
        box = [cx - p["width"] / 2, bottom - p["height"], cx + p["width"] / 2, bottom]
        return [expect(f"{p['kind']}.hurtbox", m, box, "where bullets hit it")]

    def touches(self, p):
        return {f"{p['kind']}.hurtbox"}

    def allowed_test_failures(self, p):
        # the asked size may leave the painted body, which the default-monster hurtbox test pins
        return {f"tests/test_hurtboxes.py::test_default_monster_hurtbox_is_within_one_pixel_of_its_body[{p['kind']}]"}

    def reference(self, p, files: Files) -> Files:
        ref.hurtbox(files, p["kind"], p["width"], p["height"])
        return files


@register_family
class BiteSize(MonsterFamily):
    name = "bite_size"
    tier: ClassVar[Tier] = "medium"
    templates = (
        Template(
            "size",
            lambda p: (
                f"Change the size of the wolf's bite hitbox to {p['width']}x{p['height']} pixels (it is {BASE['wolf.bite'][0]}x{BASE['wolf.bite'][1]} now). "
                "Its centre stays where it is." + KEEP
            ),
        ),
        Template(
            "area",
            lambda p: (
                f"Wolf bites should hit a {p['width']} by {p['height']} pixel area instead of {BASE['wolf.bite'][0]} by {BASE['wolf.bite'][1]}, centred on the "
                "same point in front of the wolf's mouth." + KEEP
            ),
        ),
    )

    def sample(self, rng):
        w, h = rng.choice(((21, 15), (18, 18), (12, 9), (24, 12), (9, 9)))
        return {"width": w, "height": h}

    def checks(self, p, m, base):
        bw, bh = BASE["wolf.bite"]
        dw, dh = (p["width"] - bw) / 2, (p["height"] - bh) / 2
        span = base["wolf.bite_span"]
        checks = []
        if dw:  # a wider bite reaches further ahead
            checks.append(expect("wolf.bite_reach", m, base["wolf.bite_reach"] + dw, "how far ahead a bite lands"))
        if dh:
            checks.append(expect("wolf.bite_span", m, [span[0] - dh, span[1] + dh], "how tall a bite is"))
        return checks

    def touches(self, p):
        return {"wolf.bite_reach", "wolf.bite_span"}

    def reference(self, p, files):
        ref.bite_size(files, p["width"], p["height"])
        return files


@register_family
class BiteReach(MonsterFamily):
    name = "bite_reach"
    tier: ClassVar[Tier] = "medium"
    templates = (
        Template(
            "reach",
            lambda p: (
                f"Wolf bites should reach {'farther' if p['reach'] > BASE['wolf.bite_reach'] else 'less far'}: put the centre of the bite "
                f"hitbox {num(p['reach'])} pixels in front of the wolf's mouth instead of {num(BASE['wolf.bite_reach'])}. "
                "The bite's size stays "
                "the same." + KEEP
            ),
        ),
    )

    def sample(self, rng):
        return {"reach": rng.choice((9.0, 21.0, 24.0, 27.0))}

    def checks(self, p, m, base):
        want = base["wolf.bite_reach"] + p["reach"] - BASE["wolf.bite_reach"]
        return [expect("wolf.bite_reach", m, want, "how far ahead a bite lands")]

    def touches(self, p):
        return {"wolf.bite_reach"}

    def reference(self, p, files):
        ref.attack(files, "wolf", "bite_reach", p["reach"])
        return files


@register_family
class ArrowRadius(MonsterFamily):
    name = "arrow_radius"
    tier: ClassVar[Tier] = "easy"
    templates = (
        Template(
            "radius",
            lambda p: (
                f"Make troll arrows {'harder' if p['radius'] > BASE['troll.arrow_radius'] else 'easier'} to dodge by changing their hitbox: "
                f"a circle of radius {num(p['radius'])} pixels instead of {num(BASE['troll.arrow_radius'])}." + KEEP
            ),
        ),
    )

    def sample(self, rng):
        return {"radius": rng.choice((1.5, 4.5, 6.0))}

    def checks(self, p, m, base):
        return [expect("troll.arrow_radius", m, p["radius"], "arrow hit radius")]

    def touches(self, p):
        return {"troll.arrow_radius"}

    def reference(self, p, files):
        ref.attack(files, "troll", "arrow_radius", p["radius"])
        return files


# ============================================================================ attack speed
class Timing(MonsterFamily):
    """One attack duration: a factor of today's, said as seconds or as words."""

    tier: ClassVar[Tier] = "easy"
    kind: ClassVar[str]
    field: ClassVar[str]
    key: ClassVar[str]
    what: ClassVar[str]
    tests: ClassVar[frozenset[str]] = frozenset()

    def __init_subclass__(cls, **kw: Any) -> None:
        super().__init_subclass__(**kw)
        if not hasattr(cls, "what"):
            return
        base = BASE[f"{cls.kind}.{cls.field}"]
        cls.templates = (
            Template("seconds", lambda p: f"Make {cls.what} last {secs(p['value'])} instead of {secs(base)}." + KEEP),
            Template(
                "relative", lambda p: f"Make {cls.what} {RELATIVE[p['factor']]} (it is {secs(base)} now)." + KEEP
            ),
        )

    def sample(self, rng):
        factor = rng.choice(tuple(RELATIVE))
        return {"factor": factor, "value": round(BASE[f"{self.kind}.{self.field}"] * factor, 4)}

    def checks(self, p, m, base):
        return [expect(self.key, m, round(p["value"] / DT), f"{self.field} length in steps")]

    def touches(self, p):
        return {self.key}

    def allowed_test_failures(self, p):
        return set(self.tests)

    def reference(self, p, files):
        ref.attack(files, self.kind, self.field, p["value"])
        return files


@register_family
class WolfWindup(Timing):
    name, kind, field, key = "wolf_windup", "wolf", "windup", "wolf.windup_ticks"
    what = "the wolf's attack wind-up (how long it crouches and flashes red before it lunges)"
    tests = frozenset({WOLF_TIMING_TEST})


@register_family
class WolfRecover(Timing):
    name, kind, field, key = "wolf_recover", "wolf", "recover", "wolf.recover_ticks"
    what = "the wolf's recovery after a lunge (how long it stands still before it can move again)"
    tests = frozenset({WOLF_TIMING_TEST})


@register_family
class WolfCooldown(Timing):
    name, kind, field, key = "wolf_cooldown", "wolf", "cooldown", "wolf.cooldown_ticks"
    what = "the wolf's attack cooldown (the wait after it recovers before it can attack again)"
    tests = frozenset({WOLF_TIMING_TEST})


@register_family
class TrollDraw(Timing):
    name, kind, field, key = "troll_draw", "troll", "draw_time", "troll.draw_ticks"
    what = "the troll's bow draw (how long it draws, flashing red, before the arrow is released)"


@register_family
class TrollCooldown(MonsterFamily):
    name = "troll_cooldown"
    tier: ClassVar[Tier] = "easy"
    templates = (
        Template(
            "range",
            lambda p: (
                f"After a troll shoots, it should wait a random time between {num(p['lo'])} and {secs(p['hi'])} "
                "before it can start drawing again (now it waits between 1.8 and 2.5 seconds)." + KEEP
            ),
        ),
        Template(
            "factor",
            lambda p: (
                f"Trolls should shoot {'more' if p['factor'] < 1 else 'less'} often: multiply both ends of the random "
                f"wait after each shot by {p['factor']} (now it waits between 1.8 and 2.5 seconds)." + KEEP
            ),
        ),
    )

    def sample(self, rng):
        factor = rng.choice((0.5, 0.6, 1.5))
        lo, hi = BASE["troll.cooldown"]
        return {"factor": factor, "lo": round(lo * factor, 3), "hi": round(hi * factor, 3)}

    def checks(self, p, m, base):
        got = m.get("troll.cooldown_s")
        ok = None if got is None else within_range(got, p["lo"], p["hi"])
        return [Check("wait between shots", ok, [p["lo"], p["hi"]], got)]

    def touches(self, p):
        return {"troll.cooldown_s"}

    def reference(self, p, files):
        ref.troll_cooldown(files, p["lo"], p["hi"])
        return files


# ============================================================================ damage
class Damage(MonsterFamily):
    tier: ClassVar[Tier] = "easy"
    key: ClassVar[str]
    what: ClassVar[str]

    def __init_subclass__(cls, **kw: Any) -> None:
        super().__init_subclass__(**kw)
        if not hasattr(cls, "what"):
            return
        cls.templates = (
            Template(
                "hp", lambda p: f"{cls.what} should take {p['damage']} hit points off the hero instead of 1." + KEEP
            ),
            Template(
                "deal",
                lambda p: f"Make {cls.what.lower()} deal {p['damage']} damage to the hero (it deals 1 now)." + KEEP,
            ),
        )

    def sample(self, rng):
        return {"damage": rng.choice((2, 3))}

    def checks(self, p, m, base):
        return [expect(self.key, m, p["damage"], "damage to the hero")]

    def touches(self, p):
        return {self.key}


@register_family
class WolfBite(Damage):
    name, key, what = "wolf_bite", "wolf.bite_damage", "Wolf bites"

    def reference(self, p, files):
        ref.attack(files, "wolf", "damage", p["damage"])
        return files


@register_family
class TrollArrow(Damage):
    name, key, what = "troll_arrow", "troll.arrow_damage", "Troll arrows"

    def reference(self, p, files):
        ref.attack(files, "troll", "arrow_damage", p["damage"])
        return files


# ============================================================================ movement
@register_family
class Speed(MonsterFamily):
    name = "speed"
    tier: ClassVar[Tier] = "easy"
    templates = (
        Template(
            "absolute",
            lambda p: (
                f"Set the {p['kind']}'s move speed to {num(p['speed'])} pixels per second (it is "
                f"{num(BASE[p['kind'] + '.speed'])} now)." + KEEP
            ),
        ),
        Template(
            "relative",
            lambda p: (
                f"Make {p['kind']}s move {round(abs(p['factor'] - 1) * 100)}% "
                f"{'faster' if p['factor'] > 1 else 'slower'} than they do now ({num(BASE[p['kind'] + '.speed'])} pixels "
                "per second)." + KEEP
            ),
        ),
    )

    def sample(self, rng):
        kind, factor = rng.choice(("wolf", "troll")), rng.choice((0.6, 0.75, 1.25, 1.5))
        return {"kind": kind, "factor": factor, "speed": round(BASE[f"{kind}.speed"] * factor, 2)}

    def checks(self, p, m, base):
        return [expect(f"{p['kind']}.speed", m, p["speed"], "top walking speed")]

    def touches(self, p):
        # How a monster roams depends on how fast it walks: its movement statistics may change with it.
        return {f"{p['kind']}.speed", *MOVEMENT[p["kind"]]}

    def reference(self, p, files):
        ref.speed(files, p["kind"], p["speed"])
        return files


class Behaviour(MonsterFamily):
    """A change to a behaviour table, judged by the movement statistics its reference measured."""

    tier: ClassVar[Tier] = "medium"
    kind: ClassVar[str]

    def sample(self, rng):
        return {}

    def calibrated(self, p: dict[str, Any]) -> dict[str, Any]:
        return CALIBRATED[self.name]

    def checks(self, p, m, base):
        """The statistics the change moves; the others it may leave where they are (or move within noise)."""
        return [expect(k, m, v) for k, v in self.calibrated(p).items() if not same(k, v, base[k])]

    def touches(self, p):
        return set(MOVEMENT[self.kind])


@register_family
class WolfNoPause(Behaviour):
    name, kind = "wolf_no_pause", "wolf"
    templates = (
        Template(
            "never_stop",
            lambda p: (
                "Wolves should never stop to stand still while they hunt the hero: remove that choice from "
                "their movement, and keep their other movement choices in the same proportions as now." + KEEP
            ),
        ),
        Template(
            "keep_moving",
            lambda p: (
                "While hunting, wolves sometimes pause and stand still. Take that out so they always keep "
                "moving; the other ways they move keep the same relative odds." + KEEP
            ),
        ),
    )

    def reference(self, p, files):
        ref.wolf_no_pause(files)
        return files


@register_family
class WolfDirect(Behaviour):
    name, kind = "wolf_direct", "wolf"
    templates = (
        Template(
            "straight",
            lambda p: (
                "Wolves should run straight at the hero while they hunt: no zig-zagging, sidestepping, "
                "wandering or pausing. Their attack stays the same." + KEEP
            ),
        ),
        Template(
            "charge",
            lambda p: (
                "Make wolves charge the hero in a straight line instead of weaving around, wandering off or "
                "stopping. Nothing about their bite changes." + KEEP
            ),
        ),
    )

    def reference(self, p, files):
        ref.wolf_direct(files)
        return files


@register_family
class TrollRange(Behaviour):
    name, kind = "troll_range", "troll"
    templates = (
        Template(
            "bands",
            lambda p: (
                f"Trolls should keep {'farther from' if p['shift'] > 0 else 'closer to'} the hero. Today a troll backs "
                f"away when the hero is closer than {num(BASE['troll.close'])} pixels, is comfortable between "
                f"{num(BASE['troll.close'])} and {num(BASE['troll.far'])} pixels, and drifts in from farther than "
                f"{num(BASE['troll.far'])}. Move those distances to {num(BASE['troll.close'] + p['shift'])} and "
                f"{num(BASE['troll.far'] + p['shift'])} pixels; how it behaves in each range stays the same." + KEEP
            ),
        ),
    )

    def sample(self, rng):
        return {"shift": rng.choice((-60.0, 60.0))}

    def calibrated(self, p):
        return CALIBRATED[f"{self.name}{p['shift']:+g}"]

    def allowed_test_failures(self, p):
        return {TROLL_BANDS_TEST}

    def reference(self, p, files):
        ref.troll_range(files, p["shift"])
        return files


@register_family
class TrollNoRetreat(Behaviour):
    name, kind = "troll_no_retreat", "troll"
    templates = (
        Template(
            "strafe",
            lambda p: (
                "Trolls should stop backing away when the hero gets close. When the hero is within 120 pixels, "
                "a troll should sidestep around the hero (strafe) wherever it would have retreated, with the same odds; "
                "its other choices at that distance stay as they are." + KEEP
            ),
        ),
    )

    def reference(self, p, files):
        ref.troll_no_retreat(files)
        return files


# ============================================================================ projectiles
ARROW_KEEP = (
    " Every arrow keeps today's speed, size and damage, and the draw, the red warning and the wait between shots stay "
    "the same."
)
VOLLEY = {"troll.arrows_per_volley", "troll.volley_offsets_deg", "troll.burst_gap_ticks"}


@register_family
class Spread(MonsterFamily):
    name = "spread"
    tier: ClassVar[Tier] = "hard"
    templates = (
        Template(
            "fan",
            lambda p: (
                f"When a troll shoots, it should fire {p['count']} arrows at once in a fan instead of one. The middle "
                "arrow flies where the single arrow flies now, and the others spread out evenly on both sides so the "
                f"fan covers {num(p['angle'])} degrees from the first arrow to the last "
                f"({num(p['angle'] / (p['count'] - 1))} degrees between neighbouring arrows)." + ARROW_KEEP + KEEP
            ),
        ),
    )

    def sample(self, rng):
        return {"count": rng.choice((3, 5)), "angle": rng.choice((20.0, 30.0, 40.0))}

    def checks(self, p, m, base):
        n, a = p["count"], p["angle"]
        return [
            expect("troll.arrows_per_volley", m, [n, n], "arrows per shot"),
            expect("troll.volley_offsets_deg", m, [-a / 2 + i * a / (n - 1) for i in range(n)], "fan angles"),
            expect("troll.burst_gap_ticks", m, [0] * (n - 1), "arrows leave together"),
        ]

    def touches(self, p):
        return set(VOLLEY)

    def allowed_test_failures(self, p):
        return {ONE_ARROW_TEST}

    def reference(self, p, files):
        ref.spread(files, p["count"], p["angle"])
        return files


@register_family
class Burst(MonsterFamily):
    name = "burst"
    tier: ClassVar[Tier] = "hard"
    templates = (
        Template(
            "burst",
            lambda p: (
                f"When a troll shoots, it should fire a burst of {p['count']} arrows one after another, "
                f"{secs(p['interval'])} apart, instead of a single arrow. Each arrow is aimed at the hero at the "
                "moment it is released, the way the single arrow is aimed now. The troll stays where it is until the "
                "last arrow of the burst is away, and its usual wait before it can draw again starts after that last "
                "arrow." + ARROW_KEEP + KEEP
            ),
        ),
    )

    def sample(self, rng):
        return {"count": rng.choice((2, 3, 4)), "interval": rng.choice((0.1, 0.15, 0.2, 0.25))}

    def checks(self, p, m, base):
        n = p["count"]
        return [
            expect("troll.arrows_per_volley", m, [n, n], "arrows per shot"),
            expect("troll.volley_offsets_deg", m, [0.0] * n, "each arrow aimed at the hero"),
            expect("troll.burst_gap_ticks", m, [round(p["interval"] / DT)] * (n - 1), "steps between arrows"),
        ]

    def touches(self, p):
        return set(VOLLEY)

    def allowed_test_failures(self, p):
        return {ONE_ARROW_TEST}

    def reference(self, p, files):
        ref.burst(files, p["count"], p["interval"])
        return files


@register_family
class ArrowSpeed(MonsterFamily):
    name = "arrow_speed"
    tier: ClassVar[Tier] = "easy"
    templates = (
        Template(
            "absolute",
            lambda p: f"Troll arrows should fly at {num(p['speed'])} pixels per second instead of {num(BASE['troll.arrow_speed'])}."
            + KEEP,
        ),
        Template(
            "relative",
            lambda p: (
                f"Make troll arrows fly {round(abs(p['factor'] - 1) * 100)}% "
                f"{'faster' if p['factor'] > 1 else 'slower'} than they do now ({num(BASE['troll.arrow_speed'])} pixels per second)."
                + KEEP
            ),
        ),
    )

    def sample(self, rng):
        # Slower than 0.75x and the game's own arrow tests, which give an arrow 1 s to land, no longer hold.
        factor = rng.choice((0.75, 1.3, 1.5))
        return {"factor": factor, "speed": round(BASE["troll.arrow_speed"] * factor, 2)}

    def checks(self, p, m, base):
        return [expect("troll.arrow_speed", m, p["speed"], "arrow speed")]

    def touches(self, p):
        return {"troll.arrow_speed"}

    def reference(self, p, files):
        ref.attack(files, "troll", "arrow_speed", p["speed"])
        return files
