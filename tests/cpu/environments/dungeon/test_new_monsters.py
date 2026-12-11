"""The new-monsters family's checks on hand-built measurements, without running a game. From the repo root:
``python -m pytest tests/cpu/environments/dungeon/test_new_monsters.py``."""

from __future__ import annotations

import copy
import math
from typing import Any

import pytest

from halo.environments.tasks.dungeon import areas  # noqa: F401 - registers the families
from halo.environments.tasks.dungeon.new_monsters.grading import (
    BANDS,
    MOVEMENT,
    expected_range,
    phase_moves,
    spread,
    verify_base,
    windup_s,
)
from halo.environments.tasks.dungeon.new_monsters.measure import collateral
from halo.environments.tasks.dungeon.task import Change, Task, get_area, get_family

# A spider much like the old medium1 prompt's, as the probe would measure it.
SPIDER: dict[str, Any] = {
    "hp": 3,
    "bullets_to_kill": 3,
    "hurtbox": [-7.0, -10.0, 7.0, 0.0],
    "art": {
        "body_edges": [[-7.0, -10.0, 7.0, 0.0], [-7.0, -9.0, 7.0, 0.0]],
        "body_poses": [["spider_walk", 0], ["spider_walk", 1]],
        "poses": {"MOVE": [["spider_walk", 0]], "WINDUP": [["spider_raised", 0]]},
        "red": {"MOVE": False, "WINDUP": True, "ACTIVE": False, "RECOVER": False},
        "white_on_hit": True,
    },
    "movement": {"speed": 70.0, "retreat_near": 0.45, "moving_fraction": 0.48, "directness": -0.1},
    "trigger_range": 250.0,
    "cycle": {
        "phase_ticks": {"MOVE": [122, 179], "WINDUP": [30, 30]},
        "damage": [1],
        "shot_damage": [1],
        "cooldown_s": [2.0333, 2.9833],
        "shots_per_attack": [1, 1],
        "shot_kinds": ["web"],
        "shot_speed": [225.0],
        "shot_radius": [3.0],
        "radius_by_kind": {"web": 3.0},
        "shot_lifetime": [3.0],
        "volley_offsets_deg": [0.0],
    },
    "aim": {"error_deg": [0.0, 0.0, 0.0, 0.0], "hit": [True, True, True, True]},
    "phase_moving": {"MOVE": 70.0, "WINDUP": 0.0},
    "projectile_art": {"web": {"width": 5.0, "height": 5.0}},
}
SPEC = {
    "names": ["spider"],
    "projectile_names": ["web"],
    "count": 2,
    "attack": "ranged",
    "attributes": {
        "health": "low",
        "speed": 70,
        "windup": "medium",
        "projectile_speed": "slow",
        "cooldown": [2, 3],
        "retreats_when_hero_near": True,
        "chases_hero": False,
        "spread": "aimed",
        "moves_while_winding_up": False,
        "telegraph": True,
        "distinct_poses": True,
    },
}


def measured(spider: dict[str, Any] | None = None, kinds: list[str] | None = None) -> dict[str, Any]:
    kinds = ["spider"] if kinds is None else kinds
    return {
        "new": {"kinds": kinds, "views": ["spider", "troll", "wolf"], "monsters": {"spider": spider or SPIDER}},
        "spawns.all": [{"wolf": 3, "troll": 3, "spider": 2}] * 4,
    }


def checks(spec: dict[str, Any], m: dict[str, Any]) -> dict[str, bool | None]:
    return {c.name: c.ok for c in get_family("new_monsters", "new_monster").checks(spec, m, {})}


def test_a_spider_that_matches_its_spec_passes_every_check() -> None:
    result = checks(SPEC, measured())
    assert result and all(result.values()), {k: v for k, v in result.items() if v is not True}


def test_no_new_monster_or_two_fail_alone() -> None:
    for kinds in ([], ["spider", "bat"]):
        result = checks(SPEC, measured(kinds=kinds))
        assert list(result.values()) == [False]


