"""Draws a GameState onto the 320x320 logical surface. Read-only with respect to the sim.

Each monster, projectile and the gun is drawn by its view in ``render/assets`` (looked up by kind in
``render/assets/registry.py``); this module only orders and dispatches.
"""

from __future__ import annotations

import random
from collections.abc import Callable
from functools import partial

import pygame

from dungeon.config import GameConfig
from dungeon.geometry import Vec2
from dungeon.render import hud, room
from dungeon.render.assets import props
from dungeon.render.assets.base import DrawContext
from dungeon.render.assets.hero import HeroView
from dungeon.render.assets.registry import (
    MONSTER_VIEWS,
    PROJECTILE_VIEWS,
    WEAPON_VIEWS,
    view_for,
)
from dungeon.render.canvas import Canvas
from dungeon.render.effects import Effects
from dungeon.render.surfaces import build_sprites
from dungeon.sim.combat import hero_hurtbox, monster_hurtbox
from dungeon.sim.room import build_room
from dungeon.sim.state import GameState, box_at


class Renderer:
    """Owns the logical surface, the views, a visual-only RNG and the effects."""

    def __init__(self, config: GameConfig, visual_seed: int = 0) -> None:
        self.cfg = config
        size = config.display.logical_size
        self.surface = pygame.Surface((size, size))
        self.canvas = Canvas(self.surface)
        self.monster_views = {k: v(build_sprites(v.SPRITES)) for k, v in MONSTER_VIEWS.items()}
        self.projectile_views = {
            k: v(build_sprites(v.SPRITES)) for k, v in PROJECTILE_VIEWS.items()
        }
        weapon = view_for(WEAPON_VIEWS, config.gun.kind)
        self.hero_view = HeroView(
            build_sprites(HeroView.SPRITES), weapon(build_sprites(weapon.SPRITES))
        )
        self.props = build_sprites(props.SPRITES)
        self.rng = random.Random(visual_seed)  # never the simulation RNG
        self.effects = Effects(
            self.rng,
            death_colors={k: v.POOF_COLOR for k, v in MONSTER_VIEWS.items()},
            wall_hit_colors={k: v.PUFF_COLOR for k, v in PROJECTILE_VIEWS.items()},
            feel=config.feel,
        )
        self.room = build_room(config)
        self.background = room.build_background(config, self.room)
        self.glow = room.build_glow()
        self.vignette = room.build_vignette(size)
        self.font = pygame.font.Font(None, 16)
        self.big_font = pygame.font.Font(None, 36)
        self.anim_time = 0.0
        self.debug = False

    def advance(self, dt: float) -> None:
        """Advance render-only time and effects by one frame."""
        self.anim_time += dt
        self.effects.update(dt)

    def draw(self, state: GameState) -> None:
        """Draw the world, effects, vignette and HUD for ``state``."""
        cam = self.effects.camera_offset()
        canvas = self.canvas
        canvas.offset = (round(cam.x), round(cam.y))
        self.surface.fill((0, 0, 0))
        self.surface.blit(self.background, canvas.offset)
        room.draw_torches(
            canvas, self.props["torch"], self.cfg.room.torches, self.anim_time, self.rng, self.glow
        )
        ctx = DrawContext(self.cfg, state, self.anim_time, self.effects.monster_flash)

        # Everything that stands on the floor, back to front by the bottom of its footprint.
        drawables: list[tuple[float, int, Callable[[], None]]] = []
        for i, pillar in enumerate(self.room.pillars):
            drawables.append((pillar.y1, -1 - i, partial(room.draw_pillar, canvas, pillar)))
        hero = state.hero
        hero_bottom = box_at(hero.pos, self.cfg.hero.body).y1
        drawables.append((hero_bottom, hero.id, partial(self.hero_view.draw, canvas, ctx)))
        for m in state.monsters:
            bottom = box_at(m.pos, self.cfg.monster(m.kind).body).y1
            view = view_for(self.monster_views, m.kind)
            drawables.append((bottom, m.id, partial(view.draw, canvas, m, ctx)))
        for _, _, draw in sorted(drawables, key=lambda d: (d[0], d[1])):
            draw()

        for p in state.projectiles:
            view_for(self.projectile_views, p.kind).draw(canvas, p, ctx)
        self._draw_effects()
        self.surface.blit(self.vignette, (0, 0))
        hud.draw_hud(self.surface, state, self.cfg, self.effects, self.font)
        if self.debug:
            self._draw_debug(state, ctx)

    def draw_crosshair(self, pos: Vec2) -> None:
        """The mouse crosshair, centred on a logical-space point."""
        hud.draw_crosshair(self.surface, self.props["crosshair"][0].normal, pos)

    def draw_overlay(self, title: str, lines: list[str]) -> None:
        """Dim the screen and show centred text (title, pause, victory, game over)."""
        hud.draw_overlay(self.surface, title, lines, self.font, self.big_font)

    def _draw_effects(self) -> None:
        """Muzzle flash and particles."""
        fx = self.effects
        if fx.muzzle_frames > 0:
            self.canvas.circle((255, 230, 120), fx.muzzle_pos, 3)
            self.canvas.circle((255, 255, 240), fx.muzzle_pos, 1)
        for p in fx.particles:
            fade = p.life / p.max_life
            r, g, b = (round(ch * (0.4 + 0.6 * fade)) for ch in p.color)
            self.canvas.fill((r, g, b), p.pos, p.size)

    def _draw_debug(self, state: GameState, ctx: DrawContext) -> None:
        """Bodies (green), hurtboxes (blue), each view's attack shapes, projectile radii (red)."""
        canvas = self.canvas
        cfg = self.cfg
        hero = state.hero
        canvas.box(box_at(hero.pos, cfg.hero.body), (40, 220, 80))
        canvas.box(hero_hurtbox(hero, cfg), (60, 120, 255))
        for m in state.monsters:
            canvas.box(box_at(m.pos, cfg.monster(m.kind).body), (40, 220, 80))
            canvas.box(monster_hurtbox(m, cfg), (60, 120, 255))
            view_for(self.monster_views, m.kind).draw_debug(canvas, m, ctx)
        for p in state.projectiles:
            canvas.circle((255, 50, 50), p.pos, round(p.radius), 1)
