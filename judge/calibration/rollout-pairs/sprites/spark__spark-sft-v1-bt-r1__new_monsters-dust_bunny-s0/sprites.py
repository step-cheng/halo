from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

DUST_BUNNY_PALETTE: dict[str, RGBA] = {
    "g": (165, 168, 172, 255),  # main grey dust
    "l": (210, 212, 218, 255),  # light lint / fluff strand
    "d": (125, 128, 133, 255),  # darker shading
    "k": (18, 18, 22, 255),  # black eye
}

DUST_BUNNY_IDLE: tuple[Grid, ...] = (
    (
        "...............",
        "....l.....l....",
        "....ggggggg....",
        "...ggggggggg...",
        "..ggggggggggg..",
        ".lgggggggggggl.",
        "..gggkgggkggg..",
        ".lgggggggggggl.",
        "...ggggggggg...",
        "....ggggggg....",
        ".....ggggg.....",
        "...............",
        "...............",
    ),
    (
        "...............",
        "...............",
        "....ggggggg....",
        "...ggggggggg...",
        ".lgggggggggggl.",
        "..ggggggggggg..",
        "..gggkgggkggg..",
        "..ggggggggggg..",
        ".lgggggggggggl.",
        "....ggggggg....",
        "....l.....l....",
        "...............",
        "...............",
    ),
)


class DustBunnyView(MonsterView):
    SPRITES = {
        "dust_bunny_idle": SpriteSpec(DUST_BUNNY_IDLE, DUST_BUNNY_PALETTE, outline=True),
    }
    ANCHOR = (7, 12)
    POOF_COLOR = (170, 170, 175)
