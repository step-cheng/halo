from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

TAX_COLLECTOR_PALETTE: dict[str, RGBA] = {
    "g": (118, 128, 138, 255),  # grey suit
    "d": (82, 90, 102, 255),  # dark suit shadow
    "l": (165, 175, 188, 255),  # light suit highlight
    "w": (236, 236, 232, 255),  # shirt white
    "t": (172, 32, 36, 255),  # tie red
    "k": (32, 32, 38, 255),  # glasses frame black
    "e": (224, 202, 168, 255),  # skin
    "f": (200, 180, 145, 255),  # skin shadow
    "h": (68, 52, 36, 255),  # hair brown
    "b": (122, 90, 46, 255),  # briefcase brown
    "c": (88, 64, 32, 255),  # briefcase dark / bulge
    "y": (210, 180, 70, 255),  # brass clasp
    "a": (230, 230, 235, 255),  # glasses lens glint
}

TAX_COLLECTOR_ARC_PALETTE: dict[str, RGBA] = {
    "w": (255, 255, 255, 255),
    "p": (200, 210, 220, 255),
}

TAX_COLLECTOR_WALK: tuple[Grid, ...] = (
    (
        "........................",
        "........................",
        ".........hhhhhh.........",
        "........hhheehhh........",
        ".......heekkkkeeh.......",
        ".......hekaakakeh.......",
        ".......heekkkkeeh.......",
        ".......heeeeeeeeh.......",
        "........heeeeeeh........",
        ".........hhhhhh.........",
        "........gggggggg........",
        ".......ggwwwwgggg.......",
        ".......ggwttwgggg.......",
        ".......ggwttbbbbbb......",
        ".......ggwttbccccb......",
        ".......ggwttbccccb......",
        ".......gggggbccccb......",
        ".......gdgggbbyybb......",
        ".......gdgggggdgg.......",
        "........ggg..ggg........",
        "........ggg..ggg........",
        "........ggg..ggg........",
        "........ggg..ggg........",
        ".......dddd..dddd.......",
        "........................",
        "........................",
    ),
    (
        "........................",
        "........................",
        ".........hhhhhh.........",
        "........hhheehhh........",
        ".......heekkkkeeh.......",
        ".......hekaakakeh.......",
        ".......heekkkkeeh.......",
        ".......heeeeeeeeh.......",
        "........heeeeeeh........",
        ".........hhhhhh.........",
        "........gggggggg........",
        ".......ggwwwwgggg.......",
        ".......ggwttwgggg.......",
        ".......ggwttbbbbbb......",
        ".......ggwttbccccb......",
        ".......ggwttbccccb......",
        ".......gggggbccccb......",
        ".......gdgggbbyybb......",
        ".......gdgggggdgg.......",
        "........ggg..ggg........",
        ".........gg..gg.........",
        ".........gg..gg.........",
        "........ggg..ggg........",
        ".......dddd..dddd.......",
        "........................",
        "........................",
    ),
)

TAX_COLLECTOR_WINDUP: Grid = (
    "........................",
    "........................",
    ".........hhhhhh.........",
    "........hhheehhh........",
    ".......heekkkkeeh.......",
    ".......hekaakakeh.......",
    ".......heekkkkeeh.......",
    ".......heeeeeeeeh.......",
    "........heeeeeeh........",
    ".........hhhhhh.........",
    "...bbbb.gggggggg........",
    "..bcccccgwwwwgggg.......",
    "..bcccccgwttwgggg.......",
    "..bcccccgwttwgggg.......",
    "...byybggwttwgggg.......",
    ".......ggwttwgggg.......",
    ".......gggggggggg.......",
    ".......gdgggggdgg.......",
    ".......gdgggggdgg.......",
    "........ggg..ggg........",
    "........ggg..ggg........",
    "........ggg..ggg........",
    "........ggg..ggg........",
    ".......dddd..dddd.......",
    "........................",
    "........................",
)

TAX_COLLECTOR_SWING: Grid = (
    "........................",
    "........................",
    ".........hhhhhh.........",
    "........hhheehhh........",
    ".......heekkkkeeh.......",
    ".......hekaakakeh.......",
    ".......heekkkkeeh.......",
    ".......heeeeeeeeh.......",
    "........heeeeeeh........",
    ".........hhhhhh.........",
    "........gggggggg........",
    ".......ggwwwwgggg.......",
    ".......ggwttwgggg.bbbbbb",
    ".......ggwttwgggg.bccccb",
    ".......ggwttwgggg.bccccb",
    ".......ggwttwgggg.bccccb",
    ".......gggggggggg.bbyybb",
    ".......gdgggggdgg.......",
    ".......gdgggggdgg.......",
    "........ggg..ggg........",
    "........ggg..ggg........",
    "........ggg..ggg........",
    "........ggg..ggg........",
    ".......dddd..dddd.......",
    "........................",
    "........................",
)

TAX_COLLECTOR_ARC: Grid = (
    "pp........",
    "ppp.......",
    ".ppp......",
    "..ppp.....",
    "..www.....",
    "...www....",
    "...www....",
    "....www...",
    "....www...",
    "....www...",
    ".....www..",
    ".....www..",
    ".....www..",
    ".....www..",
    "......www.",
    "......www.",
    "......www.",
    "......www.",
    "......www.",
    "......www.",
    "......www.",
    "......www.",
    "......www.",
    ".....www..",
    ".....www..",
    ".....www..",
    ".....www..",
    "....www...",
    "....www...",
    "....www...",
    "...www....",
    "...www....",
    "..www.....",
    "..ppp.....",
    ".ppp......",
    "ppp.......",
    "pp........",
)


class TaxCollectorView(MonsterView):
    SPRITES = {
        "tax_collector_walk": SpriteSpec(TAX_COLLECTOR_WALK, TAX_COLLECTOR_PALETTE, outline=True),
        "tax_collector_windup": SpriteSpec((TAX_COLLECTOR_WINDUP,), TAX_COLLECTOR_PALETTE, outline=True),
        "tax_collector_swing": SpriteSpec((TAX_COLLECTOR_SWING,), TAX_COLLECTOR_PALETTE, outline=True),
        "tax_collector_arc": SpriteSpec((TAX_COLLECTOR_ARC,), TAX_COLLECTOR_ARC_PALETTE, outline=False),
    }
    ANCHOR = (12, 24)
    POOF_COLOR = (150, 155, 165)
