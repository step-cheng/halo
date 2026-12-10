"""The weapons task families: changes to the hero's gun, from one stat to new mechanics and their visuals.

Prompts describe behaviour in a player's or designer's words and never name code or config fields; checks judge
only what the probe measures the game doing.
"""

from __future__ import annotations

import math
import random
from pathlib import Path
from typing import Any, ClassVar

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
from halo.environments.tasks.dungeon.weapons import reference as ref
from halo.environments.tasks.dungeon.weapons.measure import (
    collateral,
    gun_pattern,
    hue_distance,
    hue_of,
    same,
    shots_before_reload,
    summarize,
)

# The base game's gun, quoted by relative wordings ("twice as fast"); ``verify_base`` checks the game still has it.
BASE = {"speed": 900.0, "damage": 1, "cooldown": 0.2, "magazine": 6, "reload_time": 1.2, "travel": 900.0}


def verify_base(base: dict[str, Any]) -> None:
    """Raise if the unchanged game's gun, as the probe measures it, is not ``BASE``."""
    wrong = {k: {"prompts assume": v, "measured": base.get(k)} for k, v in BASE.items() if not same(k, base.get(k), v)}
    if wrong:
        raise ValueError(f"the base game's gun moved from what the weapons prompts quote; update BASE: {wrong}")


AREA = register_area(Area("weapons", Path(__file__).with_name("probe.py"), summarize, collateral, verify_base)).name
KNOCKBACK_SPEED = 90.0
COLOURS = {
    "red": (235, 50, 50),
    "green": (70, 230, 90),
    "blue": (70, 130, 255),
    "cyan": (60, 230, 235),
    "magenta": (240, 70, 220),
    "purple": (165, 80, 255),
}
FACTOR_WORDS = {
    0.25: "a quarter",
    0.5: "half",
    0.75: "three quarters",
    1.5: "one and a half times",
    2.0: "twice",
    3.0: "three times",
    4.0: "four times",
}
MONSTER_PLURALS = {"wolf": "wolves", "troll": "trolls"}
GUN_TEST = "tests/test_gun.py"
GUN_SHOT_COUNTING_TESTS = (
    f"{GUN_TEST}::test_cooldown_enforced_while_held",
    f"{GUN_TEST}::test_magazine_empties_after_six_and_auto_reloads",
)
# Asserts hits <= shots fired, which no weapon whose one shot can hit several monsters keeps.
ONE_HIT_PER_SHOT_TEST = "tests/test_evaluation.py::test_run_episode_counts_damage_consistently"


ORDINALS = {2: "second", 3: "third"}


def plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


def close(name: str, got: Any, want: float, tol: float) -> Check:
    return Check(name, None if got is None else abs(got - want) <= tol, round(want, 4), got)


def equal(name: str, got: Any, want: Any) -> Check:
    return Check(name, None if got is None else got == want, want, got)


def dt(m: dict[str, Any]) -> float:
    return m["dt"]


class WeaponFamily(Family):
    area: ClassVar[str] = AREA


# ============================================================================ easy: one stat
@register_family
class BulletSpeed(WeaponFamily):
    name = "bullet_speed"
    tier: ClassVar[Tier] = "easy"
    templates = (
        Template("absolute", lambda p: f"Make the hero's bullets fly at {p['speed']:g} pixels per second." + KEEP),
        Template(
            "relative",
            lambda p: f"Make the hero's bullets fly {FACTOR_WORDS[p['factor']]} as fast as they do now." + KEEP,
        ),
        Template(
            "player",
            lambda p: (
                "The gun's bullets should cover "
                f"{p['speed']:g} px every second. Don't touch anything else about the gun."
            ),
        ),
        Template("terse", lambda p: f"Set the player's projectile velocity to {p['speed']:g} px/s.", "eval"),
    )

    def sample(self, rng: random.Random) -> dict[str, Any]:
        factor = rng.choice([0.5, 0.75, 1.5, 2.0])
        return {"factor": factor, "speed": BASE["speed"] * factor}

    def checks(self, p, m, base):
        return [close("bullet speed", m["speed"], p["speed"], 0.02 * p["speed"])]

    def touches(self, p):
        return {"speed", "travel", "lifetime"}

    def reference(self, p, files: Files) -> Files:
        ref.gun_stats(files, {"bullet_speed": float(p["speed"])})
        return files


@register_family
class BulletDamage(WeaponFamily):
    name = "bullet_damage"
    tier: ClassVar[Tier] = "easy"
    templates = (
        Template("absolute", lambda p: f"Each of the hero's bullets should deal {p['damage']} damage." + KEEP),
        Template("relative", lambda p: f"Make the hero's gun hit {p['damage']} times as hard as it does now." + KEEP),
        Template("terse", lambda p: f"Bullet damage: {p['damage']}.", "eval"),
    )

    def sample(self, rng):
        return {"damage": rng.choice([2, 3, 4, 5])}

    def checks(self, p, m, base):
        return [equal("damage dealt by one bullet", m["damage"], p["damage"])]

    def touches(self, p):
        return {"damage", "damage_attr"}

    def reference(self, p, files):
        ref.gun_stats(files, {"bullet_damage": p["damage"]})
        return files


