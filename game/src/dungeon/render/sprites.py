"""Pygame Surfaces for the pixel art in ``sprite_art``: frames, flipped and tinted variants.

The grids, palettes and the table of sprites the game draws live in ``sprite_art`` (no pygame);
this module turns them into Surfaces once, at startup.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import pygame

from dungeon.render.sprite_art import (
    FLASH_WHITE,
    GUN_PIVOT,
    RGBA,
    SPRITES,
    TELEGRAPH_RED,
    TRANSPARENT,
    Grid,
    grid_pixels,
)

__all__ = ["TELEGRAPH_RED", "FrameVariants", "SpriteBank", "grid_to_surface"]


def grid_to_surface(
    grid: Grid, palette: dict[str, RGBA], name: str, outline: bool = False
) -> pygame.Surface:
    """Validate a grid and build a per-pixel-alpha Surface of its ``grid_pixels``."""
    pixels = grid_pixels(grid, palette, name, outline)
    surf = pygame.Surface((len(grid[0]), len(grid)), pygame.SRCALPHA)
    for y, row in enumerate(pixels):
        for x, color in enumerate(row):
            if color != TRANSPARENT:
                surf.set_at((x, y), color)
    return surf


def tinted(surf: pygame.Surface, color: RGBA) -> pygame.Surface:
    """A silhouette of ``surf`` filled with ``color`` (alpha preserved)."""
    out = surf.copy()
    out.fill((0, 0, 0, 255), special_flags=pygame.BLEND_RGBA_MULT)
    out.fill((*color[:3], 0), special_flags=pygame.BLEND_RGBA_ADD)
    return out


def red_tinted(surf: pygame.Surface) -> pygame.Surface:
    """``surf`` washed strongly toward telegraph red."""
    out = surf.copy()
    out.fill((255, 110, 110, 255), special_flags=pygame.BLEND_RGBA_MULT)
    out.fill((110, 0, 0, 0), special_flags=pygame.BLEND_RGBA_ADD)
    return out


@dataclass(frozen=True)
class FrameVariants:
    """One animation frame with its precomputed variants."""

    normal: pygame.Surface
    flipped: pygame.Surface
    white: pygame.Surface
    white_flipped: pygame.Surface
    red: pygame.Surface
    red_flipped: pygame.Surface

    def pick(self, flip: bool, white: bool = False, red: bool = False) -> pygame.Surface:
        """The variant for a facing and tint (white wins over red)."""
        if white:
            return self.white_flipped if flip else self.white
        if red:
            return self.red_flipped if flip else self.red
        return self.flipped if flip else self.normal


def _variants(surf: pygame.Surface) -> FrameVariants:
    flipped = pygame.transform.flip(surf, True, False)
    return FrameVariants(
        normal=surf,
        flipped=flipped,
        white=tinted(surf, FLASH_WHITE),
        white_flipped=tinted(flipped, FLASH_WHITE),
        red=red_tinted(surf),
        red_flipped=red_tinted(flipped),
    )


def _surfaces(name: str) -> tuple[pygame.Surface, ...]:
    """One Surface per frame of ``SPRITES[name]``."""
    spec = SPRITES[name]
    return tuple(
        grid_to_surface(g, spec.palette, f"{name}[{i}]", spec.outline)
        for i, g in enumerate(spec.frames)
    )


def _anim(name: str) -> tuple[FrameVariants, ...]:
    """``_surfaces`` with each frame's flipped and tinted variants."""
    return tuple(_variants(surf) for surf in _surfaces(name))


class SpriteBank:
    """Every Surface the renderer needs, built once (requires an initialised display)."""

    ROTATION_BUCKETS = 32

    def __init__(self) -> None:
        self.hero_idle = _anim("hero_idle")[0]
        self.hero_walk = _anim("hero_walk")
        self.hero_roll = _anim("hero_roll")
        self.wolf_run = _anim("wolf_run")
        self.wolf_crouch = _anim("wolf_crouch")[0]
        self.wolf_bite = _anim("wolf_bite")[0]
        self.troll_walk = _anim("troll_walk")
        self.troll_raised = _anim("troll_raised")[0]
        self.troll_drawn = _anim("troll_drawn")[0]
        self.bullet = _surfaces("bullet")[0]
        self.torch = _surfaces("torch")
        self.crosshair = _surfaces("crosshair")[0]
        self._gun_right = _pivot_centered(_surfaces("gun")[0], GUN_PIVOT)
        self._gun_left = pygame.transform.flip(self._gun_right, False, True)
        arrow = _surfaces("arrow")[0]
        self._arrow_rot = tuple(
            pygame.transform.rotate(arrow, -self._bucket_angle(i))
            for i in range(self.ROTATION_BUCKETS)
        )
        self._gun_rot: dict[tuple[int, bool], pygame.Surface] = {}

    def _bucket_angle(self, i: int) -> float:
        return 360.0 * i / self.ROTATION_BUCKETS

    def _bucket(self, angle_deg: float, buckets: int) -> int:
        return round(angle_deg / 360.0 * buckets) % buckets

    def arrow(self, angle_rad: float) -> pygame.Surface:
        """The arrow sprite rotated to the nearest of 32 cached angles."""
        return self._arrow_rot[self._bucket(math.degrees(angle_rad), self.ROTATION_BUCKETS)]

    def gun(self, angle_rad: float) -> pygame.Surface:
        """The gun rotated about its pivot (pivot at the centre of the returned Surface).

        Flipped vertically when aiming left so it is never upside down.
        """
        buckets = 64
        b = self._bucket(math.degrees(angle_rad), buckets)
        left = math.cos(angle_rad) < 0.0
        key = (b, left)
        if key not in self._gun_rot:
            base = self._gun_left if left else self._gun_right
            self._gun_rot[key] = pygame.transform.rotate(base, -360.0 * b / buckets)
        return self._gun_rot[key]


def _pivot_centered(surf: pygame.Surface, pivot: tuple[int, int]) -> pygame.Surface:
    """Pad ``surf`` so that ``pivot`` is the exact centre (so rotation keeps it fixed)."""
    px, py = pivot
    w, h = surf.get_size()
    half_w = max(px, w - px)
    half_h = max(py, h - py)
    out = pygame.Surface((half_w * 2, half_h * 2), pygame.SRCALPHA)
    out.blit(surf, (half_w - px, half_h - py))
    return out
