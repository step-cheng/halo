"""The stone room: pre-rendered floor and walls, pillars, flickering torches and the vignette."""

from __future__ import annotations

import math
import random

import pygame

from dungeon.config import GameConfig
from dungeon.geometry import AABB, Vec2
from dungeon.render.canvas import Canvas, aabb_rect
from dungeon.render.surfaces import FrameVariants
from dungeon.sim.state import Room

Color = tuple[int, int, int]

FLOOR_BASE: tuple[Color, ...] = ((46, 50, 62), (42, 46, 58), (36, 39, 50), (48, 52, 63))
MORTAR: Color = (26, 28, 36)
CRACK: Color = (31, 33, 42)
BRICK: Color = (30, 27, 36)
BRICK_LINE: Color = (18, 16, 22)
WALL_EDGE: Color = (84, 80, 96)
PILLAR_TOP: Color = (92, 96, 110)
PILLAR_TOP_EDGE: Color = (126, 130, 144)
PILLAR_FRONT: Color = (58, 60, 72)
GLOW: Color = (120, 74, 26)

PILLAR_HEIGHT = 18  # how far the pillar's top face is drawn above its footprint


def build_background(cfg: GameConfig, room: Room) -> pygame.Surface:
    """Floor tiles, brick walls, wall edges and soft shadows, drawn once."""
    width, height = cfg.surface_size
    t = cfg.display.tile
    bg = pygame.Surface((width, height))
    floor = room.floor
    for ty in range(cfg.room.tiles[1]):
        for tx in range(cfg.room.tiles[0]):
            rect = pygame.Rect(tx * t, ty * t, t, t)
            if floor.contains_point(Vec2(rect.centerx, rect.centery)):
                _draw_floor_tile(bg, rect, tx, ty)
    for wall in room.walls:
        _draw_bricks(bg, aabb_rect(wall))
    # lighter top edges on the inner face of each wall, plus a soft floor shadow
    f = aabb_rect(floor)
    pygame.draw.line(bg, WALL_EDGE, (f.left, f.top - 1), (f.right - 1, f.top - 1))
    pygame.draw.line(bg, WALL_EDGE, (f.left - 1, f.top), (f.left - 1, f.bottom - 1))
    pygame.draw.line(bg, WALL_EDGE, (f.right, f.top), (f.right, f.bottom - 1))
    pygame.draw.line(bg, WALL_EDGE, (0, 0), (width - 1, 0))
    shadow = pygame.Surface((f.width, 9), pygame.SRCALPHA)
    for i in range(9):
        pygame.draw.line(shadow, (0, 0, 0, 120 - i * 13), (0, i), (f.width, i))
    bg.blit(shadow, f.topleft)
    for pillar in room.pillars:
        r = aabb_rect(pillar)
        drop = pygame.Surface((r.width + 6, 12), pygame.SRCALPHA)
        drop.fill((0, 0, 0, 110))
        bg.blit(drop, (r.left + 3, r.bottom - 4))
    return bg


def build_glow(radius: int = 72) -> pygame.Surface:
    """A radial torch glow, added onto the scene."""
    surf = pygame.Surface((radius * 2, radius * 2))
    for r in range(radius, 0, -1):
        k = (1.0 - r / radius) ** 1.6
        pygame.draw.circle(surf, tuple(round(c * k) for c in GLOW), (radius, radius), r)
    return surf


def build_vignette(size: tuple[int, int]) -> pygame.Surface:
    """Darkened screen corners."""
    width, height = size
    surf = pygame.Surface(size, pygame.SRCALPHA)
    cx, cy = width / 2, height / 2
    step = 4
    for y in range(0, height, step):
        for x in range(0, width, step):
            d = math.hypot((x + step / 2 - cx) / cx, (y + step / 2 - cy) / cy) / 1.41
            alpha = round(min(1.0, max(0.0, (d - 0.45) / 0.55)) ** 1.5 * 200)
            surf.fill((0, 0, 8, alpha), pygame.Rect(x, y, step, step))
    return surf


