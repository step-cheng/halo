"""pygame front end: window, fixed-timestep loop, screens and input mapping."""

from __future__ import annotations

import argparse
import random
from enum import Enum

import pygame

from dungeon.config import DEFAULT_CONFIG, GameConfig
from dungeon.geometry import ZERO, Vec2
from dungeon.input import InputState
from dungeon.render.renderer import Renderer
from dungeon.sim.state import GameState, Phase
from dungeon.sim.world import World


class Screen(Enum):
    TITLE = "title"
    PLAYING = "playing"
    PAUSED = "paused"
    VICTORY = "victory"
    GAME_OVER = "game_over"


class App:
    """The playable game. ``run()`` owns the loop; ``frame()`` is one iteration."""

    def __init__(self, config: GameConfig = DEFAULT_CONFIG, seed: int | None = None) -> None:
        pygame.init()
        self.cfg = config
        self.fixed_seed = seed
        self.seed_source = random.Random()  # picks new seeds; never used by the sim
        self.scale = config.display.scale
        self.window = self._open_window()
        pygame.mouse.set_visible(False)
        self.renderer = Renderer(config)
        self.world = World(config)
        self.state: GameState = self.world.reset(self._next_seed())
        self.screen = Screen.TITLE
        self.clock = pygame.time.Clock()
        self.accumulator = 0.0
        self.running = True
        self._roll_pressed = False
        self._reload_pressed = False

    # ---------------------------------------------------------------- set-up
    def _open_window(self) -> pygame.Surface:
        pygame.display.set_caption(self.cfg.display.title)
        return pygame.display.set_mode(self._scaled_size())

    def _next_seed(self) -> int:
        if self.fixed_seed is not None:
            return self.fixed_seed
        return self.seed_source.randrange(2**31)

    def start_game(self) -> None:
        """Begin a fresh game (new seed unless one was fixed on the command line)."""
        self.state = self.world.reset(self._next_seed())
        self.renderer.effects.reset()
        self.accumulator = 0.0
        self.screen = Screen.PLAYING

    # ------------------------------------------------------------------ loop
    def run(self) -> None:
        """Play until the window is closed."""
        while self.running:
            frame_dt = self.clock.tick(self.cfg.display.max_fps) / 1000.0
            for event in pygame.event.get():
                self.handle_event(event)
            self.frame(frame_dt)
            pygame.display.flip()
        pygame.quit()

    def frame(self, frame_dt: float, scripted: InputState | None = None) -> None:
        """Advance the simulation by whole fixed steps for ``frame_dt``, then render.

        ``scripted`` replaces keyboard/mouse input (used by tests).
        """
        self.renderer.advance(frame_dt)
        if self.screen is Screen.PLAYING:
            self._simulate(frame_dt, scripted)
        self._render()

    def _simulate(self, frame_dt: float, scripted: InputState | None) -> None:
        sim = self.cfg.sim
        self.accumulator = min(self.accumulator + frame_dt, sim.dt * sim.max_steps_per_frame)
        while self.accumulator >= sim.dt:
            inp = scripted if scripted is not None else self._build_input()
            events = self.world.step(self.state, inp)
            self.renderer.effects.consume(events)
            self.accumulator -= sim.dt
            # edge-triggered presses are delivered to one step only
            self._roll_pressed = False
            self._reload_pressed = False
            if self.state.phase is Phase.VICTORY:
                self.screen = Screen.VICTORY
                break
            if self.state.phase is Phase.GAME_OVER:
                self.screen = Screen.GAME_OVER
                break

    # ----------------------------------------------------------------- input
    def handle_event(self, event: pygame.event.Event) -> None:
        """Map one pygame event to a screen change or a queued action."""
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.KEYDOWN:
            self._on_key(event.key)
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
            self._roll_pressed = True

    def _on_key(self, key: int) -> None:
        if key == pygame.K_f:
            alt = self.cfg.display.alt_scale
            self.scale = self.cfg.display.scale if self.scale == alt else alt
            self.window = self._open_window()
        elif key == pygame.K_h:
            self.renderer.debug = not self.renderer.debug
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            if self.screen in (Screen.TITLE, Screen.VICTORY, Screen.GAME_OVER):
                self.start_game()
        elif key == pygame.K_ESCAPE:
            if self.screen is Screen.PLAYING:
                self.screen = Screen.PAUSED
            elif self.screen is Screen.PAUSED:
                self.screen = Screen.PLAYING
                self.accumulator = 0.0
        elif key == pygame.K_SPACE:
            self._roll_pressed = True
        elif key == pygame.K_r:
            self._reload_pressed = True

    def _build_input(self) -> InputState:
        keys = pygame.key.get_pressed()
        move = Vec2(
            float(keys[pygame.K_d]) - float(keys[pygame.K_a]),
            float(keys[pygame.K_s]) - float(keys[pygame.K_w]),
        )
        return InputState(
            move=move.normalized() if move != ZERO else ZERO,
            aim=self.mouse_logical(),
            fire=pygame.mouse.get_pressed()[0],
            reload_pressed=self._reload_pressed,
            roll_pressed=self._roll_pressed,
        )

    def mouse_logical(self) -> Vec2:
        """Mouse position converted from window pixels to logical pixels."""
        mx, my = pygame.mouse.get_pos()
        return self.window_to_logical(mx, my)

    def window_to_logical(self, wx: float, wy: float) -> Vec2:
        """Undo the letterbox offset and the scale."""
        ox, oy, _ = self._viewport()
        return Vec2((wx - ox) / self.scale, (wy - oy) / self.scale)

    def _scaled_size(self) -> tuple[int, int]:
        """The logical surface's size in window pixels at the current scale."""
        w, h = self.cfg.surface_size
        return round(w * self.scale), round(h * self.scale)

    def _viewport(self) -> tuple[int, int, tuple[int, int]]:
        size = self._scaled_size()
        ww, wh = self.window.get_size()
        return (ww - size[0]) // 2, (wh - size[1]) // 2, size

    # ---------------------------------------------------------------- render
    def _render(self) -> None:
        r = self.renderer
        r.draw(self.state)
        if self.screen is Screen.TITLE:
            r.draw_overlay(
                "DUNGEON",
                [
                    "Slay 3 wolves and 3 trolls.",
                    "WASD move   Mouse aim   LMB fire",
                    "R reload   Space/RMB roll   Esc pause",
                    "H debug boxes   F window size",
                    "",
                    "Press Enter to start",
                ],
            )
        elif self.screen is Screen.PAUSED:
            r.draw_overlay("PAUSED", ["Esc to resume"])
        elif self.screen is Screen.VICTORY:
            damage = self.cfg.hero.hp - self.state.hero.hp
            r.draw_overlay(
                "VICTORY",
                [
                    f"Clear time: {self.state.time:.1f} s",
                    f"Damage taken: {damage}",
                    "",
                    "Enter to play again",
                ],
            )
        elif self.screen is Screen.GAME_OVER:
            r.draw_overlay("GAME OVER", [f"Survived {self.state.time:.1f} s", "", "Enter to retry"])
        r.draw_crosshair(self.mouse_logical())
        ox, oy, size = self._viewport()
        self.window.fill((0, 0, 0))
        self.window.blit(pygame.transform.scale(r.surface, size), (ox, oy))


def main(argv: list[str] | None = None) -> None:
    """Command-line entry point: ``python -m dungeon [--seed N] [--scale S]``."""
    parser = argparse.ArgumentParser(description="Top-down bullet-hell dungeon crawler")
    parser.add_argument("--seed", type=int, default=None, help="fix the game seed")
    parser.add_argument("--scale", type=float, default=None, help="window pixels per logical pixel")
    args = parser.parse_args(argv)
    cfg = DEFAULT_CONFIG
    if args.scale is not None:
        from dataclasses import replace

        cfg = replace(cfg, display=replace(cfg.display, scale=args.scale))
    App(cfg, seed=args.seed).run()
