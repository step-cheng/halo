"""Reference solutions written into a copy of the game, as an agent's edit would be, for the "
"end-to-end tests."""

from __future__ import annotations

import pickle
import shutil
import subprocess
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Any

from dungeon.config import GameConfig

GAME_DIR = Path(__file__).resolve().parents[2]
COPY_IGNORE = shutil.ignore_patterns(
    ".venv", "tasks", "runs", "prompts", "__pycache__", "*.pyc", ".pytest_cache", "*.egg-info"
)


def copy_game(dest: Path) -> Path:
    """A copy of the game folder (code, tests, tools) without tasks, runs or prompts."""
    game = dest / "game"
    shutil.copytree(GAME_DIR, game, ignore=COPY_IGNORE)
    return game


def _edit(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    if text.count(old) != 1:
        raise AssertionError(f"{path.name}: expected exactly one {old[:60]!r}")
    path.write_text(text.replace(old, new), encoding="utf-8")


def write_config(game: Path, cfg: GameConfig) -> None:
    """Make ``cfg`` the game's shipped config: config.py ends by rebinding DEFAULT_CONFIG to it."""
    blob = pickle.dumps(cfg).hex()
    with open(game / "src/dungeon/config.py", "a", encoding="utf-8") as out:
        out.write(
            "\nimport pickle as _pickle\n\nDEFAULT_CONFIG = "
            f"_pickle.loads(bytes.fromhex({blob!r}))\n"
        )


def add_troll_fields(game: Path, **fields: Any) -> None:
    """New TrollAttackConfig fields with their defaults set to the task's values."""
    lines = "".join(
        f"    {name}: {type(value).__name__} = {value!r}\n" for name, value in fields.items()
    )
    _edit(
        game / "src/dungeon/config.py",
        "    bow_offset: tuple[float, float] = (0.0, -12.0)  # arrow origin relative to position\n",
        "    bow_offset: tuple[float, float] = (0.0, -12.0)  # arrow origin relative to position\n"
        + lines,
    )


SPREAD_FIRE = """def _fire_arrow(
    state: GameState, monster: Monster, a: TrollAttackConfig, bow: Vec2, events: list[Event]
) -> None:
    count = a.arrow_count
    for i in range(count):
        offset = 0.0 if count == 1 else -a.spread_deg / 2 + i * a.spread_deg / (count - 1)
        direction = monster.facing.rotated(math.radians(offset))
        pid = state.new_id()
        state.projectiles.append(
            Projectile(
                id=pid,
                kind="arrow",
                team=Team.MONSTER,
                pos=bow,
                vel=direction * a.arrow_speed,
                radius=a.arrow_radius,
                damage=a.arrow_damage,
                lifetime=a.arrow_lifetime,
                origin=bow,
                source_id=monster.id,
                source_kind=monster.kind,
            )
        )
        events.append(ArrowFired(monster.id, pid, bow, direction))
"""


def solve_spread(game: Path, count: int, angle: float) -> None:
    add_troll_fields(game, arrow_count=count, spread_deg=angle)
    troll = game / "src/dungeon/sim/ai/troll.py"
    text = troll.read_text(encoding="utf-8")
    start = text.index("def _fire_arrow(")
    troll.write_text(text[:start] + SPREAD_FIRE, encoding="utf-8")
    _edit(troll, "import random\n", "import math\nimport random\n")


BURST_THINK = """        # ACTIVE: waiting between the arrows of a burst
        if monster.attack_phase is AttackPhase.ACTIVE:
            monster.vel = ZERO
            monster.attack_timer = tick(monster.attack_timer, dt, eps)
            if monster.attack_timer <= 0.0:
                if aim.length_sq() > 0.0:
                    monster.facing = aim
                _fire_arrow(state, monster, a, bow, events)
                _next_shot(state, monster, a)
            return

        # DRAW
        monster.vel = ZERO
        monster.attack_timer = tick(monster.attack_timer, dt, eps)
        if monster.attack_timer > a.aim_lock + eps and aim.length_sq() > 0.0:
            monster.facing = aim
        if monster.attack_timer <= 0.0:
            _fire_arrow(state, monster, a, bow, events)
            monster.shots_left = a.burst_count
            _next_shot(state, monster, a)
"""

NEXT_SHOT = '''

def _next_shot(state: GameState, monster: Monster, a: TrollAttackConfig) -> None:
    """After an arrow: wait for the next one of the burst, or start the cooldown after the last."""
    monster.shots_left -= 1
    if monster.shots_left > 0:
        monster.attack_phase = AttackPhase.ACTIVE
        monster.attack_timer = a.burst_interval
        return
    lo, hi = a.cooldown
    monster.attack_cooldown = state.rng.uniform(lo, hi)
    monster.attack_phase = AttackPhase.MOVE
'''


def solve_burst(game: Path, count: int, interval: float) -> None:
    add_troll_fields(game, burst_count=count, burst_interval=interval)
    _edit(
        game / "src/dungeon/sim/state.py",
        "    knockback_timer: float = 0.0  # time left in the knockback decay\n",
        "    knockback_timer: float = 0.0  # time left in the knockback decay\n"
        "    shots_left: int = 0  # arrows left in a troll's burst\n",
    )
    troll = game / "src/dungeon/sim/ai/troll.py"
    text = troll.read_text(encoding="utf-8")
    start = text.index("        # DRAW\n")
    end = text.index("    def after_move(")
    text = text[:start] + BURST_THINK + "\n" + text[end:]
    troll.write_text(text.rstrip("\n") + "\n" + NEXT_SHOT, encoding="utf-8")


def run_game_tests(game: Path, deselect: Sequence[str] = ()) -> subprocess.CompletedProcess[str]:
    """The game's own test suite on the copy, as the grader runs it: less the tests a task
    invalidates."""
    skipped = [f"--deselect={test}" for test in deselect]
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider", *skipped, "tests"],
        cwd=game,
        env={"PYTHONPATH": "src:tests", "PATH": "/usr/bin:/bin", "SDL_VIDEODRIVER": "dummy"},
        capture_output=True,
        text=True,
        timeout=600,
    )


def run_verifier(game: Path, task_json: str) -> subprocess.CompletedProcess[str]:
    """``python -m tasks.verify`` on the copy's code, with this checkout's tasks package."""
    spec = game / ".task.json"
    spec.write_text(task_json, encoding="utf-8")
    return subprocess.run(
        [sys.executable, "-m", "tasks.verify", str(spec)],
        cwd=game,
        env={"PYTHONPATH": f"src:{GAME_DIR}", "PATH": "/usr/bin:/bin"},
        capture_output=True,
        text=True,
        timeout=600,
    )
