"""Headless, gym-style environment. Imports nothing from pygame."""

from __future__ import annotations

from dataclasses import dataclass

from dungeon.config import DEFAULT_CONFIG, GameConfig
from dungeon.input import InputState
from dungeon.sim.events import Event
from dungeon.sim.state import GameState, Phase
from dungeon.sim.world import World

VICTORY = "victory"
GAME_OVER = "game_over"
TIMEOUT = "timeout"


@dataclass(frozen=True)
class StepResult:
    state: GameState
    events: list[Event]
    done: bool
    outcome: str | None  # "victory", "game_over", "timeout" or None while running


class DungeonEnv:
    """``reset(seed)`` then ``step(input)`` until ``done``. Episodes time out after
    ``config.eval.max_game_seconds`` of game time unless ``max_steps`` overrides it."""

    def __init__(self, config: GameConfig = DEFAULT_CONFIG, max_steps: int | None = None) -> None:
        self.config = config
        self.world = World(config)
        if max_steps is None:
            max_steps = round(config.eval.max_game_seconds / config.sim.dt)
        self.max_steps = max_steps
        self._state: GameState | None = None

    @property
    def state(self) -> GameState:
        """The current state; raises if ``reset`` hasn't been called."""
        if self._state is None:
            raise RuntimeError("call reset(seed) first")
        return self._state

    def reset(self, seed: int) -> GameState:
        """Start a new episode."""
        self._state = self.world.reset(seed)
        return self._state

    def step(self, inp: InputState) -> StepResult:
        """Advance one fixed step."""
        state = self.state
        events = self.world.step(state, inp)
        outcome: str | None = None
        if state.phase is Phase.VICTORY:
            outcome = VICTORY
        elif state.phase is Phase.GAME_OVER:
            outcome = GAME_OVER
        elif state.tick >= self.max_steps:
            outcome = TIMEOUT
        return StepResult(state, events, outcome is not None, outcome)
