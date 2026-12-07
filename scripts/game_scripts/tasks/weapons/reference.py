"""Reference solutions for the weapons families: exact edits to the base game, parametrised by a task's params.

Each edit replaces text that must occur exactly once, so a base game that drifted from what these were written
against fails loudly instead of yielding a reference that silently does nothing.
"""

from __future__ import annotations

import re
from typing import Any

from scripts.game_scripts.tasks.task import Files

CONFIG = "src/dungeon/config.py"
GUN = "src/dungeon/sim/gun.py"
COMBAT = "src/dungeon/sim/combat.py"
STATE = "src/dungeon/sim/state.py"
EVENTS = "src/dungeon/sim/events.py"
EFFECTS = "src/dungeon/render/effects.py"
RENDERER = "src/dungeon/render/renderer.py"
BULLET = "src/dungeon/render/assets/bullet.py"
INPUT = "src/dungeon/input.py"
APP = "src/dungeon/app.py"
HUD = "src/dungeon/render/hud.py"


def replace_once(files: Files, path: str, old: str, new: str) -> None:
    text = files[path]
    n = text.count(old)
    if n != 1:
        raise ValueError(f"reference edit expects exactly one {old[:60]!r} in {path}, found {n}")
    files[path] = text.replace(old, new)


def set_config(files: Files, section: str, field: str, value: Any) -> None:
    """Set ``field``'s default in config.py's ``section`` dataclass (e.g. GunConfig.fire_cooldown)."""
    text = files[CONFIG]
    start = text.index(f"class {section}:")
    end = text.find("\n@dataclass", start)
    end = len(text) if end < 0 else end
    body = text[start:end]
    pattern = re.compile(rf"^(    {field}: [^=]+= )([^\s#]+)", re.M)
    if len(pattern.findall(body)) != 1:
        raise ValueError(f"{section}.{field} is not a single field with a default in {CONFIG}")
    files[CONFIG] = text[:start] + pattern.sub(lambda m: m.group(1) + repr(value), body) + text[end:]


def add_config(files: Files, section: str, line: str) -> None:
    """Append a field line (``name: type = default  # comment``) to config.py's ``section`` dataclass."""
    text = files[CONFIG]
    start = text.index(f"class {section}:")
    end = text.find("\n\n\n", start)
    files[CONFIG] = text[:end] + f"\n    {line}" + text[end:]


def gun_stats(files: Files, stats: dict[str, Any]) -> None:
    """Set the hero's gun's numbers in config.py's ``PISTOL = GunConfig(...)``."""
    text = files[CONFIG]
    start = text.index("PISTOL = GunConfig(")
    end = text.index("\n)\n", start)
    body = text[start:end]
    for field, value in stats.items():
        pattern = re.compile(rf"^(    {field}=)([^,]+),", re.M)
        if len(pattern.findall(body)) != 1:
            raise ValueError(f"PISTOL sets {field} other than once in {CONFIG}")
        body = pattern.sub(lambda m, v=value: f"{m.group(1)}{v!r},", body)
    files[CONFIG] = text[:start] + body + text[end:]


# --------------------------------------------------------------------------- visuals
def bullet_disc(files: Files) -> None:
    """Draw hero bullets as discs of their hit radius instead of the fixed 3 px sprite."""
    replace_once(
        files,
        BULLET,
        "        super().draw(canvas, p, ctx)\n",
        """        r = max(1, round(p.radius))
        canvas.circle((255, 222, 64), p.pos, r)
        canvas.circle((255, 255, 236), p.pos, max(1, r // 2))
""",
    )


def bullet_colour(files: Files, rgb: tuple[int, int, int]) -> None:
    r, g, b = rgb
    light = tuple(round(c + (255 - c) * 0.6) for c in rgb)
    replace_once(
        files,
        BULLET,
        """    "y": (255, 222, 64, 255),
    "w": (255, 255, 236, 255),""",
        f"""    "y": ({r}, {g}, {b}, 255),
    "w": ({light[0]}, {light[1]}, {light[2]}, 255),""",
    )
    replace_once(
        files,
        BULLET,
        "(shade, shade * 4 // 5, 40)",
        f"(shade * {r} // 255, shade * {g} // 255, shade * {b} // 255)",
    )


# --------------------------------------------------------------------------- shotgun
def shotgun(files: Files, pellets: int, fan: float) -> None:
    pellet_fire(files, pellets, fan)