@register_family
class KillInHits(WeaponFamily):
    """A goal stated in play terms: the model must find the monster's hp and work out the damage."""

    name = "kill_in_hits"
    tier: ClassVar[Tier] = "easy"
    OPTIONS: ClassVar[dict[str, list[int]]] = {"wolf": [1, 2], "troll": [1, 2, 3, 4]}
    templates = (
        Template(
            "goal",
            lambda p: (
                f"A {p['monster']} should die in exactly {plural(p['hits'], 'hit')} from the hero's gun. "
                f"Change the gun, not the {MONSTER_PLURALS[p['monster']]}."
            ),
        ),
        Template(
            "player",
            lambda p: (
                f"Killing a {p['monster']} takes too long. Tune the hero's gun so it takes exactly "
                f"{plural(p['hits'], 'bullet')} to kill one, without changing any monster."
            ),
        ),
        Template(
            "terse",
            lambda p: (
                f"Gun balance: {MONSTER_PLURALS[p['monster']]} must go down in exactly {plural(p['hits'], 'shot')}."
            ),
            "eval",
        ),
    )

    def sample(self, rng):
        monster = rng.choice(sorted(self.OPTIONS))
        return {"monster": monster, "hits": rng.choice(self.OPTIONS[monster])}

    def checks(self, p, m, base):
        kind = p["monster"]
        hp, dmg = base[f"static.{kind}_hp"], m["damage"]
        hits = None if not dmg else math.ceil(hp / dmg)
        stats = [k for k in base if k.startswith(f"static.{kind}_")]
        changed = {k: [base[k], m.get(k)] for k in stats if m.get(k) != base[k]}
        # one check, so leaving the monster alone earns nothing by itself
        return [
            Check(
                f"bullets to kill an unchanged {kind}",
                None if hits is None else hits == p["hits"] and not changed,
                {"hits": p["hits"], "monster changed": {}},
                {"hits": hits, "monster changed": changed},
            )
        ]

    def touches(self, p):
        return {"damage", "damage_attr"}

    def reference(self, p, files):
        hp = {"wolf": 4, "troll": 8}[p["monster"]]
        ref.gun_stats(files, {"bullet_damage": math.ceil(hp / p["hits"])})
        return files


@register_family
class FireRate(WeaponFamily):
    name = "fire_rate"
    tier: ClassVar[Tier] = "easy"
    templates = (
        Template(
            "rate",
            lambda p: f"Holding the trigger should fire {p['rate']} shots per second (it's 5 now)." + KEEP,
        ),
        Template(
            "interval",
            lambda p: (
                f"While the trigger is held, the gun should fire one shot every {round(1000 / p['rate'])} ms." + KEEP
            ),
        ),
        Template("terse", lambda p: f"Rate of fire: {p['rate']} rounds per second.", "eval"),
    )

    def sample(self, rng):
        return {"rate": rng.choice([2, 3, 4, 6, 10, 12])}  # each interval is a whole number of sim steps

    def checks(self, p, m, base):
        return [close("time between shots", m["cooldown"], 1 / p["rate"], 1.5 * dt(m))]

    def touches(self, p):
        return {"cooldown"}

    def reference(self, p, files):
        ref.gun_stats(files, {"fire_cooldown": round(1 / p["rate"], 6)})
        return files


@register_family
class Magazine(WeaponFamily):
    name = "magazine"
    tier: ClassVar[Tier] = "easy"
    templates = (
        Template(
            "absolute", lambda p: f"The gun should fire {plural(p['size'], 'shot')} before it has to reload." + KEEP
        ),
        Template("designer", lambda p: f"Give the hero's gun a magazine of {plural(p['size'], 'round')}." + KEEP),
        Template("terse", lambda p: f"Clip size: {p['size']}.", "eval"),
    )

    def sample(self, rng):
        return {"size": rng.choice([1, 3, 4, 8, 10, 12, 15, 20, 30])}

    def checks(self, p, m, base):
        return [equal("shots per magazine", m["magazine"], p["size"])]

    def touches(self, p):
        return {"magazine"}

    def reference(self, p, files):
        ref.gun_stats(files, {"magazine": p["size"]})
        return files


@register_family
class Reload(WeaponFamily):
    name = "reload_time"
    tier: ClassVar[Tier] = "easy"
    templates = (
        Template("absolute", lambda p: f"Reloading the gun should take {p['time']:g} seconds." + KEEP),
        Template(
            "relative",
            lambda p: f"Reloading should take {FACTOR_WORDS[p['factor']]} as long as it does now." + KEEP,
        ),
        Template("terse", lambda p: f"Reload duration = {p['time']:g} s.", "eval"),
    )

    def sample(self, rng):
        factor = rng.choice([0.25, 0.5, 0.75, 1.5, 2.0])
        return {"factor": factor, "time": round(BASE["reload_time"] * factor, 4)}

    def checks(self, p, m, base):
        return [close("reload time", m["reload_time"], p["time"], 2 * dt(m))]

    def touches(self, p):
        return {"reload_time"}

    def reference(self, p, files):
        ref.gun_stats(files, {"reload_time": p["time"]})
        return files


