"""The ``dungeon_swe`` environment's tools over MCP, so ``claude -p`` works the same workspace a model
does in training and eval: one environment episode per run, each tool call one ``env.step``.

Run inside the Halo image from the repo root, on your Claude login (never an API key):

    python scripts/environments/dungeon/dungeon_mcp.py run --prompt-file prompts/prototyping/snake.md \\
        --out-dir runs/snake-opus-halo-v1 --model opus --attempts 2 --max-turns 40

``--task-file`` (a task, or a row of ``python -m scripts.environments.dungeon.tasks_cli generate``, as JSON) in place of
``--prompt-file`` asks the task's prompt and grades the attempt with the task grader.

Each attempt writes patch.diff, result.json (grade, base_commit, Claude's turns) and
transcript.jsonl under <out-dir>/attempt-NNN. Claude Code runs the loop, so its context handling
applies; the tools, their texts, the system prompt, the workspace and the grade are the
environment's. ``serve`` is the MCP server ``run`` starts.
"""

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import Any

from halo.environments.tasks.dungeon.environment import (
    DEFAULT_HINT,
    DUNGEON_SYSTEM_PROMPT,
    HINTS,
    DungeonSweEnvironment,
)
from halo.environments.tasks.dungeon.task import Task
from halo.environments.tasks.dungeon.workspace import REPO_ROOT

SERVER_NAME = "dungeon"
DEFAULT_PROTOCOL = "2025-06-18"
# Claude Code counts the turns; the environment must never end the episode first.
UNBOUNDED_TURNS = 1_000_000
# The environment's tools, as Claude Code names them once the server connects.
TOOL_NAMES = ("read_file", "write_file", "list_files", "run_code", "run_bash_command")


class Episode:
    """One environment episode driven by MCP tool calls; saves its patch after every call, since
    Claude Code may stop the server without warning when it finishes."""

    def __init__(self, args: argparse.Namespace):
        self.env = DungeonSweEnvironment(
            game_ref=args.game_ref, code_timeout=args.code_timeout, max_turns=UNBOUNDED_TURNS
        )
        prompt = Path(args.prompt_file).read_text(encoding="utf-8")
        self.ids, _ = self.env.reset([prompt], [{}])
        self.calls = 0
        self.patch_file = Path(args.out_dir) / "patch.diff"
        self.patch_file.parent.mkdir(parents=True, exist_ok=True)
        self._save_patch()

    def tools(self) -> list[dict[str, Any]]:
        return [
            {"name": f["name"], "description": f["description"], "inputSchema": f["parameters"]}
            for f in (tool["function"] for tool in self.env.get_tools_schema())
        ]

    def call(self, name: str, arguments: dict[str, Any]) -> str:
        trajectory = self.env.get_trajectories(self.ids)[0]
        if trajectory.done:
            return "Error: the episode has ended"
        self.calls += 1
        call = {"id": f"call_{self.calls}", "type": "function"}
        call["function"] = {"name": name, "arguments": arguments}
        self.env.step(self.ids, [""], [{"tool_calls": [call]}])
        self._save_patch()
        return trajectory.messages[-1].content

    def close(self) -> None:
        self.env.cleanup(self.ids)
        self.env.close()

    def _save_patch(self) -> None:
        trajectory = self.env.get_trajectories(self.ids)[0]
        partial = self.patch_file.with_suffix(".partial")
        partial.write_text(self.env.episode_patch(trajectory), encoding="utf-8")
        partial.replace(self.patch_file)


def _handle(episode: Episode, method: str, params: dict[str, Any]) -> dict[str, Any]:
    if method == "initialize":
        return {
            "protocolVersion": params.get("protocolVersion", DEFAULT_PROTOCOL),
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": SERVER_NAME, "version": "1"},
        }
    if method == "tools/list":
        return {"tools": episode.tools()}
    if method == "tools/call":
        text = episode.call(params.get("name", ""), params.get("arguments") or {})
        # A failed command is an ordinary observation in the environment, so never isError.
        return {"content": [{"type": "text", "text": text}], "isError": False}
    if method == "ping":
        return {}
    raise KeyError(method)


def serve(args: argparse.Namespace) -> None:
    """Newline-delimited JSON-RPC on stdin/stdout until Claude closes stdin or stops the server."""
    protocol_out = sys.stdout
    sys.stdout = sys.stderr  # anything else printed must not corrupt the protocol stream
    episode = Episode(args)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    try:
        for line in sys.stdin:
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                continue
            if "id" not in msg:  # a notification: no reply
                continue
            reply: dict[str, Any] = {"jsonrpc": "2.0", "id": msg["id"]}
            try:
                reply["result"] = _handle(episode, msg.get("method", ""), msg.get("params") or {})
            except KeyError:
                reply["error"] = {"code": -32601, "message": f"method not found: {msg.get('method')}"}
            except Exception as exc:
                reply["error"] = {"code": -32603, "message": f"{type(exc).__name__}: {exc}"}
            protocol_out.write(json.dumps(reply) + "\n")
            protocol_out.flush()
    finally:
        episode.close()


