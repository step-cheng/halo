"""Every tunable number and behaviour table in the game.

All speeds are pixels per second, all durations seconds, all sizes logical pixels.
Everything is a frozen dataclass so configs are values: build variants with
``dataclasses.replace`` and pass them to ``World`` / ``DungeonEnv``.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class IntentKind(Enum):
    """Movement intents a monster can pick from its behaviour table."""

    CHASE = "chase"  # toward the hero, rotated by a fixed random jitter
    STRAFE = "strafe"  # perpendicular to the hero direction, random side
    WANDER = "wander"  # a random direction
    RETREAT = "retreat"  # away from the hero, rotated by a fixed random jitter
    DRIFT_TOWARD = "drift_toward"  # toward the hero at reduced speed
    STOP = "stop"  # stand still


@dataclass(frozen=True)
class BoxDef:
    """An AABB relative to an entity's position (the centre of its feet)."""

    w: float
    h: float
    ox: float = 0.0  # centre x offset from the entity position
    oy: float = 0.0  # centre y offset from the entity position


@dataclass(frozen=True)
class IntentOption:
    """One weighted row of a behaviour-table band."""

    kind: IntentKind
    weight: float
    jitter_deg: float = 0.0  # +- rotation for CHASE / RETREAT
    duration: tuple[float, float] | None = None  # overrides the monster's intent duration


@dataclass(frozen=True)
class DistanceBand:
    """Intent weights used while the hero is in [min_dist, max_dist) px away."""

    name: str
    min_dist: float
    max_dist: float
    options: tuple[IntentOption, ...]


@dataclass(frozen=True)
class BehaviourTable:
    """Distance bands, checked in order; the first band containing the distance wins."""

    bands: tuple[DistanceBand, ...]


@dataclass(frozen=True)
class DisplayConfig:
    tile: int = 16  # tile size in logical px
    scale: float = 2.0  # window pixels per logical pixel
    alt_scale: float = 1.5  # scale toggled with F
    max_fps: int = 120  # render frame cap
    title: str = "Dungeon"


@dataclass(frozen=True)
class SimConfig:
    dt: float = 1.0 / 60.0  # fixed simulation timestep
    max_steps_per_frame: int = 5  # accumulator cap (avoids the spiral of death)
    time_eps: float = 1e-6  # timers below this count as expired
    overlap_eps: float = 0.01  # allowed body-box overlap after a step
    relax_passes: int = 3  # body-vs-body relaxation passes per step


@dataclass(frozen=True)
class RoomConfig:
    tiles: tuple[int, int] = (30, 20)  # room width x height in tiles, including the 1-tile wall border
    pillar_tiles: tuple[tuple[int, int], ...] = ((8, 8), (19, 8))  # top-left tile of each pillar
    pillar_size: int = 3  # pillars are pillar_size x pillar_size tiles
    hero_spawn: tuple[float, float] = (240.0, 280.0)  # bottom centre of the floor
    monster_min_hero_dist: float = 180.0  # monsters spawn at least this far from the hero
    spawn_attempts: int = 2000  # placement retries before raising
    torches: tuple[tuple[float, float], ...] = (  # torch positions (on walls)
        (136.0, 8.0),
        (344.0, 8.0),
        (8.0, 160.0),
        (472.0, 160.0),
    )


@dataclass(frozen=True)
class HeroConfig:
    hp: float = 6.0
    speed: float = 180.0
    hurt_iframes: float = 0.75  # invincibility after taking damage
    body: BoxDef = BoxDef(15, 9, 0, -4.5)
    hurt: BoxDef = BoxDef(12, 19, 0, -11.5)  # 1 px inside the standing sprite on every side
    hand_offset: tuple[float, float] = (0.0, -10.5)  # gun pivot relative to position


