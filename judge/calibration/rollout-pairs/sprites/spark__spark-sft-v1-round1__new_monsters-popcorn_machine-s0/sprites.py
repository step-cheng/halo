from __future__ import annotations

from dungeon.render.assets.base import MonsterView, ProjectileView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

POPCORN_MACHINE_PALETTE: dict[str, RGBA] = {
    "r": (196, 24, 32, 255),  # red frame
    "d": (128, 16, 22, 255),  # dark red
    "o": (212, 170, 45, 255),  # gold
    "k": (160, 120, 20, 255),  # dark gold
    "w": (255, 255, 255, 255),  # white stripe
    "y": (255, 236, 140, 255),  # light popcorn
    "p": (255, 210, 70, 255),  # darker popcorn
    "b": (20, 20, 28, 255),  # black wheels / pupils
    "e": (245, 240, 230, 255),  # eye white
    "l": (210, 225, 240, 255),  # glass tint
}

KERNEL_PALETTE: dict[str, RGBA] = {
    "y": (255, 230, 85, 255),  # main yellow puff
    "w": (255, 255, 225, 255),  # highlight
    "o": (220, 170, 40, 255),  # shadow / darker edge
}

_POPCORN_MACHINE: Grid = (
    "................................",
    "....rwrwrwrwrwrwrwrwrwrwrwrw....",
    "....rwrwrwrwrwrwrwrwrwrwrwrw....",
    "....rwrwrwrwrwrwrwrwrwrwrwrw....",
    "....oooooooooooooooooooooooo....",
    "....kkkkkkkkkkkkkkkkkkkkkkkk....",
    "....rllllllllllllllllllllllr....",
    "....rlllplllyllllllllllllllr....",
    "....rllllddddlllplddddlllllr....",
    "....rllllrrrrllpllrrrryllllr....",
    "....rlllleeeeelllleeeeellllr....",
    "....rlllleebeeyllleebeellllr....",
    "....rlllleeeeelllleeeeellllr....",
    "....rllllllllylllplllllllllr....",
    "....rlllylllllllllllllpllllr....",
    "....rllllllylllllllylllllllr....",
    "....rllllllllllylllllllllllr....",
    "....rllllyllllllllllyllllllr....",
    "....rlllllllpllllylllllllllr....",
    "....rlllllllllpllllllllllllr....",
    "....rllllllllllllllllllllllr....",
    "....rrrrrrrrrrrrrrrrrrrrrrrr....",
    "....rrrroorrrrrrrrrrrroorrrr....",
    "....oooooooooooooooooooooooo....",
    "....kkkkkkkkkkkkkkkkkkkkkkkk....",
    "....rrrrrrrrrrrrrrrrrrrrrrrr....",
    "....rrrrrrrrrrrrrrrrrrrrrrrr....",
    "........bbkbb......bbkbb........",
    "........bbobb......bbobb........",
    "................................",
)

KERNEL: Grid = (
    ".yy.",
    "ywwy",
    "ywwy",
    "ywoy",
    ".yy.",
)


class PopcornMachineView(MonsterView):
    SPRITES = {
        "popcorn_machine": SpriteSpec((_POPCORN_MACHINE,), POPCORN_MACHINE_PALETTE, outline=True),
    }
    ANCHOR = (16, 28)
    POOF_COLOR = (255, 210, 90)


class KernelView(ProjectileView):
    SPRITES = {
        "kernel": SpriteSpec((KERNEL,), KERNEL_PALETTE, outline=False),
    }
    PUFF_COLOR = (255, 230, 120)
