"""Pixel art as data: grids, palettes, sprite specs and the grid -> RGBA pixel rule. No pygame.

A grid is a tuple of equal-length strings; ``.`` is transparent and every other character must be in
the sprite's palette. Asset modules in ``render/assets`` define their grids with these helpers.
"""

from __future__ import annotations

from dataclasses import dataclass

RGBA = tuple[int, int, int, int]
Grid = tuple[str, ...]

OUTLINE: RGBA = (14, 12, 20, 255)
FLASH_WHITE: RGBA = (255, 255, 255, 255)
TELEGRAPH_RED: RGBA = (235, 40, 40, 255)
TRANSPARENT: RGBA = (0, 0, 0, 0)


@dataclass(frozen=True)
class SpriteSpec:
    """One sprite the game draws: its animation frames, palette and whether it is outlined."""

    frames: tuple[Grid, ...]
    palette: dict[str, RGBA]
    outline: bool


def mirror(grid: Grid) -> Grid:
    """``grid`` flipped left to right."""
    return tuple(row[::-1] for row in grid)


def stamp(grid: Grid, marks: list[tuple[int, int, str]]) -> Grid:
    """A copy of ``grid`` with each ``(x, y, char)`` mark written over it."""
    rows = [list(r) for r in grid]
    for x, y, ch in marks:
        rows[y][x] = ch
    return tuple("".join(r) for r in rows)


def overlay(grid: Grid, piece: Grid, x: int, y: int) -> Grid:
    """A copy of ``grid`` with ``piece`` drawn over it, its top-left pixel at ``(x, y)``.

    ``.`` in ``piece`` leaves the pixel below unchanged. Raises ValueError if ``piece`` sticks out.
    """
    w, h = (len(grid[0]) if grid else 0), len(grid)
    pw, ph = max((len(row) for row in piece), default=0), len(piece)
    if x < 0 or y < 0 or x + pw > w or y + ph > h:
        raise ValueError(f"a {pw}x{ph} piece at ({x}, {y}) does not fit a {w}x{h} grid")
    marks = [
        (x + dx, y + dy, ch)
        for dy, row in enumerate(piece)
        for dx, ch in enumerate(row)
        if ch != "."
    ]
    return stamp(grid, marks)


def validate(grid: Grid, palette: dict[str, RGBA], name: str) -> None:
    """Raise ValueError unless the grid is rectangular and uses only palette chars."""
    if not grid:
        raise ValueError(f"sprite {name!r} is empty")
    width = len(grid[0])
    for y, row in enumerate(grid):
        if len(row) != width:
            raise ValueError(f"sprite {name!r} row {y} has width {len(row)}, expected {width}")
        for ch in row:
            if ch != "." and ch not in palette:
                raise ValueError(f"sprite {name!r} uses {ch!r}, which is not in its palette")


def grid_pixels(
    grid: Grid, palette: dict[str, RGBA], name: str, outline: bool = False
) -> tuple[tuple[RGBA, ...], ...]:
    """Validate a grid and return its pixels row by row, optionally outlined.

    ``.`` is ``TRANSPARENT``; with ``outline``, every transparent pixel that touches a filled one
    (left, right, up or down) becomes ``OUTLINE``.
    """
    validate(grid, palette, name)
    h, w = len(grid), len(grid[0])
    pixels = [[palette[ch] if ch != "." else TRANSPARENT for ch in row] for row in grid]
    if outline:
        for y, row in enumerate(grid):
            for x, ch in enumerate(row):
                if ch != ".":
                    continue
                neighbours = ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
                if any(
                    0 <= nx < w and 0 <= ny < h and grid[ny][nx] != "." for nx, ny in neighbours
                ):
                    pixels[y][x] = OUTLINE
    return tuple(tuple(row) for row in pixels)
