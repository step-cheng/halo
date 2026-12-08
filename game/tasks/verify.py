"""Check the importable game against a task, from game/ (or an edited copy of it):

    PYTHONPATH=src:<folder holding tasks/> python -m tasks.verify task.json [--out verdict.json]

``task.json`` holds a spec or a generated row. Prints the verdict as JSON: ``status`` is ``passed``
when every expected measurement matches, ``failed`` (exit 1) when one misses, ``error`` (exit 2)
when the game could not be measured, for example because the edit broke an import.
"""

from __future__ import annotations

import argparse
import importlib
import json
import sys
import traceback
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from tasks.spec import TaskSpec

EXIT_CODES = {"passed": 0, "failed": 1, "error": 2}


def verify(spec: TaskSpec) -> dict[str, Any]:
    verdict: dict[str, Any] = {"task_id": spec.id}
    try:
        # Imported here, not at the top: an edit that breaks the game must give a verdict, not a
        # crash.
        probes = importlib.import_module("tasks.probes")
        config = importlib.import_module("dungeon.config")
        actual = probes.fingerprint(config.DEFAULT_CONFIG)
        mismatches = probes.compare(spec.expected, actual)
    except Exception as exc:
        return {
            **verdict,
            "status": "error",
            "error": f"{type(exc).__name__}: {exc}",
            "traceback": traceback.format_exc()[-2000:],
        }
    return {**verdict, "status": "failed" if mismatches else "passed", "mismatches": mismatches}


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "task", type=Path, help="a task spec, or a generated JSONL row, as a JSON file"
    )
    parser.add_argument("--out", type=Path, help="also write the verdict here")
    args = parser.parse_args(argv)

    verdict = verify(TaskSpec.from_any(args.task.read_text(encoding="utf-8")))
    text = json.dumps(verdict, indent=2)
    if args.out:
        args.out.write_text(text, encoding="utf-8")
    print(text)
    sys.exit(EXIT_CODES[verdict["status"]])


if __name__ == "__main__":
    main()
