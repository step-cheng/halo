"""Evaluate bots over seeded episodes and report difficulty metrics.

    python tools/eval.py --bot skilled --episodes 200 --workers 8 --out metrics.json
    python tools/eval.py --bot all --episodes 100

Seeds are 0..N-1. Results are deterministic: the same arguments produce the same JSON.
"""

from __future__ import annotations

import argparse
import json
import sys
from multiprocessing import Pool
from pathlib import Path

try:
    import dungeon  # noqa: F401
except ImportError:  # running from a checkout without `pip install -e .`
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from dungeon.config import DEFAULT_CONFIG
from dungeon.evaluation import (
    BOTS,
    EpisodeResult,
    apply_overrides,
    episode_dict,
    run_episode,
    summarize,
)


def _run(job: tuple[str, int, tuple[str, ...]]) -> EpisodeResult:
    bot, seed, overrides = job
    return run_episode(bot, seed, apply_overrides(DEFAULT_CONFIG, overrides))


def _table(summaries: dict[str, dict[str, object]]) -> str:
    cols = [
        ("bot", 8),
        ("win", 7),
        ("loss", 7),
        ("timeout", 8),
        ("clear_mean", 11),
        ("clear_med", 10),
        ("dmg_taken", 10),
        ("shots", 8),
        ("acc", 7),
        ("dmg_by_monster", 24),
    ]
    lines = ["".join(name.ljust(w) for name, w in cols)]
    for bot, s in summaries.items():
        by = s["mean_damage_to_hero_by_monster"]
        assert isinstance(by, dict)
        row = [
            bot,
            f"{s['win_rate']:.0%}",
            f"{s['loss_rate']:.0%}",
            f"{s['timeout_rate']:.0%}",
            _fmt(s["mean_clear_time"], "s"),
            _fmt(s["median_clear_time"], "s"),
            _fmt(s["mean_damage_taken"], ""),
            _fmt(s["mean_shots_fired"], ""),
            "-" if s["accuracy"] is None else f"{s['accuracy']:.0%}",
            " ".join(f"{k}={v:.2f}" for k, v in by.items()),
        ]
        lines.append("".join(str(v).ljust(w) for v, (_, w) in zip(row, cols, strict=True)))
    return "\n".join(lines)


def _fmt(value: object, unit: str) -> str:
    return "-" if value is None else f"{value:.1f}{unit}"


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--bot", default="all", choices=[*BOTS, "all"])
    parser.add_argument("--episodes", type=int, default=100)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--out", type=Path, default=None, help="write metrics JSON here")
    parser.add_argument(
        "--per-episode", action="store_true", help="include every episode in the JSON"
    )
    parser.add_argument(
        "--set",
        dest="overrides",
        action="append",
        default=[],
        metavar="PATH=VALUE",
        help="override a config value, e.g. --set hero.hp=3 --set wolf.speed=110",
    )
    args = parser.parse_args()
    overrides = tuple(args.overrides)
    apply_overrides(DEFAULT_CONFIG, overrides)  # fail fast on a bad override

    bots = list(BOTS) if args.bot == "all" else [args.bot]
    jobs = [(bot, seed, overrides) for bot in bots for seed in range(args.episodes)]
    if args.workers > 1:
        with Pool(args.workers) as pool:
            results = pool.map(_run, jobs, chunksize=max(1, len(jobs) // (args.workers * 8)))
    else:
        results = [_run(job) for job in jobs]

    summaries = {bot: summarize([r for r in results if r.bot == bot]) for bot in bots}
    print(_table(summaries))
    if args.out is not None:
        payload: dict[str, object] = {
            "episodes_per_bot": args.episodes,
            "overrides": list(overrides),
            "bots": summaries,
        }
        if args.per_episode:
            payload["episodes"] = [episode_dict(r) for r in results]
        args.out.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n")
        print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
