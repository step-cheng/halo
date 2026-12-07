"""Throwaway copies of the game for an agent to edit, graded SWE-bench style.

A workspace is the game folder at a git ref, copied outside the repository into a git repo of its
own whose first commit is the pristine code. Reset and diff are git operations on that repo. A grade
applies the workspace's patch to a fresh pristine copy, puts back the pristine tests/ and tools/ so
an edit cannot change what grades it, and runs pytest there (and, if asked, tools/eval.py).

    python game/tools/sandbox.py new                       # prints the workspace's game folder
    python game/tools/sandbox.py new --patch runs/try1/attempt-000/patch.diff   # replay a result
    python game/tools/sandbox.py play  <workspace> --seed 42  # python -m dungeon on its code
    python game/tools/sandbox.py try   runs/<run>/<episode> [--keep] [-- --seed 42]
    python game/tools/sandbox.py exec  <workspace> -- claude  # any command, on its code
    python game/tools/sandbox.py diff  <workspace>
    python game/tools/sandbox.py grade <workspace> --eval-episodes 20
    python game/tools/sandbox.py reset <workspace>
    python game/tools/sandbox.py remove <workspace>
    python game/tools/sandbox.py run \\
        --agent 'my-agent --cwd {workspace} --prompt-file {prompt_file}' \\
        --prompt-file prompt.md --attempts 4 --parallel 4 --out-dir runs/try1

`try` replays a run in one step: a workspace with the folder's patch.diff applied on the commit its
result.json names, the game started on it, the workspace removed when the game closes (--keep leaves
it). It also takes a patch file (with --ref), or nothing for the pristine game.

`run` makes a workspace per attempt, runs the agent command in it, saves its log, patch and grade
under --out-dir, then removes the workspace (--keep leaves it).

Run anything in a workspace through `exec`, `play` or `run`: they put the workspace's src/ first on
PYTHONPATH. A plain `python -m dungeon` there imports the code `pip install -e` points at instead.
"""

from __future__ import annotations

import argparse
import importlib.util
import io
import json
import os
import shlex
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
import uuid
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

GAME_DIR = Path(__file__).resolve().parents[1]
GAME_NAME = GAME_DIR.name
META = "sandbox.json"
PRISTINE_TAG = "pristine"
# Restored from the base before grading, so an agent cannot rewrite its own grader.
PROTECTED = ("tests", "tools")
# Prompts, past runs (patches that solve the prompts) and task verifiers stay out of the agent's
# copy.
NOT_IN_WORKSPACE = ("prompts", "runs", "tasks")
# Needs pygame, which the Halo image lacks; skipped where pygame does not import.
PYGAME_TESTS = ("tests/test_smoke.py",)
# Caches that running the code leaves behind are not part of a patch.
IGNORED = ("__pycache__/", "*.pyc", ".pytest_cache/", ".mypy_cache/", ".ruff_cache/", "*.egg-info/")
GIT_ID = (
    "-c",
    "user.name=sandbox",
    "-c",
    "user.email=sandbox@localhost",
    "-c",
    "commit.gpgsign=false",
    "-c",
    "core.autocrlf=false",
)


def _git(cwd: Path, *args: str, capture: bool = True) -> str:
    out = subprocess.run(
        ["git", *GIT_ID, *args], cwd=cwd, check=True, capture_output=capture, text=True
    )
    return out.stdout if capture else ""


def _git_bytes(cwd: Path, *args: str) -> bytes:
    """Raw output, so a patch keeps its exact line endings on every platform."""
    return subprocess.run(["git", *GIT_ID, *args], cwd=cwd, check=True, capture_output=True).stdout


def _quote(value: str) -> str:
    """Quote for the shell that ``shell=True`` runs: cmd.exe on Windows, sh elsewhere."""
    return subprocess.list2cmdline([value]) if os.name == "nt" else shlex.quote(value)


def _rmtree(path: Path) -> None:
    """Remove a tree, read-only git objects included (Windows refuses to delete those)."""

    def make_writable(func: Any, target: str, _exc: BaseException) -> None:
        os.chmod(target, stat.S_IWRITE)
        func(target)

    # onexc arrived in Python 3.12; the game supports 3.11, which only has onerror.
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=make_writable)
    else:
        shutil.rmtree(path, onerror=make_writable)


