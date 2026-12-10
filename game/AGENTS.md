# Dungeon

A top-down bullet-hell dungeon crawler: one hero with a gun against monsters in a single stone room. Clearing the
room is Victory; dropping to 0 HP is Game Over. README.md is the human guide (setup, controls, bot results).

Before you add or change anythhing about the codebase, read the design doc for it:

- `src/monster_design.md`: what a monster is made of, the game's default monsters, and how words such as "fast",
  "tanky" or "large" translate into numbers.
- `src/weapon_design.md`: the same for weapons and the shots they fire.

Work in small steps and run the tests after each edit. Check a new sprite with `python tools/render_sprite.py <name>` and
`PYTHONPATH=src python -m pytest -q tests/test_pixels.py tests/test_asset_views.py`.