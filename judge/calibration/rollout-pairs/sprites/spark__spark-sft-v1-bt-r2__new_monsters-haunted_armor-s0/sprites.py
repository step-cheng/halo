from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

HAUNTED_ARMOR_PALETTE: dict[str, RGBA] = {
    "s": (214, 220, 230, 255),  # silver highlight
    "g": (170, 178, 192, 255),  # silver
    "d": (112, 122, 138, 255),  # darker dent
    "p": (152, 92, 220, 255),  # purple glow
    "u": (190, 150, 255, 255),  # light purple
    "r": (146, 78, 38, 255),  # rust
    "w": (128, 98, 46, 255),  # wood shaft / rusty shaft
    "a": (168, 174, 186, 255),  # steel blade
    "k": (176, 48, 48, 255),  # broken plume (red tattered)
}

HAUNTED_ARMOR: Grid = (
    "..........................",
    "..............k...a.......",
    "..............kk..aa......",
    "..............kk.aaa......",
    "..............sk..aaw.....",
    "...........ssssssssaw.....",
    "..........sggggggggsaw....",
    ".........sggggggggggsaw...",
    ".........sgppggggppgswaw..",
    "........sggppppppppggswaw.",
    "........sgguppppuupggswaw.",
    "........sggggggggggggswaw.",
    ".......sggggggggggggggswaw",
    "......sgggggdggggdgggggswa",
    "......sggpggggggggggpgsawa",
    "......sgggdggggggggdgggsaw",
    "......sggpggggggggggpgsgaw",
    "......sggggggggggggggggsaw",
    "......sggggggggggggggggsaw",
    ".......sggggggggggggggsw..",
    ".......sgggp..gggg..pgsaw.",
    ".......sgg....gg....ggsw..",
    "........ss....ss....ss....",
    "..........................",
    "..........................",
)


class HauntedArmorView(MonsterView):
    SPRITES = {
        "haunted_armor": SpriteSpec((HAUNTED_ARMOR,), HAUNTED_ARMOR_PALETTE, outline=True),
    }
    ANCHOR = (13, 23)
    POOF_COLOR = (140, 130, 180)