def _repo_root() -> Path:
    return Path(_git(GAME_DIR, "rev-parse", "--show-toplevel").strip())


def _extract(ref: str, dest: Path) -> str:
    """Write the game folder at ``ref`` into ``dest``; return the commit it resolved to."""
    root = _repo_root()
    try:
        sha = _git(root, "rev-parse", "--verify", f"{ref}^{{commit}}").strip()
    except subprocess.CalledProcessError:
        raise SystemExit(
            f"{ref} is not a commit in {root}: fetch or pull the branch it was made on"
        ) from None
    rel = GAME_DIR.relative_to(root).as_posix()
    archive = subprocess.run(
        ["git", "archive", "--format=tar", sha, rel], cwd=root, check=True, capture_output=True
    ).stdout
    dest.mkdir(parents=True, exist_ok=True)
    prefix = rel + "/"
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        members = []
        for member in tar.getmembers():
            if member.name.startswith(prefix):
                member.name = member.name[len(prefix) :]
                if member.name.split("/")[0] not in NOT_IN_WORKSPACE:
                    members.append(member)
        tar.extractall(dest, members=members, filter="data")
    return sha


def _default_root() -> Path:
    return Path(
        os.environ.get("DUNGEON_SANDBOX_ROOT") or Path(tempfile.gettempdir()) / "dungeon-sandbox"
    )


def _resolve(workspace: str) -> tuple[Path, dict[str, Any]]:
    """Accept the workspace folder or the game folder inside it; return that folder and its meta."""
    path = Path(workspace).resolve()
    for game in (path, path / GAME_NAME):
        meta = game.parent / META
        if game.name == GAME_NAME and meta.is_file():
            return game, json.loads(meta.read_text())
    raise SystemExit(
        f"{workspace} is not a sandbox workspace (no {META} beside a {GAME_NAME}/ folder)"
    )


def workspace_env(game: Path, extra: dict[str, str] | None = None) -> dict[str, str]:
    """The environment for a command in a workspace: its own src/ shadows an editable install."""
    path = os.pathsep.join(p for p in (str(game / "src"), os.environ.get("PYTHONPATH")) if p)
    return {**os.environ, **(extra or {}), "PYTHONPATH": path}


def _fill_workspace(game: Path, ref: str, patch: Path | None) -> None:
    sha = _extract(ref, game)
    _git(game, "init", "-q")
    (game / ".git" / "info" / "exclude").write_text("\n".join(IGNORED) + "\n")
    _git(game, "add", "-A")
    _git(game, "commit", "-q", "-m", f"pristine {GAME_NAME} at {sha}")
    _git(game, "tag", PRISTINE_TAG)
    (game.parent / META).write_text(json.dumps({"ref": ref, "commit": sha}, indent=2) + "\n")
    # An episode that changed nothing leaves an empty patch, which git apply refuses.
    diff = Path(patch).read_bytes() if patch is not None else b""
    if diff:
        applied = subprocess.run(
            ["git", *GIT_ID, "apply", "--binary", "-"],
            cwd=game,
            input=diff,
            capture_output=True,
        )
        if applied.returncode != 0:
            raise SystemExit(
                f"{patch} does not apply to {ref} ({sha[:12]}): "
                f"{applied.stderr.decode(errors='replace').strip()}\n"
                "Pass --ref with the base_commit from the attempt's result.json."
            )


def new_workspace(
    ref: str = "HEAD", root: Path | None = None, name: str | None = None, patch: Path | None = None
) -> Path:
    """Create a workspace and return its game folder, committed as the pristine state.

    With ``patch``, the patch is applied on top, uncommitted, so ``diff`` shows it as the change."""
    base = (root or _default_root()) / (
        name or time.strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:6]
    )
    if base.exists():
        raise SystemExit(f"{base} already exists")
    game = base / GAME_NAME
    try:
        _fill_workspace(game, ref, patch)
    except BaseException:  # Ctrl-C included: a half-made folder is not one `remove` accepts
        if base.exists():
            _rmtree(base)
        raise
    return game


