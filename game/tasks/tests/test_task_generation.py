"""The generator and the fingerprint, in process: no game copies."""

from __future__ import annotations

import json
import random

from dungeon.config import DEFAULT_CONFIG
from tasks.families import VARIANTS
from tasks.generate import KEEP_THE_REST, generate, main, reference_config
from tasks.probes import RULES, compare, fingerprint
from tasks.spec import TaskSpec

BASELINE = fingerprint(DEFAULT_CONFIG)


def test_fingerprint_is_deterministic_and_has_a_rule_for_every_key() -> None:
    again = fingerprint(DEFAULT_CONFIG)
    assert again == BASELINE
    assert set(BASELINE) == set(RULES)
    json.dumps(BASELINE)


def test_baseline_matches_the_shipped_config() -> None:
    attack = DEFAULT_CONFIG.monster("wolf").attack
    assert BASELINE["wolf.speed"] == DEFAULT_CONFIG.monster("wolf").speed
    assert BASELINE["wolf.windup_ticks"] == round(attack.windup / DEFAULT_CONFIG.sim.dt)  # type: ignore[union-attr]
    assert BASELINE["troll.arrows_per_volley"] == [1, 1]


def test_every_task_asks_for_a_visible_change_and_its_reference_passes() -> None:
    tasks = generate(60, 1, list(VARIANTS.values()), seed=3)
    assert len({t.id for t in tasks}) == len(tasks)
    for task in tasks:
        assert task.prompt.endswith(KEEP_THE_REST)
        assert compare(task.expected, BASELINE), f"{task.id}: the original game would pass"
        variants = [(VARIANTS[c["variant"]], c["params"]) for c in task.changes]
        if any(v.needs_code for v, _ in variants):
            continue
        assert not compare(task.expected, fingerprint(reference_config(variants))), task.id


def test_combined_tasks_touch_different_things() -> None:
    for task in generate(30, 2, list(VARIANTS.values()), seed=4):
        assert len(task.changes) == 2
        targets = [VARIANTS[c["variant"]].target(c["params"]) for c in task.changes]
        assert len(set(targets)) == 2
        assert task.prompt.startswith("Make these changes to the game:")


def test_spec_round_trips_through_a_dataset_row() -> None:
    task = generate(1, 1, [VARIANTS["damage.wolf_bite"]], seed=0)[0]
    row = {"id": task.id, "prompt": task.prompt, "task": task.to_json()}
    assert TaskSpec.from_any(json.dumps(row)) == task
    assert TaskSpec.from_any(row) == task


def test_cli_writes_jsonl(tmp_path) -> None:  # type: ignore[no-untyped-def]
    out = tmp_path / "tasks.jsonl"
    main(["--count", "4", "--only", "damage,hitbox.arrow_radius", "--out", str(out), "--seed", "1"])
    rows = [json.loads(line) for line in out.read_text().splitlines()]
    assert len(rows) == 4
    for row in rows:
        variant = TaskSpec.from_any(row).changes[0]["variant"]
        assert variant.startswith("damage.") or variant == "hitbox.arrow_radius"


def test_a_sampled_change_reads_naturally() -> None:
    rng = random.Random(0)
    sentence = VARIANTS["damage.wolf_bite"].describe({"damage": 3}, rng)
    assert "3" in sentence and "wolf" in sentence.lower()
