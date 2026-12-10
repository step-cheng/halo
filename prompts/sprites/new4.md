Add the look of a new monster to the game: a skeleton archer, with the arrow it shoots. Only the art is needed: it does not spawn, move or shoot yet, so leave the game's behaviour alone.

- Look: a skeleton seen from the front, about 11 pixels wide and 15 tall, with a tattered green hood and a longbow in its left hand, with the same dark outline as the other monsters. Give it a 2-frame walking animation with the bow held low, a pose with the bow raised and a pose with the bow drawn and an arrow nocked.
- The arrow is its own small sprite, about 9 by 3 pixels: a white bone shaft with a jagged bone tip and grey fletching.
- Put the skeleton's art and view in a new file, `src/dungeon/render/assets/skeleton_archer.py`, and the arrow's in another, `src/dungeon/render/assets/bone_arrow.py`, with the skeleton's view picking the pose from the monster's attack phase the way the troll's does. Register the skeleton under the kind `skeleton_archer` and the arrow under the projectile kind `bone_arrow`.

Everything else in the game should stay as it is.