def find_replay(target: Path) -> tuple[Path, str | None]:
    """The patch a run left in ``target`` (an episode or attempt folder, or the patch file itself)
    and the commit it was made on, from the result.json beside it; None where there is none."""
    patch = target / "patch.diff" if target.is_dir() else target
    if not patch.is_file():
        raise SystemExit(f"no patch at {patch}: give a run's episode folder or a patch file")
    result = patch.parent / "result.json"
    if not result.is_file():
        return patch, None
    data = json.loads(result.read_text(encoding="utf-8"))
    # The Halo eval writes base_commit at the top; `run` writes it in its grade.
    return patch, data.get("base_commit") or data.get("grade", {}).get("base_commit")


def play_workspace(game: Path, game_args: list[str]) -> int:
    """Run ``python -m dungeon`` on the workspace's own code; return its exit code."""
    command = [sys.executable, "-m", "dungeon", *game_args]
    return subprocess.run(command, cwd=game, env=workspace_env(game)).returncode


def try_run(
    target: Path | None, ref: str | None, root: Path | None, keep: bool, game_args: list[str]
) -> int:
    """Play ``target``'s patch (pristine code without one) in a new workspace, removed afterwards
    unless ``keep``; ``ref`` overrides the commit its result.json names."""
    patch, commit = find_replay(target) if target is not None else (None, None)
    ref = ref or commit or "HEAD"
    game = new_workspace(ref, root, patch=patch)
    print(f"playing {patch or 'the pristine game'} on {ref[:12]} in {game}", file=sys.stderr)
    try:
        return play_workspace(game, game_args)
    except KeyboardInterrupt:
        return 130
    finally:
        if keep:
            print(f"kept {game}; remove it with: sandbox.py remove {game}", file=sys.stderr)
        else:
            remove_workspace(game)


def workspace_patch(game: Path) -> bytes:
    """The workspace's changes against the pristine commit, new and deleted files included."""
    _git(game, "add", "-A")
    patch = _git_bytes(game, "diff", "--cached", "--binary", PRISTINE_TAG)
    _git(game, "reset", "-q")
    return patch


def reset_workspace(game: Path) -> None:
    _git(game, "reset", "-q", "--hard", PRISTINE_TAG)
    _git(game, "clean", "-qfdx")


def remove_workspace(game: Path) -> None:
    _rmtree(game.parent)


def _pytest(copy: Path, timeout: float) -> dict[str, Any]:
    report = copy / ".pytest-report.xml"
    cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", f"--junitxml={report}"]
    skipped = []
    if importlib.util.find_spec("pygame") is None:
        skipped = list(PYGAME_TESTS)
        cmd += [f"--ignore={t}" for t in skipped]
    env = {
        **os.environ,
        "PYTHONPATH": os.pathsep.join(["src", "tests", os.environ.get("PYTHONPATH", "")]),
    }
    try:
        proc = subprocess.run(
            cmd, cwd=copy, env=env, capture_output=True, text=True, timeout=timeout
        )
    except subprocess.TimeoutExpired:
        return {"status": "timeout", "passed": 0, "failed": [], "skipped_files": skipped}
    failed, passed = [], 0
    if report.is_file():
        for case in ET.parse(report).iter("testcase"):
            test_id = f"{case.get('classname')}::{case.get('name')}"
            if case.find("failure") is not None or case.find("error") is not None:
                failed.append(test_id)
            elif case.find("skipped") is None:
                passed += 1
    # Exit 1 is failing tests; anything else (collection error, crash) is reported with its tail.
    status = {0: "passed", 1: "failed"}.get(proc.returncode, "error")
    result: dict[str, Any] = {
        "status": status,
        "passed": passed,
        "failed": failed,
        "skipped_files": skipped,
    }
    if status != "passed":
        result["output_tail"] = (proc.stdout + proc.stderr)[-4000:]
    return result


def _eval(copy: Path, episodes: int, timeout: float) -> dict[str, Any]:
    out = copy / ".eval.json"
    cmd = [
        sys.executable,
        "tools/eval.py",
        "--bot",
        "all",
        "--episodes",
        str(episodes),
        "--out",
        str(out),
    ]
    env = {**os.environ, "PYTHONPATH": os.pathsep.join(["src", os.environ.get("PYTHONPATH", "")])}
    try:
        proc = subprocess.run(
            cmd, cwd=copy, env=env, capture_output=True, text=True, timeout=timeout
        )
    except subprocess.TimeoutExpired:
        return {"status": "timeout"}
    if proc.returncode != 0 or not out.is_file():
        return {"status": "error", "output_tail": (proc.stdout + proc.stderr)[-4000:]}
    return {"status": "ok", "metrics": json.loads(out.read_text())}