def draw_torches(
    canvas: Canvas,
    frames: tuple[FrameVariants, ...],
    torches: tuple[tuple[float, float], ...],
    anim_time: float,
    rng: random.Random,
    glow: pygame.Surface,
) -> None:
    """Each wall torch's flame frame plus a glow whose size flickers (visual RNG)."""
    ox, oy = canvas.offset
    s = canvas.surface
    for i, (x, y) in enumerate(torches):
        frame = frames[int(anim_time * 9 + i * 1.7) % len(frames)].normal
        s.blit(frame, (round(x) - 3 + ox, round(y) - 6 + oy))
        scale = 1.0 + rng.uniform(-0.06, 0.06)
        g = glow
        if scale != 1.0:
            gw = round(glow.get_width() * scale)
            g = pygame.transform.scale(glow, (gw, gw))
        gx = round(x) - g.get_width() // 2 + ox
        gy = round(y) - g.get_height() // 2 + oy
        s.blit(g, (gx, gy), special_flags=pygame.BLEND_RGB_ADD)


def draw_pillar(canvas: Canvas, pillar: AABB) -> None:
    """A pillar: a lit top face raised PILLAR_HEIGHT above its footprint, and a brick front."""
    r = aabb_rect(pillar).move(canvas.offset)
    top = pygame.Rect(r.left, r.top - PILLAR_HEIGHT, r.width, r.height)
    front = pygame.Rect(r.left, r.bottom - PILLAR_HEIGHT, r.width, PILLAR_HEIGHT)
    s = canvas.surface
    pygame.draw.rect(s, PILLAR_TOP, top)
    pygame.draw.line(s, PILLAR_TOP_EDGE, top.topleft, (top.right - 1, top.top))
    pygame.draw.line(s, PILLAR_TOP_EDGE, top.topleft, (top.left, top.bottom - 1))
    for k in range(1, 3):  # flagstone seams on top
        y = top.top + k * top.height // 3
        pygame.draw.line(s, PILLAR_FRONT, (top.left + 3, y), (top.right - 4, y))
    pygame.draw.rect(s, PILLAR_FRONT, front)
    for y in range(front.top + 6, front.bottom, 6):
        pygame.draw.line(s, BRICK_LINE, (front.left, y), (front.right - 1, y))
    pygame.draw.rect(
        s, (16, 16, 22), pygame.Rect(top.left, top.top, r.width, top.height + PILLAR_HEIGHT), 1
    )


def _tile_variant(tx: int, ty: int) -> int:
    """Stable pseudo-random floor variant from the tile coordinates."""
    h = (tx * 73856093) ^ (ty * 19349663) ^ 0x5BD1E995
    h = (h ^ (h >> 13)) * 0x5BD1E995 & 0xFFFFFFFF
    return (h >> 7) % 4


def _draw_floor_tile(surf: pygame.Surface, rect: pygame.Rect, tx: int, ty: int) -> None:
    variant = _tile_variant(tx, ty)
    local = random.Random(tx * 1000 + ty)  # stable per-tile detail, independent of the sim
    surf.fill(FLOOR_BASE[variant], rect)
    if variant == 2:  # split into two darker stones
        mid = rect.left + 6 + local.randrange(5)
        pygame.draw.line(surf, MORTAR, (mid, rect.top), (mid, rect.bottom - 1))
    for _ in range(4):  # speckles
        x = rect.left + local.randrange(rect.width)
        y = rect.top + local.randrange(rect.height)
        surf.set_at((x, y), tuple(max(0, c - 8) for c in FLOOR_BASE[variant]))
    if variant == 1:  # crack
        x, y = rect.left + 3 + local.randrange(6), rect.top + 2 + local.randrange(4)
        for _ in range(7):
            surf.set_at((x, y), CRACK)
            x += local.choice((0, 1, 1))
            y += 1
    pygame.draw.line(surf, MORTAR, rect.topleft, (rect.right - 1, rect.top))
    pygame.draw.line(surf, MORTAR, rect.topleft, (rect.left, rect.bottom - 1))


def _draw_bricks(surf: pygame.Surface, area: pygame.Rect) -> None:
    surf.fill(BRICK, area)
    for row, y in enumerate(range(area.top, area.bottom, 4)):
        pygame.draw.line(surf, BRICK_LINE, (area.left, y), (area.right - 1, y))
        offset = 4 if row % 2 else 0
        for x in range(area.left + offset, area.right, 8):
            pygame.draw.line(surf, BRICK_LINE, (x, y), (x, min(y + 3, area.bottom - 1)))
