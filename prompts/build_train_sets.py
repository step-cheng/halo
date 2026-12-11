"""Train task rows and the Spark SFT prompt subset, from the cc_opus and cc_sonnet requests.

    python prompts/build_train_sets.py                           # in the Halo image, from the repo root
    python prompts/build_train_sets.py --append new_monsters=10  # append 10 more monster prompts to the SFT set

train.jsonl holds every request not in eval.jsonl (the Opus requests eval does not use, and all Sonnet requests).
sft_spark_prompts.jsonl holds PER_AREA of them per area, picked greedily so each feature (attribute band, attack kind,
movement style) appears about as often as in the area's pool, and at least once; Opus and Sonnet keep their pool share.
Rows alternate monster and weapon, so any prefix of the file is balanced. The SFT file is written only when absent:
--append keeps every row already in it verbatim and adds picks by the same greedy, counting all rows already chosen.
"""

from __future__ import annotations

import argparse
import collections
import json
import logging
import random
from pathlib import Path

from build_requests_cc_sonnet import MOVEMENT, band_of

from halo.environments.tasks.dungeon.task import Change, Task

logger = logging.getLogger(__name__)

HERE = Path(__file__).resolve().parent
AREAS = {"new_monsters": "new_monster", "new_weapons": "new_weapon"}
SOURCES = ("opus", "sonnet")
PER_AREA = 25
SEED = 0


def task_row(area: str, request: dict) -> dict:
    """An eval_dungeon --tasks row, the task as JSON text (as in build_requests_cc_*.task_row) but split train."""
    change = Change(area, AREAS[area], "handwritten", request["spec"])
    task = Task(id=request["id"], tier="hard", split="train", prompt=request["prompt"], changes=(change,))
    return {"id": task.id, "prompt": task.prompt, "task": json.dumps(task.to_json())}


def features(area: str, spec: dict) -> set[str]:
    attack = spec.get("attack", "")
    out = {f"attack={attack}"} if area == "new_monsters" else set()
    for attr, want in spec["attributes"].items():
        out.add(f"{attr}={band_of(area, attr, want, attack) or 'set'}")
        if area == "new_monsters" and attr in MOVEMENT and want is True:
            out.add(f"movement={attr}")
    return out


def pick(area: str, pool: list[dict], k: int, rng: random.Random) -> list[dict]:
    """Greedy: each step takes the request whose features are furthest below their proportional target, within each
    source's pool share."""
    feats = {r["id"]: features(area, r["spec"]) for r in pool}
    freq = collections.Counter(f for fs in feats.values() for f in fs)
    target = {f: max(1.0, k * n / len(pool)) for f, n in freq.items()}
    quota = {s: round(k * sum(r["source"] == s for r in pool) / len(pool)) for s in SOURCES}
    quota[SOURCES[-1]] = k - sum(quota[s] for s in SOURCES[:-1])
    chosen: list[dict] = []
    have = collections.Counter()
    left = list(pool)
    rng.shuffle(left)
    while len(chosen) < k:
        open_sources = {s for s in SOURCES if sum(r["source"] == s for r in chosen) < quota[s]}

        def gain(r: dict) -> float:
            return sum(max(0.0, target[f] - have[f]) / target[f] for f in feats[r["id"]])

        best = max((r for r in left if r["source"] in open_sources), key=gain)
        chosen.append(best)
        left.remove(best)
        have.update(feats[best["id"]])
    log_coverage(area, pool, chosen, f"quota {quota}")
    return chosen


def pick_more(area: str, pool: list[dict], taken: set[str], n: int, rng: random.Random) -> list[dict]:
    """``n`` more by the same greedy, against the targets of the grown set and counting every request in ``taken``."""
    feats = {r["id"]: features(area, r["spec"]) for r in pool}
    freq = collections.Counter(f for fs in feats.values() for f in fs)
    target = {f: max(1.0, (len(taken) + n) * c / len(pool)) for f, c in freq.items()}
    have = collections.Counter(f for i in taken for f in feats[i])
    left = [r for r in pool if r["id"] not in taken]
    rng.shuffle(left)
    if n > len(left):
        raise ValueError(f"{area}: {n} more asked but only {len(left)} train requests are not in the SFT set")
    more: list[dict] = []
    while len(more) < n:
        best = max(left, key=lambda r: sum(max(0.0, target[f] - have[f]) / target[f] for f in feats[r["id"]]))
        more.append(best)
        left.remove(best)
        have.update(feats[best["id"]])
    log_coverage(area, pool, [r for r in pool if r["id"] in taken] + more, f"appended {[r['id'] for r in more]}")
    return more


def log_coverage(area: str, pool: list[dict], chosen: list[dict], note: str) -> None:
    feats = {r["id"]: features(area, r["spec"]) for r in pool}
    freq = collections.Counter(f for fs in feats.values() for f in fs)
    have = collections.Counter(f for r in chosen for f in feats[r["id"]])
    missing = sorted(f for f in freq if not have[f])
    logger.info(
        f"\n{area}: {len(chosen)} of {len(pool)}  {note}  features covered {len(freq) - len(missing)}/{len(freq)}"
    )
    if missing:
        logger.info(f"  not covered: {missing}")
    for f in sorted(freq):
        logger.info(
            f"  {f:40s} pool {freq[f]:3d} ({freq[f] / len(pool):4.0%})  picked {have[f]:2d} ({have[f] / len(chosen):4.0%})"
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--append", action="append", default=[], help="area=N: N more SFT prompts for the area")
    args = parser.parse_args()
    append = {area: int(n) for area, n in (spec.split("=") for spec in args.append)}
    logging.basicConfig(level=logging.INFO, format="%(message)s", force=True)  # halo imports configure logging first
    eval_ids = {json.loads(line)["id"] for line in (HERE / "eval.jsonl").open()}
    train = {}
    for area in AREAS:
        pool = []
        for source in SOURCES:
            for line in (HERE / area / f"requests_cc_{source}.jsonl").open():
                request = json.loads(line)
                if request["id"] not in eval_ids:
                    pool.append({**request, "source": source})
        train[area] = pool
    rows = [task_row(area, r) for area in AREAS for r in train[area]]
    (HERE / "train.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    counts = {area: collections.Counter(r["source"] for r in train[area]) for area in AREAS}
    logger.info(f"wrote {len(rows)} train rows {counts}")
    sft_path = HERE / "sft_spark_prompts.jsonl"
    if not sft_path.exists():
        rng = random.Random(SEED)
        sft = {area: pick(area, train[area], PER_AREA, rng) for area in AREAS}
        pairs = zip(*(sft[area] for area in AREAS), strict=True)
        sft_rows = [task_row(area, r) for pair in pairs for area, r in zip(AREAS, pair, strict=True)]
        sft_path.write_text("".join(json.dumps(r) + "\n" for r in sft_rows))
        logger.info(f"wrote {len(sft_rows)} SFT prompt rows")
    taken = {json.loads(line)["id"] for line in sft_path.open()}
    added = []
    for area, n in append.items():
        rng = random.Random(f"{SEED}-{area}-{len(taken)}")
        added += [
            task_row(area, r) for r in pick_more(area, train[area], taken & {r["id"] for r in train[area]}, n, rng)
        ]
    if added:
        with sft_path.open("a") as out:
            out.writelines(json.dumps(r) + "\n" for r in added)
        logger.info(f"appended {len(added)} SFT prompt rows; {len(taken) + len(added)} in all")


if __name__ == "__main__":
    main()
