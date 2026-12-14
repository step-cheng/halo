"""Sprite win rate of eval runs: for each (task, seed), the sprite judges compare the sheets of every two models.

Each model gives one run per seed whose ``<id>-s0`` folders hold ``sprite.png`` and ``sprite.json`` from
``render_eval_sprites.py``. Each pair is judged by every judge in both orders (``sprite_judge.decide``), and P(X beats
Y) is X's mean probability over those calls. X takes the pair above ``--threshold``, Y below 1 - threshold, else it
is a tie. A model scores 1 per pair won and 0.5 per tie, and the top score takes the (task, seed); a two-way tie gives
1/2 each and a three-way tie 1/3 each. A (task, seed) where some model's sheet did not render is skipped. Calls are
appended to ``calls.jsonl`` in ``--out``, so a rerun only makes the calls that are missing or failed.

Run: ``set -a; source .env; set +a; python3 judge/judge_eval_sprites.py --model base=RUN0,RUN1,RUN2
--model sft=... --model rl=... --out DIR``.
"""

from __future__ import annotations

import argparse
import itertools
import json
import logging
import os
import statistics
import sys
import threading
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests
from build_rollout_pairs import SUBJECTS

# isort: split
from sprite_judge import REWARD_JUDGES, Drawing, decide, request_line  # via build_rollout_pairs

HERE = Path(__file__).resolve().parent

logger = logging.getLogger(__name__)


def _drawing(run: Path, task_id: str) -> Drawing | None:
    """The sheet of ``task_id``'s sample-0 rollout in ``run`` as the judges see it; None when it did not render."""
    episode = run / f"{task_id}-s0"
    record = json.loads((episode / "sprite.json").read_text())
    if not record["rendered"]:
        return None
    if "rows" not in record:
        raise ValueError(f"{episode}/sprite.json has no rows: rerun render_eval_sprites.py --force on {run}")
    return Drawing(record["rows"], (episode / "sprite.png").read_bytes())


def _call_key(record: dict) -> tuple:
    return record["task"], record["seed"], record["a"], record["b"], record["judge"]


def _pair_verdict(p_first: float, threshold: float) -> float:
    """The first model's points for a pair: 1 for a win, 0.5 for a tie, 0 for a loss."""
    return 1.0 if p_first > threshold else 0.0 if p_first < 1 - threshold else 0.5


def score(calls: list[dict], models: list[str], cases: list[tuple[str, int]], threshold: float) -> dict:
    """Points of each model per (task, seed) in ``cases``, from the calls that returned a probability."""
    probs = defaultdict(list)  # (task, seed, X, Y) -> X's probabilities, X before Y in ``models``
    for call in calls:
        if call["p_a"] is None:
            continue
        a, b = call["a"], call["b"]
        first, second, p_first = (a, b, call["p_a"]) if models.index(a) < models.index(b) else (b, a, 1 - call["p_a"])
        probs[(call["task"], call["seed"], first, second)].append(p_first)
    results = []
    for task, seed in cases:
        pairs, scores = {}, dict.fromkeys(models, 0.0)
        for x, y in itertools.combinations(models, 2):
            ps = probs[(task, seed, x, y)]
            if not ps:
                raise ValueError(f"{task} seed {seed}: no judge call on {x} vs {y} returned a probability")
            p = statistics.mean(ps)
            points = _pair_verdict(p, threshold)
            scores[x] += points
            scores[y] += 1 - points
            pairs[f"{x}-{y}"] = {"p": p, "calls": len(ps), "points": points}
        top = max(scores.values())
        leaders = [m for m in models if scores[m] == top]
        results.append({
            "task": task, "seed": seed, "area": task.split("-")[0], "pairs": pairs, "scores": scores,
            "points": {m: (1 / len(leaders) if m in leaders else 0.0) for m in models},
        })  # fmt: skip
    return {"cases": results}