@pytest.mark.parametrize(
    ("path", "value", "failing"),
    [
        (("bullets_to_kill",), 6, "health"),
        (("cycle", "phase_ticks", "WINDUP"), [60, 60], "windup"),
        (("cycle", "shot_speed"), [330.0], "projectile_speed"),
        (("cycle", "cooldown_s"), [1.0, 2.9], "cooldown"),
        (("movement", "retreat_near"), 0.0, "retreats_when_hero_near"),
        (("movement", "directness"), 0.6, "chases_hero"),
        (("phase_moving", "WINDUP"), 40.0, "moves_while_winding_up"),
        (("cycle", "volley_offsets_deg"), [-10.0, 10.0], "spread"),
        (("hurtbox",), [-7.0, -14.0, 7.0, 0.0], "hurtbox within 1 px of the body"),
        (("aim", "hit"), [True, False, True, True], "its shots hit a still hero on every side"),
        (("art", "red", "MOVE"), True, "pulses red only while winding up"),
        (("art", "white_on_hit"), False, "flashes white when hit"),
        (("projectile_art", "web"), {"width": 20.0, "height": 20.0}, "projectile hitbox matches its sprite"),
        (("cycle", "shot_kinds"), ["arrow"], "projectile name"),
    ],
)
def test_each_check_fails_on_its_own_mistake(path: tuple[str, ...], value: Any, failing: str) -> None:
    spider = copy.deepcopy(SPIDER)
    target = spider
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    result = checks(SPEC, measured(spider))
    assert result[failing] is False
    assert all(ok for name, ok in result.items() if name != failing), result


def test_unchecked_attributes_are_free() -> None:
    spider = copy.deepcopy(SPIDER)
    spider["movement"]["speed"] = 200.0
    spec = copy.deepcopy(SPEC)
    del spec["attributes"]["speed"]
    assert all(checks(spec, measured(spider)).values())


def test_bands_follow_the_design_doc() -> None:
    assert expected_range("health", "medium", None) == (5, 8)
    assert expected_range("health", "super_high", None) == (14, math.inf)  # no slack must not make the top nan
    lo, hi = expected_range("windup", "fast", "melee")
    assert hi == pytest.approx(0.35 + 1.5 / 60)  # under 0.35 s, plus 1.5 ticks of slack
    assert lo < 0
    with pytest.raises(ValueError):
        expected_range("health", "enormous", None)


@pytest.mark.parametrize(
    ("movement", "true"),
    [
        ({"moving_fraction": 0.67, "directness": 0.31, "retreat_near": -0.32}, {"chases_hero"}),  # the wolf
        ({"moving_fraction": 0.49, "directness": -0.02, "retreat_near": 0.60}, {"retreats_when_hero_near", "wanders"}),
        ({"moving_fraction": 0.75, "directness": -0.02, "retreat_near": 0.05}, {"wanders"}),
        ({"moving_fraction": 0.01, "directness": None, "retreat_near": None}, {"stands_still"}),
    ],
)
def test_each_movement_behaviour_is_its_own_check(movement: dict[str, Any], true: set[str]) -> None:
    got = {name: read({"movement": movement}) for name, read in MOVEMENT.items()}
    assert {name for name, ok in got.items() if ok} == true
    assert all(ok is False for name, ok in got.items() if name not in true)


def test_a_rise_at_the_start_of_the_wind_up_is_not_moving_while_winding_up() -> None:
    # The snake rises for the first 0.25 s of a 0.8 s wind-up: 31% of the steps move, the median step does not.
    spider = copy.deepcopy(SPIDER)
    spider["phase_moving"]["WINDUP"] = 0.0
    assert checks(SPEC, measured(spider))["moves_while_winding_up"] is True


@pytest.mark.parametrize(("want", "ok"), [(False, True), (True, False)])
def test_an_attack_with_no_active_phase_does_not_move_while_attacking(want: bool, ok: bool) -> None:
    # The spider, like the troll, fires straight from its wind-up back to MOVE: the probe never sees ACTIVE.
    spec = copy.deepcopy(SPEC)
    spec["attributes"]["moves_while_attacking"] = want
    assert "ACTIVE" not in SPIDER["phase_moving"]
    assert checks(spec, measured(copy.deepcopy(SPIDER)))["moves_while_attacking"] is ok