def pellet_fire(files: Files, pellets: int, fan: float) -> None:
    """Guns gain a pellet count and fan (``pellets`` and ``fan`` by default); a trigger pull fires them all."""
    add_config(files, "GunConfig", f"pellets: int = {pellets}  # projectiles per trigger pull, fanned evenly")
    add_config(files, "GunConfig", f"pellet_fan_deg: float = {float(fan)}  # angle between the outermost pellets")
    replace_once(
        files,
        GUN,
        """    direction = aim_direction(hero, cfg)
    if g.spread_deg > 0.0:
        direction = direction.rotated(math.radians(state.rng.uniform(-g.spread_deg, g.spread_deg)))
    pivot = gun_pivot(hero, cfg)
    muzzle = pivot + direction * g.muzzle_offset
    pid = state.new_id()
    state.projectiles.append(
        Projectile(
            id=pid,
            kind=g.projectile,
            team=Team.HERO,
            pos=muzzle,
            vel=direction * g.bullet_speed,
            radius=g.bullet_radius,
            damage=g.bullet_damage,
            lifetime=g.bullet_lifetime,
            origin=pivot,
            source_id=hero.id,
            source_kind="hero",
        )
    )
    hero.gun.ammo -= 1
    hero.gun.cooldown = g.fire_cooldown
    events.append(ShotFired(pid, muzzle, direction))""",
        """    aim = aim_direction(hero, cfg)
    if g.spread_deg > 0.0:
        aim = aim.rotated(math.radians(state.rng.uniform(-g.spread_deg, g.spread_deg)))
    pivot = gun_pivot(hero, cfg)
    for k in range(g.pellets):
        offset = 0.0 if g.pellets == 1 else -g.pellet_fan_deg / 2 + g.pellet_fan_deg * k / (g.pellets - 1)
        direction = aim.rotated(math.radians(offset))
        muzzle = pivot + direction * g.muzzle_offset
        pid = state.new_id()
        state.projectiles.append(
            Projectile(
                id=pid,
                kind=g.projectile,
                team=Team.HERO,
                pos=muzzle,
                vel=direction * g.bullet_speed,
                radius=g.bullet_radius,
                damage=g.bullet_damage,
                lifetime=g.bullet_lifetime,
                origin=pivot,
                source_id=hero.id,
                source_kind="hero",
            )
        )
        if k == g.pellets // 2:
            events.append(ShotFired(pid, pivot + aim * g.muzzle_offset, aim))
    hero.gun.ammo -= 1
    hero.gun.cooldown = g.fire_cooldown""",
    )


# --------------------------------------------------------------------------- pierce
def pierce(files: Files, count: int) -> None:
    add_config(files, "GunConfig", f"pierce: int = {count}  # monsters one bullet can hit before it is spent")
    replace_once(
        files,
        COMBAT,
        """            if p.team is Team.HERO:
                damage_monster(monsters_by_id[hit.target_id], p.damage, p.vel, cfg, events)
            else:
                source = _source_monster(p, state, monsters_by_id)
                damage_hero(state, p.damage, source, cfg, events)
            continue""",
        """            if p.team is Team.HERO:
                damage_monster(monsters_by_id[hit.target_id], p.damage, p.vel, cfg, events)
                if len(p.hit_ids) < cfg.gun.pierce:
                    # fly on from the point of contact; the monster just hit is no longer a target
                    p.pos = start + (end - start) * hit.t
                    p.age += dt
                    p.lifetime = tick(p.lifetime, dt, cfg.sim.time_eps)
                    if p.lifetime > 0.0:
                        survivors.append(p)
            else:
                source = _source_monster(p, state, monsters_by_id)
                damage_hero(state, p.damage, source, cfg, events)
            continue""",
    )


# --------------------------------------------------------------------------- knockback
def knockback(files: Files, factor: float, base_speed: float) -> None:
    set_config(files, "HitReactionConfig", "knockback_speed", base_speed * factor)