def _summary(results: list[dict], models: list[str], skipped: list, calls: list[dict]) -> tuple[dict, str]:
    def rates(rows: list[dict]) -> dict:
        return {m: sum(r["points"][m] for r in rows) / len(rows) for m in models} if rows else {}

    groups = {"overall": results}
    for area in SUBJECTS:
        groups[area] = [r for r in results if r["area"] == area]
    for seed in sorted({r["seed"] for r in results}):
        groups[f"seed {seed}"] = [r for r in results if r["seed"] == seed]
    pairs = {}
    for x, y in itertools.combinations(models, 2):
        verdicts = [r["pairs"][f"{x}-{y}"] for r in results]
        pairs[f"{x} vs {y}"] = {
            f"{x} wins": sum(v["points"] == 1 for v in verdicts),
            "ties": sum(v["points"] == 0.5 for v in verdicts),
            f"{y} wins": sum(v["points"] == 0 for v in verdicts),
            f"mean P({x})": statistics.mean(v["p"] for v in verdicts),
        }
    summary = {
        "win_rate": {name: {"n": len(rows), **rates(rows)} for name, rows in groups.items() if rows},
        "pairs": pairs,
        "skipped": [{"task": t, "seed": s, "unrendered": u} for t, s, u in skipped],
        "calls": len(calls),
        "failed_calls": sum(c["p_a"] is None for c in calls),
        "cost": sum((c.get("usage") or {}).get("cost") or 0 for c in calls),
    }
    lines = ["| | (task, seed) | " + " | ".join(models) + " |", "|---|---|" + "---|" * len(models)]
    for name, row in summary["win_rate"].items():
        lines.append(f"| {name} | {row['n']} | " + " | ".join(f"{100 * row[m]:.1f}%" for m in models) + " |")
    lines += ["", "| pair | first wins | ties | second wins | mean P(first) |", "|---|---|---|---|---|"]
    for name, row in pairs.items():
        values = list(row.values())
        lines.append(f"| {name} | {values[0]} | {values[1]} | {values[2]} | {values[3]:.2f} |")
    lines += [
        "",
        f"skipped (task, seed) with an unrendered sheet: {len(skipped)}; judge calls: {summary['calls']}, "
        f"failed: {summary['failed_calls']}; cost ${summary['cost']:.2f}",
    ]
    return summary, "\n".join(lines) + "\n"


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument(
        "--model", action="append", required=True, help="NAME=RUN_DIR,RUN_DIR,... with one run per seed, in order"
    )
    parser.add_argument("--tasks", type=Path, default=HERE.parent / "prompts" / "eval.jsonl")
    parser.add_argument("--judges", default=",".join(REWARD_JUDGES), help="comma-separated OpenRouter model ids")
    parser.add_argument("--threshold", type=float, default=0.6, help="mean probability that wins a pair")
    parser.add_argument("--concurrency", type=int, default=16)
    parser.add_argument("--limit", type=int, default=None, help="judge only the first N tasks (a smoke test)")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if "OPENROUTER_API_KEY" not in os.environ:
        sys.exit("OPENROUTER_API_KEY is not set: run `set -a; source .env; set +a` first")

    runs = {}
    for spec in args.model:
        name, _, dirs = spec.partition("=")
        runs[name] = [Path(d) for d in dirs.split(",")]
    models, judges = list(runs), args.judges.split(",")
    seeds = {len(dirs) for dirs in runs.values()}
    if len(seeds) != 1:
        sys.exit(f"every --model needs the same number of runs (seeds); got {seeds}")
    tasks = {}
    for line in args.tasks.read_text().splitlines():
        row = json.loads(line)
        tasks[row["id"]] = {"subject": SUBJECTS[row["id"].split("-")[0]], "request": request_line(row["prompt"])}
    task_ids = list(tasks)[: args.limit]

    drawings, cases, skipped = {}, [], []
    for task, seed in itertools.product(task_ids, range(seeds.pop())):
        for model in models:
            drawings[(task, seed, model)] = _drawing(runs[model][seed], task)
        unrendered = [m for m in models if drawings[(task, seed, m)] is None]
        if unrendered:
            skipped.append((task, seed, unrendered))
        else:
            cases.append((task, seed))

    args.out.mkdir(parents=True, exist_ok=True)
    log = args.out / "calls.jsonl"
    done = {}
    if log.exists():
        for line in log.read_text().splitlines():
            record = json.loads(line)
            done[_call_key(record)] = record
    jobs = [
        (task, seed, a, b, judge)
        for task, seed in cases
        for x, y in itertools.combinations(models, 2)
        for a, b in ((x, y), (y, x))
        for judge in judges
        if (done.get((task, seed, a, b, judge)) or {}).get("p_a") is None
    ]
    logger.info(
        "%d (task, seed) to judge, %d skipped for an unrendered sheet; %d calls to make", len(cases), len(skipped),
        len(jobs),
    )  # fmt: skip

    session = requests.Session()
    session.headers["Authorization"] = f"Bearer {os.environ['OPENROUTER_API_KEY']}"
    session.mount("https://", requests.adapters.HTTPAdapter(pool_maxsize=args.concurrency))
    lock = threading.Lock()

    def judge(job: tuple) -> dict:
        task, seed, a, b, model = job
        verdict = decide(
            session, model, tasks[task]["subject"], tasks[task]["request"],
            drawings[(task, seed, a)], drawings[(task, seed, b)],
        )  # fmt: skip
        record = {"task": task, "seed": seed, "a": a, "b": b, "judge": model, "p_a": verdict["p_a"]}
        record.update(choice=verdict["choice"], usage=verdict["usage"], error=verdict["error"])
        with lock, log.open("a") as f:
            f.write(json.dumps(record) + "\n")
        return record

    with ThreadPoolExecutor(args.concurrency) as pool:
        for count, future in enumerate(as_completed([pool.submit(judge, job) for job in jobs]), 1):
            record = future.result()
            done[_call_key(record)] = record
            if count % 200 == 0:
                logger.info("%d/%d calls", count, len(jobs))

    judged = set(cases)
    calls = [record for key, record in done.items() if key[:2] in judged]
    results = score(calls, models, cases, args.threshold)["cases"]
    summary, table = _summary(results, models, skipped, calls)
    (args.out / "cases.jsonl").write_text("".join(json.dumps(r) + "\n" for r in results))
    (args.out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    (args.out / "summary.md").write_text(table)
    logger.info("\n%s", table)


if __name__ == "__main__":
    main()
