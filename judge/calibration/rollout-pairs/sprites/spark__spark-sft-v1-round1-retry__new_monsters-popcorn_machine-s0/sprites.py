from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

POPCORN_MACHINE_PALETTE: dict[str, RGBA] = {
    "r": (190, 30, 30, 255),  # red body
    "d": (120, 20, 20, 255),  # dark red shadow
    "g": (210, 170, 50, 255),  # gold trim
    "y": (250, 220, 90, 255),  # light gold highlight
    "l": (210, 220, 235, 255),  # glass
    "s": (170, 180, 200, 255),  # glass shadow
    "w": (255, 255, 255, 255),  # popcorn / eye white
    "o": (255, 240, 180, 255),  # popcorn puff
    "b": (40, 40, 40, 255),  # wheel / dark
    "e": (255, 60, 60, 255),  # angry eye red
    "k": (20, 20, 20, 255),  # pupil
    "p": (60, 60, 70, 255),
}

KERNEL_PALETTE: dict[str, RGBA] = {
    "y": (255, 220, 90, 255),  # yellow puff
    "w": (255, 255, 210, 255),  # highlight
}

POPCORN_MACHINE: Grid = (
    "..................................",
    "............rgrgrgrgrg............",
    "...........rgrgrgrgrgrg...........",
    "...........gggggggggggg...........",
    "...........rggggggggggr...........",
    "...........rggggggggggr...........",
    "..........rggggggggggggr..........",
    "..........rglggggggglgr...........",
    "..........rglllllllllgr...........",
    "..........rglllllllllgr...........",
    "..........rgllwwllwwlgr...........",
    "..........rgllwwllwwlgr...........",
    "..........rgllkkelkklgr...........",
    "..........rgllkkelkklgr...........",
    "..........rglllllllllgr...........",
    "..........rglllllllllgr...........",
    "..........rglooooooolgr...........",
    "..........rglooooooolgr...........",
    "..........rgloowwooogr............",
    "..........rglooowwoogr............",
    "..........rglooooooolgr...........",
    "..........rglllllllllgr...........",
    "..........rgggggggggggr...........",
    "..........rgggggggggggr...........",
    "..........rgggggggggggr...........",
    "..........rgggggggggggr...........",
    "..........rrrrrrrrrrrrr...........",
    "..........rrrrrrrrrrrrr...........",
    "...........rgggggggggr............",
    "...........rgggggggggr............",
    "...........rgggggggggr............",
    "............ggggggggg.............",
    "............ggggggggg.............",
    "...........gg.......gg............",
    "..........ggg.......ggg...........",
    "...........bbb.......bbb..........",
    "...........bbb.......bbb..........",
    "..................................",
)

KERNEL: Grid = (
    ".yy.",
    "ywwy",
    "ywwy",
    ".yy.",
)


class PopcornMachineView(MonsterView):
    SPRITES = {
        "popcorn_machine": SpriteSpec((POPCORN_MACHINE,), POPCORN_MACHINE_PALETTE, outline=True),
    }
    ANCHOR = (17, 37)
    POOF_COLOR = (255, 220, 120)


class KernelView(ProjectileView):
    SPRITES = {
        "kernel": SpriteSpec((KERNEL,), KERNEL_PALETTE, outline=False),
    }
    PUFF_COLOR = (255, 220, 90)
