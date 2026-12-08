Add the look of a new monster to the game: a boar. Only its art is needed: it does not spawn, move or attack yet, so leave the game's behaviour alone.

- Look: a brown boar seen from the side, about the hero's size, about 15 pixels wide and 10 tall, with a darker mane along its back, small curved tusks, a flat pink snout and short legs, with the same dark outline as the other monsters. Give it a 2-frame running animation, a wind-up pose pawing the ground with its head lowered and a charging pose with its tusks forward.
- Put its art and view in a new file, `src/dungeon/render/assets/boar.py`, with the view picking the pose from the monster's attack phase the way the wolf's does, and register it under the kind `boar`.

Everything else in the game should stay as it is.
