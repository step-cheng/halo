# Dungeon: a top-down bullet-hell dungeon crawler

One hero with a gun against 3 wolves and 3 trolls in a single stone room. Clear the
room for **Victory**; drop to 0 HP for **Game Over**.

The code is built to be modified and evaluated automatically: the simulation is pure,
deterministic Python with no pygame; every gameplay number lives in `config.py`; and a
headless environment, scripted bots and an evaluation script report difficulty metrics.

## Setup

Requires Python 3.11+.

```bash
python -m venv .venv
.venv/Scripts/activate            # Windows  (macOS/Linux: source .venv/bin/activate)
pip install -e ".[dev]"           # pygame-ce (pinned), plus pytest, ruff, mypy
```

`pygame-ce` and classic `pygame` both install the `pygame` module and conflict, so use
a fresh virtual environment if classic pygame is installed globally.

## Play

```bash
python -m dungeon                 # random seed each game
python -m dungeon --seed 42       # every game uses seed 42
python -m dungeon --scale 3       # start with a 3x window
```

| Input | Action |
|---|---|
| W A S D | move (diagonals normalised) |
| Mouse | aim |
| Left mouse (hold) | fire |
| R | reload |
| Space / right mouse | dodge roll |
| Esc | pause / resume |
| Enter | start / restart (Title, Victory, Game Over) |
| H | toggle debug boxes |
| F | toggle window scale (2x / 3x) |

**Reading the room:** monsters pulse **red** only while winding up an attack, which is
your cue to roll or step aside. A wolf crouches before it lunges, then stands still for
half a second: shoot it then. A troll raises and draws its bow, then fires straight at
where you were 0.15 s before release, so keep moving sideways. Pillars block arrows and
the trolls' line of sight.

Debug view (H): green = body boxes, blue = hurtboxes, red = active hitboxes,
yellow = a drawing troll's aim line (bright) and line of sight to you (dim).

## Tests and checks

```bash
pytest                            # 77 tests, about 40 s (the invariant sweep dominates)
ruff check . && ruff format --check .
mypy                              # strict for sim/, config, geometry, input, env, bots, evaluation
```

What is covered:

- **Unit tests:** geometry, collision (wall sliding, pillars, the hero never pushed,
  50/50 monster split, no tunnelling), gun, dodge roll, combat, wolf, troll, behaviour
  tables and game flow.
- **Invariant tests:** RandomBot and SkilledBot over 8 seeds × 2,500 steps, checked
  after *every* step: no body overlaps beyond ε, bodies on the floor, no NaN/inf, timers
  and HP in range, unique ids, no projectile inside a wall.
- **Determinism:** a recorded input sequence replayed twice gives the same state hash
  and event log. Eval JSON is identical with 1 or 2 workers.
- **Architecture:** importing `dungeon.sim`, `dungeon.env`, the bots and the evaluation
  module never loads pygame (checked in a subprocess).
- **Smoke test:** with `SDL_VIDEODRIVER=dummy`, builds the app, plays 120 scripted
  frames and renders every screen.

## Evaluation

```bash
python tools/eval.py --bot skilled --episodes 200 --workers 8
python tools/eval.py --bot all --episodes 100 --workers 8 --out metrics.json
python tools/eval.py --bot all --episodes 100 --set hero.hp=2 --set wolf.speed=110
```

Seeds are `0..N-1`, and each episode is capped at 180 s of game time (a timeout).
Reports win, loss and timeout rates; mean and median clear time; mean damage taken;
mean shots fired; accuracy; and mean damage dealt to the hero per monster type. Prints
a table and writes JSON (`--per-episode` adds every episode). `--set path=value`
overrides any config field without editing code (paths like `hero.hp`,
`gun.spread_deg`, `wolf.speed` or `troll.attack.draw_time`). The output is
deterministic.

### Results (default config, 100 episodes per bot)

| bot | win | loss | timeout | clear mean / median | dmg taken | shots | accuracy | dmg to hero by monster |
|---|---|---|---|---|---|---|---|---|
| random | 96% | 4% | 0% | 24.8 s / 23.6 s | 2.5 | 59.5 | 60% | troll 1.56, wolf 0.96 |
| basic | 100% | 0% | 0% | 18.0 s / 18.1 s | 0.9 | 50.6 | 71% | troll 0.88, wolf 0.04 |
| skilled | 100% | 0% | 0% | 17.4 s / 16.8 s | 0.0 | 47.8 | 75% | troll 0.02, wolf 0.02 |

`--bot skilled --episodes 200 --workers 8`: 100% wins, mean clear 17.4 s, 0.0 damage.

**Sanity check (SkilledBot vs RandomBot).** With the default numbers, SkilledBot
(100%) wins only slightly more often than RandomBot (96%), although it takes far less
damage (0.0 vs 2.5 HP). As the spec asks, I investigated before touching any numbers:

