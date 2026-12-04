"""Countdown timer helper shared by the simulation systems."""

from __future__ import annotations


def tick(timer: float, dt: float, eps: float) -> float:
    """Count ``timer`` down by ``dt``; values at or below ``eps`` snap to exactly 0."""
    if timer <= 0.0:
        return 0.0
    timer -= dt
    return 0.0 if timer <= eps else timer
