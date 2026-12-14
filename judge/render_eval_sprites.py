"""Sprite sheets of eval rollouts, solved or not: for each ``<id>-s<k>`` episode folder of a run (``patch.diff`` and
``result.json``, as ``eval_dungeon.py --patch_dir`` writes them), the new monster's or weapon's sprites drawn as the
judges see them (``sheet_rows``, ``build_drawing``), written beside it as ``sprite.png``, with ``sprite.json``:
``rendered``, ``subject``, ``equipped``, the rows' text the judges read beside the sheet and, when nothing renders,
``error``.

Run on a CPU node: ``python3 judge/render_eval_sprites.py RUN_DIR [...] [--sample 0] [--workers 16] [--force]``.
"""

from __future__ import annotations

import argparse
import json
import logging
import subprocess
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from build_rollout_pairs import SUBJECTS
from rollout_sprites import sheet_rows
from sprite_code import Rejected

# isort: split
from sprite_judge import build_drawing  # via sprite_code

logger = logging.getLogger(__name__)

# Each worker's scratch folder, outside any git tree (``git apply`` skips a patch inside one).
work_dir: Path | None = None


def _start_worker() -> None:
    global work_dir
    work_dir = Path(tempfile.mkdtemp(prefix="render-sprites-"))


def _render(episode: Path) -> dict:
    task_id, sample = episode.name.rsplit("-s", 1)
    area = task_id.split("-")[0]
    record = {"id": task_id, "sample": int(sample), "subject": SUBJECTS[area]}
    try:
        rows, _, equipped = sheet_rows(work_dir, episode, area, episode.name)
        drawing = build_drawing(rows)
        (episode / "sprite.png").write_bytes(drawing.sheet)
        record.update(rendered=True, equipped=equipped, rows=drawing.rows)
    except (RuntimeError, Rejected, subprocess.CalledProcessError, subprocess.TimeoutExpired) as err:
        record.update(rendered=False, equipped=None, error=str(err)[-500:])
    (episode / "sprite.json").write_text(json.dumps(record, indent=1) + "\n")
    return record


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="+", type=Path, help="run folders holding <id>-s<k> episode folders")
    parser.add_argument("--sample", type=int, default=None, help="only this sample index (default: every sample)")
    parser.add_argument("--workers", type=int, default=16)
    parser.add_argument("--force", action="store_true", help="redraw episodes that already have sprite.json")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    episodes = []
    for run in args.runs:
        for folder in sorted(p for p in run.iterdir() if (p / "patch.diff").is_file()):
            if args.sample is not None and not folder.name.endswith(f"-s{args.sample}"):
                continue
            if args.force or not (folder / "sprite.json").exists():
                episodes.append(folder)
    logger.info("rendering %d episode(s) with %d workers", len(episodes), args.workers)
    with ProcessPoolExecutor(args.workers, initializer=_start_worker) as pool:
        records = list(pool.map(_render, episodes))
    for run in args.runs:
        mine = [json.loads(p.read_text()) for p in run.glob("*/sprite.json")]
        mine = [r for r in mine if args.sample is None or r["sample"] == args.sample]
        drawn = sum(r["rendered"] for r in mine)
        logger.info("%s: %d/%d sprite sheets rendered", run.name, drawn, len(mine))
    failed = [r for r in records if not r["rendered"]]
    for r in failed[:10]:
        logger.info("  not rendered %s-s%d: %s", r["id"], r["sample"], r["error"][-160:])


if __name__ == "__main__":
    main()
