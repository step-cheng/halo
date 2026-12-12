"""Blind A/B sheets of rollout sprite sets, for hand-rating them and checking the reward judges against you.

Half of ``--count`` pairs hold two ``--policy`` rollouts of one monster task, half a policy rollout and an
``--others`` rollout of it, each pair from a different monster where the rollouts allow. A rollout's sprites
are extracted (``extract_episode``) and drawn as the judges see them (``build_sheet``); one that does not
render is listed under ``skipped``, and a pair whose two sets are the same is not used. ``pairs/pair-NN.png``
holds A on the left and B on the right, each model on each side in half its pairs. ``index.html`` shows the
judges' instructions and each pair exactly as they get it (``build_state``: the request, then each drawing's
row names and its sheet, ``sheets/pair-NN-A.png``), and saves your picks as ``labels.csv``;
``pairs.jsonl`` is the key, which ``judge_sprites.py --pairs`` reads.

Run: ``python3 judge/build_rollout_pairs.py --tasks TASKS.jsonl [...] --policy RUN [...] --others RUN [...]``.
"""

from __future__ import annotations

import argparse
import base64
import csv
import hashlib
import html
import itertools
import json
import random
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "sprites"))
from extract_few_shot import extract_episode  # noqa: E402
from judge_sprites import CRITERIA, OUT, SEPARATOR, TASK, build_sheet, build_state, encode_png  # noqa: E402
from sprite_code import Rejected, load_rows  # noqa: E402

SEED = 0
GLYPH_SCALE = 8  # image pixels per pixel of the A and B labels
GLYPHS = {
    "A": (" ### ", "#   #", "#   #", "#####", "#   #", "#   #", "#   #"),
    "B": ("#### ", "#   #", "#   #", "#### ", "#   #", "#   #", "#### "),
}
GAP = 24  # image pixels between A and B
PAD = (255, 255, 255, 255)
INK = (30, 30, 30, 255)


def _monster_tasks(paths: list[Path]) -> dict[str, dict]:
    """The new-monster tasks of the tasks files by id, each with its monster's name and its request: the
    prompt on one line. Raises if two files give one id different prompts, since its rollouts would then
    answer different requests."""
    tasks, prompts = {}, {}
    for path in paths:
        for row in map(json.loads, path.read_text().splitlines()):
            if not row["id"].startswith("new_monsters-"):
                continue
            if prompts.setdefault(row["id"], row["prompt"]) != row["prompt"]:
                raise ValueError(f"{row['id']}: {path} gives it a different prompt than an earlier tasks file")
            name = json.loads(row["task"])["changes"][0]["params"]["names"][0]
            tasks[row["id"]] = {"id": row["id"], "name": name, "request": " ".join(row["prompt"].split())}
    return tasks


def _task_id(episode: Path) -> str:
    """``new_monsters-lich`` for the episode folder ``new_monsters-lich-s3``."""
    return re.sub(r"-s\d+$", "", episode.name)


def _episodes(runs: list[Path]) -> dict[str, list[Path]]:
    """Every new-monster episode folder of ``runs``, by task id."""
    found: dict[str, list[Path]] = {}
    for run in runs:
        for episode in sorted(run.glob("new_monsters-*-s*")):
            found.setdefault(_task_id(episode), []).append(episode)
    return found


def _rollout_id(episode: Path) -> str:
    """``<source>/<run>/<episode>``, e.g. ``spark/spark-sft-v1-nebius/new_monsters-lich-s0``."""
    return "/".join(episode.parts[-3:])


