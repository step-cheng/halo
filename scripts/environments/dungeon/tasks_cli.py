"""Command line for the task families, run from the repo root as ``python -m scripts.environments.dungeon.tasks_cli``.

  generate   sample tasks from every family into a JSONL file (train and eval rows, by family and wording);
             ``--changes N`` asks for N changes of one area at once
  grade      grade a patch (e.g. a run's patch.diff) against one task
  reference  build each family's reference solution, prove it solves its task and the unchanged game does not,
             and save one playable game per family (``python game/tools/sandbox.py try <dir>/<family>``)

``--python`` is the interpreter that runs the game (it needs pytest, and pygame for the visual checks).
"""

from __future__ import annotations

import argparse
import collections
import json
import random
import sys
from pathlib import Path
from typing import Any

from halo.environments.tasks.dungeon import areas  # noqa: F401 - registers the families
from halo.environments.tasks.dungeon.grading import grade_patch, local_base
from halo.environments.tasks.dungeon.task import Files, Task, build_task, combine, get_family, registered_areas
from halo.environments.tasks.dungeon.workspace import load_game, unified_patch


def families(area: str | None, name: str | None) -> list[tuple[str, str]]:
    """The sampled families (hand-written ones have nothing to generate or prove), optionally of one area or name."""
    out = [
        (a, f)
        for a, spec in registered_areas().items()
        for f, cls in spec.families.items()
        if cls.sampled and area in (None, a)
    ]
    return [(a, f) for a, f in out if name in (None, f)]


def reference_files(task: Task, original: Files) -> Files:
    """The game after every change's reference solution, applied in order."""
    files = dict(original)
    for c in task.changes:
        files = get_family(c.area, c.family).reference(c.params, files)
    return files


def compatible(parts: list[Task], original: Files) -> bool:
    """Whether ``parts`` can be asked at once: changes of one area that each alter some measurement and no
    measurement in common, and whose reference solutions apply one after another. (A change that alters no measured
    key, such as adding a second gun, has nothing to show a clash with, so it is asked alone.)"""
    changes = [c for t in parts for c in t.changes]
    if len({c.area for c in changes}) != 1 or len({c.family for c in changes}) != len(changes):
        return False
    touched = [get_family(c.area, c.family).touches(c.params) for c in changes]
    if not all(touched) or sum(len(t) for t in touched) != len(set().union(*touched)):
        return False
    try:
        reference_files(combine(parts), original)
    except ValueError:
        return False
    return True


def sample_task(args: argparse.Namespace, rng: random.Random, pool: list[tuple[str, str]], original: Files) -> Task:
    """One task of ``args.changes`` changes from families in ``pool``, resampled until they can be asked at once."""
    for _ in range(200):
        first = rng.choice(pool)
        same_area = [f for f in pool if f[0] == first[0]]
        picks = [first, *rng.sample(same_area, min(args.changes, len(same_area)) - 1)] if args.changes > 1 else [first]
        parts = [build_task(get_family(area, name), rng) for area, name in picks]
        if len(parts) == args.changes and (args.changes == 1 or compatible(parts, original)):
            return parts[0] if len(parts) == 1 else combine(parts)
    raise SystemExit(f"found no {args.changes} families that can be asked together in {sorted(pool)}")


def row(task: Task) -> dict[str, Any]:
    """A dataset row: the prompt the model sees, and the task the grader reads (``--context_fields task``)."""
    return {"id": task.id, "prompt": task.prompt, "split": task.split, "tier": task.tier, "task": task.to_json()}


def generate(args: argparse.Namespace) -> None:
    rng = random.Random(args.seed)
    original, _ = load_game(args.ref)
    pool = families(args.area, args.family)
    tasks: dict[str, Task] = {}
    for _ in range(args.per_family * len(pool)):
        task = sample_task(args, rng, pool, original)
        drawn = any(get_family(c.area, c.family).requires_pygame(c.params) for c in task.changes)
        if not (args.no_pygame and drawn):
            tasks.setdefault(task.id, task)
    with open(args.out, "w") as f:
        for task in tasks.values():
            f.write(json.dumps(row(task)) + "\n")
    counts = collections.Counter(("+".join(c.family for c in t.changes), t.split) for t in tasks.values())
    for (family, split), n in sorted(counts.items()):
        print(f"{family:32s} {split:5s} {n}")
    print(f"{len(tasks)} unique tasks -> {args.out}")


def find_task(path: str, task_id: str) -> Task:
    for line in Path(path).read_text().splitlines():
        data = json.loads(line)
        if data["id"] == task_id:
            return Task.from_json(data)
    raise SystemExit(f"no task {task_id!r} in {path}")