# --------------------------------------------------------------------------- explosions
def explosions(files: Files, radius: float, damage: int) -> None:
    """Hero bullets explode where they hit a monster or a wall; every monster whose hurtbox centre is within
    ``radius`` takes ``damage`` (the monster hit takes only that). An Explosion event drives a ring effect."""
    add_config(files, "GunConfig", f"explosion_radius: float = {float(radius)}  # blast reach from the impact point")
    add_config(files, "GunConfig", f"explosion_damage: int = {damage}  # damage to every monster in the blast")
    files[EVENTS] += '''

@dataclass(frozen=True, slots=True)
class Explosion(Event):
    """A hero bullet exploded at ``pos``, damaging monsters within ``radius``."""

    pos: Vec2
    radius: float
'''
    replace_once(files, COMBAT, "    Event,\n    HeroHurt,", "    Event,\n    Explosion,\n    HeroHurt,")
    replace_once(
        files,
        COMBAT,
        """            events.append(ProjectileHitWall(p.id, p.kind, contact))
            continue
        if hit is not None and hit.target_id is not None:
            p.hit_ids.append(hit.target_id)
            if p.team is Team.HERO:
                damage_monster(monsters_by_id[hit.target_id], p.damage, p.vel, cfg, events)""",
        """            events.append(ProjectileHitWall(p.id, p.kind, contact))
            if p.team is Team.HERO:
                _explode(state, contact, cfg, events)
            continue
        if hit is not None and hit.target_id is not None:
            p.hit_ids.append(hit.target_id)
            if p.team is Team.HERO:
                _explode(state, start + (end - start) * hit.t, cfg, events)""",
    )
    replace_once(
        files,
        COMBAT,
        "\n\ndef _targets_for(",
        '''


def _explode(state: GameState, centre: Vec2, cfg: GameConfig, events: list[Event]) -> None:
    """Damage every live monster whose hurtbox centre is within the blast radius of ``centre``."""
    g = cfg.gun
    events.append(Explosion(centre, g.explosion_radius))
    for m in state.monsters:
        middle = monster_hurtbox(m, cfg).center
        if m.hp > 0 and middle.distance_to(centre) <= g.explosion_radius:
            damage_monster(m, g.explosion_damage, middle - centre, cfg, events)


def _targets_for(''',
    )
    replace_once(
        files, EFFECTS, "from dungeon.sim.events import (", "from dungeon.sim.events import (\n    Explosion,"
    )
    replace_once(
        files,
        EFFECTS,
        "    particles: list[Particle] = field(default_factory=list)\n",
        "    particles: list[Particle] = field(default_factory=list)\n"
        "    explosions: list[list] = field(default_factory=list)  # [pos, radius, age] of live blast rings\n",
    )
    replace_once(
        files,
        EFFECTS,
        "        self.particles.clear()\n",
        "        self.particles.clear()\n        self.explosions.clear()\n",
    )
    replace_once(
        files,
        EFFECTS,
        "            elif isinstance(e, ProjectileHitWall):",
        "            elif isinstance(e, Explosion):\n"
        "                self.explosions.append([e.pos, e.radius, 0.0])\n"
        "                self._add_shake(2.0)\n"
        "            elif isinstance(e, ProjectileHitWall):",
    )
    replace_once(
        files,
        EFFECTS,
        "        self.particles = alive\n",
        "        self.particles = alive\n"
        "        for blast in self.explosions:\n"
        "            blast[2] += dt\n"
        "        self.explosions = [b for b in self.explosions if b[2] < 0.4]\n",
    )
    replace_once(
        files,
        RENDERER,
        "        for p in fx.particles:\n",
        """        for pos, radius, age in fx.explosions:
            grow = min(1.0, age / 0.12)
            fade = 1.0 - age / 0.4
            if age < 0.1:
                self.canvas.circle((255, 250, 210), pos, max(2, round(radius * grow * 0.5)))
            ring = (255, round(120 + 120 * fade), round(60 * fade))
            self.canvas.circle(ring, pos, max(2, round(radius * grow)), 2)
        for p in fx.particles:
""",
    )