@dataclass(frozen=True)
class GunConfig:
    """The hero's gun. ``kind`` selects its look (render/assets); ``projectile`` the shot's look."""

    kind: str
    projectile: str  # Projectile.kind of each shot
    fire_cooldown: float
    magazine: int
    reload_time: float
    bullet_speed: float
    bullet_damage: float
    bullet_lifetime: float
    bullet_radius: float
    spread_deg: float  # +- random spread per shot
    muzzle_offset: float  # muzzle distance from the hand along the aim


PISTOL = GunConfig(
    kind="pistol",
    projectile="bullet",
    fire_cooldown=0.20,
    magazine=6,
    reload_time=1.2,
    bullet_speed=900.0,
    bullet_damage=1,
    bullet_lifetime=1.0,
    bullet_radius=3.0,
    spread_deg=0.0,
    muzzle_offset=13.5,
)


@dataclass(frozen=True)
class RollConfig:
    duration: float = 0.35
    speed_mult: float = 2.2  # roll speed = hero speed * speed_mult
    iframes: float = 0.25  # invincible for this long from the roll start
    cooldown: float = 0.6  # counted from the end of the roll


@dataclass(frozen=True)
class SteeringConfig:
    accel: float = 900.0  # max change of velocity, px/s^2
    separation_radius: float = 36.0  # same-type monsters push apart within this distance
    separation_weight: float = 0.8  # separation strength relative to move speed
    wall_lookahead: float = 18.0  # probe distance for wall sliding
    drift_speed_factor: float = 0.4  # DRIFT_TOWARD speed relative to move speed


@dataclass(frozen=True)
class HitReactionConfig:
    flash_time: float = 0.08  # white flash on damage (renderer)
    knockback_speed: float = 90.0  # initial knockback impulse, px/s
    knockback_time: float = 0.1  # impulse decays linearly to zero over this time


@dataclass(frozen=True)
class WolfAttackConfig:
    trigger_range: float = 39.0  # centre-to-centre distance that starts the attack
    windup: float = 0.35
    facing_lock: float = 0.15  # facing locks for the final part of the wind-up
    lunge_time: float = 0.10
    lunge_distance: float = 36.0
    recover: float = 0.5
    cooldown: float = 1.2  # after recovering
    damage: float = 1
    bite: BoxDef = BoxDef(15, 12)  # size of the bite hitbox
    bite_reach: float = 15.0  # bite centre distance in front of the mouth origin
    mouth_offset: tuple[float, float] = (0.0, -7.5)  # bite origin relative to position


@dataclass(frozen=True)
class TrollAttackConfig:
    max_range: float = 390.0
    draw_time: float = 0.7
    aim_lock: float = 0.15  # aim locks for the final part of the draw
    arrow_speed: float = 330.0
    arrow_damage: float = 1
    arrow_lifetime: float = 3.0
    arrow_radius: float = 3.0
    cooldown: tuple[float, float] = (1.8, 2.5)  # uniform random after firing
    initial_cooldown: tuple[float, float] = (0.5, 2.5)  # uniform random at spawn
    bow_offset: tuple[float, float] = (0.0, -18.0)  # arrow origin relative to position


AttackConfig = WolfAttackConfig | TrollAttackConfig


@dataclass(frozen=True)
class MonsterConfig:
    """Everything that defines a monster type. ``kind`` selects its brain module."""

    kind: str
    hp: float
    speed: float
    body: BoxDef
    hurt: BoxDef
    behaviour: BehaviourTable
    attack: AttackConfig
    intent_duration: tuple[float, float] = (0.4, 1.2)


WOLF = MonsterConfig(
    kind="wolf",
    hp=4,
    speed=142.5,
    body=BoxDef(21, 10, 0, -5),
    hurt=BoxDef(27, 15, 0, -7.5),
    behaviour=BehaviourTable(
        bands=(
            DistanceBand(
                "hunt",
                0.0,
                float("inf"),
                (
                    IntentOption(IntentKind.CHASE, 55, jitter_deg=40),
                    IntentOption(IntentKind.STRAFE, 20),
                    IntentOption(IntentKind.WANDER, 10),
                    IntentOption(IntentKind.STOP, 15, duration=(0.3, 0.8)),
                ),
            ),
        )
    ),
    attack=WolfAttackConfig(),
)

