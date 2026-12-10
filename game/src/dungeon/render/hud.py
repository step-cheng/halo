"""Screen-space UI: HP and ammo pips, roll and reload bars, hurt flash, crosshair and overlays."""

from __future__ import annotations

import math

import pygame

from dungeon.config import GameConfig
from dungeon.geometry import Vec2
from dungeon.render.effects import Effects
from dungeon.render.pixels import TELEGRAPH_RED
from dungeon.sim.state import GameState

Color = tuple[int, int, int]

HUD_TEXT: Color = (226, 226, 216)
HUD_DIM: Color = (70, 70, 80)
HP_PIP: Color = (236, 196, 110)
AMMO_PIP: Color = (255, 222, 64)
ROLL_BAR: Color = (120, 190, 230)


def draw_hud(
    s: pygame.Surface, state: GameState, cfg: GameConfig, effects: Effects, font: pygame.font.Font
) -> None:
    """HP pips, magazine, roll readiness, monster count, reload bar and the red hurt flash."""
    hero = state.hero
    for i in range(math.ceil(cfg.hero.hp)):  # health may be fractional
        r = pygame.Rect(9 + i * 14, 8, 10, 10)
        pygame.draw.rect(s, (12, 12, 16), r.inflate(2, 2))
        pygame.draw.rect(s, HP_PIP if i < hero.hp else HUD_DIM, r)
    for i in range(cfg.gun.magazine):
        r = pygame.Rect(9 + i * 7, 24, 4, 9)
        pygame.draw.rect(s, AMMO_PIP if i < hero.gun.ammo else HUD_DIM, r)
    ammo = font.render(f"{hero.gun.ammo}/{cfg.gun.magazine}", False, HUD_TEXT)
    s.blit(ammo, (12 + cfg.gun.magazine * 7, 23))
    # dodge-roll readiness bar
    bar = pygame.Rect(9, 39, 42, 4)
    pygame.draw.rect(s, HUD_DIM, bar)
    ready = 0.0 if hero.roll.active else 1.0 - hero.roll.cooldown / cfg.roll.cooldown
    pygame.draw.rect(
        s, ROLL_BAR, pygame.Rect(bar.left, bar.top, round(bar.width * ready), bar.height)
    )

    label = font.render(f"Monsters: {len(state.monsters)}", False, HUD_TEXT)
    s.blit(label, (s.get_width() - label.get_width() - 9, 8))

    if hero.gun.reloading:
        progress = 1.0 - hero.gun.reload_timer / cfg.gun.reload_time
        r = pygame.Rect(round(hero.pos.x) - 12, round(hero.pos.y) - 33, 24, 4)
        pygame.draw.rect(s, (12, 12, 16), r.inflate(2, 2))
        pygame.draw.rect(s, HUD_DIM, r)
        pygame.draw.rect(
            s, AMMO_PIP, pygame.Rect(r.left, r.top, round(r.width * progress), r.height)
        )

    if effects.hurt_flash > 0.0:
        alpha = round(160 * effects.hurt_flash / cfg.feel.hurt_flash_time)
        edge = pygame.Surface(s.get_size(), pygame.SRCALPHA)
        w, h = s.get_size()
        for k in range(9):
            pygame.draw.rect(
                edge,
                (*TELEGRAPH_RED[:3], max(0, alpha - k * 17)),
                (k, k, w - 2 * k, h - 2 * k),
                1,
            )
        s.blit(edge, (0, 0))


def draw_crosshair(s: pygame.Surface, sprite: pygame.Surface, pos: Vec2) -> None:
    """The mouse crosshair, centred on a logical-space point (no camera shake)."""
    s.blit(
        sprite, (round(pos.x) - sprite.get_width() // 2, round(pos.y) - sprite.get_height() // 2)
    )


def draw_overlay(
    s: pygame.Surface,
    title: str,
    lines: list[str],
    font: pygame.font.Font,
    big_font: pygame.font.Font,
) -> None:
    """Dim the screen and show centred text (title, pause, victory, game over)."""
    shade = pygame.Surface(s.get_size(), pygame.SRCALPHA)
    shade.fill((0, 0, 0, 150))
    s.blit(shade, (0, 0))
    cx = s.get_width() // 2
    y = s.get_height() // 2 - 30 - 10 * len(lines)
    text = big_font.render(title, False, (240, 232, 210))
    s.blit(text, (cx - text.get_width() // 2, y))
    y += text.get_height() + 12
    for line in lines:
        t = font.render(line, False, HUD_TEXT)
        s.blit(t, (cx - t.get_width() // 2, y))
        y += t.get_height() + 4
