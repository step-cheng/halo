# Dungeon: guide for agents changing the code

A top-down bullet-hell dungeon crawler: one hero with a gun against 3 wolves and 3 trolls in a single stone room.
Clearing the room is **Victory**; dropping to 0 HP is **Game Over**. The code is built to be modified and checked
automatically: the simulation is pure, deterministic Python that never imports pygame, every gameplay number lives in
`src/dungeon/config.py`, and only `render/` and `app.py` use pygame. Tasks are usually a new monster, a changed
behaviour or a tuned number. README.md is the human guide (setup, controls, bot results).

## Layout

```
src/dungeon/
  config.py        every number + behaviour tables (frozen dataclasses); DEFAULT_CONFIG
  geometry.py      Vec2, AABB, MTV, segment/circle/swept tests
  input.py         InputState: the only way input enters the sim
  sim/             pure Python, never imports pygame (a test checks this)
    state.py       GameState, Hero, Monster, Projectile, Room, AttackPhase, state_hash()
    world.py       World.reset(seed) / World.step(state, input, dt) -> list[Event]
    collision.py   move-and-slide, body relaxation, projectile sweeps, line of sight
    combat.py      hurtboxes, damage, i-frames, knockback, melee hits, projectile flight
    gun.py         cooldown, magazine, reload, bullet spawn
    hero.py        movement, facing, dodge roll
    room.py        walls, pillars, spawn placement
    events.py      typed events
    timers.py      countdown helper (snaps float drift to exact zero)
    ai/
      brain.py     Brain protocol (on_spawn / think / after_move)
      registry.py  monster kind -> brain
      behaviours.py  weighted intent tables, steering, separation, wall sliding
      wolf.py      MOVE -> WINDUP -> LUNGE -> RECOVER (melee template)
      troll.py     MOVE -> DRAW -> MOVE (ranged template)
  render/          reads GameState + events, never mutates them
    sprite_art.py  pixel-art grids + palettes, SPRITES table, grid_pixels (no pygame)
    sprites.py     SPRITES -> pygame Surfaces (+ flipped/white/red variants), SpriteBank
    renderer.py    floor, y-sorted characters and pillars, projectiles, vignette, HUD, debug
    effects.py     shake, kick, muzzle flash, hit flashes, particles (own RNG)
  app.py           window, fixed-timestep accumulator, screens, input mapping
  env.py           DungeonEnv: reset(seed) / step(InputState) -> StepResult
  evaluation.py    run_episode, summarize, config overrides (used by tools/eval.py)
  bots/            base helpers + RandomBot, BasicBot, SkilledBot
tests/             pytest; tests/helpers.py builds states and runs steps
tools/eval.py      bots play many episodes and report win rate and damage per monster kind
tools/render_sprite.py  a SPRITES entry -> PNG, no pygame (`--list` to see them)
```

**One step** (`World.step`, fixed `dt = 1/60`):
1. Hero: timers, roll, gun, velocity.
2. Each monster's brain, in id order: attack state machine, or intent plus steering.
3. Bodies move with x-then-y wall resolution, then 3 relaxation passes.
4. Melee hitboxes (wolf bites).
5. Projectiles: swept moves, hits, walls, lifetime.
6. Dead monsters are removed, then Victory or Game Over is checked.

**Determinism:** the only simulation randomness is `GameState.rng` (`random.Random(seed)`). Entities have increasing
integer ids and are processed in id order; no set or dict iteration affects the outcome. Rendering and bots use their
own RNGs. `state_hash()` fingerprints the full state, including the RNG.

## Rules the code keeps

- **Attack phases are generic:** `AttackPhase` is MOVE / WINDUP / ACTIVE / RECOVER. The wolf's lunge is ACTIVE and the
  troll's draw is WINDUP. WINDUP always means telegraphing: the renderer pulses the monster red only then, so red is
  reserved for "about to attack" (HP pips are gold).
- **The hero is never shoved** by monster bodies; monsters are pushed apart instead. Walls and pillars block everyone.
- **Invincibility frames:** while the hero is invincible, enemy hits pass through without being used up.
- **Timers** snap to exactly 0 below 1e-6 s, so durations are exact step counts.
- **Damage is credited to a monster kind** (`tools/eval.py` reports damage by kind), even from a dead troll's arrow.
- **Game-feel numbers** (kick, shake, flashes, particles) are render-only, in `config.FeelConfig`.

## Adding a new monster

Example: a **bat** that zig-zags in and dives.

1. **Config** (`config.py`): add an attack dataclass and a `MonsterConfig`, then register it:
   ```python
   @dataclass(frozen=True)
   class BatAttackConfig:
       trigger_range: float = 40.0
       windup: float = 0.3
       dive_time: float = 0.2
       dive_distance: float = 40.0
       damage: int = 1
       cooldown: float = 1.5


   AttackConfig = WolfAttackConfig | TrollAttackConfig | BatAttackConfig

   BAT = MonsterConfig(
       kind="bat",
       hp=2,
       speed=110.0,
       body=BoxDef(8, 4, 0, -2),
       hurt=BoxDef(10, 8, 0, -6),
       sprite_size=(12, 10),
       behaviour=BehaviourTable(
           bands=(
               DistanceBand(
                   "any",
                   0.0,
                   float("inf"),
                   (
                       IntentOption(IntentKind.CHASE, 60, jitter_deg=60),
                       IntentOption(IntentKind.STRAFE, 40),
                   ),
               ),
           )
       ),
       attack=BatAttackConfig(),
   )
   # in GameConfig:
   monsters = (WOLF, TROLL, BAT)
   spawns = (SpawnGroup("wolf", 3), SpawnGroup("troll", 3), SpawnGroup("bat", 2))
   ```
2. **Brain** (`sim/ai/bat.py`): a class with `on_spawn`, `think` and `after_move`. `wolf.py` is the closest template
   for melee, `troll.py` for ranged. Use `update_intent` + `intent_velocity_dir` + `steer` from `behaviours.py` for
   movement; set `attack_phase` to `WINDUP`/`ACTIVE`/`RECOVER` (`WINDUP` gets the red telegraph automatically) and
   emit `AttackTelegraphStarted`. For a melee hit, call `combat.melee_hit` in `after_move`; for a projectile, append
   a `Projectile` like `troll._fire_arrow`.
3. **Register** it in `sim/ai/registry.py`: `"bat": BatBrain()`.
4. **Art**: add grids (tuples of equal-length strings; `.` is transparent, every other character must be in the
   palette) and a palette in `render/sprite_art.py`, defined before first use, and a `SPRITES` entry per animation
   (frames, palette, outline). Build each entry in `SpriteBank` (`self.bat_fly = _anim("bat_fly")`) and add a branch in
   `Renderer._draw_monster` (projectiles: `Renderer._draw_projectiles`). Check the drawing with
   `python tools/render_sprite.py bat_fly`.
5. **Tests**: copy `tests/test_wolf.py` for state timings. The invariant tests and `tools/eval.py` cover the new
   type automatically.

Collision, combat, projectiles, spawning, events and the eval metrics need no changes.

## Checking your work

```bash
PYTHONPATH=src python -m pytest -q tests --ignore=tests/test_smoke.py   # test_smoke.py needs pygame
PYTHONPATH=src python -m pytest -q tests/test_sprite_art.py             # every sprite grid is well formed
python tools/render_sprite.py --list                                    # sprites the game can draw
python tools/eval.py --bot skilled --episodes 20 --workers 2            # does the game still play and finish
```
Run the tests after each edit: an ImportError, NameError or a test file that fails to load usually means the last
edit broke an import or used a name before defining it.
