"""Sprite art as data: the pixel rule, the SPRITES table, and that pygame draws exactly it."""

import os

import pytest

from dungeon.render.assets.registry import SPRITES
from dungeon.render.pixels import OUTLINE, TRANSPARENT, grid_pixels, overlay, stamp

PALETTE = {"a": (10, 20, 30, 255), "b": (200, 100, 50, 255)}


def test_grid_pixels_maps_palette_and_transparency() -> None:
    pixels = grid_pixels(("a.", ".b"), PALETTE, "t")
    assert pixels == ((PALETTE["a"], TRANSPARENT), (TRANSPARENT, PALETTE["b"]))


def test_outline_rings_filled_pixels_by_four_neighbours() -> None:
    pixels = grid_pixels((".....", "..a..", "....."), PALETTE, "t", outline=True)
    ring = {(2, 0), (1, 1), (3, 1), (2, 2)}
    for y, row in enumerate(pixels):
        for x, color in enumerate(row):
            if (x, y) == (2, 1):
                assert color == PALETTE["a"]
            elif (x, y) in ring:
                assert color == OUTLINE
            else:
                assert color == TRANSPARENT, (x, y)


@pytest.mark.parametrize(
    ("grid", "message"),
    [((), "is empty"), (("aa", "a"), "row 1 has width 1"), (("az",), "uses 'z'")],
)
def test_invalid_grids_raise(grid: tuple[str, ...], message: str) -> None:
    with pytest.raises(ValueError, match=message):
        grid_pixels(grid, PALETTE, "t")


def test_stamp_overwrites_marked_pixels_only() -> None:
    assert stamp(("...", "..."), [(0, 0, "a"), (2, 1, "b")]) == ("a..", "..b")


def test_overlay_draws_filled_piece_pixels_at_its_offset() -> None:
    grid = ("aaaa", "aaaa", "aaaa")
    assert overlay(grid, ("b.", ".b"), 2, 1) == ("aaaa", "aaba", "aaab")


@pytest.mark.parametrize(("x", "y"), [(-1, 0), (0, -1), (3, 0), (0, 2)])
def test_overlay_refuses_a_piece_that_does_not_fit(x: int, y: int) -> None:
    with pytest.raises(ValueError, match="does not fit"):
        overlay(("....", "....", "...."), ("bb", "bb"), x, y)


@pytest.mark.parametrize("name", sorted(SPRITES))
def test_every_sprite_validates(name: str) -> None:
    spec = SPRITES[name]
    for i, grid in enumerate(spec.frames):
        grid_pixels(grid, spec.palette, f"{name}[{i}]", spec.outline)


def test_built_surfaces_are_exactly_the_table() -> None:
    """Every Surface the renderer builds for a SPRITES entry equals grid_pixels of that entry."""
    pytest.importorskip("pygame")
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    from dungeon.render.surfaces import build_sprites

    built = build_sprites(SPRITES)
    for name, spec in SPRITES.items():
        frames = built[name]
        assert len(frames) == len(spec.frames), name
        for i, (frame, grid) in enumerate(zip(frames, spec.frames, strict=True)):
            surf = frame.normal
            expected = grid_pixels(grid, spec.palette, name, spec.outline)
            got = tuple(
                tuple(tuple(surf.get_at((x, y))) for x in range(surf.get_width()))
                for y in range(surf.get_height())
            )
            assert got == expected, f"{name}[{i}]"