def grade_workspace(
    game: Path, eval_episodes: int = 0, timeout: float = 600.0, keep_agent_tests: bool = False
) -> dict[str, Any]:
    """Apply the workspace's patch to a fresh pristine copy and test it there."""
    meta = json.loads((game.parent / META).read_text())
    patch = workspace_patch(game)
    result: dict[str, Any] = {"base_commit": meta["commit"], "patch_lines": patch.count(b"\n")}
    with tempfile.TemporaryDirectory(prefix="dungeon-grade-", ignore_cleanup_errors=True) as tmp:
        copy = Path(tmp) / GAME_NAME
        _extract(meta["commit"], copy)
        if patch:
            subprocess.run(["git", "init", "-q"], cwd=copy, check=True)
            applied = subprocess.run(
                ["git", "apply", "--binary", "-"],
                cwd=copy,
                input=patch,
                capture_output=True,
            )
            if applied.returncode != 0:
                return {
                    **result,
                    "status": "patch_failed",
                    "output_tail": applied.stderr.decode(errors="replace")[-4000:],
                }
        restored = [] if keep_agent_tests else list(PROTECTED)
        if restored:
            pristine = Path(tmp) / "pristine"
            _extract(meta["commit"], pristine)
            for folder in restored:
                shutil.rmtree(copy / folder, ignore_errors=True)
                shutil.copytree(pristine / folder, copy / folder)
        result["restored"] = restored
        result["tests"] = _pytest(copy, timeout)
        if eval_episodes > 0:
            result["eval"] = _eval(copy, eval_episodes, timeout)
    result["status"] = result["tests"]["status"]
    return result


