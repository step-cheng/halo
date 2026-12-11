"""Summarize dungeon eval trajectories (trajectories.jsonl, or its .partial while the run is live).

Reports success and grade score by area, success@k, turns, tool calls and their mix, tokens, reasoning length and,
given prices, the bill. Writes analysis.txt, analysis.json and episodes.csv beside the input unless --no_write.
    python scripts/environments/dungeon/analyze_eval.py $RESULTS/evals/dungeon-eval/glimmer-30b-base/trajectories.jsonl
    python scripts/environments/dungeon/analyze_eval.py $RESULTS/rollouts/spark/x/trajectories.jsonl.partial --price_in 1.25 --price_out 4.25
"""

import argparse
import csv
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

CHARS_PER_TOKEN = 4


def q(values, p):
    values = sorted(values)
    return values[min(len(values) - 1, int(p * len(values)))] if values else 0


def grade_of(e: dict) -> dict:
    """The task grader's verdict, stored as JSON text in the episode's info."""
    g = (e.get("info") or {}).get("dungeon_grade")
    if isinstance(g, str):
        try:
            g = json.loads(g)
        except json.JSONDecodeError:
            g = {}
    return g if isinstance(g, dict) else {}


def estimated_prompt_tokens(e: dict, meta: dict) -> int:
    """Input tokens when the run predates usage.prompt_tokens: each turn resends everything before it."""
    base = len(json.dumps(meta.get("tools") or [])) // CHARS_PER_TOKEN
    total, seen = 0, 0
    for m in e.get("messages", []):
        if m.get("role") == "assistant":
            total += base + seen // CHARS_PER_TOKEN
        seen += len(json.dumps(m))
    return total


def episode_row(e: dict, meta: dict, price_in: float, price_out: float) -> dict:
    s = e.get("stats") or {}
    info = e.get("info") or {}
    grade = grade_of(e)
    reasoning = [
        len(m.get("reasoning_content") or m.get("reasoning") or "")
        for m in e.get("messages", [])
        if m.get("role") == "assistant"
    ]
    prompt_tokens = s.get("prompt_tokens")
    estimated = prompt_tokens is None
    if estimated:
        prompt_tokens = estimated_prompt_tokens(e, meta)
    completion = s.get("completion_tokens", 0) or 0
    return {
        "id": e.get("id"),
        "sample": e.get("sample_index"),
        "area": str(e.get("id")).split("-")[0],
        "success": bool(e.get("success")),
        "score": grade.get("score"),
        "status": grade.get("status"),
        "generation_error": bool(e.get("generation_error")),
        "turns": s.get("generations", 0),
        "tool_calls": s.get("tool_calls", info.get("total_tool_calls", 0)) or 0,
        "tool_mix": info.get("tool_call_counts") or {},
        "completion_tokens": completion,
        "prompt_tokens": prompt_tokens,
        "prompt_tokens_estimated": estimated,
        "cached_prompt_tokens": s.get("cached_prompt_tokens") or 0,
        "reasoning_chars": sum(reasoning),
        "reasoning_turns": sum(c > 0 for c in reasoning),
        "reasoning_chars_per_turn": reasoning,
        "length_capped": bool(s.get("length_capped")),
        "empty_turns": s.get("empty_turns", 0) or 0,
        "cost_usd": (prompt_tokens * price_in + completion * price_out) / 1e6,
    }


def spread(values) -> dict:
    return {
        "median": q(values, 0.5),
        "mean": round(statistics.fmean(values), 1) if values else 0,
        "p10": q(values, 0.1),
        "p90": q(values, 0.9),
        "max": max(values, default=0),
    }


