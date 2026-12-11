"""The new-weapons family's checks on hand-built readings, without running a game. From the repo root:
``python -m pytest tests/cpu/environments/dungeon/test_new_weapons.py``."""

from __future__ import annotations

import copy
import math
from typing import Any

import pytest

from halo.environments.tasks.dungeon import areas  # noqa: F401 - registers the families
from halo.environments.tasks.dungeon.new_weapons.grading import ON_AIM_TEST, PISTOL, expected_range, verify_base
from halo.environments.tasks.dungeon.new_weapons.measure import blast, firing, over_time, readings
from halo.environments.tasks.dungeon.task import Change, Task, get_area, get_family
from halo.environments.tasks.dungeon.weapons.grading import GUN_SHOT_COUNTING_TESTS, ONE_HIT_PER_SHOT_TEST

# A burning shotgun as the probe would read it: 5 pellets 10 degrees apart, a small blast, a burn after each hit.
SHOTGUN: dict[str, Any] = {
    "errors": {},
    "size": 18.0,
    "ammo": 2,
    "reload_time": 3.0,
    "time_between_shots": 0.8,
    "burst": {"count": 1, "gap": None},
    "projectiles_per_shot": 5,
    "volley_offsets_deg": [-20.0, -10.0, 0.0, 10.0, 20.0],
    "projectile_speed": [375.0] * 5,
    "projectile_kinds": ["pellet"],
    "radius_by_kind": {"pellet": 2.0},
    "kept_kind": "pellet",
    "scatter": 0.0,
    "aim_centre": 0.0,
    "range": 249.0,
    "range_slack": 375.0 / 60,
    "hit_radius": 2.0,
    "projectile_art": {"pellet": {"width": 4.0, "height": 4.0}},
    "pierce": 1,
    "knockback": 11.25,
    "ricochet": 0,
    "area_on_monster": {"radius": 30.0, "damage": 2.0},
    "area_on_wall": {"radius": 30.0, "damage": 2.0},
    "damage": 0.5,
    "damage_over_time": {"damage": 1.0, "interval": 0.5, "duration": 3.0},
    "hero_hp_lost": 0.0,
}
GUN = {
    "kind": "shotgun",
    "projectile": "pellet",
    "weapon_views": ["shotgun"],
    "projectile_views": ["arrow", "pellet"],
    "files": ["pellet", "shotgun", "world"],
}
SPEC = {
    "names": ["shotgun"],
    "projectile_names": ["pellet"],
    "attributes": {
        "size": "medium",
        "ammo": "low",
        "reload_time": "slow",
        "time_between_shots": 0.8,
        "projectiles_per_shot": 5,
        "spread": 10,
        "damage": 0.5,
        "projectile_speed": "medium",
        "range": [200, 300],
        "knockback": "large",
        "pierce": "none",
        "ricochet": "none",
        "burst": False,
        "scatter": 0,
        "area_of_effect": {"radius": 30, "damage": 2},
        "damage_over_time": {"damage": 1, "interval": 0.5, "duration": 3},
    },
}


def measured(weapon: dict[str, Any] | None = None, gun: dict[str, Any] | None = None) -> dict[str, Any]:
    return {"gun": gun or GUN, "weapon": weapon or SHOTGUN}


def checks(spec: dict[str, Any], m: dict[str, Any]) -> dict[str, bool | None]:
    return {c.name: c.ok for c in get_family("new_weapons", "new_weapon").checks(spec, m, {})}


def test_a_shotgun_that_matches_its_spec_passes_every_check() -> None:
    result = checks(SPEC, measured())
    assert len(result) == 4 + 2 + len(SPEC["attributes"]) + 4
    assert all(result.values()), {k: v for k, v in result.items() if v is not True}


def test_the_pistol_is_not_a_new_weapon() -> None:
    result = checks(SPEC, measured(gun={**GUN, "kind": "pistol"}))
    assert result == {"the hero holds a new weapon": False}


