"""Draws a GameState onto the 320x320 logical surface. Read-only with respect to the sim."""

from __future__ import annotations

import math
import random
from collections.abc import Callable
from functools import partial

import pygame

from dungeon.config import GameConfig
from dungeon.geometry import AABB, Vec2
from dungeon.render.effects import Effects
from dungeon.render.sprites import TELEGRAPH_RED, FrameVariants, SpriteBank
from dungeon.sim.ai.troll import bow_position, troll_attack_config
from dungeon.sim.ai.wolf import bite_hitbox, wolf_attack_config
from dungeon.sim.combat import hero_hurtbox, monster_hurtbox
from dungeon.sim.gun import aim_direction, gun_pivot
from dungeon.sim.room import build_room
from dungeon.sim.state import AttackPhase, GameState, Hero, Monster, Room, box_at

Color = tuple[int, int, int]

FLOOR_BASE: tuple[Color, ...] = ((46, 50, 62), (42, 46, 58), (36, 39, 50), (48, 52, 63))
MORTAR: Color = (26, 28, 36)
CRACK: Color = (31, 33, 42)
BRICK: Color = (30, 27, 36)
BRICK_LINE: Color = (18, 16, 22)
WALL_EDGE: Color = (84, 80, 96)
PILLAR_TOP: Color = (92, 96, 110)
PILLAR_TOP_EDGE: Color = (126, 130, 144)
PILLAR_FRONT: Color = (58, 60, 72)
HUD_TEXT: Color = (226, 226, 216)
HUD_DIM: Color = (70, 70, 80)
HP_PIP: Color = (236, 196, 110)
AMMO_PIP: Color = (255, 222, 64)
ROLL_BAR: Color = (120, 190, 230)
GLOW: Color = (120, 74, 26)

PILLAR_HEIGHT = 12  # how far the pillar's top face is drawn above its footprint


def _tile_variant(tx: int, ty: int) -> int:
    """Stable pseudo-random floor variant from the tile coordinates."""
    h = (tx * 73856093) ^ (ty * 19349663) ^ 0x5BD1E995
    h = (h ^ (h >> 13)) * 0x5BD1E995 & 0xFFFFFFFF
    return (h >> 7) % 4


