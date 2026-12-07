"""Command line for the task families, run from the repo root as ``python -m scripts.game_scripts.tasks.cli``.

  generate   sample tasks from every family into a JSONL file (train and eval rows, by family and wording)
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

from scripts.game_scripts.game_workspace import load_game, unified_patch
from scripts.game_scripts.tasks import areas  # noqa: F401 - registers the families
from scripts.game_scripts.tasks.grader import grade_patch, local_base
from scripts.game_scripts.tasks.task import AREAS, Task, build_task, get_family


def families(area: str | None, name: str | None) -> list[tuple[str, str]]:
    out = [(a, f) for a, spec in AREAS.items() for f in spec.families if (area in (None, a))]
    return [(a, f) for a, f in out if name in (None, f)]


def generate(args: argparse.Namespace) -> None:
    rng = random.Random(args.seed)
    tasks: dict[str, Task] = {}
    for area, name in families(args.area, args.family):
        family = get_family(area, name)
        for _ in range(args.per_family):
            task = build_task(family, rng)
            if not (args.no_pygame and family.requires_pygame(task.params)):
                tasks.setdefault(task.id, task)
    with open(args.out, "w") as f:
        for task in tasks.values():
            f.write(json.dumps(task.to_json()) + "\n")
    counts = collections.Counter((t.family, t.split) for t in tasks.values())
    for (family, split), n in sorted(counts.items()):
        print(f"{family:16s} {split:5s} {n}")
    print(f"{len(tasks)} unique tasks -> {args.out}")


def find_task(path: str, task_id: str) -> Task:
    for line in Path(path).read_text().splitlines():
        row = json.loads(line)
        if row["id"] == task_id:
            return Task.from_json(row)
    raise SystemExit(f"no task {task_id!r} in {path}")


def grade(args: argparse.Namespace) -> None:
    task = find_task(args.tasks, args.id)
    result, commit = grade_patch(task, Path(args.patch).read_text(), args.ref, args.python)
    print(json.dumps({"task": task.id, "base_commit": commit, **result.to_json()}, indent=2, default=str))


def reference_patch(task: Task, ref: str) -> str:
    before, _ = load_game(ref)
    after = get_family(task.area, task.family).reference(task.params, dict(before))
    return unified_patch(before, after)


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
        f"{verdict} {task.family:14s} {task.split:5s} ref={ref_grade.score:.2f} base={base_grade.score:.2f} "
        f"{json.dumps(task.params)}{extra}"
    )


def reference(args: argparse.Namespace) -> None:
    out = Path(args.out) if args.out else None
    original, _ = load_game(args.ref)
    for area in sorted({a for a, _ in families(args.area, args.family)}):
        if AREAS[area].verify_base is not None:
            AREAS[area].verify_base(local_base(area, original, args.python))
    bad = 0
    for area, name in families(args.area, args.family):
        family = get_family(area, name)
        rng = random.Random(f"{args.seed}-{area}-{name}")
        for k in range(args.samples):
            task = build_task(family, rng, family.templates[0], family.showcase if k == 0 else None)
            patch = reference_patch(task, args.ref)
            ref_grade, commit = grade_patch(task, patch, args.ref, args.python)
            base_grade, _ = grade_patch(task, "", args.ref, args.python)
            print(summary_line(task, ref_grade, base_grade), flush=True)
            bad += not proven(ref_grade, base_grade)
            if out is not None and k == 0:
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