@pytest.mark.parametrize(
    ("key", "value", "failing"),
    [
        ("size", 22.0, "size"),
        ("ammo", 4, "ammo"),
        ("reload_time", 2.0, "reload_time"),
        ("time_between_shots", 0.6, "time_between_shots"),
        ("projectiles_per_shot", 3, "projectiles_per_shot"),
        ("volley_offsets_deg", [-40.0, -20.0, 0.0, 20.0, 40.0], "spread"),
        ("damage", 1.0, "damage"),
        ("projectile_speed", [900.0] * 5, "projectile_speed"),
        ("range", 400.0, "range"),
        ("knockback", 3.75, "knockback"),
        ("pierce", 2, "pierce"),
        ("ricochet", 1, "ricochet"),
        ("burst", {"count": 3, "gap": 0.1}, "burst"),
        ("scatter", 6.0, "scatter"),
        ("area_on_wall", None, "area_of_effect"),
        ("damage_over_time", {"damage": 1.0, "interval": 1.0, "duration": 3.0}, "damage_over_time"),
        ("hero_hp_lost", 2.0, "never hurts the hero"),
        ("projectile_art", {"pellet": {"width": 12.0, "height": 12.0}}, "projectile hitbox matches its sprite"),
        ("aim_centre", 5.0, "shots are centred on the aim"),
        ("projectile_kinds", ["bullet"], "projectile name"),
    ],
)
def test_each_check_fails_on_its_own_mistake(key: str, value: Any, failing: str) -> None:
    weapon = {**copy.deepcopy(SHOTGUN), key: value}
    result = checks(SPEC, measured(weapon))
    assert result[failing] is False
    others = {name: ok for name, ok in result.items() if name != failing and ok is not True}
    if key == "projectile_kinds":  # a projectile with no view and no file of its name fails those too
        others = {k: v for k, v in others.items() if "projectile" not in k}
    assert not others, others


def test_an_unlimited_range_fails_the_norm() -> None:
    result = checks({"attributes": {}}, measured({**SHOTGUN, "range": math.inf}))
    assert result["projectiles have a limited range"] is False


def test_unchecked_attributes_are_free() -> None:
    spec = {"names": ["shotgun"], "attributes": {"projectiles_per_shot": 5}}
    weapon = {**SHOTGUN, "ammo": 40, "damage": 9.0, "knockback": 0.0, "damage_over_time": None}
    assert all(checks(spec, measured(weapon)).values())


def test_bands_follow_the_design_doc() -> None:
    assert expected_range("ammo", "medium") == (4, 6)
    lo, hi = expected_range("knockback", "large")
    assert lo > 9 and lo == pytest.approx(9) and hi == math.inf  # an open band takes anything above it
    assert expected_range("projectile_speed", "slow") == (0, pytest.approx(306.0))
    with pytest.raises(ValueError):
        expected_range("ammo", "enormous")


def test_firing_reads_bursts_reloads_and_scatter() -> None:
    def shots(steps: list[int], offsets: list[float] | None = None) -> list[dict[str, Any]]:
        return [
            {"step": s, "projectiles": [{"kind": "b", "speed": 1.0, "offset": o, "radius": 1.0}]}
            for s, o in zip(steps, offsets or [0.0] * len(steps), strict=True)
        ]

    out = firing(
        {
            "cycle": {"shots": shots([0, 6, 12, 48, 54, 60, 150]), "reload_started": [], "reload_finished": []},
            "stream": {"shots": shots([0, 6, 12, 48, 54, 60, 96], [3.0, -1.0, 0.0, 4.0, -4.0, 1.0, 0.0])},
            "tap": {"shots": shots([0, 6, 12])},
        }
    )
    assert out["burst"] == {"count": 3, "gap": pytest.approx(0.1)}
    assert out["time_between_shots"] == pytest.approx(0.6)  # between bursts, not within them
    assert out["ammo"] == 6 and out["reload_time"] == pytest.approx(1.5 - 0.6)  # no reload events: the long pause
    assert out["scatter"] == 4.0


