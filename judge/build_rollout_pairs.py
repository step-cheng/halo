"""Blind A/B sheets of rollout sprite sets, for hand-rating them and checking the reward judges against you.

For each monster task in ``--tasks``, every rollout of it in the ``--anchor`` run and the ``--others`` runs
has the sprites it added extracted (``extract_episode``) and drawn as the judges see them (``build_sheet``);
a rollout whose sprites do not render is listed under ``skipped``. Each anchor rollout is paired with every
other rendered rollout of its monster whose sprites differ, in a random order: ``pairs/pair-NN.png`` holds
A on the left and B on the right. ``index.html`` shows each pair with its request and saves your
picks as ``labels.csv``; ``pairs.jsonl`` is the key, read by ``judge_sprites.py --pairs``.

Run: ``python3 judge/build_rollout_pairs.py --tasks TASKS.jsonl --anchor RUN --others RUN [RUN ...]``.
"""

from __future__ import annotations

import argparse
import csv
import html
import json
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE / "sprites"), str(HERE.parent / "data/sprites")]
from check_sprites import Rejected  # noqa: E402
from extract_few_shot import extract_episode  # noqa: E402
from judge_sprites import OUT, SEPARATOR, build_sheet, encode_png, load_animations  # noqa: E402

SEED = 0
MAX_COUNT_LINE = 60  # the longest closing "Add 2 dire wolves to the start of the game." paragraph
GLYPH_SCALE = 8  # image pixels per pixel of the A and B labels
GLYPHS = {
    "A": (" ### ", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"),
    "B": ("#### ", "#   #", "#   #", "#### ", "#   #", "#   #", "#### "),
}
GAP = 24  # image pixels between A and B
PAD = (255, 255, 255, 255)
INK = (30, 30, 30, 255)


def _monster_tasks(path: Path) -> list[dict]:
    """The new-monster tasks of a tasks file, each with its monster's name and its request: the prompt
    without its closing paragraph, which only says how many to add."""
    tasks = []
    for row in map(json.loads, path.read_text().splitlines()):
        if not row["id"].startswith("new_monsters-"):
            continue
        name = json.loads(row["task"])["changes"][0]["params"]["names"][0]
        *request, count = row["prompt"].strip().split("\n\n")
        if "\n" in count or len(count) > MAX_COUNT_LINE:
            raise ValueError(f"{row['id']}: the prompt does not end in a one-line count paragraph: {count!r}")
        tasks.append({"id": row["id"], "name": name, "request": " ".join(" ".join(request).split())})
    return tasks


def _rollout_id(episode: Path) -> str:
    """``<source>/<run>/<episode>``, e.g. ``spark/spark-sft-v1-nebius/new_monsters-lich-s0``."""
    return "/".join(episode.parts[-3:])


def _extract(work: Path, name: str, episode: Path, out: Path) -> dict:
    """The rollout's sprite code, written to ``out``, and its animations; raises if it does not render."""
    info = extract_episode(work, name, episode)
    animations = load_animations(info["code"], _rollout_id(episode))
    out.mkdir(parents=True, exist_ok=True)
    (out / "sprites.py").write_text(info["code"])
    success = json.loads((episode / "result.json").read_text())["success"]
    return {"id": _rollout_id(episode), "dir": out, "animations": animations, "success": success}


def _label(letter: str, width: int) -> list[list[tuple]]:
    """A white band ``width`` wide with ``letter`` drawn centred in it."""
    glyph = GLYPHS[letter]
    height = (len(glyph) + 4) * GLYPH_SCALE
    rows = [[PAD] * width for _ in range(height)]
    left = (width - len(glyph[0]) * GLYPH_SCALE) // 2
    for gy, line in enumerate(glyph):
        for gx, ch in enumerate(line):
            if ch == "#":
                for y in range((gy + 2) * GLYPH_SCALE, (gy + 3) * GLYPH_SCALE):
                    rows[y][left + gx * GLYPH_SCALE : left + (gx + 1) * GLYPH_SCALE] = [INK] * GLYPH_SCALE
    return rows


def _pair_sheet(a: list[list[tuple]], b: list[list[tuple]]) -> bytes:
    """A's sheet left of B's, each under its letter, split by a dark grey bar."""
    columns = []
    for letter, sheet in (("A", a), ("B", b)):
        width = len(sheet[0])
        columns.append(_label(letter, width) + sheet)
    height = max(len(c) for c in columns)
    columns = [c + [[PAD] * len(c[0]) for _ in range(height - len(c))] for c in columns]
    return encode_png([ra + [SEPARATOR] * GAP + rb for ra, rb in zip(*columns, strict=True)])


INDEX = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Sprite pairs</title>
<style>
body {{ font-family: sans-serif; margin: 2em; max-width: 1400px; }}
section {{ border-top: 1px solid #ccc; padding: 1em 0; }}
img {{ max-width: 100%; image-rendering: pixelated; }}
.request {{ color: #333; max-width: 70em; }}
label {{ margin-right: 1.5em; font-size: 1.1em; }}
#bar {{ position: sticky; top: 0; background: #fff; padding: .5em 0; border-bottom: 1px solid #ccc; }}
</style></head><body>
<div id="bar"><b>Which drawing better matches the requested look, as pixel art?</b> A is left, B is right.
Picks are kept in this browser. <button onclick="save()">Download labels.csv</button> <span id="count"></span></div>
{sections}
<script>
const pairs = {pairs};
const key = p => "sprite-pairs:" + p;
function count() {{
  const done = pairs.filter(p => localStorage.getItem(key(p))).length;
  document.getElementById("count").textContent = done + " / " + pairs.length + " picked";
}}
for (const p of pairs) {{
  const v = localStorage.getItem(key(p));
  if (v) document.querySelector(`input[name="${{p}}"][value="${{v}}"]`).checked = true;
  for (const r of document.querySelectorAll(`input[name="${{p}}"]`))
    r.onchange = () => {{ localStorage.setItem(key(p), r.value); count(); }};
}}
count();
function save() {{
  const csv = "pair,preferred\\n" + pairs.map(p => p + "," + (localStorage.getItem(key(p)) || "")).join("\\n") + "\\n";
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([csv], {{type: "text/csv"}}));
  a.download = "labels.csv";
  a.click();
}}
</script></body></html>
"""

SECTION = """<section><h2>{pair} &middot; {kind}</h2><p class="request"><b>Requested:</b> {request}</p>
<img src="pairs/{pair}.png" alt="{pair}"><p>
<label><input type="radio" name="{pair}" value="A"> A</label>
<label><input type="radio" name="{pair}" value="B"> B</label>
<label><input type="radio" name="{pair}" value="tie"> tie</label></p></section>"""


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tasks", type=Path, required=True, help="tasks JSONL of the anchor run")
    parser.add_argument("--anchor", type=Path, required=True, help="run folder whose rollouts every pair holds")
    parser.add_argument("--others", type=Path, nargs="+", required=True, help="run folders to pair them with")
    parser.add_argument("--out", type=Path, default=OUT / "rollout-pairs")
    args = parser.parse_args()

    labels = args.out / "labels.csv"
    if labels.exists() and any(row["preferred"].strip() for row in csv.DictReader(labels.open())):
        sys.exit(f"{labels} holds picks, which a rebuild would mismatch: move it away first")
    for sub in ("sprites", "pairs"):
        shutil.rmtree(args.out / sub, ignore_errors=True)
    rng = random.Random(SEED)
    work = Path(tempfile.mkdtemp(prefix="rollout_pairs_"))
    rows, skipped = [], []
    for task in _monster_tasks(args.tasks):
        rendered = {}
        for run in (args.anchor, *args.others):
            for episode in sorted(run.glob(f"{task['id']}-s*")):
                folder = args.out / "sprites" / _rollout_id(episode).replace("/", "__")
                try:
                    rendered[episode] = _extract(work, task["name"], episode, folder)
                except (RuntimeError, Rejected, subprocess.CalledProcessError) as err:
                    detail = err.stderr.decode().strip() if isinstance(err, subprocess.CalledProcessError) else err
                    skipped.append({"rollout": _rollout_id(episode), "reason": str(detail)})
        anchors = [r for e, r in rendered.items() if e.parent == args.anchor]
        for anchor in anchors:
            for other in rendered.values():
                if other is anchor or other["animations"] == anchor["animations"]:
                    continue
                a, b = (anchor, other) if rng.random() < 0.5 else (other, anchor)
                pair = f"pair-{len(rows) + 1:02d}"
                kind = task["name"].replace("_", " ")
                rows.append({
                    "pair": pair, "kind": kind, "request": task["request"],
                    "a": a["id"], "b": b["id"], "a_success": a["success"], "b_success": b["success"],
                    "a_dir": str(a["dir"].relative_to(args.out)), "b_dir": str(b["dir"].relative_to(args.out)),
                })  # fmt: skip
                (args.out / "pairs").mkdir(parents=True, exist_ok=True)
                sheet = _pair_sheet(build_sheet(a["animations"]), build_sheet(b["animations"]))
                (args.out / "pairs" / f"{pair}.png").write_bytes(sheet)
    shutil.rmtree(work)

    (args.out / "pairs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (args.out / "skipped.jsonl").write_text("".join(json.dumps(r) + "\n" for r in skipped))
    labels.write_text("pair,preferred\n" + "".join(f"{r['pair']},\n" for r in rows))
    sections = "\n".join(
        SECTION.format(pair=r["pair"], kind=html.escape(r["kind"]), request=html.escape(r["request"])) for r in rows
    )
    (args.out / "index.html").write_text(INDEX.format(sections=sections, pairs=json.dumps([r["pair"] for r in rows])))
    print(f"{len(rows)} pairs, {len(skipped)} rollouts skipped -> {args.out}")  # noqa: T201 (the run summary)
    for s in skipped:
        print(f"  skipped {s['rollout']}: {s['reason'][:200]}")  # noqa: T201


if __name__ == "__main__":
    main()