# --------------------------------------------------------------------------- burst fire
def burst(files: Files, count: int, interval: float) -> None:
    add_config(files, "GunConfig", f"burst_count: int = {count}  # shots per trigger pull")
    add_config(files, "GunConfig", f"burst_interval: float = {interval}  # seconds between shots in a burst")
    replace_once(
        files,
        STATE,
        "    reload_timer: float = 0.0  # time left in the current reload; 0 = not reloading\n",
        "    reload_timer: float = 0.0  # time left in the current reload; 0 = not reloading\n"
        "    burst_left: int = 0  # shots still to fire in the current burst\n",
    )
    replace_once(
        files,
        GUN,
        """    if inp.reload_pressed and gun.ammo < cfg.gun.magazine and not gun.reloading:
        _start_reload(hero, cfg, events)

    if not inp.fire or hero.roll.active or gun.reloading or gun.cooldown > 0.0:
        return
    if gun.ammo <= 0:
        _start_reload(hero, cfg, events)
        return
    _fire(state, cfg, events)""",
        """    if inp.reload_pressed and gun.ammo < cfg.gun.magazine and not gun.reloading:
        gun.burst_left = 0
        _start_reload(hero, cfg, events)

    bursting = gun.burst_left > 0
    if (not inp.fire and not bursting) or hero.roll.active or gun.reloading or gun.cooldown > 0.0:
        return
    if gun.ammo <= 0:
        gun.burst_left = 0
        _start_reload(hero, cfg, events)
        return
    if not bursting:
        gun.burst_left = cfg.gun.burst_count
    _fire(state, cfg, events)""",
    )
    replace_once(
        files,
        GUN,
        "    hero.gun.cooldown = g.fire_cooldown\n",
        "    hero.gun.burst_left -= 1\n"
        "    hero.gun.cooldown = g.burst_interval if hero.gun.burst_left > 0 else g.fire_cooldown\n",
    )


# --------------------------------------------------------------------------- bouncing
def bounce(files: Files, count: int) -> None:
    add_config(files, "GunConfig", f"bullet_bounces: int = {count}  # wall bounces before a bullet is spent")
    replace_once(
        files,
        STATE,
        "    age: float = 0.0\n    hit_ids: list[int] = field(default_factory=list)\n",
        "    age: float = 0.0\n    hit_ids: list[int] = field(default_factory=list)\n"
        "    bounces_left: int = 0  # wall hits this projectile reflects off before the next one destroys it\n",
    )
    replace_once(
        files,
        GUN,
        '            source_kind="hero",\n',
        '            source_kind="hero",\n            bounces_left=g.bullet_bounces,\n',
    )
    replace_once(
        files,
        COMBAT,
        """            contact = start + (end - start) * hit.t
            events.append(ProjectileHitWall(p.id, p.kind, contact))
            continue""",
        """            contact = start + (end - start) * hit.t
            if p.bounces_left > 0 and hit.t > 0.0:  # a shot fired from inside a wall's reach just dies
                _reflect(p, contact, statics)
                p.age += dt
                p.lifetime = tick(p.lifetime, dt, cfg.sim.time_eps)
                if p.lifetime > 0.0:
                    survivors.append(p)
                continue
            events.append(ProjectileHitWall(p.id, p.kind, contact))
            continue""",
    )
    replace_once(
        files,
        COMBAT,
        "\n\ndef _targets_for(",
        '''


def _reflect(p: Projectile, contact: Vec2, statics: tuple[AABB, ...]) -> None:
    """Mirror ``p`` off the face of the static box it touches at ``contact`` and spend one bounce."""
    for s in statics:
        box = s.expanded(p.radius)
        if not (box.x0 - 1e-3 <= contact.x <= box.x1 + 1e-3 and box.y0 - 1e-3 <= contact.y <= box.y1 + 1e-3):
            continue
        across = min(abs(contact.x - box.x0), abs(contact.x - box.x1))
        along = min(abs(contact.y - box.y0), abs(contact.y - box.y1))
        p.vel = Vec2(-p.vel.x, p.vel.y) if across <= along else Vec2(p.vel.x, -p.vel.y)
        break
    p.pos = contact + p.vel.normalized() * 0.01
    p.bounces_left -= 1


def _targets_for(''',
    )


