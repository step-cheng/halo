from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

ROLLING_CHEESE_PALETTE: dict[str, RGBA] = {
    "y": (242, 210, 70, 255),  # main cheese yellow
    "d": (212, 175, 45, 255),  # dark rim / crust
    "l": (255, 235, 125, 255),  # highlight
    "h": (165, 120, 30, 255),  # hole interior
    "e": (40, 30, 15, 255),  # eye
    "w": (255, 255, 255, 255),  # eye shine
    "m": (90, 35, 30, 255),  # mouth
}

ROLLING_CHEESE_RUN: tuple[Grid, ...] = (
    (
        "..........................",
        "..........................",
        ".............d............",
        ".........ddddldddd........",
        "........ddllllyyydd.......",
        ".......dllllllyyyyyd......",
        "......dlllllllyyyyyyd.....",
        ".....ddlllhhhlyyyyyydd....",
        ".....dllllhhhhyyyyyyyd....",
        ".....dllllhhhlyyeyyyyd....",
        ".....dyyyywyyyyyhhhyyd....",
        "....dyyyyyyyyyyyhhhyyyd...",
        ".....dyyyyyyyyyyhhhyyd....",
        ".....dyyyyyyyyyyyyyyyd....",
        ".....dyyyyhhhmmmyyyyyd....",
        ".....ddyyyhhhmyyyyyydd....",
        "......dyyyyyyyyyyyyyd.....",
        ".......dyyyyyyyyyyyd......",
        "........ddyyyyyyydd.......",
        ".........ddddydddd........",
        ".............d............",
        "..........................",
    ),
    (
        "..........................",
        "..........................",
        ".............d............",
        ".........ddddldddd........",
        "........ddllllyyydd.......",
        ".......dllllllyyyyyd......",
        "......dlllllllyyyyyyd.....",
        ".....ddlllllllyyyyyydd....",
        ".....dlllhhlllyhhhyyyd....",
        ".....dlllhhlllyhhhyyyd....",
        ".....dyyyhhyyyyhhhyyyd....",
        "....dyyyyyyyyyyyhyyyyyd...",
        ".....dyyyyyyyyyyyyyyyd....",
        ".....dyyyyyyyyyyyyyyyd....",
        ".....dyyyyymhhhmyyyyyd....",
        ".....ddyyyyyhhhyyyyydd....",
        "......dyyyyyhhhyyyyyd.....",
        ".......dyyyyyyyyyyyd......",
        "........ddyyyyyyydd.......",
        ".........ddddydddd........",
        ".............d............",
        "..........................",
    ),
    (
        "..........................",
        "..........................",
        ".............d............",
        ".........ddddldddd........",
        "........ddllllyyydd.......",
        ".......dllllllyyyyyd......",
        "......dlllllllyyyyyyd.....",
        ".....ddlllllllhhhyyydd....",
        ".....dllllllllhhhyyyyd....",
        ".....dllllelllyyeyyyyd....",
        ".....dyyhhhyyyyywyyyyd....",
        "....dyyyhhhyyyyyyyyyyyd...",
        ".....dyyhhhyyyyyyyyyyd....",
        ".....dyyyyyyyyhhhyyyyd....",
        ".....dyyyyymmhhhhyyyyd....",
        ".....ddyyyyyymhhhyyydd....",
        "......dyyyyyyyyyyyyyd.....",
        ".......dyyyyyyyyyyyd......",
        "........ddyyyyyyydd.......",
        ".........ddddydddd........",
        ".............d............",
        "..........................",
    ),
    (
        "..........................",
        "..........................",
        ".............d............",
        ".........ddddldddd........",
        "........ddllllyyydd.......",
        ".......dllllllyyyyyd......",
        "......dlllllhhhyyyyyd.....",
        ".....ddlllllhhhyyyyydd....",
        ".....dllllllhhhyyyyyyd....",
        ".....dllllelllyyeyyyyd....",
        ".....dyyyywyyyyywyyyyd....",
        "....dyyyyyhyyyyyyyyyyyd...",
        ".....dyyyhhhyyyyhhyyyd....",
        ".....dyyyhhhyyyyhhyyyd....",
        ".....dyyyhhhmmmmhhyyyd....",
        ".....ddyyyyyymyyyyyydd....",
        "......dyyyyyyyyyyyyyd.....",
        ".......dyyyyyyyyyyyd......",
        "........ddyyyyyyydd.......",
        ".........ddddydddd........",
        ".............d............",
        "..........................",
    ),
)


class RollingCheeseView(MonsterView):
    SPRITES = {
        "rolling_cheese_run": SpriteSpec(ROLLING_CHEESE_RUN, ROLLING_CHEESE_PALETTE, outline=True),
    }
    ANCHOR = (13, 21)
    POOF_COLOR = (242, 210, 90)
