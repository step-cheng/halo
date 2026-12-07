"""Maps each kind to the view that draws it, and collects every sprite. Register new assets here.

Monster kinds match ``MonsterConfig.kind``, weapon kinds ``GunConfig.kind`` and projectile kinds
``Projectile.kind``.
"""

from __future__ import annotations

from collections.abc import Mapping
from types import MappingProxyType
from typing import TypeVar

from dungeon.render.assets import props
from dungeon.render.assets.arrow import ArrowView
from dungeon.render.assets.base import MonsterView, ProjectileView, WeaponView
from dungeon.render.assets.bullet import BulletView
from dungeon.render.assets.hero import HeroView
from dungeon.render.assets.pistol import PistolView
from dungeon.render.assets.troll import TrollView
from dungeon.render.assets.wolf import WolfView
from dungeon.render.pixels import SpriteSpec

MONSTER_VIEWS: Mapping[str, type[MonsterView]] = MappingProxyType(
    {
        "wolf": WolfView,
        "troll": TrollView,
    }
)

PROJECTILE_VIEWS: Mapping[str, type[ProjectileView]] = MappingProxyType(
    {
        "bullet": BulletView,
        "arrow": ArrowView,
    }
)

WEAPON_VIEWS: Mapping[str, type[WeaponView]] = MappingProxyType(
    {
        "pistol": PistolView,
    }
)

View = TypeVar("View")


def view_for(views: Mapping[str, View], kind: str) -> View:
    """The view registered for ``kind``; raises KeyError with a helpful message if missing."""
    try:
        return views[kind]
    except KeyError:
        raise KeyError(f"no view registered for {kind!r} in render/assets/registry.py") from None


def _all_sprites() -> dict[str, SpriteSpec]:
    tables = [HeroView.SPRITES, props.SPRITES]
    for views in (MONSTER_VIEWS, PROJECTILE_VIEWS, WEAPON_VIEWS):
        tables += [view.SPRITES for view in views.values()]
    sprites: dict[str, SpriteSpec] = {}
    for table in tables:
        for name, spec in table.items():
            if name in sprites:
                raise ValueError(f"sprite name {name!r} is used twice; start it with its kind")
            sprites[name] = spec
    return sprites


# Every sprite the game draws, by name (what tools/render_sprite.py renders).
SPRITES: Mapping[str, SpriteSpec] = MappingProxyType(_all_sprites())
