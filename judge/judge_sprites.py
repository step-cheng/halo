"""Checks the sprite judges (``sprite_judge``, which the RL reward calls) against hand ratings.

Each rollout pair of ``build_rollout_pairs.py`` that ``labels.csv`` prefers a side of is judged in both orders by
every judge, and the verdicts are compared with those picks: agreement, position bias, mean P(hand-preferred) and
cost. ``--chat`` judges through chat completions instead of the Decisions API.

Run: ``set -a; source .env; set +a; python3 judge/judge_sprites.py [--pairs FOLDER] [--judges A,B]``.
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import os
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests
from sprite_code import load_rows

# isort: split
from sprite_judge import (  # Halo's dungeon package, which importing sprite_code puts on sys.path
    REWARD_JUDGES,
    TASKS,
    SpriteRow,
    build_drawing,
    build_state,
    decide,
    post_json,
)

HERE = Path(__file__).resolve().parent

logger = logging.getLogger(__name__)

BASE_URL = "https://openrouter.ai/api/v1"
OUT = HERE / "calibration"
OUTPUT = """
Return your output as a json object with the single key "preferred", whose value is "A" or "B", \
and nothing else."""


def _load_rollout_pairs(folder: Path) -> tuple[list[tuple[dict, dict]], dict[str, str]]:
    """The pairs of ``build_rollout_pairs.py`` in ``folder`` that ``labels.csv`` prefers a side of, as
    (A, B) with score 1 on the preferred side, each side with its subject and drawing (from the probe's ``rows.json``
    where the builder wrote one, else from its ``sprites.py``); the request of each kind."""
    with (folder / "labels.csv").open() as f:
        labels = {row["pair"]: row["preferred"].strip().upper() for row in csv.DictReader(f)}
    pairs, looks = [], {}
    for row in map(json.loads, (folder / "pairs.jsonl").read_text().splitlines()):
        if labels.get(row["pair"]) not in ("A", "B"):
            continue
        looks[row["kind"]] = row["request"]
        sides = []
        for side, label in (("a", "A"), ("b", "B")):
            sprites = folder / row[f"{side}_dir"]
            if (sprites / "rows.json").exists():
                sprite_rows = [SpriteRow.from_probe(r) for r in json.loads((sprites / "rows.json").read_text())]
            else:
                sprite_rows = load_rows((sprites / "sprites.py").read_text(), row[side])
            sides.append({
                "folder": row[side], "kind": row["kind"], "subject": row.get("subject", "monster"),
                "score": int(labels[row["pair"]] == label), "drawing": build_drawing(sprite_rows),
            })  # fmt: skip
        pairs.append(tuple(sides))
    return pairs, looks


def _messages(pair: tuple[dict, dict], looks: dict) -> list[dict]:
    """The chat form of ``build_state``: the same text and images, after the instructions as a system turn."""
    state = build_state(looks[pair[0]["kind"]], pair[0]["drawing"], pair[1]["drawing"])
    parts = [{"type": "text", "text": part} if isinstance(part, str) else part for part in state]
    return [{"role": "system", "content": TASKS[pair[0]["subject"]] + OUTPUT}, {"role": "user", "content": parts}]


def _parse(content: str | None) -> str | None:
    """The judge's last "preferred" choice, or None if it gave no valid one."""
    found = re.findall(r'"preferred"\s*:\s*"([AB])"', content or "", re.I)
    return found[-1].upper() if found else None


def _compare(session: requests.Session, model: str, pair: tuple[dict, dict], looks: dict) -> dict:
    """One judgement of ``pair`` shown as (A, B), with the judge's thinking turned off."""
    body = {
        "model": model,
        "messages": _messages(pair, looks),
        "temperature": 0.0,
        "top_p": 1.0,
        "max_tokens": 256,
        "reasoning": {"enabled": False},
    }
    try:
        reply = post_json(session, f"{BASE_URL}/chat/completions", body)
    except RuntimeError as err:  # one refused request is recorded, not fatal to the run
        reply = {"error": str(err), "choices": [{"message": {}}]}
    content = reply["choices"][0]["message"].get("content")
    return {
        "judge": model,
        "a": pair[0]["folder"],
        "b": pair[1]["folder"],
        "kind": pair[0]["kind"],
        "human": "A" if pair[0]["score"] > pair[1]["score"] else "B",
        "preferred": _parse(content),
        "content": content,
        "usage": reply.get("usage"),
        "error": reply.get("error"),
    }


