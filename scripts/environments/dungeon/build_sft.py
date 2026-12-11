"""Rejection-sample dungeon rollouts into SFT rows: keep the episodes the task grader solved, leave every trajectory.

    python scripts/environments/dungeon/build_sft.py --run spark=$RESULTS/rollouts/spark/spark-sft-v1-nebius \
        --run glimmer=$RESULTS/rollouts/glimmer/glimmer-rs-v1 --out $RESULTS/datasets/sft/dungeon-rs-v1

Each run folder gets accepted.jsonl, one line per kept episode with its rollout details. The out folder gets
<source>.jsonl per source and all.jsonl: messages in the OpenAI tool-use shape with each turn's reasoning_content,
plus the run's tools and the episode's reasoning_effort, for SFT with tools_field and reasoning_effort_field.
"""

import argparse
import ast
import collections
import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

TRAJECTORY_FILES = ("trajectories.jsonl", "trajectories.jsonl.partial")


def read_run(folder: Path) -> tuple[dict, list[dict]]:
    """The run's meta line and episodes, from its finished trajectory file or, for a stopped run, the partial one."""
    path = next((folder / name for name in TRAJECTORY_FILES if (folder / name).exists()), None)
    if path is None:
        raise SystemExit(f"no trajectory file in {folder}: run the eval with --save_trajectories or --save_partial")
    lines = [json.loads(line) for line in path.open() if line.strip()]
    meta = next((x for x in lines if x.get("type") == "meta"), {})
    return meta, [x for x in lines if x.get("type") == "episode"]


def grade_of(episode: dict) -> dict:
    grade = (episode.get("info") or {}).get("dungeon_grade")
    return json.loads(grade) if isinstance(grade, str) else grade or {}


def verdict(episode: dict) -> str | None:
    """Why the episode is rejected, or None to keep it: only a solve with no lost turn trains."""
    if episode.get("generation_error"):
        return "generation_error"
    if (episode.get("info") or {}).get("error"):
        return "lost_turn"
    solved = bool(grade_of(episode).get("solved"))
    if bool(episode.get("success")) != solved:
        raise SystemExit(f"{episode['id']} s{episode['sample_index']}: success and dungeon_grade.solved disagree")
    return None if solved else "unsolved"


def tool_calls(raw) -> list[dict]:
    """Calls as the chat templates take them: arguments as JSON text."""
    calls = ast.literal_eval(raw) if isinstance(raw, str) else raw or []
    return [
        {
            "id": c["id"],
            "type": "function",
            "function": {
                "name": c["function"]["name"],
                "arguments": c["function"]["arguments"]
                if isinstance(c["function"]["arguments"], str)
                else json.dumps(c["function"]["arguments"]),
            },
        }
        for c in calls
    ]


def sft_messages(episode: dict) -> list[dict]:
    out = []
    for m in episode["messages"]:
        role = m["role"]
        if role == "assistant":
            msg = {"role": role, "content": m.get("content") or ""}
            reasoning = m.get("reasoning_content") or m.get("thinking")
            if reasoning:
                msg["reasoning_content"] = reasoning
            if m.get("tool_calls"):
                msg["tool_calls"] = tool_calls(m["tool_calls"])
            out.append(msg)
        elif role == "tool":
            out.append(
                {
                    "role": role,
                    "content": m.get("content") or "",
                    "tool_call_id": m.get("tool_call_id"),
                    "name": m.get("name"),
                }
            )
        else:
            out.append({"role": role, "content": m.get("content") or ""})
    return out


def details(episode: dict, run: Path, source: str) -> dict:
    stats = episode.get("stats") or {}
    reasoning = [
        len(m.get("reasoning_content") or m.get("thinking") or "")
        for m in episode["messages"]
        if m["role"] == "assistant"
    ]
    return {
        "source": source,
        "run": str(run),
        "id": episode["id"],
        "sample_index": episode["sample_index"],
        "score": grade_of(episode).get("score"),
        "turns": stats.get("generations"),
        "tool_calls": stats.get("tool_calls"),
        "tool_mix": (episode.get("info") or {}).get("tool_call_counts"),
        "completion_tokens": stats.get("completion_tokens"),
        "prompt_tokens": stats.get("prompt_tokens"),
        "reasoning_chars": sum(reasoning),
        "reasoning_turns": sum(c > 0 for c in reasoning),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--run", action="append", required=True, help="source=run_folder; repeat per run")
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")

    rows: dict[str, list[dict]] = collections.defaultdict(list)
    for spec in args.run:
        source, folder = spec.split("=", 1)
        folder = Path(folder)
        meta, episodes = read_run(folder)
        effort = (meta.get("env_kwargs") or {}).get("reasoning_effort")
        reasons = collections.Counter()
        kept = []
        for e in episodes:
            reason = verdict(e)
            reasons[reason or "accepted"] += 1
            if reason is None:
                kept.append(details(e, folder, source))
                rows[source].append(
                    {
                        "messages": sft_messages(e),
                        "tools": meta.get("tools") or [],
                        "reasoning_effort": e.get("reasoning_effort") or effort,
                        "source": source,
                        "id": e["id"],
                        "sample_index": e["sample_index"],
                    }
                )
        (folder / "accepted.jsonl").write_text("".join(json.dumps(k) + "\n" for k in kept))
        logger.info(f"{source} {folder}: {len(episodes)} episodes {dict(reasons)}")

    args.out.mkdir(parents=True, exist_ok=True)
    for source, rs in rows.items():
        (args.out / f"{source}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rs))
    every = [r for rs in rows.values() for r in rs]
    (args.out / "all.jsonl").write_text("".join(json.dumps(r) + "\n" for r in every))
    by_area = collections.Counter((r["source"], r["id"].split("-")[0]) for r in every)
    logger.info(f"wrote {len(every)} rows to {args.out}: {dict(by_area)}")


if __name__ == "__main__":
    main()