def _attempt(
    args: argparse.Namespace, out_dir: Path, system_prompt: str, grader: DungeonSweEnvironment
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    for name in ("result.json", "patch.diff"):
        (out_dir / name).unlink(missing_ok=True)
    server_args = [
        str(Path(__file__).resolve()), "serve",
        "--prompt-file", str(Path(args.prompt_file).resolve()),
        "--out-dir", str(out_dir.resolve()),
        "--game-ref", args.game_ref,
        "--code-timeout", str(args.code_timeout),
    ]  # fmt: skip
    server = {
        "type": "stdio",
        "command": sys.executable,
        "args": server_args,
        "env": {"PYTHONPATH": str(REPO_ROOT)},
    }
    tools = ",".join(f"mcp__{SERVER_NAME}__{t}" for t in TOOL_NAMES)
    # An empty folder, so Claude Code finds no project CLAUDE.md or settings.
    with tempfile.TemporaryDirectory() as cwd:
        config = Path(cwd) / "mcp.json"
        config.write_text(json.dumps({"mcpServers": {SERVER_NAME: server}}))
        command = [
            args.claude, "-p",
            "--model", args.model,
            "--system-prompt", system_prompt,
            "--tools", "",                 # no built-in tools: only the environment's
            "--restricted",                # ignore user and project settings files
            "--mcp-config", str(config), "--strict-mcp-config",
            "--allowedTools", tools,
            "--permission-prompts", "none",
            "--max-turns", str(args.max_turns),
            "--output-format", "stream-json", "--verbose",
        ]  # fmt: skip
        env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
        started = time.monotonic()
        final: dict[str, Any] = {}
        with open(out_dir / "transcript.jsonl", "w", encoding="utf-8") as transcript:
            proc = subprocess.Popen(
                command, cwd=cwd, env=env, text=True,
                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            )  # fmt: skip
            proc.stdin.write(Path(args.prompt_file).read_text(encoding="utf-8"))
            proc.stdin.close()
            for line in proc.stdout:
                transcript.write(line)
                event = json.loads(line) if line.startswith("{") else {}
                if event.get("type") == "result":
                    final = event
                for block in (event.get("message") or {}).get("content") or []:
                    if event.get("type") == "assistant" and block.get("type") == "tool_use":
                        print(f"  {out_dir.name}: {block['name'].split('__')[-1]}", flush=True)
            proc.wait()
    patch = (out_dir / "patch.diff").read_text(encoding="utf-8") if (out_dir / "patch.diff").exists() else ""
    result = {"base_commit": grader.game_commit, "grade": grader.grade_patch(patch, args.task)}
    result["agent"] = {
        "model": args.model,
        "exit_code": proc.returncode,
        "status": final.get("subtype"),
        "turns": final.get("num_turns"),
        "api_equivalent_usd": final.get("total_cost_usd"),
        "seconds": round(time.monotonic() - started, 1),
    }
    (out_dir / "result.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return result


def run(args: argparse.Namespace) -> None:
    if not args.claude:
        raise SystemExit("claude is not on PATH")
    system_prompt = (
        Path(args.system_prompt_file).read_text(encoding="utf-8")
        if args.system_prompt_file
        else DUNGEON_SYSTEM_PROMPT + HINTS[args.hint]
    )
    out_dir = Path(args.out_dir)
    args.task = None
    if args.task_file:
        args.task = Task.from_json(Path(args.task_file).read_text(encoding="utf-8")).to_json()
        out_dir.mkdir(parents=True, exist_ok=True)
        args.prompt_file = str(out_dir / "prompt.md")
        Path(args.prompt_file).write_text(args.task["prompt"], encoding="utf-8")
    # Grades each attempt's patch after Claude exits, on a fresh copy of the game at the same ref.
    grader = DungeonSweEnvironment(game_ref=args.game_ref)
    summary = []
    for index in range(args.attempts):
        result = _attempt(args, out_dir / f"attempt-{index:03d}", system_prompt, grader)
        grade, agent = result.get("grade") or {}, result["agent"]
        lines = sum(1 for _ in (out_dir / f"attempt-{index:03d}" / "patch.diff").open())
        print(
            f"attempt {index:3d}  {agent['status']}  turns {agent['turns']}  "
            f"{grade.get('status')}  passed {grade.get('passed', '-')}  "
            f"failed {len(grade.get('failed', []))}  patch {lines} lines",
            flush=True,
        )
        summary.append(result)
    grader.close()
    (out_dir / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__.splitlines()[0], formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="mode", required=True)
    for name in ("run", "serve"):
        p = sub.add_parser(name)
        p.add_argument("--prompt-file", required=(name == "serve"))
        p.add_argument("--out-dir", required=True)
        p.add_argument("--game-ref", default="HEAD")
        p.add_argument("--code-timeout", type=float, default=60.0)
        if name == "run":
            p.add_argument("--model", default="opus")
            p.add_argument("--attempts", type=int, default=1)
            p.add_argument("--max-turns", type=int, default=40)
            p.add_argument("--hint", choices=sorted(HINTS), default=DEFAULT_HINT, help="as the environment's hint")
            p.add_argument("--system-prompt-file", help="default: the environment's, with --hint")
            p.add_argument("--task-file", help="a task or generated task row (JSON), in place of --prompt-file")
            # Claude Code's installer puts it in ~/.local/bin, which the image's PATH lacks.
            search = os.pathsep.join((os.environ.get("PATH", ""), str(Path.home() / ".local/bin")))
            p.add_argument("--claude", default=shutil.which("claude", path=search))
    args = parser.parse_args()
    if args.mode == "run" and bool(args.prompt_file) == bool(args.task_file):
        parser.error("run needs exactly one of --prompt-file and --task-file")
    serve(args) if args.mode == "serve" else run(args)


if __name__ == "__main__":
    main()
