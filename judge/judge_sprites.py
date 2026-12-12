"""Pairwise VLM judging of sprite sets: the judges of the sprite RL reward, checked against hand ratings.

A sprite set (one monster's animations) becomes one PNG: animations stacked top to bottom with dark
grey lines between them, frames side by side, 14x, over a transparency checkerboard. Two Decisions
API judges on OpenRouter, ``REWARD_JUDGES``, each give P(A) and P(B) for which set better matches
the requested look; the reward is their mean P(rollout wins). Per prompt the RL reward plans 24
comparisons, each judged once in a random order: the 8 rollouts in a cycle (i vs i+1), and each
against the same 2 references from the prompt's sprite bank, which every rollout then joins.
Here, every pair of differently hand-rated examples of a kind is judged in both orders, and the
verdicts are compared with the hand ratings; ``--pairs`` judges instead the rollout pairs of
``build_rollout_pairs.py`` that ``labels.csv`` prefers a side of. ``--chat`` judges through chat
completions instead of the Decisions API.

Run: ``set -a; source .env; set +a; python3 judge/judge_sprites.py [--pairs judge/calibration/rollout-pairs]``.
"""

from __future__ import annotations

import argparse
import base64
import csv
import json
import logging
import os
import random
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(REPO / "data/sprites"))
from check_sprites import _execute, _sprites, _views  # noqa: E402
from dungeon.render.pixels import grid_pixels  # noqa: E402
from generate_sprites import MAX_ATTEMPTS, RETRY_STATUS, _complete  # noqa: E402
from render_sprite import encode_png  # noqa: E402

logger = logging.getLogger(__name__)

BASE_URL = "https://openrouter.ai/api/v1"
DECISIONS_URL = "https://openrouter.ai/api/alpha/decisions"
# chosen in calibration: 10/10 and 8/10 pairs in both orders, position shift -0.02 and +0.08
REWARD_JUDGES = ("google/gemini-decision-1", "perplexity/pplx-decider-v1.2")
EXAMPLES = HERE / "sprites/few-shot-examples"
PROMPTS = REPO / "prompts/archived"
OUT = HERE / "calibration"
SCALE = 14  # image pixels per sprite pixel
MARGIN = SCALE  # checkerboard around each animation, so no sprite touches a separator
CHECKER_CELL = 8  # smaller than a sprite pixel, so the background never reads as part of the art
CHECKER = ((255, 255, 255, 255), (204, 204, 204, 255))
SEPARATOR = (88, 88, 88, 255)  # dark grey, apart from the near-black outline every sprite has
SEPARATOR_PX = 4

SNAKE_LOOK = (
    "a red snake with white wings. It lies coiled on the ground while it moves, flies into the air "
    "before it attacks, and spits a relatively large fireball."
)

TASK = f"""\
You are a judge for pixel art sprites.

The sprites are small pixel art for a top-down dungeon game, usually 10 to 50 pixels on a side. \
Each image is enlarged {SCALE}x, so one sprite pixel is a {SCALE}x{SCALE} block, and the white \
and grey checkerboard behind the sprites marks transparent pixels. Judge them as small pixel art, \
where a single pixel can be an eye or a claw, not as detailed illustrations, and do not mark them \
down for being blocky. For scale, the controllable hero in the game is about 14 pixels wide and 21 tall.

You will be shown two drawings, A and B, of the same requested monster. Each drawing is one image \
holding its animations as rows, top to bottom, separated by dark grey lines; the frames of an \
animation are side by side in its row, left to right. Decide which drawing better matches the \
requested description: its general shape, its colors and its finer details, and how good it looks \
as pixel art. You must pick one."""

SYSTEM = f"""{TASK}
Return your output as a json object with the single key "preferred", whose value is "A" or "B", \
and nothing else."""


def _requests() -> dict[str, str]:
    """The request of each example kind, its look as the agent was asked for it."""
    requests_ = {"snake": f"a snake. Look: {SNAKE_LOOK}"}
    for kind, name in (("cat", "medium0"), ("spider", "medium1"), ("bunny", "medium2")):
        text = (PROMPTS / "medium" / f"{name}.md").read_text()
        requests_[kind] = f"a {kind}. Look: {re.search(r'^- Look: (.*)$', text, re.M).group(1)}"
    return requests_


def load_animations(code: str, name: str) -> list[tuple[str, list]]:
    """The animations of sprite code in the sprite prompt's format, run as module ``name``, as
    (sprite name, [frame pixels]), monster first; raises ``Rejected`` if the code does not render."""
    monster, projectiles = _views(_execute(code, name), name)
    return [
        (sprite, [grid_pixels(tuple(g), spec.palette, sprite, spec.outline) for g in spec.frames])
        for _, sprite, spec in _sprites([monster, *projectiles])
    ]


