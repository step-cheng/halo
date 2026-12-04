"""World: builds a fresh GameState and advances it one fixed step at a time."""

from __future__ import annotations

import random

from dungeon.config import DEFAULT_CONFIG, GameConfig
from dungeon.geometry import AABB, Vec2
from dungeon.input import InputState
from dungeon.sim.ai.registry import brain_for
from dungeon.sim.collision import Body, move_and_slide, relax_bodies
from dungeon.sim.combat import knockback_velocity, update_projectiles
from dungeon.sim.events import Event, GameOver, Victory
from dungeon.sim.hero import update_hero
from dungeon.sim.room import build_room, find_spawn
from dungeon.sim.state import GameState, GunState, Hero, Monster, Phase, box_at
from dungeon.sim.timers import tick


class World:
    """Owns the config; all mutable state lives in the GameState it creates."""

    def __init__(self, config: GameConfig = DEFAULT_CONFIG) -> None:
        self.config = config

    def reset(self, seed: int) -> GameState:
        """A new game: room, hero at bottom centre, monsters at random clear spots."""
        cfg = self.config
        rng = random.Random(seed)
        room = build_room(cfg)
        hx, hy = cfg.room.hero_spawn
        hero = Hero(id=0, pos=Vec2(hx, hy), hp=cfg.hero.hp, gun=GunState(ammo=cfg.gun.magazine))
        hero.aim = Vec2(hx, hy - 1.0)
        state = GameState(
            seed=seed, rng=rng, room=room, hero=hero, monsters=[], projectiles=[], next_id=1
        )
        occupied: list[AABB] = [box_at(hero.pos, cfg.hero.body)]
        for group in cfg.spawns:
            mcfg = cfg.monster(group.kind)
            brain = brain_for(group.kind)
            for _ in range(group.count):
                pos = find_spawn(
                    rng,
                    room,
                    mcfg.body,
                    hero.pos,
                    cfg.room.monster_min_hero_dist,
                    occupied,
                    cfg.room.spawn_attempts,
                )
                occupied.append(box_at(pos, mcfg.body))
                monster = Monster(id=state.new_id(), kind=mcfg.kind, pos=pos, hp=mcfg.hp)
                brain.on_spawn(monster, mcfg, rng)
                state.monsters.append(monster)
        return state

    def step(self, state: GameState, inp: InputState, dt: float | None = None) -> list[Event]:
        """Advance ``state`` by one fixed step and return the events it produced.

        Does nothing once the game is won or lost.
        """
        if state.phase is not Phase.PLAYING:
            return []
        cfg = self.config
        dt = cfg.sim.dt if dt is None else dt
        events: list[Event] = []

        update_hero(state, inp, cfg, dt, events)
        for m in state.monsters:
            m.knockback_timer = tick(m.knockback_timer, dt, cfg.sim.time_eps)
            brain_for(m.kind).think(state, m, cfg.monster(m.kind), cfg, dt, events)

        self._move_bodies(state, dt)

        for m in state.monsters:
            brain_for(m.kind).after_move(state, m, cfg.monster(m.kind), cfg, events)
        update_projectiles(state, cfg, dt, events)
        state.monsters = [m for m in state.monsters if m.hp > 0]

        state.time += dt
        state.tick += 1
        if state.hero.hp <= 0:
            state.phase = Phase.GAME_OVER
            events.append(GameOver(state.time))
        elif not state.monsters:
            state.phase = Phase.VICTORY
            events.append(Victory(state.time))
        return events

    def _move_bodies(self, state: GameState, dt: float) -> None:
        cfg = self.config
        statics = state.room.statics
        hero = state.hero
        hero.pos = move_and_slide(hero.pos, hero.vel * dt, cfg.hero.body, statics)
        for m in state.monsters:
            mcfg = cfg.monster(m.kind)
            velocity = m.vel + knockback_velocity(m, cfg)
            m.pos = move_and_slide(m.pos, velocity * dt, mcfg.body, statics)

        bodies = [Body(hero.id, hero.pos, cfg.hero.body, pushable=False)]
        bodies += [
            Body(m.id, m.pos, cfg.monster(m.kind).body, pushable=True) for m in state.monsters
        ]
        relax_bodies(bodies, state.room, cfg.sim.relax_passes)
        for m, body in zip(state.monsters, bodies[1:], strict=True):
            m.pos = body.pos
