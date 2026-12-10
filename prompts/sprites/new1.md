Add the look of a new monster to the game: a bridge troll that fights with its fists. Only its art is needed: it does not spawn, move or attack yet, so leave the game's behaviour alone.

- Look: a squat brown troll seen from the front, round-bellied and about as wide as it is tall, about 18 pixels each way, with mossy patches on its shoulders, a long drooping nose and a rope belt, with the same dark outline as the other monsters. Give it a 2-frame waddling walk, a wind-up pose with one fist pulled back and a punching pose with that fist thrust forward.
- Put its art and view in a new file, `src/dungeon/render/assets/bridge_troll.py`, with the view picking the pose from the monster's attack phase the way the wolf's does, and register it under the kind `bridge_troll`.

Everything else in the game should stay as it is.