@register_family
class Range(WeaponFamily):
    name = "range"
    tier: ClassVar[Tier] = "easy"
    templates = (
        Template(
            "absolute",
            lambda p: (
                f"The hero's bullets should disappear after flying {p['distance']} pixels. "
                "Keep their speed as it is." + KEEP
            ),
        ),
        Template(
            "relative",
            lambda p: (
                f"Bullets should reach {FACTOR_WORDS[p['factor']]} as far as they do now before vanishing, "
                "at the same speed." + KEEP
            ),
        ),
        Template("terse", lambda p: f"Max bullet range {p['distance']} px, velocity unchanged.", "eval"),
    )

    def sample(self, rng):
        factor = rng.choice([0.25, 0.5, 0.75, 1.5, 2.0])
        return {"factor": factor, "distance": round(BASE["travel"] * factor)}

    def checks(self, p, m, base):
        d = p["distance"]
        return [close("distance a bullet flies", m["travel"], d, max(18.0, 0.03 * d))]

    def touches(self, p):
        return {"travel", "lifetime"}

    def reference(self, p, files):
        ref.gun_stats(files, {"bullet_lifetime": round(p["distance"] / BASE["speed"], 6)})
        return files


@register_family
class Spread(WeaponFamily):
    name = "spread"
    showcase: ClassVar[dict[str, Any]] = {"degrees": 10}
    tier: ClassVar[Tier] = "easy"
    templates = (
        Template(
            "absolute",
            lambda p: (
                "Make the gun less accurate: each shot should leave at a random angle up to "
                f"{p['degrees']} degrees either side of where the hero aims." + KEEP
            ),
        ),
        Template(
            "player",
            lambda p: (
                f"The gun is a laser right now. Give it some random inaccuracy: shots can stray up to "
                f"{p['degrees']}° off the aim line in either direction." + KEEP
            ),
        ),
        Template("terse", lambda p: f"Add ±{p['degrees']}° random bullet spread.", "eval"),
    )

    def sample(self, rng):
        return {"degrees": rng.choice([3, 5, 8, 10, 15])}

    def checks(self, p, m, base):
        deg = p["degrees"]
        widest = m["spread"]
        return [
            Check(
                "widest stray angle",
                None if widest is None else 0.75 * deg <= widest <= deg + 0.25,
                f"{0.75 * deg:g}..{deg + 0.25:g}",
                widest,
            ),
            Check(
                "shots vary",
                None if widest is None else m["spread_distinct"] >= 10,
                ">= 10 angles",
                m["spread_distinct"],
            ),
        ]

    def touches(self, p):
        return {"spread"}

    def reference(self, p, files):
        ref.gun_stats(files, {"spread_deg": float(p["degrees"])})
        return files


@register_family
class Hitbox(WeaponFamily):
    name = "hitbox"
    tier: ClassVar[Tier] = "easy"
    templates = (
        Template(
            "absolute",
            lambda p: (
                f"Make the hero's bullets easier to land: they should hit anything within {p['radius']} px of "
                "their centre (it's 3 px now). How they look can stay the same." + KEEP
            ),
        ),
        Template("terse", lambda p: f"Bullet collision radius -> {p['radius']} px.", "eval"),
    )

    def sample(self, rng):
        return {"radius": rng.choice([6, 8, 9, 12])}

    def checks(self, p, m, base):
        return [close("bullet hit radius", m["hit_radius"], p["radius"], 0.5)]

    def touches(self, p):
        return {"hit_radius", "bullet_height"}

    def reference(self, p, files):
        ref.gun_stats(files, {"bullet_radius": float(p["radius"])})
        return files


@register_family
class BulletColour(WeaponFamily):
    name = "bullet_colour"
    showcase: ClassVar[dict[str, Any]] = {"colour": "cyan"}
    tier: ClassVar[Tier] = "easy"
    draws = True
    templates = (
        Template(
            "named",
            lambda p: (
                f"Make the hero's bullets {p['colour']} instead of yellow, "
                f"something like RGB {tuple(COLOURS[p['colour']])}." + KEEP
            ),
        ),
        Template(
            "player",
            lambda p: (
                f"I want {p['colour']} bullets. Recolour the shots the hero fires "
                f"(around RGB {tuple(COLOURS[p['colour']])}), and only those." + KEEP
            ),
        ),
        Template("terse", lambda p: f"Hero bullet colour: {p['colour']} {tuple(COLOURS[p['colour']])}.", "eval"),
    )

    def sample(self, rng):
        return {"colour": rng.choice(sorted(COLOURS))}

    def checks(self, p, m, base):
        want, _ = hue_of(list(COLOURS[p["colour"]]))
        got = m["bullet_hue"]
        return [Check("bullet hue", None if got is None else hue_distance(got, want) <= 25.0, round(want), got)]

    def touches(self, p):
        return {"bullet_hue"}

    def reference(self, p, files):
        ref.bullet_colour(files, COLOURS[p["colour"]])
        return files


