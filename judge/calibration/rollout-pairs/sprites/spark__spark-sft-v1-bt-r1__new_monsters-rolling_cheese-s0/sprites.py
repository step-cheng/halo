from __future__ import annotations

from dungeon.render.assets.base import MonsterView
from dungeon.render.pixels import RGBA, Grid, SpriteSpec

ROLLING_CHEESE_PALETTE: dict[str, RGBA] = {
    "y": (248, 228, 80, 255),  # cheese bright yellow
    "o": (232, 190, 60, 255),  # cheese shadow / darker yellow
    "h": (210, 170, 50, 255),  # hole light
    "d": (150, 110, 30, 255),  # hole dark centre / tick
    "e": (40, 40, 48, 255),  # eye / mouth black
    "w": (255, 255, 255, 255),  # eye highlight
    "b": (90, 70, 20, 255),  # tick dark brown
}

ROLLING_CHEESE_ROLL: tuple[Grid, ...] = (
    (
        "..........................",
        ".............o............",
        "........ooyyyyyyyoo.......",
        "......ooyyyyyyyyyyyoo.....",
        ".....oyyyyyyyyyyhyyyyo....",
        "....oyyyyyyyyyyhdhyyyyo...",
        "...oyyyyhyyyyyyyhyyyyyyo..",
        "...oyyyhdhyyyyyyyhyyyyyo..",
        "...yyyyyhyyyyyyyhdhyyyyy..",
        "..oyyyyyyweyyyyyweyyyyyyo.",
        "...yyyyyyeeyyyyyeeyhyyyy..",
        "...oyyyyyyyhyyyyyyhdhyyo..",
        "...ooooooohdhoooooohoooo..",
        "....ooooooeeeeeeeoobbbo...",
        ".....oooooooeeeoooobbb....",
        "......ooooooooooooobb.....",
        "........ooooooooooo.......",
        ".............o............",
        "..........................",
        "..........................",
    ),
    (
        "..........................",
        ".............o............",
        "........ooyyyyyyyoo.......",
        "......ooyyyyyyyhyyyoo.....",
        ".....oyyyyyyyyhdhyyyyo....",
        "....oyyyyyyyyyyhyyyyyyo...",
        "...oyyyyyyhyyyyyyyyyyyyo..",
        "...oyyyyyhdhyyyyyyyyyyyo..",
        "...yyyyyyyhyyyyyyyyyyyyy..",
        "..oyyyyyyweyyyyyweyyyyyyo.",
        "...yyyyyyeeyyyyyeeyyyyyy..",
        "...oyyyyyyyyyyyyyhyyyyyo..",
        "...ooooooooooohohdhooooo..",
        "....obbbooeeeeeeehooooo...",
        ".....bbboooheeeooooooo....",
        "......bboohdhoooooooo.....",
        "........ooohooooooo.......",
        ".............o............",
        "..........................",
        "..........................",
    ),
    (
        "..........................",
        ".............o............",
        "........ooyyyyyyyoo.......",
        "......bbyyyyyyyyyyyoo.....",
        ".....bbbyyyyyyyyyyyyyo....",
        "....obbbyyyyyyyhyyyyyyo...",
        "...oyyyhyyyyyyhdhyyyyyyo..",
        "...oyyhdhyyyyyyhyyyyyyyo..",
        "...yyyyhyyyyyyyyyyyyyyyy..",
        "..oyyyyyyweyyyyyweyyyyyyo.",
        "...yyyyyheeyyyyyeehyyyyy..",
        "...oyyyyyhyyyyyyyhdhyyyo..",
        "...ooooooohooooooohooooo..",
        "....oooooheeeeeeeoooooo...",
        ".....ooooohoeeeooooooo....",
        "......ooooooooooooooo.....",
        "........ooooooooooo.......",
        ".............o............",
        "..........................",
        "..........................",
    ),
    (
        "..........................",
        ".............o............",
        "........ooyyyyyhyoo.......",
        "......ooyyyyyyhdhyybb.....",
        ".....oyyyyyyhyyhyyybbb....",
        "....oyyyyhyhdhyyyyybbbo...",
        "...oyyyyhdhyhyyyyyyyyyyo..",
        "...oyyyyyhyyyyyyyyyyyyyo..",
        "...yyyyyyyyyyyyyyyyyyyyy..",
        "..oyyyyyyweyyyyyweyyyyyyo.",
        "...yyyyyyeeyyyyyeeyyyyyy..",
        "...oyyyyyyyyyyyhdhyyyyyo..",
        "...ooooooooooooohooooooo..",
        "....ooooooeeeeeeeoooooo...",
        ".....ooooohdeeeooooooo....",
        "......ooooohooooooooo.....",
        "........ooooooooooo.......",
        ".............o............",
        "..........................",
        "..........................",
    ),
)


class RollingCheeseView(MonsterView):
    SPRITES = {
        "rolling_cheese_roll": SpriteSpec(ROLLING_CHEESE_ROLL, ROLLING_CHEESE_PALETTE, outline=True),
    }
    ANCHOR = (13, 18)
    POOF_COLOR = (250, 230, 100)