TROLL = MonsterConfig(
    kind="troll",
    hp=8,
    speed=82.5,
    body=BoxDef(24, 12, 0, -6),
    hurt=BoxDef(27, 27, 0, -13.5),
    behaviour=BehaviourTable(
        bands=(
            DistanceBand(
                "close",
                0.0,
                180.0,
                (
                    IntentOption(IntentKind.RETREAT, 60, jitter_deg=35),
                    IntentOption(IntentKind.WANDER, 25),
                    IntentOption(IntentKind.STOP, 15),
                ),
            ),
            DistanceBand(
                "preferred",
                180.0,
                330.0,
                (
                    IntentOption(IntentKind.WANDER, 25),
                    IntentOption(IntentKind.STRAFE, 25),
                    IntentOption(IntentKind.STOP, 50),
                ),
            ),
            DistanceBand(
                "far",
                330.0,
                float("inf"),
                (
                    IntentOption(IntentKind.WANDER, 60),
                    IntentOption(IntentKind.STOP, 25),
                    IntentOption(IntentKind.DRIFT_TOWARD, 15),
                ),
            ),
        )
    ),
    attack=TrollAttackConfig(),
)


@dataclass(frozen=True)
class FeelConfig:
    """Render-only game feel; never affects the simulation."""

    muzzle_frames: int = 2  # render frames the muzzle flash stays up
    kick_px: float = 3.0  # camera kick opposite the aim on each shot
    kick_recover: float = 0.08  # seconds for the kick to return to zero
    shake_per_shot: float = 2.25
    shake_on_hurt: float = 7.5
    shake_decay: float = 0.85  # shake multiplier per 60 Hz frame
    shake_cap: float = 9.0
    hurt_flash_time: float = 0.3  # red screen-edge flash
    monster_flash_time: float = 0.08  # white flash on damage
    poof_particles: int = 14
    puff_particles: int = 4


@dataclass(frozen=True)
class SpawnGroup:
    kind: str
    count: int


@dataclass(frozen=True)
class EvalConfig:
    max_game_seconds: float = 180.0  # episode step cap; reaching it counts as a timeout


@dataclass(frozen=True)
class GameConfig:
    """Root config. ``DEFAULT_CONFIG`` is the shipped tuning."""

    display: DisplayConfig = field(default_factory=DisplayConfig)
    sim: SimConfig = field(default_factory=SimConfig)
    room: RoomConfig = field(default_factory=RoomConfig)
    hero: HeroConfig = field(default_factory=HeroConfig)
    gun: GunConfig = PISTOL
    roll: RollConfig = field(default_factory=RollConfig)
    steering: SteeringConfig = field(default_factory=SteeringConfig)
    hit_reaction: HitReactionConfig = field(default_factory=HitReactionConfig)
    monsters: tuple[MonsterConfig, ...] = (WOLF, TROLL)
    spawns: tuple[SpawnGroup, ...] = (SpawnGroup("wolf", 3), SpawnGroup("troll", 3))
    eval: EvalConfig = field(default_factory=EvalConfig)
    feel: FeelConfig = field(default_factory=FeelConfig)

    @property
    def surface_size(self) -> tuple[int, int]:
        """The logical surface: the room, walls included, in logical px."""
        w, h = self.room.tiles
        return w * self.display.tile, h * self.display.tile

    def monster(self, kind: str) -> MonsterConfig:
        """Look up a monster type by kind; raises KeyError if it is unknown."""
        for m in self.monsters:
            if m.kind == kind:
                return m
        raise KeyError(f"unknown monster kind: {kind!r}")


DEFAULT_CONFIG = GameConfig()