- *The monsters work.* A hero who stands still dies in about 8 s (wolves landed 48
  bites from 76 lunges over 10 seeds). A hero who wanders randomly without shooting
  dies in 11–44 s.
- *Why RandomBot wins anyway:* the spec has every bot aim at a monster's hurtbox
  centre, so even RandomBot has perfect aim. Bullets are fast (600 px/s) and a wolf
  dies to 4 hits in under a second, so most wolves die before they reach the hero,
  and 6 HP absorbs the rest.
- *The bots are ordered correctly once there is less HP slack* (hero HP overridden,
  100 episodes each):

  | hero HP | random | basic | skilled |
  |---|---|---|---|
  | 1 | 7% | 40% | 96% |
  | 2 | 28% | 72% | 100% |
  | 3 | 50% | 96% | 100% |

I kept the spec's numbers as the default. If the game should be harder, the levers are
in `config.py` and can be tried with `--set` first.

## Architecture

```
src/dungeon/
  config.py        every number + behaviour tables (frozen dataclasses); DEFAULT_CONFIG
  geometry.py      Vec2, AABB, MTV, segment/circle/swept tests
  input.py         InputState: the only way input enters the sim
  sim/             pure Python, never imports pygame
    state.py       GameState, Hero, Monster, Projectile, Room, state_hash()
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
      wolf.py      MOVE -> WINDUP -> LUNGE -> RECOVER
      troll.py     MOVE -> DRAW -> MOVE
  render/          reads GameState + events, never mutates them
    sprite_art.py  pixel-art grids + palettes, SPRITES table, grid_pixels (no pygame)
    sprites.py     SPRITES -> pygame Surfaces (+ flipped/white/red variants)
    renderer.py    floor, y-sorted characters and pillars, projectiles, vignette, HUD, debug
    effects.py     shake, kick, muzzle flash, hit flashes, particles (own RNG)
  app.py           window, fixed-timestep accumulator, screens, input mapping
  env.py           DungeonEnv: reset(seed) / step(InputState) -> StepResult
  evaluation.py    run_episode, summarize, config overrides (used by tools/eval.py)
  bots/            base helpers + RandomBot, BasicBot, SkilledBot
tools/eval.py      CLI for multi-process evaluation
tools/render_sprite.py  a SPRITES entry -> PNG, no pygame (`--list` to see them)
```

**One step** (`World.step`, fixed `dt = 1/60`):
1. Hero: timers, roll, gun, velocity.
2. Each monster's brain, in id order: attack state machine, or intent plus steering.
3. Bodies move with x-then-y wall resolution, then 3 relaxation passes.
4. Melee hitboxes (wolf bites).
5. Projectiles: swept moves, hits, walls, lifetime.
6. Dead monsters are removed, then Victory or Game Over is checked.

**Determinism:** the only simulation randomness is `GameState.rng`
(`random.Random(seed)`). Entities have increasing integer ids and are processed in id
order. No set or dict iteration affects the outcome. Rendering and bots use their own
RNGs. `state_hash()` fingerprints the full state, including the RNG.

## Adding a new monster (walkthrough)

Example: a **bat** that zig-zags in and dives.

1. **Config** (`config.py`): add an attack dataclass and a `MonsterConfig`, then
   register it:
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
2. **Brain** (`sim/ai/bat.py`): a class with `on_spawn`, `think` and `after_move`.
   `wolf.py` is the closest template. Use `update_intent` + `intent_velocity_dir` +
   `steer` from `behaviours.py` for movement; set `attack_phase` to
   `WINDUP`/`ACTIVE`/`RECOVER` (`WINDUP` gets the red telegraph automatically) and
   emit `AttackTelegraphStarted`. For a melee hit, call `combat.melee_hit` in
   `after_move`; for a projectile, append a `Projectile` like `troll._fire_arrow`.
3. **Register** it in `sim/ai/registry.py`: `"bat": BatBrain()`.
4. **Art** (optional but expected): add grids and a palette in `render/sprite_art.py` and a
   `SPRITES` entry per animation (frames, palette, outline), build each entry in `SpriteBank`
   (`self.bat_fly = _anim("bat_fly")`), and add a branch in `Renderer._draw_monster`.
   Check the drawing with `python tools/render_sprite.py bat_fly`.
5. **Tests**: copy `tests/test_wolf.py` for state timings. The invariant tests and
   `tools/eval.py` cover the new type automatically (damage by monster type is keyed by
   `kind`).

Collision, combat, projectiles, spawning, events and the eval metrics need no changes.

## Design decisions and deviations

Places where the spec was ambiguous or contradictory, or where something had to change.
Each tunable lives in `config.py`.

**Environment and tooling**
- **pygame-ce in a virtualenv.** The machine's Python had classic `pygame 2.6.1`, which
  conflicts with pygame-ce, so the project uses `.venv` with `pygame-ce==2.5.2` pinned in
  `pyproject.toml`.