def test_size_is_the_longer_side_of_the_held_gun() -> None:
    def size(art: Any) -> Any:
        return readings({"firing": {"error": "not fired"}, "gun_art": art})["size"]

    assert size({"width": 14.0, "height": 6.0}) == 14.0
    assert size({"width": 9.0, "height": 21.0}) == 21.0
    assert size(None) is None  # no view registered for the gun
    assert size({"error": "KeyError: 'shotgun'"}) is None


def test_blast_and_burn_readings() -> None:
    assert blast({"satellites": [[12.0, 2.0], [15.0, 2.0], [18.0, 0.0]], "edge": 16.4}) == {
        "radius": 16.4,
        "damage": 2.0,
    }
    assert blast({"satellites": [[12.0, 0.0]], "edge": None}) is None
    burn = over_time({"drops": [[0.0, 0.5], [0.5, 1.0], [1.0, 1.0], [1.5, 1.0]]})
    assert burn == {"damage": 1.0, "interval": 0.5, "duration": 1.5}
    assert over_time({"drops": [[0.0, 1.0]]}) is None


def test_tests_a_weapon_breaks_by_design_are_allowed() -> None:
    family = get_family("new_weapons", "new_weapon")
    assert family.allowed_test_failures({"attributes": {"ammo": "low"}}) == set()
    assert family.allowed_test_failures({"attributes": {"projectiles_per_shot": 5}}) == {
        ONE_HIT_PER_SHOT_TEST,
        *GUN_SHOT_COUNTING_TESTS,
        ON_AIM_TEST,
    }
    assert family.allowed_test_failures({"attributes": {"scatter": 8}}) == {ON_AIM_TEST}
    assert family.allowed_test_failures({"attributes": {"ricochet": 2}}) == {
        "tests/test_collision.py::test_bullet_destroyed_by_wall"
    }


def test_it_guards_the_monsters_and_the_hero() -> None:
    assert get_area("new_weapons").guards == ("monsters", "new_monsters")
    assert get_area("new_weapons").collateral_gates
    task = Task("t", "hard", "eval", "p", (Change("new_weapons", "new_weapon", "handwritten", SPEC),))
    assert task.areas == ["monsters", "new_monsters", "new_weapons"]


def test_verify_base_wants_the_pistol() -> None:
    base = {"gun": {"kind": "pistol", "projectile": "bullet"}, "weapon": {**PISTOL, "range": 899.0}}
    verify_base(base)
    with pytest.raises(ValueError):
        verify_base({**base, "weapon": {**PISTOL, "range": 899.0, "ammo": 8}})


@pytest.mark.parametrize(
    ("attr", "word", "number", "reading", "wrong"),
    [
        ("reload_time", "medium", 2.0, 2.0, 1.2),  # "a 2 second reload" or "a medium reload"
        ("size", "large", 22, 22.0, 14.0),
        ("ammo", "low", 2, 2, 6),
        ("projectile_speed", "medium", 375, [375.0] * 5, [900.0] * 5),
        ("knockback", "large", 11.25, 11.25, 3.75),
    ],
)
def test_a_prompt_may_give_a_word_or_a_number(attr: str, word: str, number: float, reading: Any, wrong: Any) -> None:
    for want in (word, number, [number * 0.9, number * 1.1]):
        spec = {"attributes": {attr: want}, "norms": ()}
        assert checks(spec, measured({**SHOTGUN, attr: reading}))[attr] is True, want
        assert checks(spec, measured({**SHOTGUN, attr: wrong}))[attr] is False, want


@pytest.mark.parametrize(
    ("push", "word"),
    [
        (0.0, "none"),
        (3.75, "none"),
        (4.499, "none"),
        (4.5, "small"),
        (9.0, "small"),
        (9.001, "large"),
        (18.0, "large"),
    ],
)
def test_knockback_words_have_strict_edges(push: float, word: str) -> None:
    """The pistol's 3.75 px push is "none": under 4.5 px is too small to see."""
    for band in ("none", "small", "large"):
        result = checks({"attributes": {"knockback": band}, "norms": ()}, measured({**SHOTGUN, "knockback": push}))
        assert result["knockback"] is (band == word), (push, band)


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
