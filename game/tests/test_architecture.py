"""Architecture rules: the simulation, headless env and sprite assets never import pygame."""

import re
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src" / "dungeon"


def test_sim_env_bots_assets_do_not_import_pygame() -> None:
    code = (
        "import sys\n"
        "import dungeon.sim, dungeon.sim.world, dungeon.env, dungeon.evaluation\n"
        "import dungeon.bots.random_bot, dungeon.bots.basic_bot, dungeon.bots.skilled_bot\n"
        "import dungeon.render.pixels, dungeon.render.assets.registry\n"
        "assert 'pygame' not in sys.modules, 'pygame was imported'\n"
    )
    subprocess.run([sys.executable, "-c", code], check=True)


def test_no_pygame_imports_in_sim_or_asset_sources() -> None:
    pattern = re.compile(r"^\s*(import|from)\s+pygame", re.MULTILINE)
    sources = (
        *(SRC / "sim").rglob("*.py"),
        *(SRC / "render" / "assets").rglob("*.py"),
        SRC / "render" / "pixels.py",
    )
    for path in sources:
        assert not pattern.search(path.read_text()), f"{path} imports pygame"