# ============================================================================ medium
ARCHETYPES: dict[str, dict[str, list[Any]]] = {
    "sniper rifle": {"damage": [4, 5, 6], "speed": [1500, 1800, 2250], "magazine": [1, 2, 3], "reload": [1.5, 2.0]},
    "submachine gun": {"rate": [10, 12], "magazine": [20, 25, 30], "spread": [4, 6, 8], "reload": [1.5, 1.8]},
    "hand cannon": {"damage": [3, 4], "speed": [375, 450, 525], "rate": [2, 3], "magazine": [3, 4]},
}
STAT_WORDS = {
    "damage": lambda v: f"each bullet deals {v} damage",
    "speed": lambda v: f"bullets fly at {v} px per second",
    "magazine": lambda v: f"it holds {plural(v, 'round')} before reloading",
    "reload": lambda v: f"a reload takes {v:g} seconds",
    "rate": lambda v: f"held, it fires {v} shots per second",
    "spread": lambda v: f"shots stray randomly up to {v}° either side of the aim",
}
STAT_TERSE = {
    "damage": "dmg {}",
    "speed": "velocity {} px/s",
    "magazine": "mag {}",
    "reload": "reload {}s",
    "rate": "{} rps",
    "spread": "spread ±{}°",
}


@register_family
class Archetype(WeaponFamily):
    name = "archetype"
    tier: ClassVar[Tier] = "medium"
    templates = (
        Template(
            "list",
            lambda p: (
                f"Turn the hero's pistol into a {p['kind']}: "
                + "; ".join(STAT_WORDS[k](v) for k, v in p["stats"].items())
                + ". Anything not listed stays as it is."
            ),
        ),
        Template(
            "terse",
            lambda p: (
                f"Rework the gun as a {p['kind']} ("
                + ", ".join(STAT_TERSE[k].format(v) for k, v in p["stats"].items())
                + "). Other stats unchanged."
            ),
            "eval",
        ),
    )

    def sample(self, rng):
        kind = rng.choice(sorted(ARCHETYPES))
        return {"kind": kind, "stats": {k: rng.choice(v) for k, v in ARCHETYPES[kind].items()}}

    def checks(self, p, m, base):
        out = []
        st = p["stats"]
        if "damage" in st:
            out.append(equal("damage dealt by one bullet", m["damage"], st["damage"]))
        if "speed" in st:
            out.append(close("bullet speed", m["speed"], st["speed"], 0.02 * st["speed"]))
        if "magazine" in st:
            out.append(equal("shots per magazine", m["magazine"], st["magazine"]))
        if "reload" in st:
            out.append(close("reload time", m["reload_time"], st["reload"], 2 * dt(m)))
        if "rate" in st:
            out.append(close("time between shots", m["cooldown"], 1 / st["rate"], 1.5 * dt(m)))
        if "spread" in st:
            out += Spread().checks({"degrees": st["spread"]}, m, base)
        return out

    def touches(self, p):
        keys = {
            "damage": {"damage", "damage_attr"},
            "speed": {"speed", "travel"},
            "magazine": {"magazine"},
            "reload": {"reload_time"},
            "rate": {"cooldown"},
            "spread": {"spread"},
        }
        return set().union(*(keys[k] for k in p["stats"]))

    def reference(self, p, files):
        names = {"damage": "bullet_damage", "speed": "bullet_speed", "magazine": "magazine", "reload": "reload_time"}
        st = p["stats"]
        stats = {names[k]: (float(v) if k in ("speed", "reload") else v) for k, v in st.items() if k in names}
        if "rate" in st:
            stats["fire_cooldown"] = round(1 / st["rate"], 6)
        if "spread" in st:
            stats["spread_deg"] = float(st["spread"])
        ref.gun_stats(files, stats)
        return files


# Shots that land on more than the first target change every scene that shoots at a monster or a wall.
SPLASH_KEYS = {"damage", "pierce", "knockback", "splash_monster", "splash_wall", "flash_extent", "flash_late"}