def summarize(rows: list[dict], meta: dict, priced: bool) -> tuple[dict, list[str]]:
    out: dict = {"model": meta.get("model"), "episodes": len(rows)}
    lines = [f"model {meta.get('model')}  episodes {len(rows)}  tasks {len({r['id'] for r in rows})}"]
    by_area = defaultdict(list)
    for r in rows:
        by_area[r["area"]].append(r)
    out["by_area"] = {}
    for name, rs in [("overall", rows)] + sorted(by_area.items()):
        graded = [r for r in rs if not r["generation_error"]]
        scores = [r["score"] for r in graded if isinstance(r["score"], (int, float))]
        succ = sum(r["success"] for r in graded) / max(1, len(graded))
        out["by_area"][name] = {
            "n": len(rs),
            "generation_errors": len(rs) - len(graded),
            "success": round(succ, 4),
            "mean_score": round(statistics.fmean(scores), 4) if scores else None,
            "score_ge_0.9": sum(s >= 0.9 for s in scores),
        }
        a = out["by_area"][name]
        lines.append(
            f"  {name:13s} n={a['n']:4d} gen_err={a['generation_errors']:3d} success={a['success']:.3f} "
            f"mean_score={a['mean_score'] if a['mean_score'] is None else round(a['mean_score'], 3)} "
            f"score>=0.9={a['score_ge_0.9']}"
        )
    by_task = defaultdict(list)
    for r in rows:
        by_task[r["id"]].append(r)
    k = max((len(v) for v in by_task.values()), default=0)
    solved = sorted(t for t, v in by_task.items() if any(r["success"] for r in v))
    out["success_at_k"] = {"k": k, "solved_tasks": len(solved), "tasks": len(by_task), "ids": solved}
    lines.append(f"  success@{k} (any sample): {len(solved)}/{len(by_task)}")
    lines.append(f"  tasks solved at least once: {solved}")
    statuses = Counter(r["status"] for r in rows)
    out["grade_status"] = dict(statuses)
    lines.append(f"  grade status: {dict(statuses)}")
    buckets = Counter(
        "none" if not isinstance(r["score"], (int, float)) else f"{min(int(r['score'] * 10), 10) / 10:.1f}"
        for r in rows
    )
    out["score_histogram"] = dict(sorted(buckets.items()))
    lines.append(f"  score histogram (floor to 0.1): {dict(sorted(buckets.items()))}")

    for key in ("turns", "tool_calls", "completion_tokens", "prompt_tokens", "reasoning_chars", "reasoning_turns"):
        out[key] = spread([r[key] for r in rows])
        lines.append(f"  {key + '/episode':26s} " + "  ".join(f"{k} {v}" for k, v in out[key].items()))
    per_turn = [c for r in rows for c in r["reasoning_chars_per_turn"]]
    out["reasoning_chars_per_turn"] = spread(per_turn)
    lines.append(
        "  reasoning chars/turn       "
        + "  ".join(f"{k} {v}" for k, v in out["reasoning_chars_per_turn"].items())
        + f"  (share of turns with reasoning {sum(c > 0 for c in per_turn) / max(1, len(per_turn)):.2f})"
    )
    mix = Counter()
    for r in rows:
        mix.update(r["tool_mix"])
    out["tool_mix"] = dict(mix.most_common())
    lines.append(f"  tool mix (all episodes): {dict(mix.most_common())}")
    for label, flag in (("solved", True), ("unsolved", False)):
        rs = [r for r in rows if r["success"] == flag]
        if rs:
            out[label] = {k: q([r[k] for r in rs], 0.5) for k in ("turns", "tool_calls", "completion_tokens")}
            lines.append(f"  {label:8s} n={len(rs)} medians {out[label]}")
    out["length_capped"] = sum(r["length_capped"] for r in rows)
    out["empty_turns"] = sum(r["empty_turns"] for r in rows)
    lines.append(f"  length-capped episodes {out['length_capped']}, empty turns {out['empty_turns']}")
    est = sum(r["prompt_tokens_estimated"] for r in rows)
    tokens_in = sum(r["prompt_tokens"] for r in rows)
    tokens_out = sum(r["completion_tokens"] for r in rows)
    out["tokens"] = {
        "prompt": tokens_in,
        "completion": tokens_out,
        "cached": sum(r["cached_prompt_tokens"] for r in rows),
    }
    note = f" ({est} episodes estimated from text)" if est else ""
    lines.append(
        f"  tokens: prompt {tokens_in:,}  completion {tokens_out:,}  cached {out['tokens']['cached']:,}{note}"
    )
    if priced:
        cost = sum(r["cost_usd"] for r in rows)
        out["cost_usd"] = {"total": round(cost, 2), "per_episode": round(cost / max(1, len(rows)), 3)}
        lines.append(f"  cost: ${cost:.2f} total, ${cost / max(1, len(rows)):.2f}/episode")
    return out, lines


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("paths", nargs="+", type=Path)
    parser.add_argument("--price_in", type=float, default=0.0, help="dollars per million input tokens")
    parser.add_argument("--price_out", type=float, default=0.0, help="dollars per million output tokens")
    parser.add_argument("--no_write", action="store_true", help="print only")
    args = parser.parse_args()
    priced = bool(args.price_in or args.price_out)
    for path in args.paths:
        lines = [json.loads(line) for line in path.open()]
        meta = next((x for x in lines if x.get("type") == "meta"), {})
        rows = [episode_row(e, meta, args.price_in, args.price_out) for e in lines if e.get("type") == "episode"]
        summary, text = summarize(rows, meta, priced)
        text.insert(0, str(path))
        print("\n".join(text))
        if args.no_write:
            continue
        (path.parent / "analysis.txt").write_text("\n".join(text) + "\n")
        (path.parent / "analysis.json").write_text(json.dumps(summary, indent=1) + "\n")
        fields = [k for k in rows[0] if k not in ("tool_mix", "reasoning_chars_per_turn")] if rows else []
        with (path.parent / "episodes.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            w.writerows(rows)


if __name__ == "__main__":
    main()
