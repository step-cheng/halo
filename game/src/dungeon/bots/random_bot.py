"""RandomBot: wanders randomly and fires at a random monster."""

from __future__ import annotations

import math
import random

from dungeon.bots.base import monster_center
from dungeon.config import DEFAULT_CONFIG, GameConfig
from dungeon.geometry import ZERO, Vec2
from dungeon.input import InputState
from dungeon.sim.state import GameState


class RandomBot:
    """Changes direction and target at random intervals; occasionally rolls."""

    def __init__(self, config: GameConfig = DEFAULT_CONFIG, seed: int = 0) -> None:
        self.cfg = config
        self.rng = random.Random(seed)  # the bot's own RNG, never the simulation's
        self.move = ZERO
        self.move_timer = 0.0
        self.target_id: int | None = None
        self.target_timer = 0.0

    def act(self, state: GameState) -> InputState:
        dt = self.cfg.sim.dt
        self.move_timer -= dt
        if self.move_timer <= 0.0:
            self.move_timer = self.rng.uniform(0.2, 0.8)
            stand = self.rng.random() < 0.15
            self.move = ZERO if stand else Vec2.from_angle(self.rng.uniform(0, 2 * math.pi))
        ids = [m.id for m in state.monsters]
        self.target_timer -= dt
        if self.target_id not in ids or self.target_timer <= 0.0:
            self.target_id = self.rng.choice(ids) if ids else None
            self.target_timer = self.rng.uniform(0.5, 1.5)
        target = next((m for m in state.monsters if m.id == self.target_id), None)
        aim = monster_center(target, self.cfg) if target is not None else state.hero.pos
        return InputState(
            move=self.move,
            aim=aim,
            fire=target is not None,
            reload_pressed=False,
            roll_pressed=self.rng.random() < 0.01,
        )
