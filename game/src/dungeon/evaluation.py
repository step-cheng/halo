"""Run bot episodes headlessly and aggregate difficulty metrics (used by tools/eval.py)."""

from __future__ import annotations

import ast
import dataclasses
import statistics
from collections.abc import Callable, Mapping, Sequence
from dataclasses import asdict, dataclass, field
from types import MappingProxyType

from dungeon.bots.base import Bot
from dungeon.bots.basic_bot import BasicBot
from dungeon.bots.random_bot import RandomBot
from dungeon.bots.skilled_bot import SkilledBot
from dungeon.config import DEFAULT_CONFIG, GameConfig, MonsterConfig
from dungeon.env import GAME_OVER, TIMEOUT, VICTORY, DungeonEnv
from dungeon.sim.events import HeroHurt, MonsterHurt, ShotFired

BotFactory = Callable[[GameConfig, int], Bot]

BOTS: Mapping[str, BotFactory] = MappingProxyType(
    {
        "random": RandomBot,
        "basic": BasicBot,
        "skilled": SkilledBot,
    }
)


@dataclass(frozen=True)
class EpisodeResult:
    bot: str
    seed: int
    outcome: str  # victory / game_over / timeout
    time: float  # game seconds when the episode ended
    damage_taken: int
    shots_fired: int
    shots_hit: int
    damage_by_kind: dict[str, int] = field(default_factory=dict)


def run_episode(bot_name: str, seed: int, config: GameConfig = DEFAULT_CONFIG) -> EpisodeResult:
    """Play one seeded episode with a fresh bot (the bot's own RNG is seeded with ``seed``)."""
    env = DungeonEnv(config)
    state = env.reset(seed)
    bot = BOTS[bot_name](config, seed)
    shots = hits = damage = 0
    by_kind: dict[str, int] = {m.kind: 0 for m in config.monsters}
    while True:
        result = env.step(bot.act(state))
        for e in result.events:
            if isinstance(e, ShotFired):
                shots += 1
            elif isinstance(e, MonsterHurt):
                hits += 1
            elif isinstance(e, HeroHurt):
                damage += e.damage
                by_kind[e.source_kind] = by_kind.get(e.source_kind, 0) + e.damage
        if result.done:
            assert result.outcome is not None
            return EpisodeResult(
                bot_name, seed, result.outcome, state.time, damage, shots, hits, by_kind
            )


def _mean(values: list[float]) -> float | None:
    return round(statistics.fmean(values), 4) if values else None


def _median(values: list[float]) -> float | None:
    return round(statistics.median(values), 4) if values else None


def summarize(results: list[EpisodeResult]) -> dict[str, object]:
    """Aggregate metrics for one bot's episodes (rounded so JSON is stable)."""
    n = len(results)
    wins = [r for r in results if r.outcome == VICTORY]
    shots = sum(r.shots_fired for r in results)
    hits = sum(r.shots_hit for r in results)
    kinds = sorted({k for r in results for k in r.damage_by_kind})
    return {
        "episodes": n,
        "win_rate": round(len(wins) / n, 4) if n else 0.0,
        "loss_rate": round(sum(r.outcome == GAME_OVER for r in results) / n, 4) if n else 0.0,
        "timeout_rate": round(sum(r.outcome == TIMEOUT for r in results) / n, 4) if n else 0.0,
        "mean_clear_time": _mean([r.time for r in wins]),
        "median_clear_time": _median([r.time for r in wins]),
        "mean_damage_taken": _mean([float(r.damage_taken) for r in results]),
        "mean_shots_fired": _mean([float(r.shots_fired) for r in results]),
        "accuracy": round(hits / shots, 4) if shots else None,
        "mean_damage_to_hero_by_monster": {
            k: _mean([float(r.damage_by_kind.get(k, 0)) for r in results]) for k in kinds
        },
    }


def episode_dict(result: EpisodeResult) -> dict[str, object]:
    """A JSON-ready dict for one episode."""
    d = asdict(result)
    d["time"] = round(result.time, 4)
    return d


def apply_overrides(config: GameConfig, overrides: Sequence[str]) -> GameConfig:
    """Return ``config`` with ``path=value`` overrides applied.

    Paths are dotted field names, e.g. ``hero.hp=3`` or ``gun.spread_deg=5``; a
    monster kind can start the path, e.g. ``wolf.speed=110`` or
    ``troll.attack.draw_time=0.5``. Values are Python literals.
    """
    for item in overrides:
        path, sep, raw = item.partition("=")
        if not sep:
            raise ValueError(f"override {item!r} must look like path=value")
        try:
            value: object = ast.literal_eval(raw)
        except (ValueError, SyntaxError):
            value = raw
        parts = path.strip().split(".")
        kinds = [m.kind for m in config.monsters]
        if parts[0] in kinds:
            i = kinds.index(parts[0])
            monster = _replace_path(config.monsters[i], parts[1:], value)
            if not isinstance(monster, MonsterConfig):
                raise ValueError(f"override {item!r} must set a field, not a whole monster")
            config = dataclasses.replace(
                config, monsters=(*config.monsters[:i], monster, *config.monsters[i + 1 :])
            )
        else:
            updated = _replace_path(config, parts, value)
            if not isinstance(updated, GameConfig):
                raise ValueError(f"override {item!r} must set a field, not the whole config")
            config = updated
    return config


def _replace_path(obj: object, parts: list[str], value: object) -> object:
    if not parts:
        return value
    if not dataclasses.is_dataclass(obj) or isinstance(obj, type):
        raise ValueError(f"cannot set {'.'.join(parts)!r} on {type(obj).__name__}")
    name = parts[0]
    if name not in {f.name for f in dataclasses.fields(obj)}:
        raise ValueError(f"{type(obj).__name__} has no field {name!r}")
    return dataclasses.replace(obj, **{name: _replace_path(getattr(obj, name), parts[1:], value)})