def _attempt(args: argparse.Namespace, index: int, out_dir: Path) -> dict[str, Any]:
    attempt_dir = out_dir / f"attempt-{index:03d}"
    attempt_dir.mkdir(parents=True, exist_ok=True)
    game = new_workspace(
        args.ref, args.root, name=f"{out_dir.name}-{index:03d}-{uuid.uuid4().hex[:6]}"
    )
    fields = {"workspace": str(game), "attempt": str(index), "out_dir": str(attempt_dir)}
    if args.prompt_file:
        fields["prompt_file"] = str(Path(args.prompt_file).resolve())
    command = args.agent.format(**{k: _quote(v) for k, v in fields.items()})
    env = workspace_env(game, {f"SANDBOX_{k.upper()}": v for k, v in fields.items()})
    started = time.monotonic()
    with open(attempt_dir / "agent.log", "w") as log:
        try:
            proc = subprocess.run(
                command,
                shell=True,
                cwd=game,
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
                timeout=args.agent_timeout,
            )
            agent = {"exit_code": proc.returncode}
        except subprocess.TimeoutExpired:
            agent = {"exit_code": None, "timed_out": True}
    agent["seconds"] = round(time.monotonic() - started, 1)
    (attempt_dir / "patch.diff").write_bytes(workspace_patch(game))
    grade = grade_workspace(game, args.eval_episodes, args.test_timeout, args.keep_agent_tests)
    result = {"attempt": index, "command": command, "agent": agent, "grade": grade}
    if args.prompt_file:
        result["prompt"] = Path(args.prompt_file).read_text(encoding="utf-8")
    if args.keep:
        result["workspace"] = str(game)
    else:
        remove_workspace(game)
    (attempt_dir / "result.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


def run_attempts(args: argparse.Namespace) -> list[dict[str, Any]]:
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(max_workers=args.parallel) as pool:
        results = list(pool.map(lambda i: _attempt(args, i, out_dir), range(args.attempts)))
    (out_dir / "summary.json").write_text(json.dumps(results, indent=2) + "\n")
    for r in results:
        tests = r["grade"].get("tests", {})
        print(
            f"attempt {r['attempt']:3d}  agent exit {r['agent']['exit_code']}  "
            f"{r['agent']['seconds']:7.1f}s  {r['grade']['status']:12s}  "
            f"passed {tests.get('passed', 0):3d}  failed {len(tests.get('failed', [])):3d}  "
            f"patch {r['grade']['patch_lines']} lines"
        )
    return results


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p = sub.add_parser("new", help="create a workspace; prints its game folder")
    p.add_argument("--ref", default="HEAD", help="git ref of the pristine code (default HEAD)")
    p.add_argument(
        "--root", type=Path, help="parent folder ($DUNGEON_SANDBOX_ROOT or $TMPDIR/dungeon-sandbox)"
    )
    p.add_argument("--name")
    p.add_argument("--patch", type=Path, help="apply this patch (a run's patch.diff) on top")

    p_exec = sub.add_parser("exec", help="run a command in the workspace, on its own code")
    p_exec.add_argument("workspace")
    p_exec.add_argument("command", nargs=argparse.REMAINDER, help="after --")
    p_play = sub.add_parser("play", help="python -m dungeon on the workspace's code")
    p_play.add_argument("workspace")
    p_play.add_argument("game_args", nargs=argparse.REMAINDER, help="e.g. --seed 42 --scale 3")
    p_try = sub.add_parser(
        "try",
        help="play a run's patch in a temporary workspace; game options go after --",
        usage="sandbox.py try [run] [--ref REF] [--root ROOT] [--keep] [-- --seed 42 --scale 3]",
    )
    p_try.add_argument(
        "run", nargs="?", type=Path, help="episode folder or patch.diff (default: pristine game)"
    )
    p_try.add_argument("--ref", help="commit to apply on (default: result.json's, else HEAD)")
    p_try.add_argument("--root", type=Path)
    p_try.add_argument("--keep", action="store_true", help="leave the workspace in place")

    for name, help_text in (
        ("diff", "print the workspace's patch"),
        ("reset", "put the workspace back to its pristine state"),
        ("remove", "delete the workspace"),
    ):
        sub.add_parser(name, help=help_text).add_argument("workspace")

    p = sub.add_parser("grade", help="test the workspace's patch on a fresh pristine copy")
    p.add_argument("workspace")

    p_run = sub.add_parser("run", help="run an agent command in fresh workspaces and grade each")
    p_run.add_argument(
        "--agent",
        required=True,
        help="shell command; {workspace} {prompt_file} {attempt} {out_dir}",
    )
    p_run.add_argument("--prompt-file")
    p_run.add_argument("--attempts", type=int, default=1)
    p_run.add_argument("--parallel", type=int, default=1)
    p_run.add_argument("--out-dir", required=True)
    p_run.add_argument("--agent-timeout", type=float, default=1800.0)
    p_run.add_argument("--ref", default="HEAD")
    p_run.add_argument("--root", type=Path)
    p_run.add_argument("--keep", action="store_true", help="leave the workspaces in place")

    for q in (p, p_run):
        q.add_argument(
            "--eval-episodes", type=int, default=0, help="also run tools/eval.py over N seeds"
        )
        q.add_argument("--test-timeout", type=float, default=600.0)
        q.add_argument(
            "--keep-agent-tests",
            action="store_true",
            help="grade with the agent's tests/ and tools/",
        )

    # Options after `try ... --` are the game's (--seed, --scale), not this script's.
    argv, game_args = sys.argv[1:], []
    if argv[:1] == ["try"] and "--" in argv:
        cut = argv.index("--")
        argv, game_args = argv[:cut], argv[cut + 1 :]
    args = parser.parse_args(argv)
    if args.cmd == "new":
        print(new_workspace(args.ref, args.root, args.name, args.patch))
    elif args.cmd == "try":
        sys.exit(try_run(args.run, args.ref, args.root, args.keep, game_args))
    elif args.cmd == "run":
        run_attempts(args)
    else:
        game, _ = _resolve(args.workspace)
        if args.cmd == "play":
            sys.exit(play_workspace(game, args.game_args))
        elif args.cmd == "exec":
            command = args.command[1:] if args.command[:1] == ["--"] else args.command
            if not command:
                raise SystemExit("exec needs a command after --")
            sys.exit(subprocess.run(command, cwd=game, env=workspace_env(game)).returncode)
        elif args.cmd == "diff":
            sys.stdout.buffer.write(workspace_patch(game))
        elif args.cmd == "reset":
            reset_workspace(game)
        elif args.cmd == "remove":
            remove_workspace(game)
        else:
            result = grade_workspace(
                game, args.eval_episodes, args.test_timeout, args.keep_agent_tests
            )
            print(json.dumps(result, indent=2))
            sys.exit(0 if result["status"] == "passed" else 1)


if __name__ == "__main__":
    main()
