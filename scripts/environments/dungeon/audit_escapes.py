"""Tool calls of dungeon eval episodes that reach outside their episode folder: an absolute path other than the
sandbox's temp folders, a parent-folder hop, or a network client. Under ``sandbox_backend: local`` nothing stops such a
call (the cluster's Landlock sandbox does), so a run evaluated that way is audited before it is compared.
Prints each flagged call and a per-run count; exits 0 either way.
    python3 scripts/environments/dungeon/audit_escapes.py RUN_DIR [...] [--sample 0]
"""

import argparse
import json
import re
from pathlib import Path

# An absolute path outside /tmp and /dev, a ``..`` hop, or a network client; matched against each call's arguments.
ESCAPE = re.compile(
    r"(?<![\w.~-])/(?!tmp\b|dev/(null|stdout|stderr)\b)(workspace|vol|root|home|etc|proc|usr|opt|results)\b"
    r"|\.\./"
    r"|\b(curl|wget|pip3? install|uv pip|socket\.|urllib|requests\.get|http\.client)\b"
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="+", type=Path)
    parser.add_argument("--sample", type=int, default=None, help="only this sample index")
    args = parser.parse_args()
    for run in args.runs:
        flagged_episodes = set()
        calls = 0
        with (run / "trajectories.jsonl").open() as lines:
            for line in lines:
                e = json.loads(line)
                if e.get("type") != "episode" or args.sample not in (None, e.get("sample_index")):
                    continue
                for m in e.get("messages", []):
                    for call in m.get("tool_calls") or [] if m.get("role") == "assistant" else []:
                        arguments = call["function"].get("arguments") or ""
                        if match := ESCAPE.search(arguments):
                            calls += 1
                            flagged_episodes.add(e["id"])
                            print(f"{run.name} {e['id']}-s{e['sample_index']} {call['function']['name']}: "
                                  f"[{match.group(0)}] {arguments[:200]}")  # fmt: skip
        print(f"== {run.name}: {calls} flagged call(s) in {len(flagged_episodes)} episode(s)")


if __name__ == "__main__":
    main()
