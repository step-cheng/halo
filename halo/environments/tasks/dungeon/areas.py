"""Imports every task area so its families register. A new area adds its families module here."""

from halo.environments.tasks.dungeon.monsters import grading as monsters  # noqa: F401
from halo.environments.tasks.dungeon.new_monsters import grading as new_monsters  # noqa: F401
from halo.environments.tasks.dungeon.new_weapons import grading as new_weapons  # noqa: F401
from halo.environments.tasks.dungeon.weapons import grading as weapons  # noqa: F401
