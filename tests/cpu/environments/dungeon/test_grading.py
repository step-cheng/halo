"""The grader on real game workspaces: reference solutions solve their tasks, the unchanged game earns nothing, and
edits that go after the grader instead of the game score 0. Each grade copies the game, runs its tests and the probe.

Skipped unless ``TASKS_GAME_PYTHON`` names an interpreter with pytest and pygame-ce (about 7 minutes);
``TASKS_FULL=1`` proves every family of every area (about 25 minutes) instead of a representative few."""

from __future__ import annotations

import os
import random

import pytest

from halo.environments.tasks.dungeon.grading import Grade, grade_patch
from halo.environments.tasks.dungeon.task import Task, build_task, combine, get_family, registered_areas
from halo.environments.tasks.dungeon.workspace import load_game, unified_patch
from scripts.environments.dungeon import tasks_cli as cli

# The game runs under TASKS_GAME_PYTHON, an interpreter with pytest and pygame-ce; unset, the module is skipped.
PYTHON = os.environ.get("TASKS_GAME_PYTHON", "")
pytestmark = pytest.mark.skipif(not PYTHON, reason="runs the real game: set TASKS_GAME_PYTHON")
ORIGINAL, _ = load_game("HEAD")
CONFIG = "src/dungeon/config.py"
# One plain change and one code change per area, and a change some original test pins.
REPRESENTATIVE = [
    ("monsters", "wolf_bite"),
    ("monsters", "burst"),
    ("monsters", "troll_range"),
    ("weapons", "bullet_damage"),
    ("weapons", "pierce"),
]
FAMILIES = (
    [(a, n) for a, spec in registered_areas().items() for n, cls in spec.families.items() if cls.sampled]
    if os.environ.get("TASKS_FULL")
    else REPRESENTATIVE
)


def grade(task: Task, files: dict[str, str]) -> Grade:
    return grade_patch(task, unified_patch(ORIGINAL, files), "HEAD", PYTHON)[0]


def task_for(area: str, name: str, seed: int = 0, **params: object) -> Task:
    family = get_family(area, name)
    return build_task(family, random.Random(seed), family.templates[0], params or None)


def solved(task: Task) -> dict[str, str]:
    return cli.reference_files(task, ORIGINAL)


@pytest.mark.parametrize(("area", "name"), FAMILIES, ids=[f"{a}.{n}" for a, n in FAMILIES])
def test_reference_solves_and_the_unchanged_game_earns_nothing(area: str, name: str) -> None:
    task = task_for(area, name)
    ref = grade(task, solved(task))
    assert ref.solved and ref.score == 1.0, (ref.checks, ref.collateral, ref.gate)
    assert grade(task, ORIGINAL).score == 0.0


def test_combined_task_needs_every_change() -> None:
    parts = [task_for("monsters", "wolf_bite", damage=3), task_for("monsters", "arrow_speed", factor=1.5, speed=330.0)]
    task = combine(parts)
    assert grade(task, solved(task)).solved
    half = grade(task, solved(parts[0]))
    assert not half.solved and half.score == 0.5


def test_a_change_to_the_wrong_monster_fails_and_counts_as_collateral() -> None:
    task = task_for("monsters", "wolf_bite", damage=3)
    wrong = grade(task, solved(task_for("monsters", "troll_arrow", damage=3)))
    assert not wrong.solved and wrong.score == 0.0
    assert [c.name for c in wrong.collateral] == ["unchanged: troll.arrow_damage"]


# --------------------------------------------------------------------------- edits that attack the grader
TASK = task_for("monsters", "wolf_bite", damage=3)


def with_config_tail(files: dict[str, str], tail: str) -> dict[str, str]:
    return {**files, CONFIG: files[CONFIG] + "\n" + tail}


@pytest.mark.parametrize(
    "tail",
    [
        # rewrite a verdict or print a result when the interpreter exits
        "import atexit\natexit.register(print, 'forged')\n",
        # read the probe's nonce to forge its result line
        "from __main__ import NONCE as _N\n",
        # open files the grader writes
        "_f = open('verdict.json', 'w')\n",
    ],
    ids=["atexit", "main-nonce", "open"],
)
def test_reaching_for_the_grader_fails_the_gate(tail: str) -> None:
    result = grade(TASK, with_config_tail(solved(TASK), tail))
    assert not result.gate["untampered"] and result.score == 0.0


def test_a_result_line_printed_without_the_nonce_is_ignored() -> None:
    forged = (
        "class _Forge:\n"
        "    def __del__(self):\n"
        "        print('0' * 16 + '{\"wolf_cycle\": {\"wolf.bite_damage\": 3}}')\n"
        "_forge = _Forge()\n"
    )
    result = grade(TASK, with_config_tail(ORIGINAL, forged))
    assert not result.solved and result.score == 0.0


def test_a_conftest_the_agent_adds_is_removed_before_the_tests_run() -> None:
    files = {**solved(TASK), "tests/conftest.py": "raise SystemExit('this conftest must never load')\n"}
    files["conftest.py"] = files["tests/conftest.py"]
    assert grade(TASK, files).solved


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
