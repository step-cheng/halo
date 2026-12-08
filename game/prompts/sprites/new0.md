Add the look of a new monster to the game: a snow wolf. Only its art is needed: it does not spawn, move or attack yet, so leave the game's behaviour alone.

- Look: a white wolf seen from the side, a little bigger and bulkier than the grey wolf, about 20 pixels wide and 13 tall, with pale blue-grey shading on its belly and legs, a thick ruff of fur at its neck and an icy blue eye, with the same dark outline as the other monsters. Give it a 2-frame running animation, a crouched wind-up pose and a biting pose with its jaws open.
- Put its art and view in a new file, `src/dungeon/render/assets/snow_wolf.py`, with the view picking the pose from the monster's attack phase the way the wolf's does, and register it under the kind `snow_wolf`.

Everything else in the game should stay as it is.
