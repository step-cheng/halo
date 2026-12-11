"""Train task rows and the Spark SFT prompt subset, from the cc_opus and cc_sonnet requests.

    python prompts/build_train_sets.py                          # in the Halo image, from the repo root
    python prompts/build_train_sets.py --extra new_monsters=3   # append 3 more monster prompts to the SFT set

train.jsonl holds every request not in eval.jsonl (the Opus requests eval does not use, and all Sonnet requests).
sft_spark_prompts.jsonl holds PER_AREA of them per area, picked greedily so each feature (attribute band, attack kind,
movement style) appears about as often as in the area's pool, and at least once; Opus and Sonnet keep their pool share.
Rows alternate monster and weapon, so any prefix of the file is balanced; --extra picks append after them, chosen by the
same greedy against the larger set's targets, so the first rows never change.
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


def pick(area: str, pool: list[dict], k: int, rng: random.Random, extra: int = 0) -> tuple[list[dict], list[dict]]:
    """Greedy: each step takes the request whose features are furthest below their proportional target; ``extra`` more
    follow the first ``k`` under the targets of ``k + extra``, with no source quota."""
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
    more: list[dict] = []
    target = {f: max(1.0, (k + extra) * n / len(pool)) for f, n in freq.items()}
    while len(more) < extra:
        best = max(left, key=lambda r: sum(max(0.0, target[f] - have[f]) / target[f] for f in feats[r["id"]]))
        more.append(best)
        left.remove(best)
        have.update(feats[best["id"]])
    missing = sorted(f for f in freq if not have[f])
    logger.info(
        f"\n{area}: picked {k} of {len(pool)}  quota {quota}  features covered {len(freq) - len(missing)}/{len(freq)}"
    )
    if missing:
        logger.info(f"  not covered: {missing}")
    for f in sorted(freq):
        logger.info(
            f"  {f:40s} pool {freq[f]:3d} ({freq[f] / len(pool):4.0%})  picked {have[f]:2d} ({have[f] / (k + extra):4.0%})"
        )
    if more:
        logger.info(f"  extra: {[r['id'] for r in more]}")
    return chosen, more


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--extra", action="append", default=[], help="area=N: N more SFT prompts for the area")
    args = parser.parse_args()
    extra = {area: int(n) for area, n in (spec.split("=") for spec in args.extra)}
    logging.basicConfig(level=logging.INFO, format="%(message)s", force=True)  # halo imports configure logging first
    eval_ids = {json.loads(line)["id"] for line in (HERE / "eval.jsonl").open()}
    rng = random.Random(SEED)
    train, sft, more = {}, {}, {}
    for area in AREAS:
        pool = []
        for source in SOURCES:
            for line in (HERE / area / f"requests_cc_{source}.jsonl").open():
                request = json.loads(line)
                if request["id"] not in eval_ids:
                    pool.append({**request, "source": source})
        train[area] = pool
        sft[area], more[area] = pick(area, pool, PER_AREA, rng, extra.get(area, 0))
    rows = [task_row(area, r) for area in AREAS for r in train[area]]
    (HERE / "train.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    pairs = zip(*(sft[area] for area in AREAS), strict=True)
    sft_rows = [task_row(area, r) for pair in pairs for area, r in zip(AREAS, pair, strict=True)]
    sft_rows += [task_row(area, r) for area in AREAS for r in more[area]]
    (HERE / "sft_spark_prompts.jsonl").write_text("".join(json.dumps(r) + "\n" for r in sft_rows))
    counts = {area: collections.Counter(r["source"] for r in train[area]) for area in AREAS}
    logger.info(f"\nwrote {len(rows)} train rows {counts} and {len(sft_rows)} SFT prompt rows")


if __name__ == "__main__":
    main()
