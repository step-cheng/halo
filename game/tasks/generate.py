"""Sample templated tasks and write them as JSONL rows ``{"id", "prompt", "task"}``, ``task`` being
the spec's JSON.

Run from game/ on the original game (the expected fingerprints are measured on it):

    PYTHONPATH=src:. python -m tasks.generate --count 200 --out tasks.jsonl
    PYTHONPATH=src:. python -m tasks.generate --only damage,hitbox.hurtbox --changes 2 --count 20
    --out -

A sampled task is dropped when the original game would already pass it, so every task asks for a
visible change.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import sys
from collections.abc import Sequence
from typing import Any

from dungeon.config import DEFAULT_CONFIG, GameConfig
from tasks.families import VARIANTS
from tasks.families.base import Params, Variant
from tasks.probes import compare, expectation, fingerprint
from tasks.spec import TaskSpec

KEEP_THE_REST = "Everything else in the game should stay as it is."
MAX_ATTEMPTS_PER_TASK = 50


def reference_config(changes: Sequence[tuple[Variant, Params]]) -> GameConfig:
    """The shipped config with the config part of every change applied."""
    cfg = DEFAULT_CONFIG
    for variant, params in changes:
        cfg = variant.apply(cfg, params)
    return cfg


def expected_fingerprint(changes: Sequence[tuple[Variant, Params]]) -> dict[str, Any]:
    cfg = reference_config(changes)
    expected = expectation(cfg)
    for variant, params in changes:
        expected.update(variant.overrides(cfg, params))
    return expected


def compose_prompt(sentences: Sequence[str]) -> str:
    if len(sentences) == 1:
        return f"{sentences[0]}\n\n{KEEP_THE_REST}"
    bullets = "\n".join(f"- {s}" for s in sentences)
    return f"Make these changes to the game:\n\n{bullets}\n\n{KEEP_THE_REST}"


def build_task(
    variants: Sequence[Variant], rng: random.Random, baseline: dict[str, Any]
) -> TaskSpec | None:
    """A task asking for one change per variant, or None if two changes touch the same thing or the
    original game (``baseline``, its fingerprint) would already pass."""
    changes = [(v, v.sample(rng)) for v in variants]
    targets = [v.target(p) for v, p in changes]
    if len(set(targets)) != len(targets):
        return None
    expected = expected_fingerprint(changes)
    if not compare(expected, baseline):
        return None
    prompt = compose_prompt([v.describe(p, rng) for v, p in changes])
    change_rows = [{"variant": v.key, "params": p} for v, p in changes]
    digest = hashlib.sha1(json.dumps([prompt, change_rows], sort_keys=True).encode()).hexdigest()[
        :8
    ]
    task_id = "+".join(v.key for v in variants) + f"-{digest}"
    deselect = sorted({test for v, _ in changes for test in v.invalidates})
    return TaskSpec(
        id=task_id, prompt=prompt, changes=change_rows, expected=expected, deselect=deselect
    )


def select_variants(only: str | None) -> list[Variant]:
    """Variants named by ``only``: comma-separated ``family`` or ``family.name`` entries; every "
    "variant if None."""
    if not only:
        return list(VARIANTS.values())
    chosen: list[Variant] = []
    for name in only.split(","):
        matched = [v for key, v in VARIANTS.items() if key == name or v.family == name]
        if not matched:
            raise SystemExit(f"--only {name!r} matches no variant; known: {', '.join(VARIANTS)}")
        chosen += [v for v in matched if v not in chosen]
    return chosen


def _pick(pool: Sequence[Variant], changes: int, rng: random.Random) -> list[Variant]:
    """``changes`` distinct variants, each family equally likely whatever its number of variants."""
    families = sorted({v.family for v in pool})
    chosen = (
        rng.sample(families, changes)
        if changes <= len(families)
        else rng.choices(families, k=changes)
    )
    picked: list[Variant] = []
    for family in chosen:
        options = [v for v in pool if v.family == family and v not in picked]
        picked.append(rng.choice(options or [v for v in pool if v not in picked]))
    return picked


def generate(count: int, changes: int, pool: Sequence[Variant], seed: int) -> list[TaskSpec]:
    rng = random.Random(seed)
    baseline = fingerprint(DEFAULT_CONFIG)
    tasks: dict[str, TaskSpec] = {}
    attempts = 0
    while len(tasks) < count:
        attempts += 1
        if attempts > MAX_ATTEMPTS_PER_TASK * count:
            raise SystemExit(
                f"made only {len(tasks)} distinct tasks of {count}: widen --only or lower --count"
            )
        task = build_task(_pick(pool, changes, rng), rng, baseline)
        if task is not None:
            tasks.setdefault(task.id, task)
    return list(tasks.values())


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--count", type=int, default=50, help="tasks to write")
    parser.add_argument("--changes", type=int, default=1, help="changes asked for in each task")
    parser.add_argument("--only", help="comma-separated families or family.variant names")
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--out", default="-", help="JSONL path, or - for stdout")
    args = parser.parse_args(argv)

    pool = select_variants(args.only)
    if args.changes > len(pool):
        raise SystemExit(
            f"--changes {args.changes} needs at least that many variants; --only leaves {len(pool)}"
        )
    tasks = generate(args.count, args.changes, pool, args.seed)
    lines = [json.dumps({"id": t.id, "prompt": t.prompt, "task": t.to_json()}) for t in tasks]
    text = "\n".join(lines) + "\n"
    if args.out == "-":
        sys.stdout.write(text)
    else:
        with open(args.out, "w", encoding="utf-8") as out:
            out.write(text)
        print(f"wrote {len(tasks)} tasks to {args.out}", file=sys.stderr)


if __name__ == "__main__":
    main()