def _extract(work: Path, name: str, episode: Path, out: Path) -> dict:
    """The rollout's sprite code, written to ``out``, and its sheet rows; raises if it does not render."""
    info = extract_episode(work, name, episode)
    rows = load_rows(info["code"], _rollout_id(episode))
    out.mkdir(parents=True, exist_ok=True)
    (out / "sprites.py").write_text(info["code"])
    success = json.loads((episode / "result.json").read_text())["success"]
    return {"id": _rollout_id(episode), "dir": out, "rows": rows, "success": success}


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
.judge {{ background: #f6f6f6; border: 1px solid #ddd; padding: .5em 1em; }}
.judge p {{ font-family: monospace; white-space: pre-wrap; }}
.drawings {{ display: flex; flex-wrap: wrap; gap: 2em; align-items: flex-start; }}
.drawings > div {{ flex: 1 1 30em; }}
pre {{ white-space: pre-wrap; }}
label {{ margin-right: 1.5em; font-size: 1.1em; }}
#bar {{ position: sticky; top: 0; background: #fff; padding: .5em 0; border-bottom: 1px solid #ccc; z-index: 1; }}
</style></head><body>
<div id="bar"><b>Which drawing better matches the request?</b> Each grey box is exactly what the judges get:
the text and images below, in order (A first, shown left; B second, shown right). They see every pair in both
orders. Picks are kept in this browser. <button onclick="save()">Download labels.csv</button>
<span id="count"></span></div>
<details open><summary><b>The judges' instructions</b> (sent with every pair)</summary>
<pre class="judge">{task}</pre>
<p>The answer is a choice between: {criteria}</p></details>
{sections}
<script>
const pairs = {pairs};  // [pair, token]: a pick is stored under its two rollouts, so a rebuild never inherits it
const tokens = Object.fromEntries(pairs);
const key = p => "sprite-pairs:" + tokens[p];
function count() {{
  const done = pairs.filter(([p]) => localStorage.getItem(key(p))).length;
  document.getElementById("count").textContent = done + " / " + pairs.length + " picked";
}}
for (const [p] of pairs) {{
  const v = localStorage.getItem(key(p));
  if (v) document.querySelector(`input[name="${{p}}"][value="${{v}}"]`).checked = true;
  for (const r of document.querySelectorAll(`input[name="${{p}}"]`))
    r.onchange = () => {{ localStorage.setItem(key(p), r.value); count(); }};
}}
count();
function save() {{
  const lines = pairs.map(([p]) => p + "," + (localStorage.getItem(key(p)) || ""));
  const csv = "pair,preferred\\n" + lines.join("\\n") + "\\n";
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([csv], {{type: "text/csv"}}));
  a.download = "labels.csv";
  a.click();
}}
</script></body></html>
"""

SECTION = """<section><h2>{pair}</h2>
<div class="judge">{state}</div><p>
<label><input type="radio" name="{pair}" value="A"> A</label>
<label><input type="radio" name="{pair}" value="B"> B</label>
<label><input type="radio" name="{pair}" value="tie"> tie</label></p></section>"""


def _judge_view(state: list, files: dict[str, str]) -> str:
    """The HTML of a Decisions API ``state``, with each image shown from its file in ``files`` (by data URL):
    the request, then the two drawings side by side, each its rows' text over its sheet."""
    request, *drawings = state
    if not isinstance(request, str) or len(drawings) != 4 or not all(isinstance(t, str) for t in drawings[::2]):
        raise ValueError("build_state no longer gives the request, then text and an image per drawing")
    columns = [
        f'<div><p>{html.escape(text)}</p><img src="{files[image["image_url"]["url"]]}" alt=""></div>'
        for text, image in zip(drawings[::2], drawings[1::2], strict=True)
    ]
    return f'<p>{html.escape(request)}</p><div class="drawings">{"".join(columns)}</div>'


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tasks", type=Path, nargs="+", required=True, help="tasks JSONL files of the runs")
    parser.add_argument("--policy", type=Path, nargs="+", required=True, help="run folders of the trained model")
    parser.add_argument("--others", type=Path, nargs="+", required=True, help="run folders of another model")
    parser.add_argument("--count", type=int, default=40, help="pairs to build, half of them policy vs policy")
    parser.add_argument("--out", type=Path, default=OUT / "rollout-pairs")
    args = parser.parse_args()

    labels = args.out / "labels.csv"
    if labels.exists() and any(row["preferred"].strip() for row in csv.DictReader(labels.open())):
        sys.exit(f"{labels} holds picks, which a rebuild would mismatch: move it away first")
    for sub in ("sprites", "pairs", "sheets"):
        shutil.rmtree(args.out / sub, ignore_errors=True)
    tasks = _monster_tasks(args.tasks)
    policy, others = _episodes(args.policy), _episodes(args.others)
    missing = sorted(set(policy) - set(tasks))
    if missing:
        sys.exit(f"no tasks file holds the prompt of {missing}")
    rng = random.Random(SEED)
    work = Path(tempfile.mkdtemp(prefix="rollout_pairs_"))
    rendered: dict[Path, dict | None] = {}
    skipped = []

    def render(episode: Path) -> dict | None:
        if episode not in rendered:
            folder = args.out / "sprites" / _rollout_id(episode).replace("/", "__")
            try:
                rendered[episode] = _extract(work, tasks[_task_id(episode)]["name"], episode, folder)
            except (RuntimeError, Rejected, subprocess.CalledProcessError) as err:
                detail = err.stderr.decode().strip() if isinstance(err, subprocess.CalledProcessError) else err
                skipped.append({"rollout": _rollout_id(episode), "reason": str(detail)})
                rendered[episode] = None
        return rendered[episode]

    picked: list[tuple[str, str, dict, dict]] = []
    used: set[str] = set()
    plans = (  # (kind of pair, its candidate episode pairs for a task id, the task ids that have any)
        (
            "policy-policy",
            lambda i: list(itertools.combinations(policy[i], 2)),
            [i for i in policy if len(policy[i]) > 1],
        ),
        ("policy-other", lambda i: list(itertools.product(policy[i], others[i])), [i for i in policy if i in others]),
    )
    for (match, candidates, ids), quota in zip(plans, (args.count // 2, args.count - args.count // 2), strict=True):
        rng.shuffle(ids)
        ids.sort(key=lambda i: i in used)  # monsters no pair holds yet come first
        taken = 0
        for task_id in ids:
            if taken == quota:
                break
            options = candidates(task_id)
            rng.shuffle(options)
            for first, second in options:
                x, y = render(first), render(second)
                if x and y and x["rows"] != y["rows"]:
                    picked.append((match, task_id, x, y))
                    used.add(task_id)
                    taken += 1
                    break
        if taken < quota:
            print(f"only {taken} of {quota} {match} pairs: the rollouts allow no more")  # noqa: T201
    shutil.rmtree(work)

    # each kind of pair shows its first rollout as A in exactly half its pairs, so neither model has a side
    swaps = {}
    for match, _, _ in plans:
        n = sum(p[0] == match for p in picked)
        swaps[match] = [True] * (n // 2) + [False] * (n - n // 2)
        rng.shuffle(swaps[match])
    rng.shuffle(picked)
    for sub in ("pairs", "sheets"):
        (args.out / sub).mkdir(parents=True, exist_ok=True)
    rows, sections = [], []
    for n, (match, task_id, x, y) in enumerate(picked, 1):
        a, b = (y, x) if swaps[match].pop() else (x, y)
        pair = f"pair-{n:02d}"
        rows.append({
            "pair": pair, "kind": tasks[task_id]["name"].replace("_", " "), "request": tasks[task_id]["request"],
            "match": match, "a": a["id"], "b": b["id"], "a_success": a["success"], "b_success": b["success"],
            "a_dir": str(a["dir"].relative_to(args.out)), "b_dir": str(b["dir"].relative_to(args.out)),
        })  # fmt: skip
        sheet = _pair_sheet(build_sheet(a["rows"]), build_sheet(b["rows"]))
        (args.out / "pairs" / f"{pair}.png").write_bytes(sheet)
        sheets, files = {}, {}
        for side, label in ((a, "A"), (b, "B")):  # named by pair and side, so no path gives the model away
            sheets[side["id"]] = encode_png(build_sheet(side["rows"]))
            (args.out / "sheets" / f"{pair}-{label}.png").write_bytes(sheets[side["id"]])
            url = f"data:image/png;base64,{base64.b64encode(sheets[side['id']]).decode()}"
            files[url] = f"sheets/{pair}-{label}.png"
        kind = rows[-1]["kind"]
        sides = tuple({"folder": side["id"], "kind": kind, "rows": side["rows"]} for side in (a, b))
        state = build_state(sides, {kind: tasks[task_id]["request"]}, sheets)
        sections.append(SECTION.format(pair=pair, state=_judge_view(state, files)))

    (args.out / "pairs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (args.out / "skipped.jsonl").write_text("".join(json.dumps(r) + "\n" for r in skipped))
    labels.write_text("pair,preferred\n" + "".join(f"{r['pair']},\n" for r in rows))
    tokens = [[r["pair"], hashlib.sha1(f"{r['a']}|{r['b']}".encode()).hexdigest()[:12]] for r in rows]
    criteria = "; ".join(f"{k}: {html.escape(v)}" for k, v in CRITERIA.items())
    page = INDEX.format(
        task=html.escape(TASK), criteria=criteria, sections="\n".join(sections), pairs=json.dumps(tokens)
    )
    (args.out / "index.html").write_text(page)
    counts = {m: sum(r["match"] == m for r in rows) for m, _, _ in plans}
    print(f"{len(rows)} pairs {counts}, {len(skipped)} rollouts skipped -> {args.out}")  # noqa: T201 (the run summary)
    for s in skipped:
        print(f"  skipped {s['rollout']}: {s['reason'][:200]}")  # noqa: T201


if __name__ == "__main__":
    main()
