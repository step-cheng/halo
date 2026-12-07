"""Play a run's result: a throwaway copy of the game at a run's commit, with its patch applied.

The game folder at a git ref is copied outside the repository (prompts/ and runs/ left out), the
patch applied on top, and `python -m dungeon` started on that copy's own code. Running and grading
agents is Halo's job (scripts/game_scripts/run_harness.sh); this is for looking at what they made.

    python game/tools/sandbox.py try runs/<run>/<episode> [--keep] [-- --seed 42]  # play, clean up
    python game/tools/sandbox.py try                                  # the pristine game
    python game/tools/sandbox.py new --patch runs/<run>/<episode>/patch.diff --ref <base_commit>
    python game/tools/sandbox.py play <workspace> --seed 42
    python game/tools/sandbox.py remove <workspace>

`try` replays a run in one step: a workspace with the folder's patch.diff applied on the commit
its result.json names, the game started on it, the workspace removed when the game closes (--keep
leaves it). It also takes a patch file (with --ref), or nothing for the pristine game. `new` and
`play` do the same in two steps and keep the workspace.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any

GAME_DIR = Path(__file__).resolve().parents[1]
GAME_NAME = GAME_DIR.name
# Marks a folder as a workspace, so `remove` deletes nothing else.
META = "sandbox.json"
# Prompts, past runs (patches that solve the prompts) and task verifiers stay out of the copy.
NOT_IN_WORKSPACE = ("prompts", "runs", "tasks")


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True
    ).stdout


def _rmtree(path: Path) -> None:
    """Remove a tree, read-only files included (Windows refuses to delete those)."""

    def make_writable(func: Any, target: str, _exc: BaseException) -> None:
        os.chmod(target, stat.S_IWRITE)
        func(target)

    # onexc arrived in Python 3.12; the game supports 3.11, which only has onerror.
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=make_writable)
    else:
        shutil.rmtree(path, onerror=make_writable)


def _extract(ref: str, dest: Path) -> str:
    """Write the game folder at ``ref`` into ``dest``; return the commit it resolved to."""
    root = Path(_git(GAME_DIR, "rev-parse", "--show-toplevel").strip())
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


def _resolve(workspace: str) -> Path:
    """Accept the workspace folder or the game folder inside it; return the game folder."""
    path = Path(workspace).resolve()
    for game in (path, path / GAME_NAME):
        if game.name == GAME_NAME and (game.parent / META).is_file():
            return game
    raise SystemExit(
        f"{workspace} is not a sandbox workspace (no {META} beside a {GAME_NAME}/ folder)"
    )


def _fill_workspace(game: Path, ref: str, patch: Path | None) -> None:
    sha = _extract(ref, game)
    (game.parent / META).write_text(json.dumps({"ref": ref, "commit": sha}, indent=2) + "\n")
    # An episode that changed nothing leaves an empty patch, which git apply refuses.
    diff = Path(patch).read_bytes() if patch is not None else b""
    if diff:
        # A repo of its own, so git apply reads the patch's paths from the game folder even
        # where the workspace sits inside another repository.
        _git(game, "init", "-q")
        applied = subprocess.run(
            ["git", "apply", "--binary", "-"], cwd=game, input=diff, capture_output=True
        )
        _rmtree(game / ".git")
        if applied.returncode != 0:
            raise SystemExit(
                f"{patch} does not apply to {ref} ({sha[:12]}): "
                f"{applied.stderr.decode(errors='replace').strip()}\n"
                "Pass --ref with the base_commit from the run's result.json."
            )


def new_workspace(
    ref: str = "HEAD", root: Path | None = None, name: str | None = None, patch: Path | None = None
) -> Path:
    """Create a workspace with ``patch`` applied (if given) and return its game folder."""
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
    """The patch a run left in ``target`` (an episode or attempt folder, or the patch file
    itself) and the commit it was made on, from the result.json beside it; None where none."""
    patch = target / "patch.diff" if target.is_dir() else target
    if not patch.is_file():
        raise SystemExit(f"no patch at {patch}: give a run's episode folder or a patch file")
    result = patch.parent / "result.json"
    if not result.is_file():
        return patch, None
    data = json.loads(result.read_text(encoding="utf-8"))
    # Halo's eval and dungeon_mcp.py write base_commit at the top; older runs, in their grade.
    return patch, data.get("base_commit") or data.get("grade", {}).get("base_commit")


def play_workspace(game: Path, game_args: list[str]) -> int:
    """Run ``python -m dungeon`` on the workspace's own code (its src/ shadows an editable
    install); return the exit code."""
    path = os.pathsep.join(p for p in (str(game / "src"), os.environ.get("PYTHONPATH")) if p)
    command = [sys.executable, "-m", "dungeon", *game_args]
    try:
        return subprocess.run(command, cwd=game, env={**os.environ, "PYTHONPATH": path}).returncode
    except KeyboardInterrupt:
        return 130


def remove_workspace(game: Path) -> None:
    _rmtree(game.parent)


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
    finally:
        if keep:
            print(f"kept {game}; remove it with: sandbox.py remove {game}", file=sys.stderr)
        else:
            remove_workspace(game)


def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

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

    p_new = sub.add_parser("new", help="create a workspace; prints its game folder")
    p_new.add_argument("--ref", default="HEAD", help="git ref of the code (default HEAD)")
    p_new.add_argument(
        "--root", type=Path, help="parent folder ($DUNGEON_SANDBOX_ROOT or $TMPDIR/dungeon-sandbox)"
    )
    p_new.add_argument("--name")
    p_new.add_argument("--patch", type=Path, help="apply this patch (a run's patch.diff) on top")

    p_play = sub.add_parser("play", help="python -m dungeon on the workspace's code")
    p_play.add_argument("workspace")
    p_play.add_argument("game_args", nargs=argparse.REMAINDER, help="e.g. --seed 42 --scale 3")

    sub.add_parser("remove", help="delete the workspace").add_argument("workspace")

    # Options after `try ... --` are the game's (--seed, --scale), not this script's.
    argv, game_args = sys.argv[1:], []
    if argv[:1] == ["try"] and "--" in argv:
        cut = argv.index("--")
        argv, game_args = argv[:cut], argv[cut + 1 :]
    args = parser.parse_args(argv)
    if args.cmd == "try":
        sys.exit(try_run(args.run, args.ref, args.root, args.keep, game_args))
    elif args.cmd == "new":
        print(new_workspace(args.ref, args.root, args.name, args.patch))
    elif args.cmd == "play":
        sys.exit(play_workspace(_resolve(args.workspace), args.game_args))
    else:
        remove_workspace(_resolve(args.workspace))


if __name__ == "__main__":
    main()
