"""Pygame Surfaces for sprite specs: frames plus their flipped and tinted variants, built once."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import pygame

from dungeon.render.pixels import FLASH_WHITE, RGBA, TRANSPARENT, Grid, SpriteSpec, grid_pixels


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


def build_frames(name: str, spec: SpriteSpec) -> tuple[FrameVariants, ...]:
    """One FrameVariants per frame of ``spec`` (requires an initialised display)."""
    return tuple(
        _variants(grid_to_surface(g, spec.palette, f"{name}[{i}]", spec.outline))
        for i, g in enumerate(spec.frames)
    )


def build_sprites(sprites: Mapping[str, SpriteSpec]) -> dict[str, tuple[FrameVariants, ...]]:
    """``build_frames`` for every entry of a SPRITES table."""
    return {name: build_frames(name, spec) for name, spec in sprites.items()}
