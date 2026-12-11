"""Each SFT prompt's Spark attempts across rollout runs, under the rule: at most two, the second only after a failure.

    python3 scripts/environments/dungeon/spark_attempts.py --rollouts $RESULTS/rollouts/spark
    python3 scripts/environments/dungeon/spark_attempts.py --rollouts $RESULTS/rollouts/spark \
        --next retry --tasks_out $RESULTS/rollouts/tasks/<run>.jsonl

A generation error (the endpoint failed) is not an attempt; a lost turn is a failed one. Writes <rollouts>/attempts.jsonl,
one row per prompt; --next writes the task rows to run next: retry (one attempt, failed) or new (no attempt yet).
"""

from __future__ import annotations

import argparse
import collections
import json
import logging
from pathlib import Path

from build_sft import TRAJECTORY_FILES, grade_of, read_run, verdict

logger = logging.getLogger(__name__)

MAX_ATTEMPTS = 2


def run_folders(rollouts: Path) -> list[Path]:
    """Every run folder under ``rollouts`` holding a trajectory file, oldest finished first; failed/ is set aside."""
    folders = []
    for folder in rollouts.iterdir():
        files = [folder / name for name in TRAJECTORY_FILES if (folder / name).exists()]
        if folder.is_dir() and folder.name != "failed" and files:
            folders.append((max(f.stat().st_mtime for f in files), folder))
    return [folder for _, folder in sorted(folders)]


def attempts_by_prompt(rollouts: Path) -> dict[str, list[dict]]:
    attempts = collections.defaultdict(list)
    for folder in run_folders(rollouts):
        for episode in read_run(folder)[1]:
            why = verdict(episode)
            if why == "generation_error":
                continue
            attempts[episode["id"]].append(
                {
                    "run": folder.name,
                    "sample_index": episode["sample_index"],
                    "score": grade_of(episode).get("score"),
                    "solved": why is None,
                    "outcome": why or "solved",
                }
            )
    return attempts


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--rollouts", type=Path, required=True, help="the folder holding the Spark run folders")
    parser.add_argument("--prompts", type=Path, default=Path("prompts/sft_spark_prompts.jsonl"))
    parser.add_argument("--next", choices=("retry", "new"))
    parser.add_argument("--tasks_out", type=Path)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if bool(args.next) != bool(args.tasks_out):
        raise SystemExit("--next and --tasks_out go together")
    prompts = [json.loads(line) for line in args.prompts.open()]
    attempts = attempts_by_prompt(args.rollouts)
    unknown = sorted(set(attempts) - {p["id"] for p in prompts})
    if unknown:
        raise SystemExit(f"attempts on prompts not in {args.prompts}: {unknown}")
    table, counts = [], collections.Counter()
    for prompt in prompts:
        tries = attempts.get(prompt["id"], [])
        solved_at = next((i for i, t in enumerate(tries) if t["solved"]), None)
        if len(tries) > MAX_ATTEMPTS or (solved_at is not None and solved_at != len(tries) - 1):
            raise SystemExit(f"{prompt['id']} breaks the two-attempt rule: {tries}")
        area = prompt["id"].split("-")[0]
        state = "solved" if solved_at is not None else ("untried" if not tries else f"failed x{len(tries)}")
        counts[area, state] += 1
        table.append({"id": prompt["id"], "area": area, "state": state, "attempts": tries})
    (args.rollouts / "attempts.jsonl").write_text("".join(json.dumps(row) + "\n" for row in table))
    for area in sorted({a for a, _ in counts}):
        logger.info(f"{area}: " + "  ".join(f"{s} {n}" for (a, s), n in sorted(counts.items()) if a == area))
    if args.next:
        want = "failed x1" if args.next == "retry" else "untried"
        rows = [p for p, row in zip(prompts, table, strict=True) if row["state"] == want]
        args.tasks_out.parent.mkdir(parents=True, exist_ok=True)
        args.tasks_out.write_text("".join(json.dumps(p) + "\n" for p in rows))
        logger.info(f"wrote {len(rows)} {args.next} task rows to {args.tasks_out}")


if __name__ == "__main__":
    main()
