import os

import pytest

from dungeon.geometry import Vec2
from dungeon.input import InputState


@pytest.fixture(autouse=True)
def _dummy_video(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")


def test_app_runs_120_frames_headless() -> None:
    import pygame

    from dungeon.app import App, Screen

    app = App(seed=3)
    app.frame(1 / 60)  # title screen renders
    app.start_game()
    app.renderer.debug = True
    for i in range(120):
        inp = InputState(
            move=Vec2(1, 0) if (i // 30) % 2 else Vec2(-1, 0),
            aim=app.state.monsters[0].pos if app.state.monsters else Vec2(160, 0),
            fire=True,
            roll_pressed=i % 40 == 0,
            reload_pressed=i == 70,
        )
        app.frame(1 / 60, scripted=inp)
    assert app.state.tick > 100
    assert app.screen in (Screen.PLAYING, Screen.VICTORY, Screen.GAME_OVER)
    app.screen = Screen.PAUSED
    app.frame(1 / 60)
    logical = app.window_to_logical(64, 128)
    assert logical == Vec2(64 / app.scale, 128 / app.scale)
    assert os.environ["SDL_VIDEODRIVER"] == "dummy"
    pygame.quit()
