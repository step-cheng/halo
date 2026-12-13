"""Blind A/B sheets of rollout sprite sets, for hand-rating them and checking the reward judges against you.

Half of ``--count`` pairs hold two ``--policy`` rollouts of one ``--area`` task; the other half hold a policy
rollout and an ``--others`` rollout of it, or with ``--within`` two ``--others`` rollouts from different runs;
each pair from a different task where the rollouts allow, and with ``--prefer-solved`` pairs whose two rollouts
both solved first. A new monster's sprites are extracted as code (``extract_episode``); a new weapon's are what
the area's probe prints (``probe_episode``), as the reward reads them, or for a rollout that never equipped its
weapon the views it registered, drawn the same way (``registered_weapon_rows``; ``equipped: false`` in
``pairs.jsonl``). Either is drawn as the judges see it
(``build_drawing``); one that does not render is listed under ``skipped``, and a pair whose two sets are the same
is not used. Each model is A in half its pairs. ``index.html`` shows the judges' instructions for the area's
subject and each pair exactly as they get it (``build_state``: the request, then each drawing's row names and its
sheet, ``sheets/pair-NN-A.png``), and saves your picks as ``labels.csv``; ``pairs.jsonl`` is the key, which
``judge_sprites.py --pairs`` reads.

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

from judge_sprites import OUT
from rollout_sprites import extract_episode, probe_episode, registered_weapon_rows
from sprite_code import Rejected, load_rows

# isort: split
from sprite_judge import CRITERIA, TASKS, SpriteRow, build_drawing, build_state, request_line  # via sprite_code

SEED = 0
SUBJECTS = {"new_monsters": "monster", "new_weapons": "weapon"}  # the judges' subject of each area's sprites


def _area_tasks(paths: list[Path], area: str) -> dict[str, dict]:
    """The ``area`` tasks of the tasks files by id, each with its monster's or weapon's name and its request: the
    prompt on one line. Raises if two files give one id different prompts, since its rollouts would then
    answer different requests."""
    tasks, prompts = {}, {}
    for path in paths:
        for row in map(json.loads, path.read_text().splitlines()):
            if not row["id"].startswith(f"{area}-"):
                continue
            if prompts.setdefault(row["id"], row["prompt"]) != row["prompt"]:
                raise ValueError(f"{row['id']}: {path} gives it a different prompt than an earlier tasks file")
            name = json.loads(row["task"])["changes"][0]["params"]["names"][0]
            tasks[row["id"]] = {"id": row["id"], "name": name, "request": request_line(row["prompt"])}
    return tasks


def _task_id(episode: Path) -> str:
    """``new_monsters-lich`` for the episode folder ``new_monsters-lich-s3``."""
    return re.sub(r"-s\d+$", "", episode.name)


def _episodes(runs: list[Path], area: str) -> dict[str, list[Path]]:
    """Every ``area`` episode folder of ``runs``, by task id."""
    found: dict[str, list[Path]] = {}
    for run in runs:
        for episode in sorted(run.glob(f"{area}-*-s*")):
            found.setdefault(_task_id(episode), []).append(episode)
    return found


def _rollout_id(episode: Path) -> str:
    """``<source>/<run>/<episode>``, e.g. ``spark/spark-sft-v1-nebius/new_monsters-lich-s0``."""
    return "/".join(episode.parts[-3:])


def _solved(episode: Path) -> bool:
    return json.loads((episode / "result.json").read_text())["success"]


def _extract(work: Path, episode: Path, area: str, out: Path) -> dict:
    """The rollout's sheet rows, and what they came from written to ``out``: a new monster's sprite code
    (``sprites.py``), a new weapon's probe rows (``rows.json``). Raises if it does not render."""
    out.mkdir(parents=True, exist_ok=True)
    if area == "new_monsters":
        code = extract_episode(work, episode)
        rows = load_rows(code, _rollout_id(episode))
        (out / "sprites.py").write_text(code)
    else:
        printed = (probe_episode(work, episode, area).get("weapon") or {}).get("sprites")
        equipped = printed != []
        if not equipped:  # the hero still holds the pistol: draw the weapon the rollout registered
            printed = registered_weapon_rows(work, episode)
        if not isinstance(printed, list) or not printed:
            raise RuntimeError(f"the probe read no new weapon sprites: {printed}")
        rows = [SpriteRow.from_probe(row) for row in printed]
        (out / "rows.json").write_text(json.dumps(printed))
        return {
            "id": _rollout_id(episode),
            "dir": out,
            "rows": rows,
            "success": _solved(episode),
            "equipped": equipped,
        }
    return {"id": _rollout_id(episode), "dir": out, "rows": rows, "success": _solved(episode)}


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
    parser.add_argument("--area", choices=sorted(SUBJECTS), default="new_monsters")
    parser.add_argument("--within", action="store_true", help="pair others with others (across runs), not policy")
    parser.add_argument("--prefer-solved", action="store_true", help="take pairs whose rollouts both solved first")
    parser.add_argument("--out", type=Path, default=OUT / "rollout-pairs")
    args = parser.parse_args()

    labels = args.out / "labels.csv"
    if labels.exists() and any(row["preferred"].strip() for row in csv.DictReader(labels.open())):
        sys.exit(f"{labels} holds picks, which a rebuild would mismatch: move it away first")
    for sub in ("sprites", "sheets"):
        shutil.rmtree(args.out / sub, ignore_errors=True)
    tasks = _area_tasks(args.tasks, args.area)
    policy, others = _episodes(args.policy, args.area), _episodes(args.others, args.area)
    missing = sorted((set(policy) | set(others) if args.within else set(policy)) - set(tasks))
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
                rendered[episode] = _extract(work, episode, args.area, folder)
            except (RuntimeError, Rejected, subprocess.CalledProcessError) as err:
                detail = err.stderr.decode().strip() if isinstance(err, subprocess.CalledProcessError) else err
                skipped.append({"rollout": _rollout_id(episode), "reason": str(detail)})
                rendered[episode] = None
        return rendered[episode]

    picked: list[tuple[str, str, dict, dict]] = []
    used: set[str] = set()

    def across_runs(i: str) -> list[tuple[Path, Path]]:
        return [(x, y) for x, y in itertools.combinations(others[i], 2) if x.parent != y.parent]

    second_half = (
        ("other-other", across_runs, [i for i in others if across_runs(i)])
        if args.within
        else (
            "policy-other",
            lambda i: list(itertools.product(policy[i], others[i])),
            [i for i in policy if i in others],
        )
    )
    plans = (  # (kind of pair, its candidate episode pairs for a task id, the task ids that have any)
        (
            "policy-policy",
            lambda i: list(itertools.combinations(policy[i], 2)),
            [i for i in policy if len(policy[i]) > 1],
        ),
        second_half,
    )

    def both_solved(option: tuple[Path, Path]) -> bool:
        return args.prefer_solved and all(map(_solved, option))

    for (match, candidates, ids), quota in zip(plans, (args.count // 2, args.count - args.count // 2), strict=True):
        rng.shuffle(ids)
        # tasks no pair holds yet come first, and before them with --prefer-solved those with a both-solved pair
        ids.sort(key=lambda i: (not any(map(both_solved, candidates(i))), i in used))
        taken = 0
        for task_id in ids:
            if taken == quota:
                break
            options = candidates(task_id)
            rng.shuffle(options)
            options.sort(key=lambda option: not both_solved(option))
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
    (args.out / "sheets").mkdir(parents=True, exist_ok=True)
    rows, sections = [], []
    for n, (match, task_id, x, y) in enumerate(picked, 1):
        a, b = (y, x) if swaps[match].pop() else (x, y)
        pair = f"pair-{n:02d}"
        rows.append({
            "pair": pair, "subject": SUBJECTS[args.area], "kind": tasks[task_id]["name"].replace("_", " "),
            "request": tasks[task_id]["request"],
            "match": match, "a": a["id"], "b": b["id"], "a_success": a["success"], "b_success": b["success"],
            **{f"{k}_equipped": side["equipped"] for k, side in (("a", a), ("b", b)) if "equipped" in side},
            "a_dir": str(a["dir"].relative_to(args.out)), "b_dir": str(b["dir"].relative_to(args.out)),
        })  # fmt: skip
        drawings, files = [], {}
        for side, label in ((a, "A"), (b, "B")):  # named by pair and side, so no path gives the model away
            drawings.append(build_drawing(side["rows"]))
            (args.out / "sheets" / f"{pair}-{label}.png").write_bytes(drawings[-1].sheet)
            files[f"data:image/png;base64,{base64.b64encode(drawings[-1].sheet).decode()}"] = (
                f"sheets/{pair}-{label}.png"
            )
        state = build_state(tasks[task_id]["request"], *drawings)
        sections.append(SECTION.format(pair=pair, state=_judge_view(state, files)))

    (args.out / "pairs.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (args.out / "skipped.jsonl").write_text("".join(json.dumps(r) + "\n" for r in skipped))
    labels.write_text("pair,preferred\n" + "".join(f"{r['pair']},\n" for r in rows))
    tokens = [[r["pair"], hashlib.sha1(f"{r['a']}|{r['b']}".encode()).hexdigest()[:12]] for r in rows]
    criteria = "; ".join(f"{k}: {html.escape(v)}" for k, v in CRITERIA.items())
    page = INDEX.format(
        task=html.escape(TASKS[SUBJECTS[args.area]]),
        criteria=criteria,
        sections="\n".join(sections),
        pairs=json.dumps(tokens),
    )
    (args.out / "index.html").write_text(page)
    counts = {m: sum(r["match"] == m for r in rows) for m, _, _ in plans}
    print(f"{len(rows)} pairs {counts}, {len(skipped)} rollouts skipped -> {args.out}")  # noqa: T201 (the run summary)
    for s in skipped:
        print(f"  skipped {s['rollout']}: {s['reason'][:200]}")  # noqa: T201


if __name__ == "__main__":
    main()
