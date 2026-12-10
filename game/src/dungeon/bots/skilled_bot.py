"""SkilledBot: BasicBot plus arrow dodging, defensive rolls, target priority and pillar cover."""

from __future__ import annotations

from dataclasses import dataclass

from dungeon.bots.base import clear_shot, hero_center, monster_center, nearest, wall_repulsion
from dungeon.bots.basic_bot import BasicBot
from dungeon.geometry import Vec2
from dungeon.sim.ai.troll import has_line_of_sight, troll_attack_config
from dungeon.sim.state import AttackPhase, GameState, Monster, Team


@dataclass(frozen=True)
class ArrowThreat:
    time_to_hit: float  # seconds until closest approach
    dodge: Vec2  # unit direction that leaves the arrow's path


class SkilledBot(BasicBot):
    """See the module docstring. All perception is from the GameState alone."""

    DANGER_RADIUS = 18.0  # arrow closest-approach distance that counts as a hit
    LOOKAHEAD = 1.2  # only react to arrows arriving within this many seconds
    ROLL_ARROW_TIME = 0.15  # roll if an arrow will hit sooner than this
    WOLF_ROLL_TIME = 0.2  # roll when a winding-up wolf is this close to lunging
    WOLF_ROLL_RANGE = 72.0
    COVER_RANGE = 165.0  # only run to cover that is this close

    # ----------------------------------------------------------------- hooks
    def choose_target(self, state: GameState) -> Monster | None:
        hero = state.hero.pos
        shootable = [
            m for m in state.monsters if clear_shot(state, monster_center(m, self.cfg), self.cfg)
        ]
        recovering = [
            m for m in shootable if m.kind == "wolf" and m.attack_phase is AttackPhase.RECOVER
        ]
        if recovering:
            return nearest(state, recovering)
        close_wolves = [m for m in shootable if m.kind == "wolf" and m.pos.distance_to(hero) < 180]
        if close_wolves:
            return nearest(state, close_wolves)
        if shootable:
            return nearest(state, shootable)
        return nearest(state, state.monsters)

    def aim_point(self, state: GameState, target: Monster | None) -> Vec2:
        if target is None:
            return state.hero.aim
        center = monster_center(target, self.cfg)
        lead = center.distance_to(state.hero.pos) / self.cfg.gun.bullet_speed
        return center + target.vel * lead

    def want_roll(self, state: GameState) -> bool:
        hero = state.hero
        if hero.roll.active or hero.roll.cooldown > 0.0:
            return False
        threat = self._arrow_threat(state)
        if threat is not None and threat.time_to_hit < self.ROLL_ARROW_TIME:
            return True
        return self._lunging_wolf(state) is not None

    def movement(self, state: GameState, target: Monster | None) -> Vec2:
        threat = self._arrow_threat(state)
        if threat is not None:
            return (threat.dodge * 2.0 + wall_repulsion(state, self.WALL_MARGIN)).normalized()
        wolf = self._lunging_wolf(state) or self._winding_up_wolf(state)
        if wolf is not None:
            side = wolf.facing.perp()
            if side.dot(state.hero.pos - wolf.pos) < 0.0:
                side = -side
            away = (state.hero.pos - wolf.pos).normalized()
            return (side + away + wall_repulsion(state, self.WALL_MARGIN)).normalized()
        base = super().movement(state, target)
        cover = self._cover_point(state)
        if cover is not None:
            return ((cover - state.hero.pos).normalized() * 1.5 + base).normalized()
        return base

    # ------------------------------------------------------------ perception
    def _arrow_threat(self, state: GameState) -> ArrowThreat | None:
        """The soonest enemy projectile predicted to hit the hero, if any."""
        hc = hero_center(state, self.cfg)
        best: ArrowThreat | None = None
        for p in state.projectiles:
            if p.team is not Team.MONSTER:
                continue
            speed_sq = p.vel.length_sq()
            if speed_sq <= 0.0:
                continue
            rel = hc - p.pos
            t = rel.dot(p.vel) / speed_sq
            if t < 0.0 or t > self.LOOKAHEAD:
                continue
            miss = rel - p.vel * t
            if miss.length() > self.DANGER_RADIUS + p.radius:
                continue
            perp = p.vel.normalized().perp()
            side = miss.dot(perp)
            if abs(side) < 1e-6:
                side = wall_repulsion(state, 90.0).dot(perp) or 1.0
            dodge = perp if side > 0 else -perp
            if best is None or t < best.time_to_hit:
                best = ArrowThreat(t, dodge)
        return best

    def _winding_up_wolf(self, state: GameState) -> Monster | None:
        hero = state.hero.pos
        winding = [
            m
            for m in state.monsters
            if m.kind == "wolf"
            and m.attack_phase is AttackPhase.WINDUP
            and m.pos.distance_to(hero) < 90
        ]
        return nearest(state, winding)

    def _lunging_wolf(self, state: GameState) -> Monster | None:
        """A wolf about to lunge at the hero (time to roll)."""
        hero = state.hero.pos
        for m in state.monsters:
            if m.kind != "wolf" or m.attack_phase is not AttackPhase.WINDUP:
                continue
            if (
                m.attack_timer <= self.WOLF_ROLL_TIME
                and m.pos.distance_to(hero) < self.WOLF_ROLL_RANGE
            ):
                return m
        return None

    def _cover_point(self, state: GameState) -> Vec2 | None:
        """A spot behind a pillar from a drawing troll, if one is close and no wolf is near."""
        hero = state.hero.pos
        if any(m.kind == "wolf" and m.pos.distance_to(hero) < 180 for m in state.monsters):
            return None
        drawing = [
            m
            for m in state.monsters
            if m.kind == "troll"
            and m.attack_phase is AttackPhase.WINDUP
            and m.attack_timer > troll_attack_config(self.cfg.monster(m.kind)).aim_lock
            and has_line_of_sight(state, m, self.cfg)
        ]
        troll = nearest(state, drawing)
        if troll is None:
            return None
        best: Vec2 | None = None
        for pillar in state.room.pillars:
            c = pillar.center
            away = (c - troll.pos).normalized()
            spot = c + away * (pillar.w / 2 + 21.0)
            d = spot.distance_to(hero)
            if d < self.COVER_RANGE and (best is None or d < best.distance_to(hero)):
                best = spot
        return best
