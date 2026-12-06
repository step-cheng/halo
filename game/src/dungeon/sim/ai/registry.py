"""Maps a monster ``kind`` (from config) to its brain. Register new monster types here."""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType

from dungeon.sim.ai.brain import Brain
from dungeon.sim.ai.spider import SpiderBrain
from dungeon.sim.ai.troll import TrollBrain
from dungeon.sim.ai.wolf import WolfBrain

BRAINS: Mapping[str, Brain] = MappingProxyType(
    {
        "wolf": WolfBrain(),
        "troll": TrollBrain(),
        "spider": SpiderBrain(),
    }
)


def brain_for(kind: str) -> Brain:
    """The brain for a monster kind; raises KeyError with a helpful message if missing."""
    try:
        return BRAINS[kind]
    except KeyError:
        raise KeyError(f"no brain registered for monster kind {kind!r}") from None
