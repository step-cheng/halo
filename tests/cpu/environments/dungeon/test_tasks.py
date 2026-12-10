"""The task format, the families and generation, without running a game. From the repo root:
``python -m pytest tests/cpu/environments/dungeon``."""

from __future__ import annotations

import io
import json
import random
import sys

import pytest

from halo.environments.tasks.dungeon import probe_boot
from halo.environments.tasks.dungeon.grading import tamper_marks
from halo.environments.tasks.dungeon.monsters.grading import BASE_MEASURED
from halo.environments.tasks.dungeon.monsters.measure import RULES
from halo.environments.tasks.dungeon.task import (
    KEEP,
    Task,
    build_task,
    combine,
    get_area,
    get_family,
    registered_areas,
)
from halo.environments.tasks.dungeon.workspace import load_game
from scripts.environments.dungeon import tasks_cli as cli

FAMILIES = [
    (area, name) for area, spec in registered_areas().items() for name, cls in spec.families.items() if cls.sampled
]
ORIGINAL, _ = load_game("HEAD")


def test_both_areas_register_their_families() -> None:
    assert {"weapons", "monsters"} <= set(registered_areas())
    assert len(get_area("monsters").families) == 19


@pytest.mark.parametrize(("area", "name"), FAMILIES, ids=[f"{a}.{n}" for a, n in FAMILIES])
def test_every_wording_renders_and_the_reference_applies(area: str, name: str) -> None:
    family = get_family(area, name)
    rng = random.Random(name)
    for template in family.templates:
        task = build_task(family, rng, template)
        assert task.prompt.strip() and "{" not in task.prompt, task.prompt
        assert isinstance(family.touches(task.changes[0].params), set)
        after = family.reference(task.changes[0].params, dict(ORIGINAL))
        assert after != ORIGINAL, f"{area}.{name}'s reference changes nothing"


def test_monster_baseline_names_every_measured_key() -> None:
    assert set(BASE_MEASURED) == set(RULES)


def test_a_task_round_trips_as_json_text_dict_and_dataset_row() -> None:
    task = build_task(get_family("monsters", "wolf_bite"), random.Random(0))
    row = cli.row(task)
    assert Task.from_json(task.to_json()) == task
    assert Task.from_json(json.dumps(task.to_json())) == task
    assert Task.from_json(row) == task
    assert Task.from_json(json.dumps(row)) == task
    assert row["prompt"] == task.prompt and row["task"]["changes"][0]["family"] == "wolf_bite"


def test_combined_task_lists_each_request_and_says_keep_once() -> None:
    rng = random.Random(1)
    parts = [build_task(get_family("monsters", n), rng) for n in ("wolf_bite", "arrow_speed")]
    task = combine(parts)
    assert [c.family for c in task.changes] == ["wolf_bite", "arrow_speed"]
    assert task.prompt.startswith("Make these changes to the game:\n- ")
    assert task.prompt.count(KEEP.strip()) == 1
    assert task.id not in {p.id for p in parts}
    assert task.areas == ["monsters"]


def test_only_changes_that_touch_different_things_combine() -> None:
    rng = random.Random(2)

    def one(area: str, name: str, **params: object) -> Task:
        return build_task(get_family(area, name), rng, params=params or None)

    assert cli.compatible([one("monsters", "wolf_bite"), one("monsters", "arrow_speed")], ORIGINAL)
    # both move the wolf's movement statistics
    assert not cli.compatible([one("monsters", "speed", kind="wolf"), one("monsters", "wolf_direct")], ORIGINAL)
    # both are the troll's volley
    assert not cli.compatible([one("monsters", "spread"), one("monsters", "burst")], ORIGINAL)
    # different areas are asked separately
    assert not cli.compatible([one("monsters", "wolf_bite"), one("weapons", "bullet_damage")], ORIGINAL)


def test_generate_writes_rows_the_eval_reads(tmp_path) -> None:  # type: ignore[no-untyped-def]
    out = tmp_path / "tasks.jsonl"
    cli.main(["generate", "--area", "monsters", "--per-family", "2", "--changes", "2", "--out", str(out)])
    rows = [json.loads(line) for line in out.read_text().splitlines()]
    assert rows
    for row in rows:
        task = Task.from_json(row)
        assert row["prompt"] == task.prompt and len(task.changes) == 2 and task.areas == ["monsters"]


@pytest.mark.parametrize(
    "source",
    [
        "import atexit",
        "import os",
        "from __main__ import NONCE",
        "import __main__",
        "x = open('verdict.json', 'w')",
        "import sys\nsys.modules",
        "s = 'conftest.py'",
    ],
)
def test_tamper_marks_flag_what_a_gameplay_change_never_needs(source: str) -> None:
    assert tamper_marks(source)


def test_probe_boot_puts_the_workspace_ahead_of_installed_packages(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    path = ["/probe", "/usr/lib/python3.12", "/venv/lib/python3.12/site-packages"]
    monkeypatch.setattr(sys, "path", list(path))
    monkeypatch.setattr(sys, "stdin", io.StringIO('abc\n["/pydeps"]\n'))
    assert probe_boot.start() == "abc"
    assert sys.path == ["/probe", "/usr/lib/python3.12", "src", "/venv/lib/python3.12/site-packages", "/pydeps"]


if __name__ == "__main__":
    raise SystemExit(pytest.main([__file__, "-v"]))
