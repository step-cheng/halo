"""Same seed + same inputs => bit-identical state and event log."""

import json
import subprocess
import sys
from pathlib import Path

from dungeon.bots.random_bot import RandomBot
from dungeon.bots.skilled_bot import SkilledBot
from dungeon.config import DEFAULT_CONFIG
from dungeon.env import DungeonEnv
from dungeon.evaluation import run_episode
from dungeon.input import InputState
from dungeon.sim.events import Event
from dungeon.sim.state import state_hash

ROOT = Path(__file__).resolve().parents[1]


def _record(seed: int, steps: int) -> list[InputState]:
    env = DungeonEnv(DEFAULT_CONFIG)
    state = env.reset(seed)
    bot = RandomBot(DEFAULT_CONFIG, seed)
    inputs = []
    for _ in range(steps):
        inp = bot.act(state)
        inputs.append(inp)
        if env.step(inp).done:
            break
    return inputs


def _replay(seed: int, inputs: list[InputState]) -> tuple[str, list[Event]]:
    env = DungeonEnv(DEFAULT_CONFIG)
    state = env.reset(seed)
    log: list[Event] = []
    for inp in inputs:
        log += env.step(inp).events
    return state_hash(state), log


def test_replay_is_bit_identical() -> None:
    for seed in (0, 7, 42):
        inputs = _record(seed, 3000)
        hash_a, log_a = _replay(seed, inputs)
        hash_b, log_b = _replay(seed, inputs)
        assert hash_a == hash_b
        assert log_a == log_b
        assert len(log_a) > 20  # enough happened to compare; a stronger gun ends the room sooner


def test_different_seeds_differ() -> None:
    a = DungeonEnv().reset(1)
    b = DungeonEnv().reset(2)
    assert state_hash(a) != state_hash(b)


def test_bot_episode_is_deterministic() -> None:
    assert run_episode("skilled", 5) == run_episode("skilled", 5)
    env = DungeonEnv(max_steps=600)
    hashes = []
    for _ in range(2):
        state = env.reset(9)
        bot = SkilledBot(DEFAULT_CONFIG, 9)
        while not env.step(bot.act(state)).done:
            pass
        hashes.append(state_hash(state))
    assert hashes[0] == hashes[1]


def test_eval_script_output_is_deterministic(tmp_path: Path) -> None:
    outs = []
    for i, workers in enumerate((1, 2)):
        out = tmp_path / f"m{i}.json"
        subprocess.run(
            [
                sys.executable,
                str(ROOT / "tools" / "eval.py"),
                "--bot",
                "basic",
                "--episodes",
                "4",
                "--workers",
                str(workers),
                "--out",
                str(out),
                "--per-episode",
            ],
            check=True,
            capture_output=True,
        )
        outs.append(json.loads(out.read_text()))
    assert outs[0] == outs[1]