def grade(args: argparse.Namespace) -> None:
    task = find_task(args.tasks, args.id)
    result, commit = grade_patch(task, Path(args.patch).read_text(), args.ref, args.python)
    print(json.dumps({"task": task.id, "base_commit": commit, **result.to_json()}, indent=2, default=str))


def reference_patch(task: Task, ref: str) -> str:
    before, _ = load_game(ref)
    return unified_patch(before, reference_files(task, before))


def proven(ref_grade: Any, base_grade: Any) -> bool:
    """The reference solves its task, and the unchanged game earns nothing (no check passes by doing nothing)."""
    return ref_grade.solved and base_grade.score == 0.0


def summary_line(task: Task, ref_grade: Any, base_grade: Any) -> str:
    verdict = "ok " if proven(ref_grade, base_grade) else "BAD"
    failed = [c.name for c in ref_grade.checks if c.ok is not True] + [c.name for c in ref_grade.collateral]
    gate = {k: v for k, v in ref_grade.gate.items() if v is not True and v}
    extra = f"  failed: {failed}" if failed else ""
    extra += f"  gate: {gate}" if gate else ""
    return (
        f"{verdict} {'+'.join(c.family for c in task.changes):16s} {task.split:5s} ref={ref_grade.score:.2f} "
        f"base={base_grade.score:.2f} {json.dumps([c.params for c in task.changes])}{extra}"
    )


def reference_tasks(args: argparse.Namespace, original: Files) -> list[tuple[str, Task]]:
    """(name, task) pairs to prove: per family, ``args.samples`` single-change tasks (the first on its showcase
    parameters); with ``args.changes`` above 1, as many combined tasks instead."""
    pool = families(args.area, args.family)
    out = []
    for area, name in pool:
        family = get_family(area, name)
        rng = random.Random(f"{args.seed}-{area}-{name}")
        for k in range(args.samples):
            if args.changes > 1:
                task = sample_task(args, rng, [(area, name), *[f for f in pool if f != (area, name)]], original)
                out.append(("+".join(c.family for c in task.changes), task))
            else:
                out.append((name, build_task(family, rng, family.templates[0], family.showcase if k == 0 else None)))
    return out


def reference(args: argparse.Namespace) -> None:
    out = Path(args.out) if args.out else None
    original, _ = load_game(args.ref)
    for area in sorted({a for a, _ in families(args.area, args.family)}):
        local_base(area, original, args.python)  # raises if the base game drifted from what the prompts quote
    bad = 0
    saved: set[str] = set()
    for name, task in reference_tasks(args, original):
        patch = reference_patch(task, args.ref)
        ref_grade, commit = grade_patch(task, patch, args.ref, args.python)
        base_grade, _ = grade_patch(task, "", args.ref, args.python)
        print(summary_line(task, ref_grade, base_grade), flush=True)
        bad += not proven(ref_grade, base_grade)
        if out is not None and name not in saved:
            saved.add(name)
            game = out / name
            game.mkdir(parents=True, exist_ok=True)
            (game / "patch.diff").write_text(patch)
            result = {
                "base_commit": commit,
                "task": task.to_json(),
                "grade": ref_grade.to_json(),
                "unchanged_game_grade": base_grade.to_json(),
            }
            (game / "result.json").write_text(json.dumps(result, indent=2, default=str) + "\n")
    if bad:
        raise SystemExit(f"{bad} reference solution(s) failed their task, or the unchanged game scored above 0")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("generate", "grade", "reference"):
        p = sub.add_parser(name)
        p.add_argument("--area")
        p.add_argument("--family")
        p.add_argument("--ref", default="HEAD", help="the commit whose game/ the tasks start from")
        p.add_argument("--python", default=sys.executable)
        p.add_argument("--seed", type=int, default=0)
        p.add_argument("--changes", type=int, default=1, help="changes asked at once (of one area)")
    sub.choices["generate"].add_argument("--per-family", type=int, default=50)
    sub.choices["generate"].add_argument("--out", required=True)
    sub.choices["generate"].add_argument(
        "--no-pygame", action="store_true", help="leave out tasks that check what the game draws"
    )
    sub.choices["grade"].add_argument("--tasks", required=True, help="a JSONL file from generate")
    sub.choices["grade"].add_argument("--id", required=True)
    sub.choices["grade"].add_argument("--patch", required=True)
    sub.choices["reference"].add_argument("--samples", type=int, default=1)
    sub.choices["reference"].add_argument("--out", help="save the first sample of each family here as a game")
    args = parser.parse_args(argv)
    {"generate": generate, "grade": grade, "reference": reference}[args.command](args)


if __name__ == "__main__":
    main()
