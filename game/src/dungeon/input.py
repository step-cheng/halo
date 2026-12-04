"""The single input structure that drives the simulation."""

from __future__ import annotations

from dataclasses import dataclass

from dungeon.geometry import ZERO, Vec2


@dataclass(frozen=True, slots=True)
class InputState:
    """One step of player intent.

    ``move`` is a direction (normalised by the sim), ``aim`` a world-space point.
    ``reload_pressed`` and ``roll_pressed`` are edge-triggered requests; the sim
    ignores them when the action isn't currently allowed.
    """

    move: Vec2 = ZERO
    aim: Vec2 = ZERO
    fire: bool = False
    reload_pressed: bool = False
    roll_pressed: bool = False