def test_a_missing_phase_is_unmeasured_when_it_was_never_seen_attacking() -> None:
    spider = copy.deepcopy(SPIDER)
    spider["cycle"].update(attacks=0, damage=[], shot_damage=[], shot_kinds=[])
    spec = copy.deepcopy(SPEC)
    spec["attributes"] = {"moves_while_attacking": False}
    spec["norms"] = []
    assert checks(spec, measured(spider))["moves_while_attacking"] is None


@pytest.mark.parametrize(
    ("offsets", "kind", "gaps"),
    [
        ([0.0], "aimed", []),
        ([0.0, 0.5, 0.0], "aimed", [0.0, 0.5]),
        ([-20.0, -10.0, 0.0, 10.0, 20.0], "fan", [10.0] * 4),
        ([-7.5, 7.5], "fan", [15.0]),
        ([-180.0, -90.0, 0.0, 90.0], "ring", [90.0] * 3),
        ([0.0, 10.0, 20.0], "uneven", [10.0, 10.0]),  # a fan off to one side of the hero
    ],
)
def test_spread_reads_the_angle_of_each_shot_of_the_first_attack(offsets: list[float], kind: str, gaps: list) -> None:
    assert spread({"cycle": {"volley_offsets_deg": offsets}}) == (kind, gaps)


def test_a_spread_in_degrees_is_the_angle_between_neighbouring_shots() -> None:
    spider = copy.deepcopy(SPIDER)
    spider["cycle"]["volley_offsets_deg"] = [-20.0, 0.0, 20.0]
    spec = copy.deepcopy(SPEC)
    spec["attributes"]["spread"] = 20
    result = checks(spec, measured(spider))
    assert result["spread"] is True
    assert result["its shots are aimed at the hero"] is True
    spec["attributes"]["spread"] = 40
    assert checks(spec, measured(spider))["spread"] is False


def test_any_change_to_hero_room_or_spawns_fails_the_task() -> None:
    base = {"hero.hp": 6, "hero.speed": 180.0, "spawns.shipped": [{"troll": 3, "wolf": 3}]}
    moved = {**base, "spawns.shipped": [{"troll": 3, "wolf": 2}]}
    assert [c.name for c in collateral(moved, base, set())] == ["unchanged: spawns.shipped"]
    assert get_area("new_monsters").collateral_gates
    task = Task("t", "hard", "eval", "p", (Change("new_monsters", "new_monster", "handwritten", SPEC),))
    assert task.areas == ["monsters", "new_monsters", "weapons"]


def test_verify_base_rejects_a_game_that_already_has_a_new_monster() -> None:
    base = {
        "new": {"kinds": []},
        "spawns.shipped": [{"troll": 3, "wolf": 3}],
        "hero.hp": 6,
        "hero.speed": 180.0,
        "hero.hurtbox": [-6.0, -21.0, 6.0, -2.0],
    }
    verify_base(base)
    with pytest.raises(ValueError):
        verify_base({**base, "new": {"kinds": ["bat"]}})


def test_a_monster_that_attacks_with_no_wind_up_reads_as_a_fast_wind_up():
    """A monster that "slashes with no wind-up at all" has the fastest wind-up: 0 s, in the fast band, not the medium."""
    no_windup = {"cycle": {"attacks": 3, "damage": [2], "phase_ticks": {"ACTIVE": [3, 3]}}}
    lo, hi = BANDS["melee_windup"]["fast"]
    assert windup_s(no_windup) == [0.0] and lo <= 0.0 <= hi
    assert not BANDS["melee_windup"]["medium"][0] <= 0.0 < BANDS["melee_windup"]["medium"][1]
    assert windup_s({"cycle": {"phase_ticks": {}}}) is None, "never seen attacking: nothing measured"


@pytest.mark.parametrize(
    ("windup_speed", "moves"),
    [(150.9, True), (0.0, False)],
    ids=["saucer-fires-on-the-move", "archer-stands-to-shoot"],
)
def test_an_attack_fired_from_the_wind_up_moves_while_attacking_only_if_the_wind_up_moves(windup_speed, moves):
    meas = {"phase_moving": {"MOVE": 168.1, "WINDUP": windup_speed}, "cycle": {"attacks": 2, "shot_kinds": ["orb"]}}
    assert phase_moves(meas, "ACTIVE") is moves
    assert phase_moves({"phase_moving": {"MOVE": 168.1}, "cycle": {"attacks": 2}}, "ACTIVE") is False


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
