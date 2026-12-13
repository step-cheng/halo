"""Dungeon eval runs side by side, on one sample of each task, by area: the easy check (the grader's smoke run of the
patched game raised nothing, and the new monster's or weapon's sprite sheet renders: ``sprite.json`` from
``judge/render_eval_sprites.py``), the solve rate (the task grader's verdict), reasoning length, completion tokens,
tool calls and turns. Writes summary.md and summary.json to --out.
    python3 -m scripts.environments.dungeon.compare_runs RUN_DIR [...] [--sample 0] [--out DIR]
"""

import argparse
import json
import statistics
from pathlib import Path

from scripts.environments.dungeon.analyze_eval import episode_row, grade_of

AREAS = ("new_monsters", "new_weapons")
SPREAD_FIELDS = ("reasoning_chars", "completion_tokens", "tool_calls", "turns")


def _sprite_rendered(run: Path, row: dict) -> bool:
    folder = run / f"{row['id']}-s{row['sample']}"
    if (folder / "sprite.json").is_file():
        return json.loads((folder / "sprite.json").read_text())["rendered"]
    if (folder / "patch.diff").is_file():
        raise SystemExit(f"{folder} has a patch but no sprite.json: run judge/render_eval_sprites.py on {run} first")
    return False  # the episode changed nothing, so it drew nothing


def _episodes(run: Path, sample: int) -> list[dict]:
    rows = []
    with (run / "trajectories.jsonl").open() as lines:
        for line in lines:
            e = json.loads(line)
            if e.get("type") != "episode" or e.get("sample_index") != sample:
                continue
            row = episode_row(e, {}, 0.0, 0.0)
            row["smoke"] = bool((grade_of(e).get("gate") or {}).get("render"))
            row["sprite"] = _sprite_rendered(run, row)
            row["easy"] = row["smoke"] and row["sprite"]
            rows.append(row)
    if not rows:
        raise SystemExit(f"{run}/trajectories.jsonl holds no episode of sample {sample}")
    return rows


def _summary(rows: list[dict]) -> dict:
    n = len(rows)
    out = {
        "n": n,
        "easy_check": sum(r["easy"] for r in rows) / n,
        "smoke_passed": sum(r["smoke"] for r in rows) / n,
        "sprite_rendered": sum(r["sprite"] for r in rows) / n,
        "solve_rate": sum(r["success"] for r in rows) / n,
    }
    for field in SPREAD_FIELDS:
        values = [r[field] for r in rows]
        out[field] = {"median": statistics.median(values), "mean": statistics.fmean(values)}
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="+", type=Path)
    parser.add_argument("--sample", type=int, default=0, help="the sample index compared across runs")
    parser.add_argument("--out", type=Path, default=None, help="folder for summary.md and summary.json")
    args = parser.parse_args()

    summary = {}
    for run in args.runs:
        rows = _episodes(run, args.sample)
        summary[run.name] = {"overall": _summary(rows)}
        for area in AREAS:
            mine = [r for r in rows if r["area"] == area]
            if mine:
                summary[run.name][area] = _summary(mine)

    lines = [
        f"sample s{args.sample}; easy = smoke run passed and sprite sheet renders; medians (means) per episode",
        "",
        "| run | area | n | easy check | solve rate | reasoning chars | completion tokens | tool calls | turns |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for run, by_area in summary.items():
        for area, s in by_area.items():
            spreads = " | ".join(f"{s[f]['median']:.0f} ({s[f]['mean']:.0f})" for f in SPREAD_FIELDS)
            lines.append(f"| {run} | {area} | {s['n']} | {s['easy_check']:.1%} | {s['solve_rate']:.1%} | {spreads} |")
    text = "\n".join(lines)
    print(text)
    if args.out:
        args.out.mkdir(parents=True, exist_ok=True)
        (args.out / "summary.md").write_text(text + "\n")
        (args.out / "summary.json").write_text(json.dumps(summary, indent=1) + "\n")


if __name__ == "__main__":
    main()