@register_family
class Shotgun(WeaponFamily):
    name = "shotgun"
    showcase: ClassVar[dict[str, Any]] = {"pellets": 5, "fan": 40}
    tier: ClassVar[Tier] = "medium"
    templates = (
        Template(
            "designer",
            lambda p: (
                f"Turn the gun into a shotgun: each trigger pull fires {p['pellets']} pellets fanned out evenly "
                f"across {p['fan']}° centred on the aim (the outermost pellets {p['fan'] / 2:g}° either side). "
                "A trigger pull uses one round, and each pellet flies and hits like a bullet does now." + KEEP
            ),
        ),
        Template(
            "terse",
            lambda p: (
                f"Shotgun mode: {p['pellets']} pellets per shot, evenly spaced over a {p['fan']}° cone, "
                "1 ammo per shot, pellet stats = current bullet stats."
            ),
            "eval",
        ),
    )

    def sample(self, rng):
        return {"pellets": rng.choice([3, 5, 7]), "fan": rng.choice([20, 30, 40, 60])}

    def checks(self, p, m, base):
        n, fan = p["pellets"], p["fan"]
        want = [-fan / 2 + fan * k / (n - 1) for k in range(n)]
        got = m["fan"]
        even = (
            None if got is None else len(got) == n and all(abs(a - b) <= 1.0 for a, b in zip(got, want, strict=True))
        )
        return [
            equal("pellets per trigger pull", m["pellets"], n),
            Check("pellet angles", even, [round(a, 1) for a in want], got),
        ]

    def touches(self, p):
        return {"pellets", "spread", "bullet_height", "bounces", "travel", "hit_radius"} | SPLASH_KEYS

    def allowed_test_failures(self, p):
        # a "shot fired" per pellet, as natural as one per trigger pull, changes what these count
        return {ONE_HIT_PER_SHOT_TEST, *GUN_SHOT_COUNTING_TESTS}

    def reference(self, p, files):
        ref.shotgun(files, p["pellets"], p["fan"])
        return files


@register_family
class Pierce(WeaponFamily):
    name = "pierce"
    showcase: ClassVar[dict[str, Any]] = {"count": 3}
    tier: ClassVar[Tier] = "medium"
    templates = (
        Template(
            "designer",
            lambda p: (
                f"Bullets should punch through monsters: one bullet can hit up to {p['count']} different "
                f"monsters, dealing its normal damage to each, and is used up by the {ORDINALS[p['count']]}. "
                "Walls and pillars still stop bullets." + KEEP
            ),
        ),
        Template(
            "terse",
            lambda p: f"Add piercing: each bullet damages up to {p['count']} monsters before disappearing.",
            "eval",
        ),
    )

    def sample(self, rng):
        return {"count": rng.choice([2, 3])}

    def checks(self, p, m, base):
        lane = (m["raw"].get("lane") or {}).get("targets")
        each = None if not lane else all(t["damage"] == BASE["damage"] for t in lane[: p["count"]])
        return [
            equal("monsters hit by one bullet in a row of four", m["pierce"], p["count"]),
            Check(
                "each pierced monster takes normal damage", each, BASE["damage"], lane and [t["damage"] for t in lane]
            ),
        ]

    def touches(self, p):
        return {"pierce"}

    def allowed_test_failures(self, p):
        return {ONE_HIT_PER_SHOT_TEST}

    def reference(self, p, files):
        ref.pierce(files, p["count"])
        return files


@register_family
class Knockback(WeaponFamily):
    name = "knockback"
    showcase: ClassVar[dict[str, Any]] = {"factor": 4.0}
    tier: ClassVar[Tier] = "medium"
    templates = (
        Template(
            "relative",
            lambda p: (
                f"Monsters hit by the hero's bullets should be knocked back {FACTOR_WORDS[p['factor']]} as far "
                "as they are now." + KEEP
            ),
        ),
        Template("terse", lambda p: f"Bullet knockback x{p['factor']:g}.", "eval"),
    )

    def sample(self, rng):
        return {"factor": rng.choice([2.0, 3.0, 4.0])}

    def checks(self, p, m, base):
        want = None if base.get("knockback") is None else base["knockback"] * p["factor"]
        got = m["knockback"]
        ok = None if got is None or want is None else abs(got - want) <= 0.2 * want
        return [Check("knockback distance", ok, want, got)]

    def touches(self, p):
        return {"knockback"}

    def reference(self, p, files):
        ref.knockback(files, p["factor"], KNOCKBACK_SPEED)
        return files


@register_family
class BigBullets(WeaponFamily):
    name = "big_bullets"
    tier: ClassVar[Tier] = "medium"
    draws = True
    templates = (
        Template(
            "designer",
            lambda p: (
                f"Make the hero's bullets big: they should hit anything within {p['radius']} px of their centre, "
                f"and be drawn as round shots about {2 * p['radius']} px across (no glow beyond that), so what you see is "
                "what hits." + KEEP
            ),
        ),
        Template(
            "terse",
            lambda p: f"Bullets: hit radius {p['radius']} px, rendered at matching size ({2 * p['radius']} px wide).",
            "eval",
        ),
    )

    def sample(self, rng):
        return {"radius": rng.choice([6, 8, 9, 12])}

    def checks(self, p, m, base):
        r = p["radius"]
        h = m["bullet_height"]
        return [
            close("bullet hit radius", m["hit_radius"], r, 0.5),
            Check(
                "drawn bullet size", None if h is None else 1.6 * r <= h <= 2 * r + 3, f"{1.6 * r:g}..{2 * r + 3}", h
            ),
        ]

    def touches(self, p):
        return {"hit_radius", "bullet_height", "bullet_hue"}

    def reference(self, p, files):
        ref.gun_stats(files, {"bullet_radius": float(p["radius"])})
        ref.bullet_disc(files)
        return files


