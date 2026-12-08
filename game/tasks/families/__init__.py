"""Every task variant, by ``family.name``."""

from __future__ import annotations

from tasks.families import attack_speed, damage, hitbox, movement, projectiles
from tasks.families.base import Variant

VARIANTS: dict[str, Variant] = {
    v.key: v
    for module in (hitbox, attack_speed, damage, movement, projectiles)
    for v in module.VARIANTS
}
FAMILIES = sorted({v.family for v in VARIANTS.values()})