# --------------------------------------------------------------------------- a second weapon
def weapon_swap(files: Files, name: str, stats: dict[str, Any]) -> None:
    """A second gun, ``name`` (GunConfig fields ``stats`` over the pistol's), on key 2; key 1 is the pistol.
    Each gun keeps its own ammo, reload and cooldown while holstered."""
    pellet_fire(files, 1, 0.0)
    const = name.upper().replace(" ", "_")
    text = files[CONFIG]
    start = text.index("PISTOL = GunConfig(")
    end = text.index("\n)\n", start) + 3
    pistol = text[start:end]
    spare = pistol.replace("PISTOL = GunConfig(", f"{const} = GunConfig(  # drawn like the pistol", 1)
    for field, value in stats.items():
        spare, n = re.subn(rf"^(    {field}=)([^,]+),", lambda m, v=value: f"{m.group(1)}{v!r},", spare, flags=re.M)
        if n == 0:
            spare = spare.replace("\n)\n", f"\n    {field}={value!r},\n)\n")
    files[CONFIG] = text[:end] + "\n" + spare + text[end:]
    replace_once(
        files,
        CONFIG,
        "    gun: GunConfig = PISTOL\n",
        f"    gun: GunConfig = PISTOL\n    spare_guns: tuple[GunConfig, ...] = ({const},)  # more guns, on keys 2, 3, ...\n",
    )
    replace_once(
        files,
        STATE,
        "    roll: RollState = field(default_factory=RollState)\n",
        "    roll: RollState = field(default_factory=RollState)\n"
        "    weapon: int = 0  # gun in hand: 0 is cfg.gun, then cfg.spare_guns in order\n"
        "    holstered: dict[int, GunState] = field(default_factory=dict)  # the other guns' state, by slot\n",
    )
    replace_once(
        files,
        INPUT,
        "    roll_pressed: bool = False\n",
        "    roll_pressed: bool = False\n    weapon: int | None = None  # a gun slot picked this step (0 is the first), edge-triggered\n",
    )
    replace_once(
        files, GUN, "from dungeon.config import GameConfig\n", "from dungeon.config import GameConfig, GunConfig\n"
    )
    replace_once(
        files,
        GUN,
        "from dungeon.sim.state import GameState, Hero, Projectile, Team\n",
        "from dungeon.sim.state import GameState, GunState, Hero, Projectile, Team\n",
    )
    replace_once(
        files,
        GUN,
        "\n\ndef update_gun(",
        '''


def active_gun(hero: Hero, cfg: GameConfig) -> GunConfig:
    """The config of the gun in the hero's hand."""
    return cfg.gun if hero.weapon == 0 else cfg.spare_guns[hero.weapon - 1]


def _switch(hero: Hero, cfg: GameConfig, slot: int) -> None:
    """Holster the gun in hand and draw the one in ``slot`` (a full one the first time); unknown slots do nothing."""
    if slot == hero.weapon or not 0 <= slot <= len(cfg.spare_guns):
        return
    hero.holstered[hero.weapon] = hero.gun
    hero.weapon = slot
    hero.gun = hero.holstered.pop(slot, None) or GunState(ammo=active_gun(hero, cfg).magazine)


def update_gun(''',
    )
    replace_once(
        files,
        GUN,
        "    hero = state.hero\n    gun = hero.gun\n    eps = cfg.sim.time_eps\n",
        "    hero = state.hero\n    if inp.weapon is not None:\n        _switch(hero, cfg, inp.weapon)\n"
        "    gun = hero.gun\n    g = active_gun(hero, cfg)\n    eps = cfg.sim.time_eps\n",
    )
    replace_once(files, GUN, "            gun.ammo = cfg.gun.magazine\n", "            gun.ammo = g.magazine\n")
    replace_once(
        files,
        GUN,
        "    if inp.reload_pressed and gun.ammo < cfg.gun.magazine",
        "    if inp.reload_pressed and gun.ammo < g.magazine",
    )
    replace_once(
        files,
        GUN,
        "    hero.gun.reload_timer = cfg.gun.reload_time\n",
        "    hero.gun.reload_timer = active_gun(hero, cfg).reload_time\n",
    )
    replace_once(files, GUN, "    g = cfg.gun\n", "    g = active_gun(hero, cfg)\n")
    replace_once(
        files,
        APP,
        "        self._roll_pressed = False\n        self._reload_pressed = False\n",
        "        self._roll_pressed = False\n        self._reload_pressed = False\n"
        "        self._weapon_pressed: int | None = None\n",
    )
    replace_once(
        files,
        APP,
        "            self._reload_pressed = False\n",
        "            self._reload_pressed = False\n            self._weapon_pressed = None\n",
    )
    replace_once(
        files,
        APP,
        "        elif key == pygame.K_r:\n",
        "        elif pygame.K_1 <= key <= pygame.K_9:\n            self._weapon_pressed = key - pygame.K_1\n"
        "        elif key == pygame.K_r:\n",
    )
    replace_once(
        files,
        APP,
        "            roll_pressed=self._roll_pressed,\n",
        "            roll_pressed=self._roll_pressed,\n            weapon=self._weapon_pressed,\n",
    )
    replace_once(
        files,
        HUD,
        "from dungeon.sim.state import GameState\n",
        "from dungeon.sim.gun import active_gun\nfrom dungeon.sim.state import GameState\n",
    )
    replace_once(files, HUD, "    hero = state.hero\n", "    hero = state.hero\n    gun = active_gun(hero, cfg)\n")
    files[HUD] = files[HUD].replace("cfg.gun.", "gun.")
