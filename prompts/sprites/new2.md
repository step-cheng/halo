Add the look of a new monster to the game: a frog. Only its art is needed: it does not spawn, move or attack yet, so leave the game's behaviour alone.

- Look: a small green frog seen from the side, about 10 pixels wide and 7 tall, with a pale yellow throat, bulging eyes and long folded back legs, with the same dark outline as the other monsters. Give it a 2-frame hopping animation, a crouched wind-up pose and a leaping pose with its legs stretched out.
- Put its art and view in a new file, `src/dungeon/render/assets/frog.py`, with the view picking the pose from the monster's attack phase the way the wolf's does, and register it under the kind `frog`.

Everything else in the game should stay as it is.
