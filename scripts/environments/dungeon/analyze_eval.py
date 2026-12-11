"""Summarize a dungeon eval's trajectories.jsonl: success and reward by area, success@k, turns and reasoning length."""

import json
import statistics
import sys
from collections import defaultdict


def q(values, p):
    values = sorted(values)
    return values[min(len(values) - 1, int(p * len(values)))] if values else float("nan")


def main(path: str) -> None:
    episodes = [e for e in map(json.loads, open(path)) if e.get("type") == "episode"]
    by_area = defaultdict(list)
    by_task = defaultdict(list)
    for e in episodes:
        by_area[str(e["id"]).split("-")[0]].append(e)
        by_task[e["id"]].append(e)
    print(f"{path}: {len(episodes)} episodes, {len(by_task)} tasks")

    def line(name, eps):
        graded = [e for e in eps if not e.get("generation_error")]
        succ = [bool(e.get("success")) for e in graded]
        rew = [e.get("reward") or 0.0 for e in graded]
        print(
            f"  {name:13s} n={len(eps):4d} gen_err={len(eps) - len(graded):3d} "
            f"success={sum(succ) / max(1, len(succ)):.3f} mean_reward={statistics.fmean(rew) if rew else float('nan'):.3f}"
        )

    line("overall", episodes)
    for area, eps in sorted(by_area.items()):
        line(area, eps)
    k = max(len(v) for v in by_task.values())
    any_solved = sum(any(e.get("success") for e in v) for v in by_task.values())
    print(f"  success@{k} (any sample of a task): {any_solved}/{len(by_task)} = {any_solved / len(by_task):.3f}")
    solved_tasks = sorted(t for t, v in by_task.items() if any(e.get("success") for e in v))
    print(f"  tasks solved at least once: {solved_tasks}")

    turns, comp, reason_turn, reason_ep, capped, empty = [], [], [], [], 0, 0
    for e in episodes:
        s = e.get("stats") or {}
        turns.append(s.get("generations", 0))
        comp.append(s.get("completion_tokens", 0))
        capped += bool(s.get("length_capped"))
        empty += s.get("empty_turns", 0) or 0
        chars = [
            len(m.get("reasoning_content") or m.get("thinking") or "")
            for m in e.get("messages", [])
            if m.get("role") == "assistant"
        ]
        reason_turn += chars
        reason_ep.append(sum(chars))
    print("  per episode: turns median %d (p10 %d, p90 %d)" % (q(turns, 0.5), q(turns, 0.1), q(turns, 0.9)))
    print(
        "  completion tokens/episode (reasoning + answer): median %d, mean %d, p90 %d, max %d"
        % (q(comp, 0.5), statistics.fmean(comp), q(comp, 0.9), max(comp))
    )
    print(
        "  reasoning chars/turn: median %d, p90 %d, max %d  (~%d tokens median at 4 chars/token)"
        % (q(reason_turn, 0.5), q(reason_turn, 0.9), max(reason_turn), q(reason_turn, 0.5) / 4)
    )
    print("  reasoning chars/episode: median %d, p90 %d" % (q(reason_ep, 0.5), q(reason_ep, 0.9)))
    print(f"  length-capped episodes: {capped}, empty turns: {empty}")
    for label, group in (("solved", True), ("unsolved", False)):
        c = [(e.get("stats") or {}).get("completion_tokens", 0) for e in episodes if bool(e.get("success")) == group]
        t = [(e.get("stats") or {}).get("generations", 0) for e in episodes if bool(e.get("success")) == group]
        if c:
            print(f"  {label:8s}: n={len(c)} median completion tokens {q(c, 0.5)}, median turns {q(t, 0.5)}")
    errors = defaultdict(int)
    for e in episodes:
        if e.get("generation_error"):
            errors[str(e["generation_error"])[:120]] += 1
    for msg, n in sorted(errors.items(), key=lambda x: -x[1])[:5]:
        print(f"  generation error x{n}: {msg}")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        main(p)
