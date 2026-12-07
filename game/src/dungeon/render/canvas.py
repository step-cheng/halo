"""The logical surface plus the camera offset: every world-space drawing call goes through here.

Views in ``render/assets`` draw only through a Canvas, which keeps them free of pygame.
"""

from __future__ import annotations

import math

import pygame

from dungeon.geometry import AABB, Vec2

Color = tuple[int, int, int]


def aabb_rect(b: AABB) -> pygame.Rect:
    """``b`` as a pygame Rect, corners rounded to whole pixels."""
    return pygame.Rect(round(b.x0), round(b.y0), round(b.w), round(b.h))


def _pad_to_pivot(surf: pygame.Surface, pivot: tuple[int, int]) -> pygame.Surface:
    """Pad ``surf`` so that ``pivot`` is the exact centre (so rotation keeps it fixed)."""
    px, py = pivot
    w, h = surf.get_size()
    half_w = max(px, w - px)
    half_h = max(py, h - py)
    out = pygame.Surface((half_w * 2, half_h * 2), pygame.SRCALPHA)
    out.blit(surf, (half_w - px, half_h - py))
    return out


class Canvas:
    """Draws onto ``surface`` with world positions shifted by ``offset`` (shake and kick)."""

    def __init__(self, surface: pygame.Surface) -> None:
        self.surface = surface
        self.offset = (0, 0)
        self._rotated: dict[tuple[int, int, int, bool], pygame.Surface] = {}

    def blit(self, sprite: pygame.Surface, pos: Vec2, anchor: tuple[int, int]) -> None:
        """``sprite`` with its ``anchor`` pixel at ``pos``."""
        ox, oy = self.offset
        self.surface.blit(sprite, (round(pos.x) - anchor[0] + ox, round(pos.y) - anchor[1] + oy))

    def blit_centered(self, sprite: pygame.Surface, pos: Vec2) -> None:
        """``sprite`` centred on ``pos``."""
        self.blit(sprite, pos, (sprite.get_width() // 2, sprite.get_height() // 2))

    def blit_rotated(
        self,
        sprite: pygame.Surface,
        pos: Vec2,
        angle: float,
        buckets: int,
        pivot: tuple[int, int] | None = None,
        upright: bool = False,
    ) -> None:
        """``sprite`` (drawn pointing right) turned to ``angle`` radians, centred on ``pos``.

        The angle snaps to ``buckets`` steps, each rotation cached. With ``pivot``, that sprite
        pixel lands on ``pos``; with ``upright``, the sprite is mirrored when pointing left so it
        is never upside down.
        """
        bucket = round(math.degrees(angle) / 360.0 * buckets) % buckets
        left = upright and math.cos(angle) < 0.0
        key = (id(sprite), buckets, bucket, left)
        if key not in self._rotated:
            base = sprite if pivot is None else _pad_to_pivot(sprite, pivot)
            if left:
                base = pygame.transform.flip(base, False, True)
            self._rotated[key] = pygame.transform.rotate(base, -360.0 * bucket / buckets)
        self.blit_centered(self._rotated[key], pos)

    def set_at(self, pos: Vec2, color: Color) -> None:
        ox, oy = self.offset
        self.surface.set_at((round(pos.x) + ox, round(pos.y) + oy), color)

    def fill(self, color: Color, pos: Vec2, size: int) -> None:
        """A ``size`` x ``size`` square with its top-left at ``pos``."""
        ox, oy = self.offset
        self.surface.fill(color, pygame.Rect(round(pos.x) + ox, round(pos.y) + oy, size, size))

    def circle(self, color: Color, center: Vec2, radius: int, width: int = 0) -> None:
        ox, oy = self.offset
        pygame.draw.circle(
            self.surface, color, (round(center.x) + ox, round(center.y) + oy), radius, width
        )

    def line(self, color: Color, start: Vec2, end: Vec2) -> None:
        ox, oy = self.offset
        pygame.draw.line(
            self.surface, color, (start.x + ox, start.y + oy), (end.x + ox, end.y + oy)
        )

    def arc(
        self, color: Color, center: Vec2, size: int, start: float, stop: float, width: int
    ) -> None:
        """An arc of the circle ``size`` px across; angles in radians, counter-clockwise (y up)."""
        ox, oy = self.offset
        rect = pygame.Rect(0, 0, size, size)
        rect.center = (round(center.x + ox), round(center.y + oy))
        pygame.draw.arc(self.surface, color, rect, start, stop, width)

    def box(self, b: AABB, color: Color) -> None:
        """The outline of ``b`` (debug overlay)."""
        pygame.draw.rect(self.surface, color, aabb_rect(b).move(self.offset), 1)
