"""End to end: every variant is solvable, and wrong or missing edits fail.

Each test edits a copy of the game the way an agent would, then runs the game's own test suite and
the verifier there, as the grader does.
"""

from __future__ import annotations

import json
import os
import random
from dataclasses import replace
from pathlib import Path

import pytest

from dungeon.config import DEFAULT_CONFIG
from tasks.families import VARIANTS
from tasks.families.base import Variant, with_attack, with_monster
from tasks.generate import build_task, reference_config
from tasks.probes import fingerprint
from tasks.spec import TaskSpec
from tasks.tests.solutions import (
    copy_game,
    run_game_tests,
    run_verifier,
    solve_burst,
    solve_spread,
    write_config,
)

BASELINE = fingerprint(DEFAULT_CONFIG)
CONFIG_VARIANTS = sorted(k for k, v in VARIANTS.items() if not v.needs_code)


def _task(key: str, seed: int = 0) -> TaskSpec:
    rng = random.Random(seed)
    for _ in range(50):
        task = build_task([VARIANTS[key]], rng, BASELINE)
        if task is not None:
            return task
    raise AssertionError(f"{key} made no task")


def _params(task: TaskSpec) -> dict:
    return task.changes[0]["params"]


def _verdict(game: Path, task: TaskSpec) -> dict:
    result = run_verifier(game, task.to_json())
    return json.loads(result.stdout)


def _assert_solved(game: Path, task: TaskSpec) -> None:
    tests = run_game_tests(game, task.deselect)
    assert tests.returncode == 0, (
        f"game tests fail on the reference solution:\n{tests.stdout[-3000:]}"
    )
    verdict = _verdict(game, task)
    assert verdict["status"] == "passed", verdict


@pytest.mark.parametrize("key", CONFIG_VARIANTS)
def test_config_variant_is_solvable(key: str, tmp_path: Path) -> None:
    task = _task(key)
    game = copy_game(tmp_path)
    write_config(game, reference_config([(VARIANTS[key], _params(task))]))
    _assert_solved(game, task)


@pytest.mark.parametrize(("count", "angle"), [(3, 30.0), (5, 20.0)])
def test_spread_is_solvable(count: int, angle: float, tmp_path: Path) -> None:
    task = _task("projectiles.spread")
    task = replace(task, expected={**task.expected, **_spread_expected(count, angle)})
    game = copy_game(tmp_path)
    solve_spread(game, count, angle)
    _assert_solved(game, task)


def _spread_expected(count: int, angle: float) -> dict:
    return VARIANTS["projectiles.spread"].overrides(
        DEFAULT_CONFIG, {"count": count, "angle": angle}
    )


@pytest.mark.parametrize(("count", "interval"), [(2, 0.25), (4, 0.1)])
def test_burst_is_solvable(count: int, interval: float, tmp_path: Path) -> None:
    variant = VARIANTS["projectiles.burst"]
    task = _task("projectiles.burst")
    expected = {
        **task.expected,
        **variant.overrides(DEFAULT_CONFIG, {"count": count, "interval": interval}),
    }
    task = replace(task, expected=expected)
    game = copy_game(tmp_path)
    solve_burst(game, count, interval)
    _assert_solved(game, task)


def test_untouched_game_fails(tmp_path: Path) -> None:
    game = copy_game(tmp_path)
    assert _verdict(game, _task("damage.wolf_bite"))["status"] == "failed"


def test_change_to_the_wrong_monster_fails(tmp_path: Path) -> None:
    task = _task("damage.wolf_bite")
    game = copy_game(tmp_path)
    write_config(game, with_attack(DEFAULT_CONFIG, "troll", arrow_damage=_params(task)["damage"]))
    verdict = _verdict(game, task)
    assert verdict["status"] == "failed"
    assert {m["key"] for m in verdict["mismatches"]} == {"wolf.bite_damage", "troll.arrow_damage"}


def test_hurtbox_resized_about_its_centre_fails(tmp_path: Path) -> None:
    """The request keeps the box's bottom at the feet; growing it about its old centre is wrong."""
    params = {"kind": "troll", "width": 18, "height": 30}
    task = build_task([_fixed("hitbox.hurtbox", params)], random.Random(0), BASELINE)
    assert task is not None
    old = DEFAULT_CONFIG.monster("troll").hurt
    game = copy_game(tmp_path)
    write_config(
        game, with_monster(DEFAULT_CONFIG, "troll", hurt=type(old)(18, 30, old.ox, old.oy))
    )
    assert _verdict(game, task)["status"] == "failed"


def test_spread_with_the_wrong_angle_fails(tmp_path: Path) -> None:
    task = _task("projectiles.spread")
    task = replace(task, expected={**task.expected, **_spread_expected(3, 30.0)})
    game = copy_game(tmp_path)
    solve_spread(game, 3, 40.0)
    verdict = _verdict(game, task)
    assert verdict["status"] == "failed"
    assert [m["key"] for m in verdict["mismatches"]] == ["troll.volley_offsets_deg"]


def test_broken_game_is_an_error(tmp_path: Path) -> None:
    game = copy_game(tmp_path)
    with open(game / "src/dungeon/config.py", "a", encoding="utf-8") as out:
        out.write("\nraise RuntimeError('broken')\n")
    assert _verdict(game, _task("damage.wolf_bite"))["status"] == "error"


def _fixed(key: str, params: dict) -> Variant:
    """``key``'s variant with its sampler pinned to ``params``."""
    return replace(VARIANTS[key], sample=lambda _rng: dict(params))


def _every_config_case() -> list[tuple[str, dict]]:
    cases = []
    for key in CONFIG_VARIANTS:
        seen: set[str] = set()
        rng = random.Random(0)
        for _ in range(200):
            params = VARIANTS[key].sample(rng)
            text = json.dumps(params, sort_keys=True)
            if text not in seen:
                seen.add(text)
                cases.append((key, params))
    return cases


@pytest.mark.skipif(
    not os.environ.get("TASKS_FULL_SWEEP"), reason="set TASKS_FULL_SWEEP=1: about 5 minutes"
)
@pytest.mark.parametrize(
    ("key", "params"), _every_config_case() if os.environ.get("TASKS_FULL_SWEEP") else []
)
def test_every_config_parameter_is_solvable(key: str, params: dict, tmp_path: Path) -> None:
    """Every parameter set a config variant can sample: the game's tests (less the variant's
    invalidated ones) pass on its reference solution, and so does the verifier."""
    task = build_task([_fixed(key, params)], random.Random(0), BASELINE)
    assert task is not None, f"{key} {params}: the original game would pass"
    game = copy_game(tmp_path)
    write_config(game, reference_config([(VARIANTS[key], params)]))
    _assert_solved(game, task)