# ============================================================================ hard: new mechanics
# Where a 3 px bullet flying along y = 209.5 meets the probe's target troll, and the right wall.
MONSTER_CONTACT = [275.5, 209.5]
WALL_CONTACT = [461.0, 209.5]


def satellite_verdicts(sats: list[dict[str, Any]], centres: list[list[float]], radius: float) -> tuple[list, list]:
    """Split point satellites into those within 90% of ``radius`` of every candidate impact centre (inside) and
    those beyond 110% of it from all of them (outside); the ones between are not judged."""
    inside, outside = [], []
    for s in sats:
        x, y = s["pos"]
        dists = [math.hypot(x - cx, y - cy) for cx, cy in centres]
        if max(dists) <= 0.9 * radius:
            inside.append(s)
        elif min(dists) >= 1.1 * radius:
            outside.append(s)
    return inside, outside


@register_family
class Explosive(WeaponFamily):
    name = "explosive"
    showcase: ClassVar[dict[str, Any]] = {"radius": 75, "damage": 2, "flash": True}
    tier: ClassVar[Tier] = "hard"

    @staticmethod
    def _text(p: dict[str, Any]) -> str:
        text = (
            "Make the hero's bullets explosive. When a bullet hits a monster or a wall it explodes at the point of "
            f"impact, and every monster within {p['radius']} px of that point takes {p['damage']} damage (the monster "
            "it hit included; that is all the damage it takes). Explosions never hurt the hero."
        )
        if p["flash"]:
            text += (
                " Show each explosion: draw a bright flash or ring that reaches the blast radius and is gone within "
            )
            text += "half a second."
        return text + KEEP

    templates = (
        Template("designer", lambda p: Explosive._text(p)),
        Template(
            "terse",
            lambda p: (
                f"Explosive rounds: on impact (monster or wall), {p['damage']} damage to all monsters within "
                f"{p['radius']} px of the hit point, no extra hit damage, no self-damage"
                + (
                    ", with a visible blast flash matching the radius that fades in under 0.5 s."
                    if p["flash"]
                    else "."
                )
            ),
            "eval",
        ),
    )

    def sample(self, rng):
        return {"radius": rng.choice([52, 60, 75, 90]), "damage": rng.choice([1, 2, 3]), "flash": rng.random() < 0.5}

    def checks(self, p, m, base):
        r, d = p["radius"], p["damage"]
        out = []
        mon = m["raw"].get("aoe_monster") or {}
        wall = m["raw"].get("aoe_wall") or {}
        if "target" in mon:
            impact = mon["bullet"]["last_pos"] or MONSTER_CONTACT
            inside, outside = satellite_verdicts(mon["satellites"], [impact, MONSTER_CONTACT], r)
            out.append(self._splash("blast from a monster hit", inside, outside, d, mon["target"]["damage"]))
        else:
            out.append(Check("monster-hit scene ran", None))
        if "satellites" in wall:
            impact = wall["bullet"]["last_pos"] or WALL_CONTACT
            inside, outside = satellite_verdicts(wall["satellites"], [impact, WALL_CONTACT], r)
            out.append(self._splash("blast from a wall hit", inside, outside, d))
        else:
            out.append(Check("wall-hit scene ran", None))
        if p["flash"]:
            ext, late = m["flash_extent"], m["flash_late"]
            reach = ext is not None and 0.8 * r <= ext <= 1.25 * r + 6
            out.append(
                Check(
                    "flash reaches the blast radius, then fades",
                    None if ext is None or late is None else reach and late <= 27,
                    {"reach": f"{0.8 * r:g}..{1.25 * r + 6:g}", "pixels left after 1.2 s": "<= 27"},
                    {"reach": ext, "pixels left after 1.2 s": late},
                )
            )
        return out

    @staticmethod
    def _splash(name: str, inside: list, outside: list, d: int, hit: int | None = None) -> Check:
        """Monsters inside the blast take ``d``, those outside nothing, and the monster hit (if any) ``d``."""
        ok = bool(inside) and bool(outside) and hit in (None, d)
        ok = ok and all(s["damage"] == d for s in inside) and all(s["damage"] == 0 for s in outside)
        got = {"inside": [s["damage"] for s in inside], "outside": [s["damage"] for s in outside]}
        if hit is not None:
            got["hit"] = hit
        return Check(name, ok, {"inside": d, "outside": 0, **({"hit": d} if hit is not None else {})}, got)

    def touches(self, p):
        return SPLASH_KEYS | {"damage_attr", "hit_radius"}

    def requires_pygame(self, p):
        return p["flash"]

    def allowed_test_failures(self, p):
        return {ONE_HIT_PER_SHOT_TEST}

    def reference(self, p, files):
        ref.explosions(files, p["radius"], p["damage"])
        return files


