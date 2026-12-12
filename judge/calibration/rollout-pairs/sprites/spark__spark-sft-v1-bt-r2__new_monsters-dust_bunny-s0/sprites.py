from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

DUST_BUNNY_PALETTE: dict[str, RGBA] = {
    "g": (168, 172, 176, 255),  # main grey dust
    "l": (210, 214, 216, 255),  # light lint / fluff strands
    "k": (16, 16, 20, 255),  # black eyes
}

DUST_BUNNY_FRAMES: tuple[Grid, ...] = (
    (
        "................",
        ".......l........",
        ".....gggggg.....",
        "....gggggggg....",
        "...gggggggggg...",
        "...gggkggkggg...",
        "...gggggggggg...",
        "...gggggggggg...",
        "...gggggggggg...",
        "...gggggggggg...",
        "...lggggggggl...",
        ".....gggggg.....",
        "......l.........",
        "................",
    ),
    (
        "................",
        "......l.........",
        ".....gggggg.....",
        "....gggggggg....",
        "...gggggggggg...",
        "...gggkggkggg...",
        "...gggggggggg...",
        "...gggggggggg...",
        "...gggggggggg...",
        "...lggggggggl...",
        "....gggggggg....",
        ".....gggggg.....",
        ".......l........",
        "................",
    ),
)


class DustBunnyView(MonsterView):
    SPRITES = {
        "dust_bunny": SpriteSpec(DUST_BUNNY_FRAMES, DUST_BUNNY_PALETTE, outline=True),
    }
    ANCHOR = (8, 13)
    POOF_COLOR = (170, 172, 176)
