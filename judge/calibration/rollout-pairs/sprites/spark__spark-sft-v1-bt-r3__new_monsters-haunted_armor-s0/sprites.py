from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

HAUNTED_ARMOR_PALETTE: dict[str, RGBA] = {
    "s": (182, 192, 202, 255),  # dented silver base
    "d": (132, 142, 155, 255),  # darker silver dent shadow
    "l": (218, 228, 238, 255),  # highlight
    "p": (165, 95, 235, 255),  # purple glow
    "q": (110, 70, 185, 255),  # darker purple
    "r": (162, 110, 66, 255),  # rust
    "n": (125, 88, 48, 255),  # dark rust
    "e": (195, 48, 48, 255),  # broken plume red
    "h": (172, 172, 182, 255),  # blade silver
    "b": (110, 80, 45, 255),  # halberd wood
}

HAUNTED_ARMOR_STAND: Grid = (
    "............................",
    "............ee..............",
    "............ee..............",
    "...........ssss.............",
    "..........sssllss...........",
    ".........sslllllss..........",
    ".........sllppplls..b.......",
    ".........sllllllls..bhh.....",
    ".........sllllllls..bhr.....",
    "........sllllllllls.bhh.....",
    "........sllssssslls.b.......",
    ".......sssllsssssllssb......",
    ".......sllssssssssllsb......",
    ".......sllsslllsslls.b......",
    ".......sllsslllsslls.b......",
    ".......sppssssssssppsb......",
    ".......sllslllllslls.b......",
    ".......sllslllllslls.b......",
    "........sllssssslls..b......",
    "........sllssssslls..b......",
    "........ssll..llss...b......",
    "........ssll..llss...b......",
    "........sspp..ppss...b......",
    ".......sssl....lsss..b......",
    ".......ssss....ssss.........",
    "............................",
    "............................",
)


class HauntedArmorView(MonsterView):
    SPRITES = {
        "haunted_armor_stand": SpriteSpec((HAUNTED_ARMOR_STAND,), HAUNTED_ARMOR_PALETTE, outline=True),
    }
    ANCHOR = (14, 25)
    POOF_COLOR = (160, 140, 200)
