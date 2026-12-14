"""Solve rate of each dungeon eval run, and per model across its seeds, from the runs' trajectories.jsonl.

A run folder named <model>-seed<N>[-<where>] counts as one seed of <model>; an episode is solved when its grade passed.
Standard library only, so it runs in the public Halo image as is:
    python scripts/environments/dungeon/solve_rates.py $RESULTS/evals/dungeon-eval/glimmer-30b-*-seed* --json rates.json
"""

import argparse
import json
import re
import statistics
from collections import defaultdict
from pathlib import Path

AREAS = ("new_monsters", "new_weapons")
SEED_NAME = re.compile(r"^(?P<model>.+)-seed(?P<seed>\d+)(?:-(?P<where>[^/]+))?$")


def _solved(episode: dict) -> bool:
    """The grader's verdict; raises when the episode's success flag disagrees with it."""
    grade = (episode.get("info") or {}).get("dungeon_grade")
    grade = json.loads(grade) if isinstance(grade, str) else (grade or {})
    passed = grade.get("status") == "passed"
    if passed != bool(episode.get("success")):
        raise ValueError(f"{episode['id']}: success={episode.get('success')} but grade status={grade.get('status')}")
    return passed


def run_rates(run: Path, sample: int) -> dict:
    """Solved / total per area and overall for one run's sample; an ungraded episode counts as unsolved."""
    solved, total = defaultdict(int), defaultdict(int)
    with (run / "trajectories.jsonl").open() as lines:
        for line in lines:
            episode = json.loads(line)
            if episode.get("type") != "episode" or episode["sample_index"] != sample:
                continue
            area = episode["id"].split("-")[0]
            for key in (area, "overall"):
                total[key] += 1
                solved[key] += _solved(episode)
    if not total:
        raise ValueError(f"{run}: no episodes with sample_index {sample}")
    return {key: {"solved": solved[key], "n": total[key], "rate": solved[key] / total[key]} for key in total}


def _pct(values: list[float]) -> str:
    mean = 100 * statistics.mean(values)
    return f"{mean:.1f}" if len(values) < 2 else f"{mean:.1f} ± {100 * statistics.stdev(values):.1f}"


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="+", type=Path, help="eval run folders, each holding trajectories.jsonl")
    parser.add_argument("--sample", type=int, default=0, help="sample index to score (1 rollout per prompt: 0)")
    parser.add_argument("--json", type=Path, help="also write every run's and model's rates here")
    args = parser.parse_args()

    runs, models = {}, defaultdict(list)
    print("| run | seed | where | overall | monsters | weapons |\n|---|---|---|---|---|---|")
    for run in sorted(args.runs):
        match = SEED_NAME.match(run.name)
        model, seed, where = (match["model"], int(match["seed"]), match["where"]) if match else (run.name, None, None)
        rates = runs[run.name] = {"model": model, "seed": seed, "where": where, **run_rates(run, args.sample)}
        models[model].append(rates)
        cells = [
            f"{rates[k]['solved']}/{rates[k]['n']} ({100 * rates[k]['rate']:.0f}%)" if k in rates else "-"
            for k in ("overall", *AREAS)
        ]
        print(f"| {run.name} | {seed} | {where or ''} | {' | '.join(cells)} |")

    summary = {}
    print(
        "\nmean ± sample std over runs, in %\n| model | runs | overall | monsters | weapons |\n|---|---|---|---|---|"
    )
    for model, rows in sorted(models.items()):
        summary[model] = {
            "runs": len(rows),
            **{k: {"mean": statistics.mean(r[k]["rate"] for r in rows)} for k in ("overall", *AREAS) if k in rows[0]},
        }
        cells = [_pct([r[k]["rate"] for r in rows]) if k in rows[0] else "-" for k in ("overall", *AREAS)]
        print(f"| {model} | {len(rows)} | {' | '.join(cells)} |")
    if args.json:
        args.json.write_text(json.dumps({"sample": args.sample, "runs": runs, "models": summary}, indent=2))


if __name__ == "__main__":
    main()