@register_family
class Burst(WeaponFamily):
    name = "burst"
    showcase: ClassVar[dict[str, Any]] = {"count": 3, "interval": 0.1}
    tier: ClassVar[Tier] = "hard"
    split = "eval"
    templates = (
        Template(
            "designer",
            lambda p: (
                f"Make the gun burst-fire: one pull of the trigger fires {p['count']} shots "
                f"{round(p['interval'] * 1000)} ms apart, even if the trigger is let go straight away. Each shot uses a "
                "round, and a burst cut short by an empty magazine just ends early. Holding the trigger keeps firing bursts, "
                "with the gun's usual delay between shots after each burst." + KEEP
            ),
        ),
        Template(
            "terse",
            lambda p: (
                f"{p['count']}-round burst per trigger pull, {round(p['interval'] * 1000)} ms between rounds, "
                "normal fire delay between bursts, 1 ammo per round."
            ),
        ),
    )

    def sample(self, rng):
        return {"count": rng.choice([2, 3, 4]), "interval": rng.choice([0.05, 0.1])}

    def checks(self, p, m, base):
        n, iv = p["count"], p["interval"]
        tol = 1.5 * dt(m)
        tap = m["tap_gaps"]
        gaps = m["shot_gaps"] or []
        held = gaps[: 3 * n]
        between = [g for k, g in enumerate(held) if (k + 1) % n == 0]
        within = [g for k, g in enumerate(held) if (k + 1) % n != 0]
        cd = BASE["cooldown"]
        rhythm = bool(within) and bool(between)
        rhythm = (
            rhythm and all(abs(g - iv) <= tol for g in within) and all(cd - tol <= g <= cd + iv + tol for g in between)
        )
        return [
            equal("shots from one tap", m["tap_shots"], n),
            Check(
                "gaps inside a tapped burst",
                None if tap is None else bool(tap) and all(abs(g - iv) <= tol for g in tap),
                iv,
                tap,
            ),
            Check("held-trigger rhythm", rhythm, {"inside a burst": iv, "between bursts": f"{cd}..{cd + iv}"}, held),
        ]

    def touches(self, p):
        return {"cooldown", "tap_shots", "bullet_height"} | SPLASH_KEYS

    def allowed_test_failures(self, p):
        return set(GUN_SHOT_COUNTING_TESTS)

    def reference(self, p, files):
        ref.burst(files, p["count"], p["interval"])
        return files


@register_family
class Bounce(WeaponFamily):
    name = "bounce"
    showcase: ClassVar[dict[str, Any]] = {"count": 3}
    tier: ClassVar[Tier] = "hard"
    split = "eval"
    templates = (
        Template(
            "designer",
            lambda p: (
                f"Bullets should bounce off walls and pillars like light off a mirror, up to "
                f"{plural(p['count'], 'time')}, keeping their speed. The next wall a bullet hits after that destroys it "
                "as it does now." + KEEP
            ),
        ),
        Template(
            "terse",
            lambda p: (
                f"Ricochet: bullets reflect off walls/pillars {plural(p['count'], 'time')} at full speed, "
                "then die on the next hit."
            ),
        ),
    )

    def sample(self, rng):
        return {"count": rng.choice([1, 2, 3])}

    def checks(self, p, m, base):
        b = m["raw"].get("bounce") or {}
        flips = m["bounces"]
        speeds = b.get("speeds") or []
        life = b.get("life_left_at_vanish")
        launch = m["speed"]  # the gun's own speed, which another change asked at the same time may have moved
        kept = (
            bool(flips)
            and bool(speeds)
            and launch is not None
            and all(abs(s - launch) <= 0.02 * launch for s in speeds)
        )
        spent = flips == p["count"] and b.get("vanished_step") is not None and life is not None and life > 0.5
        turn = (m["raw"].get("bounce_angled") or {}).get("velocities") or []
        mirror = len(turn) == 2 and abs(turn[1][0] - turn[0][0]) <= 0.02 * abs(turn[0][0])
        mirror = mirror and abs(turn[1][1] + turn[0][1]) <= 0.02 * abs(turn[0][1])
        return [
            equal("bounces off the side walls", flips, p["count"]),
            Check("speed kept through bounces", kept, launch, speeds),
            Check("destroyed by the wall after the last bounce", spent, "vanishes with lifetime left", life),
            Check("mirror bounce off the floor at an angle", mirror, "(vx, vy) -> (vx, -vy)", turn),
        ]

    def touches(self, p):
        return {"bounces", "flash_extent", "flash_late", "splash_wall"}

    def allowed_test_failures(self, p):
        return {"tests/test_collision.py::test_bullet_destroyed_by_wall"}

    def reference(self, p, files):
        ref.bounce(files, p["count"])
        return files


SPARE_GUNS: dict[str, dict[str, list[Any]]] = {
    "shotgun": {"pellets": [3, 5], "fan": [20, 30, 40], "magazine": [2, 3, 4], "rate": [2, 3]},
    "rifle": {"damage": [3, 4], "speed": [900, 1200], "magazine": [3, 4, 5], "rate": [2, 3]},
}


