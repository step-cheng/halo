"""Shared test helpers for building controlled game states."""

from __future__ import annotations

from dataclasses import replace

from dungeon.config import DEFAULT_CONFIG, GameConfig
from dungeon.geometry import Vec2
from dungeon.input import InputState
from dungeon.sim.ai.registry import brain_for
from dungeon.sim.events import Event
from dungeon.sim.state import GameState, Monster
from dungeon.sim.world import World

DT = DEFAULT_CONFIG.sim.dt
IDLE = InputState(aim=Vec2(160, 0))


def frozen_monsters_config(cfg: GameConfig = DEFAULT_CONFIG) -> GameConfig:
    """A config where every monster has speed 0 (handy as passive targets)."""
    return replace(cfg, monsters=tuple(replace(m, speed=0.0) for m in cfg.monsters))


def empty_state(
    cfg: GameConfig = DEFAULT_CONFIG, hero_pos: Vec2 | None = None, seed: int = 0
) -> tuple[World, GameState]:
    """A state with no monsters except a passive, far-away troll that never shoots.

    The troll keeps the game from ending in Victory; tests can add more monsters.
    """
    world = World(cfg)
    state = world.reset(seed)
    state.monsters = []
    if hero_pos is not None:
        state.hero.pos = hero_pos
    dummy = add_monster(state, cfg, "troll", Vec2(40, 40))
    dummy.attack_cooldown = 1e9
    return world, state


def add_monster(state: GameState, cfg: GameConfig, kind: str, pos: Vec2) -> Monster:
    """Add a monster of ``kind`` at ``pos`` (initialised by its brain)."""
    mcfg = cfg.monster(kind)
    m = Monster(id=state.new_id(), kind=kind, pos=pos, hp=mcfg.hp)
    brain_for(kind).on_spawn(m, mcfg, state.rng)
    state.monsters.append(m)
    state.monsters.sort(key=lambda x: x.id)
    return m


def run(world: World, state: GameState, inp: InputState, steps: int) -> list[Event]:
    """Step ``steps`` times with the same input; returns all events."""
    events: list[Event] = []
    for _ in range(steps):
        events += world.step(state, inp)
    return events


def count(events: list[Event], kind: type) -> int:
    """Number of events of a given type."""
    return sum(isinstance(e, kind) for e in events)


def state_hash_of(state: GameState) -> str:
    """Shortcut for ``dungeon.sim.state.state_hash``."""
    from dungeon.sim.state import state_hash

    return state_hash(state)
