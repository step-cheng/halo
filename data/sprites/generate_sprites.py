"""Query an expert model on Nebius Token Factory for each monster in the pool and save its raw answers.

Each row of the output holds one sample: the monster's pool fields, the expert's answer (``content``) and its
reasoning (``reasoning``) kept apart, and the request settings. A rerun skips the samples already saved.

    set -a; source .env; set +a
    python data/sprites/generate_sprites.py --model nvidia/Nemotron-3.5-Super-VL --limit 5
    python data/sprites/generate_sprites.py --model moonshotai/Kimi-K3.1-Pro --reasoning_effort low

Models read ``--reasoning_effort`` in one of two places: the request body (``--effort_in body``, the OpenAI field)
or their chat template (``--effort_in template``); one that reads neither ignores it, so check the reasoning tokens.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import random
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests
from generate_prompt_template import build_messages

logger = logging.getLogger(__name__)

HERE = Path(__file__).resolve().parent
POOL_PATH = HERE / "sprites_to_generate.jsonl"
BASE_URL = "https://api.tokenfactory.nebius.com/v1"
DEFAULT_MODEL = "nvidia/Nemotron-3.5-Super-VL"
RETRY_STATUS = {408, 409, 429, 500, 502, 503, 504}
MAX_ATTEMPTS = 6
POOL_FIELDS = ("kind", "family", "difficulty", "size", "split", "expected_sprites", "projectile", "description")


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", default=DEFAULT_MODEL, help="expert model id, as GET /v1/models lists it")
    parser.add_argument("--base_url", default=BASE_URL)
    parser.add_argument("--pool", type=Path, default=POOL_PATH)
    parser.add_argument("--out", type=Path, help="output JSONL (default: expert/<model>.jsonl next to this script)")
    parser.add_argument("--samples", type=int, default=1, help="samples per monster")
    parser.add_argument("--temperature", type=float, default=1.0)
    parser.add_argument("--top_p", type=float, default=0.95)
    parser.add_argument("--max_tokens", type=int, default=32768, help="cap on reasoning plus answer")
    parser.add_argument("--reasoning_effort", help="e.g. low, medium or high; unset sends none (the model's default)")
    parser.add_argument("--effort_in", choices=("body", "template"), default="body", help="where to send the effort")
    parser.add_argument("--extra_body", type=json.loads, default={}, help="JSON merged into each request body")
    parser.add_argument("--split", choices=("all", "train", "test"), default="all")
    parser.add_argument("--kinds", nargs="+", help="only these kinds")
    parser.add_argument("--limit", type=int, help="only the first N monsters after filtering")
    parser.add_argument("--concurrency", type=int, default=8)
    parser.add_argument("--timeout", type=float, default=600.0, help="seconds per request")
    return parser.parse_args()


def _load_pool(args: argparse.Namespace) -> list[dict]:
    rows = [json.loads(line) for line in args.pool.read_text().splitlines() if line.strip()]
    if args.split != "all":
        rows = [r for r in rows if r["split"] == args.split]
    if args.kinds:
        missing = set(args.kinds) - {r["kind"] for r in rows}
        if missing:
            raise SystemExit(f"--kinds names monsters not in the pool (after --split): {sorted(missing)}")
        rows = [r for r in rows if r["kind"] in args.kinds]
    return rows[: args.limit]


def _done(out: Path) -> set[tuple[str, int]]:
    if not out.exists():
        return set()
    return {(r["kind"], r["sample"]) for r in map(json.loads, out.read_text().splitlines()) if r}


def _complete(session: requests.Session, args: argparse.Namespace, messages: list[dict]) -> dict:
    """One chat completion, retried with backoff on rate limits, server errors and dropped connections."""
    body = {
        "model": args.model,
        "messages": messages,
        "temperature": args.temperature,
        "top_p": args.top_p,
        "max_tokens": args.max_tokens,
        **args.extra_body,
    }
    if args.reasoning_effort and args.effort_in == "body":
        body["reasoning_effort"] = args.reasoning_effort
    elif args.reasoning_effort:
        body["chat_template_kwargs"] = {
            **body.get("chat_template_kwargs", {}),
            "reasoning_effort": args.reasoning_effort,
        }
    for attempt in range(MAX_ATTEMPTS):
        try:
            resp = session.post(f"{args.base_url}/chat/completions", json=body, timeout=args.timeout)
        except (requests.ConnectionError, requests.Timeout) as err:
            error = repr(err)
        else:
            if resp.ok:
                return resp.json()
            if resp.status_code not in RETRY_STATUS:
                raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:500]}")
            error = f"HTTP {resp.status_code}: {resp.text[:200]}"
        delay = min(60.0, 2**attempt) * (1 + random.random())
        logger.warning("attempt %d failed (%s); retrying in %.0fs", attempt + 1, error, delay)
        time.sleep(delay)
    raise RuntimeError(f"gave up after {MAX_ATTEMPTS} attempts: {error}")


def _sample(session: requests.Session, args: argparse.Namespace, monster: dict, index: int) -> dict:
    started = time.monotonic()
    data = _complete(session, args, build_messages(monster["kind"], monster["description"]))
    choice = data["choices"][0]
    message = choice["message"]
    return {
        **{field: monster[field] for field in POOL_FIELDS},
        "sample": index,
        "model": args.model,
        "temperature": args.temperature,
        "top_p": args.top_p,
        "max_tokens": args.max_tokens,
        "reasoning_effort": args.reasoning_effort,
        "effort_in": args.effort_in if args.reasoning_effort else None,
        "extra_body": args.extra_body,
        "finish_reason": choice.get("finish_reason"),
        "content": message.get("content"),
        "reasoning": message.get("reasoning_content") or message.get("reasoning"),
        "usage": data.get("usage"),
        "seconds": round(time.monotonic() - started, 1),
    }


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    args = _parse_args()
    key = os.environ.get("NEBIUS_API_KEY")
    if not key:
        raise SystemExit("NEBIUS_API_KEY is not set: run `set -a; source .env; set +a` in the repo root first")
    out = args.out or HERE / "expert" / f"{args.model.replace('/', '__')}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)

    done = _done(out)
    jobs = [(m, i) for m in _load_pool(args) for i in range(args.samples) if (m["kind"], i) not in done]
    logger.info("%s: %d samples to request, %d already in %s", args.model, len(jobs), len(done), out)

    session = requests.Session()
    session.headers["Authorization"] = f"Bearer {key}"
    finish = Counter()
    failed = 0
    with out.open("a") as fh, ThreadPoolExecutor(args.concurrency) as pool:
        futures = {pool.submit(_sample, session, args, m, i): (m["kind"], i) for m, i in jobs}
        for n, future in enumerate(as_completed(futures), 1):
            kind, index = futures[future]
            try:
                row = future.result()
            except Exception:
                failed += 1
                logger.exception("%s sample %d failed; a rerun retries it", kind, index)
                continue
            fh.write(json.dumps(row) + "\n")
            fh.flush()
            finish[row["finish_reason"]] += 1
            usage = row["usage"] or {}
            reasoning = (usage.get("completion_tokens_details") or {}).get("reasoning_tokens")
            logger.info(
                "[%d/%d] %s #%d: %s, %s tokens (%s reasoning)",
                n, len(jobs), kind, index, row["finish_reason"], usage.get("completion_tokens"), reasoning,
            )  # fmt: skip
    logger.info("finish reasons %s, %d failed; wrote %s", dict(finish), failed, out)


if __name__ == "__main__":
    main()
