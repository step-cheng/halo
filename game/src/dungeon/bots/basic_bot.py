"""BasicBot: shoots the nearest monster, keeps 100-180 px from wolves, strafes."""

from __future__ import annotations

import random

from dungeon.bots.base import monster_center, nearest, wall_repulsion
from dungeon.config import DEFAULT_CONFIG, GameConfig
from dungeon.geometry import ZERO, Vec2
from dungeon.input import InputState
from dungeon.sim.state import GameState, Monster


class BasicBot:
    """A competent-but-simple player. SkilledBot extends its hooks."""

    WOLF_MIN = 100.0  # back off from wolves closer than this
    WOLF_MAX = 180.0  # close in when every monster is farther than this
    WALL_MARGIN = 28.0

    def __init__(self, config: GameConfig = DEFAULT_CONFIG, seed: int = 0) -> None:
        self.cfg = config
        self.rng = random.Random(seed)  # the bot's own RNG, never the simulation's
        self.strafe_side = 1
        self.strafe_timer = 0.0
        self.last_pos = ZERO

    def act(self, state: GameState) -> InputState:
        target = self.choose_target(state)
        gun = state.hero.gun
        move = self.movement(state, target)
        self.last_pos = state.hero.pos
        return InputState(
            move=move,
            aim=self.aim_point(state, target),
            fire=target is not None and gun.ammo > 0,
            reload_pressed=gun.ammo == 0 and not gun.reloading,
            roll_pressed=self.want_roll(state),
        )

    # ----------------------------------------------------------------- hooks
    def choose_target(self, state: GameState) -> Monster | None:
        """The monster to shoot at."""
        return nearest(state, state.monsters)

    def aim_point(self, state: GameState, target: Monster | None) -> Vec2:
        """Where to aim (the target's hurtbox centre)."""
        if target is None:
            return state.hero.aim
        return monster_center(target, self.cfg)

    def want_roll(self, state: GameState) -> bool:
        """BasicBot never rolls."""
        return False

    def movement(self, state: GameState, target: Monster | None) -> Vec2:
        """Strafe around the target, keep wolves at range, stay off the walls."""
        hero = state.hero.pos
        self._update_strafe(state)
        move = ZERO
        if target is not None:
            to_target = (target.pos - hero).normalized()
            move = move + to_target.perp() * float(self.strafe_side)
            if target.pos.distance_to(hero) > self.WOLF_MAX:
                move = move + to_target * 0.6
        wolves = [m for m in state.monsters if m.kind == "wolf"]
        wolf = nearest(state, wolves)
        if wolf is not None and wolf.pos.distance_to(hero) < self.WOLF_MIN:
            move = move + (hero - wolf.pos).normalized() * 1.6
        move = move + wall_repulsion(state, self.WALL_MARGIN) * 2.0
        return move.normalized()

    def _update_strafe(self, state: GameState) -> None:
        self.strafe_timer -= self.cfg.sim.dt
        stuck = state.hero.pos.distance_to(self.last_pos) < 0.2 and state.tick > 0
        if self.strafe_timer <= 0.0 or stuck:
            self.strafe_side = -self.strafe_side
            self.strafe_timer = self.rng.uniform(1.0, 2.5)
