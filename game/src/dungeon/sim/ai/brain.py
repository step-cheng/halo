"""The Brain protocol every monster type implements."""

from __future__ import annotations

import random
from typing import Protocol

from dungeon.config import GameConfig, MonsterConfig
from dungeon.sim.events import Event
from dungeon.sim.state import GameState, Monster


class Brain(Protocol):
    """Per-type monster logic. Brains are stateless; all state lives on the Monster."""

    def on_spawn(self, monster: Monster, mcfg: MonsterConfig, rng: random.Random) -> None:
        """Initialise type-specific state (e.g. the first attack cooldown)."""

    def think(
        self,
        state: GameState,
        monster: Monster,
        mcfg: MonsterConfig,
        cfg: GameConfig,
        dt: float,
        events: list[Event],
    ) -> None:
        """Run the attack state machine and set ``monster.vel`` before movement."""

    def after_move(
        self,
        state: GameState,
        monster: Monster,
        mcfg: MonsterConfig,
        cfg: GameConfig,
        events: list[Event],
    ) -> None:
        """Resolve melee hitboxes once every body has moved."""