class Renderer:
    """Owns the logical surface, sprites, a visual-only RNG and the effects."""

    def __init__(self, config: GameConfig, visual_seed: int = 0) -> None:
        self.cfg = config
        size = config.display.logical_size
        self.surface = pygame.Surface((size, size))
        self.sprites = SpriteBank()
        self.rng = random.Random(visual_seed)  # never the simulation RNG
        self.effects = Effects(self.rng, config.feel)
        self.room: Room = build_room(config)
        self.background = self._build_background()
        self.glow = _radial(48, GLOW)
        self.vignette = _vignette(size)
        self.font = pygame.font.Font(None, 16)
        self.big_font = pygame.font.Font(None, 36)
        self.anim_time = 0.0
        self.debug = False

    # ------------------------------------------------------------------ frame
    def advance(self, dt: float) -> None:
        """Advance render-only time and effects by one frame."""
        self.anim_time += dt
        self.effects.update(dt)

    def draw(self, state: GameState) -> None:
        """Draw the world, effects, vignette and HUD for ``state``."""
        cam = self.effects.camera_offset()
        ox, oy = round(cam.x), round(cam.y)
        s = self.surface
        s.fill((0, 0, 0))
        s.blit(self.background, (ox, oy))
        self._draw_torches(ox, oy)

        drawables: list[tuple[float, int, Callable[[], None]]] = []
        for i, pillar in enumerate(self.room.pillars):
            drawables.append((pillar.y1, -1 - i, partial(self._draw_pillar, pillar, ox, oy)))
        hero = state.hero
        hero_bottom = box_at(hero.pos, self.cfg.hero.body).y1
        drawables.append((hero_bottom, hero.id, lambda: self._draw_hero(state, ox, oy)))
        for m in state.monsters:
            bottom = box_at(m.pos, self.cfg.monster(m.kind).body).y1
            drawables.append((bottom, m.id, partial(self._draw_monster, state, m, ox, oy)))
        for _, _, draw in sorted(drawables, key=lambda d: (d[0], d[1])):
            draw()

        self._draw_projectiles(state, ox, oy)
        self._draw_effects(ox, oy)
        s.blit(self.vignette, (0, 0))
        self._draw_hud(state)
        if self.debug:
            self._draw_debug(state, ox, oy)

    # ------------------------------------------------------------ background
    def _build_background(self) -> pygame.Surface:
        size = self.cfg.display.logical_size
        t = self.cfg.display.tile
        bg = pygame.Surface((size, size))
        floor = self.room.floor
        for ty in range(self.cfg.room.tiles):
            for tx in range(self.cfg.room.tiles):
                rect = pygame.Rect(tx * t, ty * t, t, t)
                if floor.contains_point(Vec2(rect.centerx, rect.centery)):
                    _draw_floor_tile(bg, rect, tx, ty)
        for wall in self.room.walls:
            _draw_bricks(bg, _rect(wall))
        # lighter top edges on the inner face of each wall, plus a soft floor shadow
        f = _rect(floor)
        pygame.draw.line(bg, WALL_EDGE, (f.left, f.top - 1), (f.right - 1, f.top - 1))
        pygame.draw.line(bg, WALL_EDGE, (f.left - 1, f.top), (f.left - 1, f.bottom - 1))
        pygame.draw.line(bg, WALL_EDGE, (f.right, f.top), (f.right, f.bottom - 1))
        pygame.draw.line(bg, WALL_EDGE, (0, 0), (size - 1, 0))
        shadow = pygame.Surface((f.width, 6), pygame.SRCALPHA)
        for i in range(6):
            pygame.draw.line(shadow, (0, 0, 0, 120 - i * 20), (0, i), (f.width, i))
        bg.blit(shadow, f.topleft)
        for pillar in self.room.pillars:
            r = _rect(pillar)
            drop = pygame.Surface((r.width + 4, 8), pygame.SRCALPHA)
            drop.fill((0, 0, 0, 110))
            bg.blit(drop, (r.left + 2, r.bottom - 3))
        return bg

    def _draw_torches(self, ox: int, oy: int) -> None:
        for i, (x, y) in enumerate(self.cfg.room.torches):
            frame = self.sprites.torch[int(self.anim_time * 9 + i * 1.7) % 3]
            self.surface.blit(frame, (round(x) - 2 + ox, round(y) - 4 + oy))
            scale = 1.0 + self.rng.uniform(-0.06, 0.06)
            glow = self.glow
            if scale != 1.0:
                gw = round(glow.get_width() * scale)
                glow = pygame.transform.scale(glow, (gw, gw))
            gx = round(x) - glow.get_width() // 2 + ox
            gy = round(y) - glow.get_height() // 2 + oy
            self.surface.blit(glow, (gx, gy), special_flags=pygame.BLEND_RGB_ADD)

    def _draw_pillar(self, pillar: AABB, ox: int, oy: int) -> None:
        r = _rect(pillar).move(ox, oy)
        top = pygame.Rect(r.left, r.top - PILLAR_HEIGHT, r.width, r.height)
        front = pygame.Rect(r.left, r.bottom - PILLAR_HEIGHT, r.width, PILLAR_HEIGHT)
        s = self.surface
        pygame.draw.rect(s, PILLAR_TOP, top)
        pygame.draw.line(s, PILLAR_TOP_EDGE, top.topleft, (top.right - 1, top.top))
        pygame.draw.line(s, PILLAR_TOP_EDGE, top.topleft, (top.left, top.bottom - 1))
        for k in range(1, 3):  # flagstone seams on top
            y = top.top + k * top.height // 3
            pygame.draw.line(s, PILLAR_FRONT, (top.left + 2, y), (top.right - 3, y))
        pygame.draw.rect(s, PILLAR_FRONT, front)
        for y in range(front.top + 4, front.bottom, 4):
            pygame.draw.line(s, BRICK_LINE, (front.left, y), (front.right - 1, y))
        pygame.draw.rect(
            s, (16, 16, 22), pygame.Rect(top.left, top.top, r.width, top.height + PILLAR_HEIGHT), 1
        )

    # ------------------------------------------------------------ characters
    def _draw_hero(self, state: GameState, ox: int, oy: int) -> None:
        hero = state.hero
        if hero.hurt_timer > 0.0 and int(hero.hurt_timer * 20) % 2 == 0:
            return  # i-frame flicker
        flip = hero.facing < 0
        if hero.roll.active:
            progress = hero.roll.elapsed / self.cfg.roll.duration
            frames = self.sprites.hero_roll
            sprite = frames[int(progress * len(frames) * 2) % len(frames)].pick(flip)
        elif hero.vel.length_sq() > 1.0:
            frames = self.sprites.hero_walk
            sprite = frames[int(self.anim_time * 10) % len(frames)].pick(flip)
        else:
            sprite = self.sprites.hero_idle.pick(flip)
        pos = (round(hero.pos.x) - 8 + ox, round(hero.pos.y) - 16 + oy)
        if hero.roll.active:
            self.surface.blit(sprite, pos)
            return
        direction = aim_direction(hero, self.cfg)
        if direction.y < 0.0:
            self._draw_gun(hero, ox, oy)
            self.surface.blit(sprite, pos)
        else:
            self.surface.blit(sprite, pos)
            self._draw_gun(hero, ox, oy)

    def _draw_gun(self, hero: Hero, ox: int, oy: int) -> None:
        direction = aim_direction(hero, self.cfg)
        gun = self.sprites.gun(math.atan2(direction.y, direction.x))
        pivot = gun_pivot(hero, self.cfg)
        self.surface.blit(
            gun,
            (
                round(pivot.x) - gun.get_width() // 2 + ox,
                round(pivot.y) - gun.get_height() // 2 + oy,
            ),
        )

    def _draw_monster(self, state: GameState, m: Monster, ox: int, oy: int) -> None:
        flip = m.facing.x < 0.0
        white = m.id in self.effects.monster_flash
        red = m.attack_phase is AttackPhase.WINDUP and int(state.time * 20) % 2 == 0
        if m.kind == "wolf":\n        elif m.kind == "bunny":
            sprite = self._wolf_frame(m).pick(flip, white, red)
            self.surface.blit(sprite, (round(m.pos.x) - 10 + ox, round(m.pos.y) - 12 + oy))
            if m.attack_phase is AttackPhase.ACTIVE:
                self._draw_bite_arc(m, ox, oy)
        else:
            sprite = self._troll_frame(m).pick(flip, white, red)
            self.surface.blit(sprite, (round(m.pos.x) - 12 + ox, round(m.pos.y) - 21 + oy))

    def _wolf_frame(self, m: Monster) -> FrameVariants:
        if m.attack_phase is AttackPhase.WINDUP:
            return self.sprites.wolf_crouch
        if m.attack_phase is AttackPhase.ACTIVE:
            return self.sprites.wolf_bite
        frames = self.sprites.wolf_run
        if m.attack_phase is AttackPhase.MOVE and m.vel.length_sq() > 25.0:
            return frames[int(self.anim_time * 9 + m.id) % len(frames)]
        return frames[1]

    def _troll_frame(self, m: Monster) -> FrameVariants:
        if m.attack_phase is AttackPhase.WINDUP:
            draw_time = troll_attack_config(self.cfg.monster(m.kind)).draw_time
            raised = m.attack_timer > draw_time / 2
            return self.sprites.troll_raised if raised else self.sprites.troll_drawn
        frames = self.sprites.troll_walk
        if m.vel.length_sq() > 25.0:
            return frames[int(self.anim_time * 6 + m.id) % len(frames)]
        return frames[0]

    def _draw_bite_arc(self, m: Monster, ox: int, oy: int) -> None:
        a = wolf_attack_config(self.cfg.monster(m.kind))
        mx, my = a.mouth_offset
        center = Vec2(m.pos.x + mx + ox, m.pos.y + my + oy) + m.facing * (a.bite_reach - 2)
        angle = math.atan2(-m.facing.y, m.facing.x)  # pygame arcs use y-up angles
        rect = pygame.Rect(0, 0, 14, 14)
        rect.center = (round(center.x), round(center.y))
        pygame.draw.arc(self.surface, (255, 255, 255), rect, angle - 1.0, angle + 1.0, 2)

    # ----------------------------------------------------------- projectiles
    def _draw_projectiles(self, state: GameState, ox: int, oy: int) -> None:
        s = self.surface
        for p in state.projectiles:
            d = p.vel.normalized()
            if p.kind == "bullet":
                trail_len = min(3.0, p.pos.distance_to(p.origin))
                for k in range(1, int(trail_len) + 1):
                    tp = p.pos - d * (k + 1)
                    shade = 200 - k * 50
                    s.set_at((round(tp.x) + ox, round(tp.y) + oy), (shade, shade * 4 // 5, 40))
                b = self.sprites.bullet
                s.blit(b, (round(p.pos.x) - 1 + ox, round(p.pos.y) - 1 + oy))
            else:
                img = self.sprites.arrow(math.atan2(d.y, d.x))
                c = p.pos - d * 3.5
                s.blit(
                    img,
                    (
                        round(c.x) - img.get_width() // 2 + ox,
                        round(c.y) - img.get_height() // 2 + oy,
                    ),
                )

    def _draw_effects(self, ox: int, oy: int) -> None:
        s = self.surface
        fx = self.effects
        if fx.muzzle_frames > 0:
            c = (round(fx.muzzle_pos.x) + ox, round(fx.muzzle_pos.y) + oy)
            pygame.draw.circle(s, (255, 230, 120), c, 3)
            pygame.draw.circle(s, (255, 255, 240), c, 1)
        for p in fx.particles:
            fade = p.life / p.max_life
            color = tuple(round(ch * (0.4 + 0.6 * fade)) for ch in p.color)
            rect = pygame.Rect(round(p.pos.x) + ox, round(p.pos.y) + oy, p.size, p.size)
            s.fill(color, rect)

    # -------------------------------------------------------------------- HUD
    def _draw_hud(self, state: GameState) -> None:
        s = self.surface
        hero = state.hero
        for i in range(self.cfg.hero.hp):
            r = pygame.Rect(6 + i * 9, 5, 7, 7)
            pygame.draw.rect(s, (12, 12, 16), r.inflate(2, 2))
            pygame.draw.rect(s, HP_PIP if i < hero.hp else HUD_DIM, r)
        for i in range(self.cfg.gun.magazine):
            r = pygame.Rect(6 + i * 5, 16, 3, 6)
            pygame.draw.rect(s, AMMO_PIP if i < hero.gun.ammo else HUD_DIM, r)
        ammo = self.font.render(f"{hero.gun.ammo}/{self.cfg.gun.magazine}", False, HUD_TEXT)
        s.blit(ammo, (8 + self.cfg.gun.magazine * 5, 15))
        # dodge-roll readiness bar
        bar = pygame.Rect(6, 26, 28, 3)
        pygame.draw.rect(s, HUD_DIM, bar)
        ready = 0.0 if hero.roll.active else 1.0 - hero.roll.cooldown / self.cfg.roll.cooldown
        pygame.draw.rect(
            s, ROLL_BAR, pygame.Rect(bar.left, bar.top, round(bar.width * ready), bar.height)
        )

        label = self.font.render(f"Monsters: {len(state.monsters)}", False, HUD_TEXT)
        s.blit(label, (s.get_width() - label.get_width() - 6, 5))

        if hero.gun.reloading:
            progress = 1.0 - hero.gun.reload_timer / self.cfg.gun.reload_time
            r = pygame.Rect(round(hero.pos.x) - 8, round(hero.pos.y) - 22, 16, 3)
            pygame.draw.rect(s, (12, 12, 16), r.inflate(2, 2))
            pygame.draw.rect(s, HUD_DIM, r)
            pygame.draw.rect(
                s, AMMO_PIP, pygame.Rect(r.left, r.top, round(r.width * progress), r.height)
            )

        if self.effects.hurt_flash > 0.0:
            alpha = round(160 * self.effects.hurt_flash / self.cfg.feel.hurt_flash_time)
            edge = pygame.Surface(s.get_size(), pygame.SRCALPHA)
            w = s.get_width()
            for k in range(6):
                pygame.draw.rect(
                    edge,
                    (*TELEGRAPH_RED[:3], max(0, alpha - k * 25)),
                    (k, k, w - 2 * k, w - 2 * k),
                    1,
                )
            s.blit(edge, (0, 0))

    def draw_crosshair(self, pos: Vec2) -> None:
        """The mouse crosshair, centred on a logical-space point."""
        c = self.sprites.crosshair
        self.surface.blit(
            c, (round(pos.x) - c.get_width() // 2, round(pos.y) - c.get_height() // 2)
        )

    def draw_overlay(self, title: str, lines: list[str]) -> None:
        """Dim the screen and show centred text (title, pause, victory, game over)."""
        s = self.surface
        shade = pygame.Surface(s.get_size(), pygame.SRCALPHA)
        shade.fill((0, 0, 0, 150))
        s.blit(shade, (0, 0))
        cx = s.get_width() // 2
        y = s.get_height() // 2 - 20 - 7 * len(lines)
        text = self.big_font.render(title, False, (240, 232, 210))
        s.blit(text, (cx - text.get_width() // 2, y))
        y += text.get_height() + 8
        for line in lines:
            t = self.font.render(line, False, HUD_TEXT)
            s.blit(t, (cx - t.get_width() // 2, y))
            y += t.get_height() + 3

    # ------------------------------------------------------------------ debug
    def _draw_debug(self, state: GameState, ox: int, oy: int) -> None:
        s = self.surface
        cfg = self.cfg
        hero = state.hero

        def box(b: AABB, color: Color) -> None:
            pygame.draw.rect(s, color, _rect(b).move(ox, oy), 1)

        box(box_at(hero.pos, cfg.hero.body), (40, 220, 80))
        box(hero_hurtbox(hero, cfg), (60, 120, 255))
        for m in state.monsters:
            mcfg = cfg.monster(m.kind)
            box(box_at(m.pos, mcfg.body), (40, 220, 80))
            box(monster_hurtbox(m, cfg), (60, 120, 255))
            if m.kind == "wolf" and m.attack_phase is AttackPhase.ACTIVE:
                box(bite_hitbox(m, wolf_attack_config(mcfg)), (255, 50, 50))
            if m.kind == "troll" and m.attack_phase is AttackPhase.WINDUP:
                a = troll_attack_config(mcfg)
                bow = bow_position(m, a)
                target = hero_hurtbox(hero, cfg).center
                aim_end = bow + m.facing * a.max_range
                pygame.draw.line(
                    s, (255, 230, 60), (bow.x + ox, bow.y + oy), (aim_end.x + ox, aim_end.y + oy)
                )
                pygame.draw.line(
                    s, (150, 140, 40), (bow.x + ox, bow.y + oy), (target.x + ox, target.y + oy)
                )
        for p in state.projectiles:
            pygame.draw.circle(
                s, (255, 50, 50), (round(p.pos.x) + ox, round(p.pos.y) + oy), round(p.radius), 1
            )


def _rect(b: AABB) -> pygame.Rect:
    return pygame.Rect(round(b.x0), round(b.y0), round(b.w), round(b.h))


def _draw_floor_tile(surf: pygame.Surface, rect: pygame.Rect, tx: int, ty: int) -> None:
    variant = _tile_variant(tx, ty)
    local = random.Random(tx * 1000 + ty)  # stable per-tile detail, independent of the sim
    surf.fill(FLOOR_BASE[variant], rect)
    if variant == 2:  # split into two darker stones
        mid = rect.left + 6 + local.randrange(5)
        pygame.draw.line(surf, MORTAR, (mid, rect.top), (mid, rect.bottom - 1))
    for _ in range(4):  # speckles
        x = rect.left + local.randrange(rect.width)
        y = rect.top + local.randrange(rect.height)
        surf.set_at((x, y), tuple(max(0, c - 8) for c in FLOOR_BASE[variant]))
    if variant == 1:  # crack
        x, y = rect.left + 3 + local.randrange(6), rect.top + 2 + local.randrange(4)
        for _ in range(7):
            surf.set_at((x, y), CRACK)
            x += local.choice((0, 1, 1))
            y += 1
    pygame.draw.line(surf, MORTAR, rect.topleft, (rect.right - 1, rect.top))
    pygame.draw.line(surf, MORTAR, rect.topleft, (rect.left, rect.bottom - 1))


def _draw_bricks(surf: pygame.Surface, area: pygame.Rect) -> None:
    surf.fill(BRICK, area)
    for row, y in enumerate(range(area.top, area.bottom, 4)):
        pygame.draw.line(surf, BRICK_LINE, (area.left, y), (area.right - 1, y))
        offset = 4 if row % 2 else 0
        for x in range(area.left + offset, area.right, 8):
            pygame.draw.line(surf, BRICK_LINE, (x, y), (x, min(y + 3, area.bottom - 1)))


def _radial(radius: int, color: Color) -> pygame.Surface:
    surf = pygame.Surface((radius * 2, radius * 2))
    for r in range(radius, 0, -1):
        k = (1.0 - r / radius) ** 1.6
        pygame.draw.circle(surf, tuple(round(c * k) for c in color), (radius, radius), r)
    return surf


def _vignette(size: int) -> pygame.Surface:
    surf = pygame.Surface((size, size), pygame.SRCALPHA)
    c = size / 2
    step = 4
    for y in range(0, size, step):
        for x in range(0, size, step):
            d = math.hypot(x + step / 2 - c, y + step / 2 - c) / (c * 1.41)
            alpha = round(min(1.0, max(0.0, (d - 0.45) / 0.55)) ** 1.5 * 200)
            surf.fill((0, 0, 8, alpha), pygame.Rect(x, y, step, step))
    return surf
