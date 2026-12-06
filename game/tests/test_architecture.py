"""Architecture rules: the simulation, headless env and sprite art never import pygame."""

import re
import subprocess
import sys
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src" / "dungeon"


def test_sim_env_bots_do_not_import_pygame() -> None:
    code = (
        "import sys\n"
        "import dungeon.sim, dungeon.sim.world, dungeon.env, dungeon.evaluation\n"
        "import dungeon.bots.random_bot, dungeon.bots.basic_bot, dungeon.bots.skilled_bot\n"
        "import dungeon.render.sprite_art\n"
        "assert 'pygame' not in sys.modules, 'pygame was imported'\n"
    )
    subprocess.run([sys.executable, "-c", code], check=True)


def test_no_pygame_imports_in_sim_or_sprite_art_sources() -> None:
    pattern = re.compile(r"^\s*(import|from)\s+pygame", re.MULTILINE)
    for path in (*(SRC / "sim").rglob("*.py"), SRC / "render" / "sprite_art.py"):
        assert not pattern.search(path.read_text()), f"{path} imports pygame"