def _load_examples() -> list[dict]:
    """Every hand-rated example with its animations as (name, [frame pixels])."""
    examples = json.loads((EXAMPLES / "manifest.json").read_text())
    for ex in examples:
        ex["animations"] = load_animations((EXAMPLES / ex["folder"] / "sprites.py").read_text(), ex["folder"])
    return examples


def build_sheet(animations: list[tuple[str, list]]) -> list[list[tuple]]:
    """The RGBA pixel rows of one sprite set's sheet: each animation a row of its frames (one sprite
    pixel apart), rows separated by dark grey lines, over a checkerboard where pixels are transparent."""
    strips = []
    for _, frames in animations:
        width = (sum(len(f[0]) for f in frames) + len(frames) - 1) * SCALE
        height = max(len(f) for f in frames) * SCALE
        strips.append((frames, width, height))
    width = max(w for _, w, _ in strips) + 2 * MARGIN
    height = sum(h + 2 * MARGIN for _, _, h in strips) + SEPARATOR_PX * (len(strips) - 1)
    pattern = [[CHECKER[(x // CHECKER_CELL + parity) % 2] for x in range(width)] for parity in (0, 1)]
    rows = [list(pattern[(y // CHECKER_CELL) % 2]) for y in range(height)]
    top = 0
    for i, (frames, _, strip_h) in enumerate(strips):
        if i:
            rows[top : top + SEPARATOR_PX] = [[SEPARATOR] * width for _ in range(SEPARATOR_PX)]
            top += SEPARATOR_PX
        left = MARGIN
        for frame in frames:
            for sy, line in enumerate(frame):
                for sx, color in enumerate(line):
                    if not color[3]:
                        continue
                    a = color[3] / 255
                    for y in range(top + MARGIN + sy * SCALE, top + MARGIN + (sy + 1) * SCALE):
                        for x in range(left + sx * SCALE, left + (sx + 1) * SCALE):
                            under = rows[y][x]
                            rows[y][x] = (
                                *(round(c * a + u * (1 - a)) for c, u in zip(color[:3], under[:3], strict=True)),
                                255,
                            )
            left += (len(frame[0]) + 1) * SCALE
        top += strip_h + 2 * MARGIN
    return rows


def _load_rollout_pairs(folder: Path) -> tuple[list[tuple[dict, dict]], dict[str, str], dict[str, bytes]]:
    """The pairs of ``build_rollout_pairs.py`` in ``folder`` that ``labels.csv`` prefers a side of, as
    (A, B) with score 1 on the preferred side; the request of each kind; each rollout's sheet."""
    with (folder / "labels.csv").open() as f:
        labels = {row["pair"]: row["preferred"].strip().upper() for row in csv.DictReader(f)}
    pairs, looks, sheets = [], {}, {}
    for row in map(json.loads, (folder / "pairs.jsonl").read_text().splitlines()):
        if labels.get(row["pair"]) not in ("A", "B"):
            continue
        looks[row["kind"]] = row["request"]
        sides = []
        for side, label in (("a", "A"), ("b", "B")):
            animations = load_animations((folder / row[f"{side}_dir"] / "sprites.py").read_text(), row[side])
            sheets[row[side]] = encode_png(build_sheet(animations))
            score = int(labels[row["pair"]] == label)
            sides.append({"folder": row[side], "kind": row["kind"], "score": score, "animations": animations})
        pairs.append(tuple(sides))
    return pairs, looks, sheets


def _rows_text(animations: list[tuple[str, list]]) -> str:
    """The rows of a sheet, named top to bottom."""
    names = []
    for i, (name, frames) in enumerate(animations, 1):
        count = f"{len(frames)} frames, left to right" if len(frames) > 1 else "1 frame"
        names.append(f"{i}. {name} ({count})")
    return "; ".join(names)


def _messages(pair: tuple[dict, dict], looks: dict, sheets: dict[str, bytes]) -> list[dict]:
    parts: list[dict] = [{"type": "text", "text": f"Requested: {looks[pair[0]['kind']]}"}]
    for label, ex in (("A", pair[0]), ("B", pair[1])):
        rows = _rows_text(ex["animations"])
        parts.append({"type": "text", "text": f"Drawing {label}, rows top to bottom: {rows}."})
        url = f"data:image/png;base64,{base64.b64encode(sheets[ex['folder']]).decode()}"
        parts.append({"type": "image_url", "image_url": {"url": url}})
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": parts}]


def _parse(content: str | None) -> str | None:
    """The judge's last "preferred" choice, or None if it gave no valid one."""
    found = re.findall(r'"preferred"\s*:\s*"([AB])"', content or "", re.I)
    return found[-1].upper() if found else None


def _compare(session: requests.Session, model: str, pair: tuple[dict, dict], looks: dict, sheets: dict) -> dict:
    """One judgement of ``pair`` shown as (A, B), with the judge's thinking turned off."""
    args = argparse.Namespace(
        model=model, base_url=BASE_URL, temperature=0.0, top_p=1.0, max_tokens=256,
        extra_body={"reasoning": {"enabled": False}}, reasoning_effort=None, effort_in="body", timeout=300,
    )  # fmt: skip
    try:
        reply = _complete(session, args, _messages(pair, looks, sheets))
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


def _state(pair: tuple[dict, dict], looks: dict, sheets: dict[str, bytes]) -> list:
    """The pair as a Decisions API ``state``: the request, then each drawing's rows and image."""
    state: list = [f"Requested: {looks[pair[0]['kind']]}"]
    for label, ex in (("A", pair[0]), ("B", pair[1])):
        state.append(f"Drawing {label}, rows top to bottom: {_rows_text(ex['animations'])}.")
        url = f"data:image/png;base64,{base64.b64encode(sheets[ex['folder']]).decode()}"
        state.append({"type": "image_url", "image_url": {"url": url}})
    return state


def _decide(session: requests.Session, model: str, pair: tuple[dict, dict], looks: dict, sheets: dict) -> dict:
    """One judgement of ``pair`` shown as (A, B) through the Decisions API: a choice between A and B
    answered with a probability for each, retried with backoff on rate limits and server errors."""
    body = {
        "model": model,
        "state": _state(pair, looks, sheets),
        "questions": {
            "preferred": {
                "type": "choice",
                "instructions": TASK,
                "criteria": {"A": "Drawing A is the better one.", "B": "Drawing B is the better one."},
            }
        },
    }
    reply: dict = {}
    for attempt in range(MAX_ATTEMPTS):
        try:
            resp = session.post(DECISIONS_URL, json=body, timeout=300)
        except (requests.ConnectionError, requests.Timeout) as err:
            reply = {"error": repr(err)}
        else:
            if resp.ok:
                reply = resp.json()
                break
            reply = {"error": f"HTTP {resp.status_code}: {resp.text[:300]}"}
            if resp.status_code not in RETRY_STATUS:
                break
        time.sleep(min(60.0, 2**attempt) * (1 + random.random()))
    answer = (reply.get("answers") or {}).get("preferred") or {}
    probabilities = answer.get("probabilities") or {}
    human = "A" if pair[0]["score"] > pair[1]["score"] else "B"
    return {
        "judge": model,
        "a": pair[0]["folder"],
        "b": pair[1]["folder"],
        "kind": pair[0]["kind"],
        "human": human,
        "preferred": answer.get("choice") if answer.get("type") == "choice" else None,
        "p_a": probabilities.get("A"),
        "p_human": probabilities.get(human),
        "answer": answer,
        "usage": reply.get("usage"),
        "error": reply.get("error"),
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
    parser.add_argument("--render-only", action="store_true", help="write the sheets and send nothing")
    parser.add_argument(
        "--pairs",
        type=Path,
        help="judge the labelled pairs of this build_rollout_pairs.py folder instead of the few-shot examples",
    )
    parser.add_argument(
        "--chat",
        action="store_true",
        help="judge through chat completions, thinking off, instead of the Decisions API",
    )
    args = parser.parse_args()

    if args.pairs:
        pairs, looks, sheets = _load_rollout_pairs(args.pairs)
        out = args.pairs
        if not pairs:
            sys.exit(f"no pair in {args.pairs / 'labels.csv'} prefers A or B")
    else:
        examples, looks = _load_examples(), _requests()
        sheets = {ex["folder"]: encode_png(build_sheet(ex["animations"])) for ex in examples}
        (OUT / "sheets").mkdir(parents=True, exist_ok=True)
        for folder, data in sheets.items():
            (OUT / "sheets" / f"{folder}.png").write_bytes(data)
        if args.render_only:
            return
        pairs = [(a, b) for a, b in combinations(examples, 2) if a["kind"] == b["kind"] and a["score"] != b["score"]]
        out = OUT
    if "OPENROUTER_API_KEY" not in os.environ:
        sys.exit("OPENROUTER_API_KEY is not set: run `set -a; source .env; set +a` first")

    judges = args.judges.split(",")
    jobs = [(m, order) for m in judges for a, b in pairs for order in ((a, b), (b, a))]
    session = requests.Session()
    session.headers["Authorization"] = f"Bearer {os.environ['OPENROUTER_API_KEY']}"
    with ThreadPoolExecutor(args.concurrency) as pool:
        judge = _compare if args.chat else _decide
        results = list(pool.map(lambda job: judge(session, job[0], job[1], looks, sheets), jobs))
    with (out / f"pairwise_{'openrouter' if args.chat else 'decisions'}.jsonl").open("w") as f:
        for r in results:
            f.write(json.dumps(r) + "\n")
    _summary(results, judges)


if __name__ == "__main__":
    main()