def _decide(session: requests.Session, model: str, pair: tuple[dict, dict], looks: dict) -> dict:
    """One judgement of ``pair`` shown as (A, B) through the Decisions API, as the reward makes it."""
    first, second = pair
    verdict = decide(session, model, first["subject"], looks[first["kind"]], first["drawing"], second["drawing"])
    human = "A" if pair[0]["score"] > pair[1]["score"] else "B"
    p_a = verdict["p_a"]
    return {
        "judge": model,
        "a": pair[0]["folder"],
        "b": pair[1]["folder"],
        "kind": pair[0]["kind"],
        "human": human,
        "preferred": verdict["choice"],
        "p_a": p_a,
        "p_human": None if p_a is None else (p_a if human == "A" else 1 - p_a),
        "answer": verdict["answer"],
        "usage": verdict["usage"],
        "error": verdict["error"],
    }


def _summary(results: list[dict], judges: list[str]) -> None:
    """Per judge, then for the judges averaged: each pair counted as agreeing with the hand rating
    in both orders, against it in both, or split; unparsed verdicts count as against."""
    by_pair: dict[tuple[str, frozenset], list] = {}
    for r in results:
        by_pair.setdefault((r["judge"], frozenset((r["a"], r["b"]))), []).append(r)
    pairs = sorted({key[1] for key in by_pair}, key=sorted)
    for judge in [*judges, "average"]:
        members = judges if judge == "average" else [judge]
        agree = reverse = split = 0
        lines = []
        for pair in pairs:
            rows = [r for m in members for r in by_pair[(m, pair)]]
            credit = sum(r["preferred"] == r["human"] for r in rows) / len(rows)
            agree += credit == 1.0
            reverse += credit == 0.0
            split += 0.0 < credit < 1.0
            better = next(r["a"] if r["human"] == "A" else r["b"] for r in rows)
            worse = next(iter(pair - {better}))
            lines.append(f"    {better[:34]:34} > {worse[:34]:34} credit {credit:.2f}")
        rows = [r for r in results if r["judge"] in members]
        usage = [r.get("usage") or {} for r in rows]
        logger.info(
            "%-40s pairs %d: agree in both orders %d, reversed %d, split %d | unparsed %d (errors %d) | picks A %.0f%% "
            "| tokens in %.0f | reasoning tokens %d",
            judge, len(pairs), agree, reverse, split, sum(r["preferred"] is None for r in rows),
            sum(bool(r.get("error")) for r in rows),
            100 * sum(r["preferred"] == "A" for r in rows) / max(len(rows), 1),
            sum(u.get("prompt_tokens") or u.get("input_tokens") or 0 for u in usage) / max(len(rows), 1),
            sum((u.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0 for u in usage),
        )  # fmt: skip
        probs = [r for r in rows if r.get("p_human") is not None]
        if probs:
            logger.info(
                "%-40s mean P(hand-preferred) %.2f | mean P(A) %.2f | cost $%.4f",
                "", sum(r["p_human"] for r in probs) / len(probs), sum(r["p_a"] for r in probs) / len(probs),
                sum(u.get("cost") or 0 for u in usage),
            )  # fmt: skip
        for line in lines:
            logger.info(line)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--judges", default=",".join(REWARD_JUDGES), help="comma-separated OpenRouter model ids")
    parser.add_argument("--concurrency", type=int, default=8)
    parser.add_argument(
        "--pairs", type=Path, default=OUT / "rollout-pairs", help="the build_rollout_pairs.py folder to judge"
    )
    parser.add_argument(
        "--chat",
        action="store_true",
        help="judge through chat completions, thinking off, instead of the Decisions API",
    )
    args = parser.parse_args()

    pairs, looks = _load_rollout_pairs(args.pairs)
    if not pairs:
        sys.exit(f"no pair in {args.pairs / 'labels.csv'} prefers A or B")
    if "OPENROUTER_API_KEY" not in os.environ:
        sys.exit("OPENROUTER_API_KEY is not set: run `set -a; source .env; set +a` first")

    judges = args.judges.split(",")
    jobs = [(m, order) for m in judges for a, b in pairs for order in ((a, b), (b, a))]
    session = requests.Session()
    session.headers["Authorization"] = f"Bearer {os.environ['OPENROUTER_API_KEY']}"
    with ThreadPoolExecutor(args.concurrency) as pool:
        judge = _compare if args.chat else _decide
        results = list(pool.map(lambda job: judge(session, job[0], job[1], looks), jobs))
    with (args.pairs / f"pairwise_{'openrouter' if args.chat else 'decisions'}.jsonl").open("w") as f:
        for r in results:
            f.write(json.dumps(r) + "\n")
    _summary(results, judges)


if __name__ == "__main__":
    main()
