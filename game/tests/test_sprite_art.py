"""Sprite art as data: the pixel rule, the SPRITES table, and that pygame draws exactly it."""

import os

import pytest

from dungeon.render.sprite_art import (
    OUTLINE,
    SPRITES,
    TRANSPARENT,
    grid_pixels,
)

PALETTE = {"a": (10, 20, 30, 255), "b": (200, 100, 50, 255)}
# Built pivot-padded and rotated, so their Surfaces are not their grids; the bank only has methods.
ROTATED = {"gun", "arrow"}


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


@pytest.mark.parametrize("name", sorted(SPRITES))
def test_every_sprite_validates(name: str) -> None:
    spec = SPRITES[name]
    for i, grid in enumerate(spec.frames):
        grid_pixels(grid, spec.palette, f"{name}[{i}]", spec.outline)


def test_sprite_bank_draws_exactly_the_table() -> None:
    """Every Surface SpriteBank builds equals grid_pixels of its SPRITES entry."""
    pygame = pytest.importorskip("pygame")
    os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
    from dungeon.render.sprites import FrameVariants, SpriteBank

    bank = SpriteBank()
    for name, spec in SPRITES.items():
        if name in ROTATED:
            continue
        built = getattr(bank, name)
        frames = built if isinstance(built, tuple) else (built,)
        assert len(frames) == len(spec.frames), name
        for i, (frame, grid) in enumerate(zip(frames, spec.frames, strict=True)):
            surf = frame.normal if isinstance(frame, FrameVariants) else frame
            expected = grid_pixels(grid, spec.palette, name, spec.outline)
            got = tuple(
                tuple(tuple(surf.get_at((x, y))) for x in range(surf.get_width()))
                for y in range(surf.get_height())
            )
            assert got == expected, f"{name}[{i}]"
    assert isinstance(bank.gun(0.0), pygame.Surface)
    assert isinstance(bank.arrow(0.0), pygame.Surface)