def spare_gun_words(p: dict[str, Any]) -> str:
    if p["kind"] == "shotgun":
        return (
            f"a shotgun that fires {p['pellets']} pellets fanned evenly across {p['fan']}° per trigger pull, holds "
            f"{plural(p['magazine'], 'shell')} and fires {p['rate']} times per second while the trigger is held"
        )
    return (
        f"a rifle whose bullets deal {p['damage']} damage and fly at {p['speed']} px per second, that holds "
        f"{plural(p['magazine'], 'round')} and fires {p['rate']} times per second while the trigger is held"
    )


@register_family
class WeaponSwap(WeaponFamily):
    """A second gun on key 2, the pistol on key 1, each keeping its own ammo; graded by pressing the keys in the
    running app, so it holds whatever the agent names its input or state."""

    name = "weapon_swap"
    tier: ClassVar[Tier] = "hard"
    split = "eval"
    showcase: ClassVar[dict[str, Any]] = {"kind": "shotgun", "pellets": 5, "fan": 30, "magazine": 4, "rate": 2}
    templates = (
        Template(
            "designer",
            lambda p: (
                f"Give the hero a second weapon: {spare_gun_words(p)}. The game starts with the pistol in hand; "
                f"pressing 2 switches to the {p['kind']} and pressing 1 back to the pistol. Each weapon keeps its "
                "own ammo: switching never refills or empties either one. Anything not mentioned about the "
                f"{p['kind']} (reload time, range, look) is the same as the pistol's." + KEEP
            ),
        ),
        Template(
            "terse",
            lambda p: (
                f"Weapon slots: 1 = pistol (as now, the starting gun), 2 = {spare_gun_words(p)}. Separate ammo per "
                "weapon; everything else as the pistol."
            ),
        ),
    )

    def sample(self, rng):
        kind = rng.choice(sorted(SPARE_GUNS))
        return {"kind": kind, **{k: rng.choice(v) for k, v in SPARE_GUNS[kind].items()}}

    def requires_pygame(self, p):
        return True  # the keys are pressed in the running app

    def checks(self, p, m, base):
        raw = m["raw"].get("swap") or {}
        dt = m["dt"]
        second = gun_pattern(raw.get("after_2") or [], dt)
        pistol = gun_pattern(raw.get("after_1") or [], dt)
        is_second = self._is(second, self._expected(p))
        is_pistol = self._is(pistol, self._expected({"kind": "pistol"}))
        rate_ok = second is not None and second["cooldown"] is not None
        rate_ok = (
            rate_ok and abs(second["cooldown"] - 1 / p["rate"]) <= 1.5 * dt and second["magazine"] == p["magazine"]
        )
        left = [
            shots_before_reload(raw.get(k) or [], dt) if raw.get(k) else None
            for k in ("first_gun_left", "second_gun_left")
        ]
        want_left = [BASE["magazine"] - 2, p["magazine"] - 1]
        return [
            Check(f"pressing 2 draws the {p['kind']}", is_second, self._expected(p), second),
            Check(
                f"the {p['kind']}'s fire rate and magazine",
                rate_ok,
                {"cooldown": round(1 / p["rate"], 4), "magazine": p["magazine"]},
                second and {"cooldown": second["cooldown"], "magazine": second["magazine"]},
            ),
            Check(
                "pressing 1 then draws the pistol again",
                is_second and is_pistol,
                self._expected({"kind": "pistol"}),
                pistol,
            ),
            Check(
                "each weapon keeps its own ammo",
                left == want_left,
                {"pistol left": want_left[0], f"{p['kind']} left": want_left[1]},
                {"pistol left": left[0], f"{p['kind']} left": left[1]},
            ),
        ]

    @staticmethod
    def _expected(p: dict[str, Any]) -> dict[str, Any]:
        n = p.get("pellets", 1)
        fan = p.get("fan", 0)
        return {
            "pellets": n,
            "fan": [0.0] if n == 1 else [-fan / 2 + fan * k / (n - 1) for k in range(n)],
            "speed": float(p.get("speed", BASE["speed"])),
            "damage": p.get("damage", BASE["damage"]),
        }

    @staticmethod
    def _is(got: dict[str, Any] | None, want: dict[str, Any]) -> bool:
        if got is None or got["pellets"] != want["pellets"] or got["damage"] != want["damage"]:
            return False
        if abs(got["speed"] - want["speed"]) > 0.02 * want["speed"]:
            return False
        return all(abs(a - b) <= 1.0 for a, b in zip(got["fan"], want["fan"], strict=True))

    def touches(self, p):
        return set()

    def reference(self, p, files):
        stats: dict[str, Any] = {"fire_cooldown": round(1 / p["rate"], 6), "magazine": p["magazine"]}
        if p["kind"] == "shotgun":
            stats |= {"pellets": p["pellets"], "pellet_fan_deg": float(p["fan"])}
        else:
            stats |= {"bullet_damage": p["damage"], "bullet_speed": float(p["speed"])}
        ref.weapon_swap(files, p["kind"], stats)
        return files