- **Extra modules beyond the spec's layout:** `sim/timers.py` (shared timer helper),
  `sim/ai/brain.py` + `sim/ai/registry.py` (the Brain protocol and kind → brain map, so a
  new monster touches no collision or combat code), `evaluation.py` (episode runner and
  metrics, shared by `tools/eval.py` and the tests) and `__main__.py`.
- **`mypy` strictness:** strict for `sim/`, `config`, `geometry`, `input`, `env`, `bots`
  and `evaluation`. The pygame modules are type-checked non-strictly.

**Simulation**
- **"Monsters block the roll" vs. "monsters never shove the hero".** These conflict. The
  hero is never moved by body collisions, so a rolling hero pushes monsters aside like a
  walking one. Walls and pillars still block the roll.
- **Body relaxation:** each overlapping pair tries the four axis-aligned separations,
  shortest first, and applies the first one that leaves every moved body clear of walls
  and pillars (preferring one that creates no new overlap). This is "re-resolve against
  walls", done so that a push into a wall can't bounce straight back into the overlap.
  Invariant tests confirm ε = 0.01 holds after every step.
- **Added `ProjectileHitWall` event.** The spec says wall-hit puffs are spawned "from the
  event" but its event list had none.
- **Generic attack phases:** `AttackPhase = MOVE / WINDUP / ACTIVE / RECOVER`. The wolf's
  `LUNGE` is `ACTIVE`; the troll's `DRAW` is `WINDUP` (aliases exist in `wolf.py` and
  `troll.py`). `WINDUP` always means "telegraphing".
- **Wolf behaviour table** has one band for all distances: while in trigger range but on
  cooldown, the wolf keeps using the table. Trigger distance is measured between entity
  positions (feet centres). The bite box is centred `bite_reach` px along the facing from
  a mouth point 5 px above the feet.
- **Troll bow position** is a fixed offset (0, −12) from the feet, independent of facing.
  Line of sight runs from there to the hero's hurtbox centre.
- **Wall sliding** turns the desired direction into the full-speed wall tangent (rather
  than the shortened projection) so retreating trolls don't stall. A head-on tie picks the
  side toward the room centre. Up to two walls are handled, which escapes corners.
- **Swept tests** grow boxes by the projectile radius (slightly conservative at corners;
  tunnelling is impossible). A bullet's first sweep starts at the gun pivot, so a hero
  hugging a wall can't fire a bullet that starts beyond it.
- **Invincible hero:** enemy projectiles pass through and are *not* marked as having hit,
  so one that is still overlapping when i-frames end can hit. Bites behave the same way.
- **Fire held during a roll** is ignored entirely, including the empty-magazine auto
  reload. An auto reload starts when the trigger is pulled on an empty magazine (not on
  the 6th shot).
- **Roll direction** falls back to the facing direction if there is no movement input
  and the aim point is on the hero.
- **Same-step win and loss:** if the hero dies on the step the last monster dies, it is
  Game Over.
- **Timers** snap to exactly 0 when below 1e-6 s, so durations are exact step counts
  (e.g. reload = 72 steps) despite float drift.
- **Damage from a dead troll's arrow** is still credited to that troll's kind.

**Rendering**
- **Floor, walls and pillars** are drawn procedurally with pygame primitives (the floor
  variant comes from a hash of the tile coordinates, so it is stable). Characters,
  gun, projectiles, torches and the crosshair are character grids with palettes. The
  1-px dark outline is added automatically when sprites are built.
- **Game-feel numbers** (kick, shake, flashes, particles) are in `config.FeelConfig`.
  They are render-only.
- **HP pips are gold, not red.** Red is reserved for telegraphs and the hurt edge flash.
- **The red telegraph pulse** uses simulation time (read-only) at 10 Hz. The troll shows
  the raised-bow frame for the first half of its draw and the drawn frame for the second.
- **The window** is exactly `320 × scale`. Mouse mapping still subtracts a computed
  letterbox offset, so a resizable or fullscreen window would work.

**Bots and evaluation**
- **Bots** take `(config, seed)` and own their RNG. They read only `GameState` and the
  static config.
- **SkilledBot** predicts each arrow's closest approach to its hurtbox and sidesteps
  perpendicular to the arrow's path. It rolls when an arrow is <0.15 s away or a
  winding-up wolf within 48 px is ≤0.2 s from lunging. Targets are prioritised: a
  recovering wolf, then nearby wolves, then anything with a clear shot. It leads moving
  targets, and when a troll is drawing on it (and no wolf is near) it moves behind the
  nearest pillar.
- **`--set` overrides** and `--per-episode` were added to `tools/eval.py` for
  experimenting with difficulty.
- **Sanity check:** see "Results" above. The bots are ordered correctly, the default
  tuning is lenient, and the spec's numbers were kept.
