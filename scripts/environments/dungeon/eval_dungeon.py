"""Halo's eval_env.py on the ``dungeon_swe`` environment, plus prompt files and playable patches.

Run inside the Halo image from the repo root. Every eval_env.py flag passes through
(``--training_config`` included); this wrapper adds:
  --prompts PATH...   .md files or folders of them, one example each (id = file name), in place
                      of --dataset
  --tasks FILE        a JSONL of task rows (python -m scripts.environments.dungeon.tasks_cli generate), in place of
                      --dataset: each episode is graded by the task grader
  --patch_dir DIR     after the eval, write DIR/<id>-s<sample>/patch.diff and result.json for
                      every episode, for ``game/tools/sandbox.py try DIR/<id>-s<sample>``
  --request_timeout S seconds one model turn may take (default 600; eval_env.py has no flag for it and
                      uses 180 without a --training_config, which cuts long reasoning turns of a dense
                      model under load)

    python scripts/environments/dungeon/eval_dungeon.py --prompts prompts/prototyping/snake.md \\
        --base_url http://localhost:8000/v1 --model meta-models/Muse-Glimmer-30B \\
        --max_turns 40 --env_kwargs '{"reasoning_effort": "high"}' --num_samples 4 \\
        --patch_dir runs/snake-glimmer-v1
"""

import argparse
import json
import re
import sys
import tempfile
from pathlib import Path

from halo.entrypoints import eval_contract
from halo.environments.tasks.dungeon.environment import BASE_COMMIT_KEY, GRADE_KEY, PATCH_KEY
from scripts.environments.inference import eval_env


def write_prompt_dataset(paths: list[str], dest: Path) -> int:
    files = []
    for name in paths:
        path = Path(name)
        files += sorted(path.glob("*.md")) if path.is_dir() else [path]
    if not files:
        raise SystemExit(f"--prompts found no .md files in {paths}")
    with open(dest, "w", encoding="utf-8") as out:
        for file in files:
            row = {"id": file.stem, "prompt": file.read_text(encoding="utf-8")}
            out.write(json.dumps(row) + "\n")
    return len(files)


def export_patches(trajectories: Path, patch_dir: Path) -> int:
    """One folder per episode in a trajectories JSONL written by the eval."""
    count = 0
    with open(trajectories, encoding="utf-8") as lines:
        for line in lines:
            record = json.loads(line)
            info = record.get("info") or {}
            if record.get("type") != "episode" or PATCH_KEY not in info:
                continue
            name = re.sub(r"[^\w.-]", "_", str(record.get("id") or record["index"]))
            folder = patch_dir / f"{name}-s{record['sample_index']}"
            folder.mkdir(parents=True, exist_ok=True)
            (folder / "patch.diff").write_text(info[PATCH_KEY], encoding="utf-8")
            result = {
                "id": record.get("id"),
                "sample_index": record["sample_index"],
                "base_commit": info.get(BASE_COMMIT_KEY),
                "reward": record.get("reward"),
                "success": record.get("success"),
                "grade": info.get(GRADE_KEY),
                "stats": record.get("stats"),
            }
            (folder / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
            count += 1
    return count


def main() -> None:
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--prompts", nargs="+")
    parser.add_argument("--tasks", type=Path)
    parser.add_argument("--patch_dir", type=Path)
    parser.add_argument("--request_timeout", type=float, default=600.0)
    ours, rest = parser.parse_known_args()
    eval_contract.REQUEST_TIMEOUT_SECONDS = ours.request_timeout  # read when the rollout config is built

    with tempfile.TemporaryDirectory() as tmp:
        if ours.prompts and ours.tasks:
            raise SystemExit("pass --prompts or --tasks, not both")
        if ours.prompts:
            dataset = Path(tmp) / "prompts.jsonl"
            write_prompt_dataset(ours.prompts, dataset)
            rest += ["--dataset", str(dataset), "--split", "train"]
        if ours.tasks:
            rest += ["--dataset", str(ours.tasks.resolve()), "--split", "train", "--context_fields", "task"]
        if "--env_type" not in rest and "--training_config" not in rest:
            rest += ["--env_type", "dungeon_swe"]
        trajectories = None
        if ours.patch_dir:
            if "--save_trajectories" in rest:
                trajectories = Path(rest[rest.index("--save_trajectories") + 1])
            else:
                trajectories = ours.patch_dir / "trajectories.jsonl"
                rest += ["--save_trajectories", str(trajectories)]
        sys.argv = [sys.argv[0], *rest]
        eval_env.main()

    if ours.patch_dir:
        count = export_patches(trajectories, ours.patch_dir)
        print(f"wrote {count} episode folder(s) under {ours.patch_dir}")


if __name__ == "__main__":
    main()
