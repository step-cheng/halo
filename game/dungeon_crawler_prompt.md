# Build: top-down bullet-hell dungeon crawler (Python + pygame-ce)

## Context and goals

Build a small, complete, top-down bullet-hell dungeon crawler in Python, in the spirit of Enter the Gungeon, Nuclear Throne, The Binding of Isaac, Soul Knight and Realm of the Mad God. One hero with a gun fights 3 wolves and 3 trolls in a single square dungeon room. The game ends in Victory when every monster is dead, or Game Over when the hero's HP reaches 0.

This codebase will be the **seed for many later modifications** (new monsters, new attacks, difficulty changes, new mechanics), and those modifications will be **evaluated automatically by running the game headless**. So beyond "it plays well", the priorities are:

1. **Clean architecture.** Game logic (simulation) is fully separate from pygame (input, rendering).
2. **Determinism.** The same seed plus the same input sequence produces the same game, bit for bit.
3. **Data-driven tuning.** Every gameplay number and behaviour table lives in one config module.
4. **Tests.** Invariant and unit tests that also catch regressions from future edits.
5. **Headless evaluation.** A gym-style environment, scripted bots, and an evaluation script that reports difficulty metrics.

Use good software-engineering practice throughout: small modules with one job each, type hints everywhere, dataclasses, no mutable global state, clear names, docstrings on public functions, and no dead code.

## Tech stack

- Python 3.11+.
- `pygame-ce` (community edition; `import pygame`), pinned in `pyproject.toml`.
- `pytest` for tests, `ruff` for lint and formatting, `mypy` (strict for `sim/`).
- No other runtime dependencies. The simulation must not need numpy.
- All art is original and generated in code. No downloaded assets, images or fonts beyond pygame's default font.

## Project layout

```
pyproject.toml
README.md                how to install, play, run tests, run eval; controls
src/dungeon/
  config.py              ALL tunable numbers + behaviour tables (frozen dataclasses)
  geometry.py            Vec2 helpers, AABB, circle, segment tests, MTV
  input.py               InputState dataclass (the only way input enters the sim)
  sim/                   pure Python; MUST NOT import pygame
    state.py             GameState, entity dataclasses, ids
    world.py             World.step(state, input, dt) -> list[Event]; reset(seed)
    collision.py         body-vs-static, body-vs-body resolution, projectile sweeps
    combat.py            hitboxes, hurtboxes, damage, i-frames, knockback
    gun.py               fire cooldown, magazine, reload
    hero.py              movement, dodge roll
    ai/
      behaviours.py      weighted behaviour-table machinery, steering
      wolf.py            wolf brain + attack state machine
      troll.py           troll brain + attack state machine
    room.py              room layout, walls, pillars, spawn placement
    events.py            Event types emitted by step()
  render/                pygame, except sprite_art.py
    sprite_art.py        pixel-art grids + palettes + SPRITES table, no pygame
    sprites.py           SPRITES -> Surfaces (+ flipped/flash variants)
    renderer.py          draws GameState; camera shake/kick; HUD; debug boxes
    effects.py           visual-only effects driven by sim Events
  app.py                 pygame window, fixed-timestep loop, screens, input mapping
  env.py                 headless DungeonEnv: reset(seed) / step(InputState)
  bots/
    base.py              Bot protocol: act(state) -> InputState
    random_bot.py
    basic_bot.py
    skilled_bot.py
tools/
  eval.py                run N seeded episodes per bot, print/save metrics as JSON
tests/
  ...                    see the Tests section
```

Entry points: `python -m dungeon` (play) and `python tools/eval.py --bot skilled --episodes 200 --workers 8`.

## Core architecture rules

- **Simulation and rendering are separate.** `sim/` never imports pygame; add a test that enforces this. The renderer only reads `GameState` and the `Event` list and never mutates simulation state.
- **One input structure.** `InputState(move: Vec2, aim: Vec2 /* world-space point */, fire: bool, reload_pressed: bool, roll_pressed: bool)`. `app.py` builds it from keyboard and mouse. Bots build it directly.
- **Fixed timestep.** The simulation always steps at `dt = 1/60`. `app.py` uses an accumulator and runs 0..N steps per rendered frame, capped to avoid a spiral of death. Every speed and duration in config is in **pixels per second** or **seconds**, never frames.
- **Determinism.** All simulation randomness comes from one `random.Random(seed)` stored in `GameState`. Visual randomness (shake, particles, torch flicker) uses a **separate** RNG in the renderer, so drawing can never change the simulation. Never iterate over sets or dict orders that could vary; give entities monotonically increasing integer ids and process them in id order.
- **Events.** `World.step` returns a list of typed events: `ShotFired`, `ReloadStarted`, `ReloadFinished`, `RollStarted`, `HeroHurt`, `MonsterHurt`, `MonsterDied`, `AttackTelegraphStarted`, `ArrowFired`, `BiteLanded`, `Victory`, `GameOver`. The renderer uses them for screenshake, flashes and muzzle flash. Future sound would use them too.
- **Config.** Every number in this document lives in `config.py` as a frozen dataclass field with a short comment. Monster definitions (stats, attack timings, box sizes, behaviour tables) are data. Adding a new monster type should mean a new config entry plus a new brain module, without touching collision or combat code.

## Coordinate system, resolution, window

- Logical resolution is **320 × 320** px: a 20 × 20 grid of 16-px tiles. All simulation is in logical pixels; +x is right, +y is down.
- The renderer draws to a 320 × 320 surface, then scales it by a whole-number factor (default 2, configurable; also F to toggle 3×) with nearest-neighbour scaling. The HUD is drawn on the logical surface, on top of the room.
- Mouse position must be converted from window coordinates to logical coordinates using the scale factor and any letterbox offset. Hide the system cursor and draw a small pixel crosshair.

## Room

- A 1-tile wall border surrounds an 18 × 18-tile floor.
- **Two pillars,** each 2 × 2 tiles, placed symmetrically left and right of centre (default tile origins (5, 8) and (13, 8); in config). Pillars block movement, block projectiles, and block troll line of sight.
- **Spawning,** using the sim RNG:
  - the hero spawns at bottom centre;
  - each monster spawns at a random floor position at least 120 px from the hero, not overlapping walls, pillars or other monsters (retry with a cap; raise a clear error if placement fails).

## Hitbox model (critical)

Every character has three separate shapes, all defined in config as offsets relative to the entity's position (the centre of its feet):

| Shape | Purpose | Shape type |
|---|---|---|
| **Body box** | Movement collision: stops characters overlapping each other or walls. Sits at the feet. | AABB |
| **Hurtbox** | Where the entity can take damage. | AABB |
| **Hitbox** | Owned by an attack (bullet, arrow, bite). Exists only while the attack is active. | circle (projectiles) or AABB (bite) |

Default sizes (sprite size for reference):

| Entity | Sprite | Body box (w × h) | Hurtbox (w × h) | Notes |
|---|---|---|---|---|
| Hero | 16 × 16 | 10 × 6 | 6 × 10 | Hurtbox deliberately smaller than the sprite (bullet-hell convention) |
| Wolf | 20 × 14 | 14 × 7 | 16 × 10 | |
| Troll | 24 × 24 | 16 × 8 | 18 × 20 | |
| Bullet | 3 × 3 | — | — | hitbox circle r = 2 |
| Arrow | 9 × 3 | — | — | hitbox circle r = 2 at the arrowhead |
| Bite | — | — | — | hitbox AABB 10 × 8, centred 10 px in front of the wolf along its locked facing direction |

**Collision rules**

- **Characters against walls and pillars:** move along the x-axis and resolve, then along the y-axis and resolve. Characters slide along walls.
- **Characters against characters:** after all movement, run 3 relaxation passes over overlapping body-box pairs, separating by the minimum translation vector.
  - monster vs monster: split 50/50;
  - hero vs monster: the monster takes 100% of the push, so monsters never shove the hero;
  - re-resolve every push against walls and pillars.
- **Invariant:** after each step, no two body boxes overlap by more than ε = 0.01 px, and every body box is inside the floor area.
- **Projectiles:** use swept tests (segment from previous to new position against hurtboxes and static boxes) or substeps no longer than half the smallest hurtbox dimension, so fast bullets can never pass through a target.
  - On hitting a wall or pillar, the projectile is destroyed (spawn a tiny visual-only puff from the event).
  - Projectiles have a maximum lifetime.
- **Teams:** hero projectiles damage only monsters; monster attacks damage only the hero. There is no friendly fire.
- **One hit per attack:** every attack instance has an id and a set of entity ids it has already hit; it damages each target at most once. A bullet or arrow is destroyed on its first damaging hit.
- **Invincibility:** if the hero is invincible (post-hit i-frames or dodge-roll i-frames), enemy projectiles **pass through** without being consumed, and bites do nothing.

## Hero

- **Controls:**
  - WASD to move (diagonals normalised);
  - mouse to aim;
  - hold left mouse to fire (fires whenever the cooldown allows);
  - R to reload;
  - Space or right mouse to dodge roll;
  - H to toggle debug boxes;
  - Esc to pause or resume;
  - Enter to start or restart from Title, Victory or Game Over;
  - F to toggle the window scale.
- **Stats:** HP 6, move speed 120 px/s. After taking damage, the hero is invincible for 0.75 s and flickers (renderer).
- **Gun** (the fire cooldown is always enforced, independent of the magazine):
  - fire cooldown 0.20 s; magazine 6; reload time 1.2 s;
  - bullet speed 600 px/s, damage 1, lifetime 1.0 s, spread 0° (config field, so it can change later);
  - the bullet spawns at the gun muzzle (pivot at the hero's hand plus muzzle offset along the aim direction);
  - firing with an empty magazine starts a reload automatically;
  - R starts a reload only if the magazine isn't full and no reload is running;
  - the hero can't fire while reloading;
  - a reload keeps running during a dodge roll.
- **Dodge roll:**
  - direction is the current movement input, or toward the aim point if there is no movement input;
  - lasts 0.35 s at 2.2× move speed, with the direction locked;
  - invincible for the first 0.25 s;
  - cooldown 0.6 s, counted from the end of the roll;
  - the hero can't fire or start another roll while rolling;
  - body collision still applies (walls, pillars and monsters block the roll).
- The hero faces left or right based on the aim's x position relative to the hero.

## Monsters: shared machinery

**Behaviour tables (movement personality).** Each monster periodically picks a short-lived movement *intent* from a weighted table chosen by its current distance band to the hero. An intent lasts a random 0.4–1.2 s (per-monster config), or until the band changes or an attack starts. Intent kinds:

- `CHASE(jitter_deg)`: toward the hero, rotated by a random angle in ±jitter, fixed for the intent's duration;
- `STRAFE`: perpendicular to the hero direction, random side;
- `WANDER`: a random direction;
- `RETREAT(jitter_deg)`: away from the hero, rotated by ±jitter;
- `DRIFT_TOWARD`: toward the hero at 40% speed;
- `STOP`: stand still.

**Steering:**
- velocity moves toward `desired_direction * speed` with a capped acceleration (default 600 px/s²), so motion looks smooth;
- monsters of the same type add a soft separation force within 24 px, so they spread out;
- if the desired direction runs into a wall or pillar within 12 px ahead, slide along it: project the direction onto the wall's tangent and choose the tangent side that best matches the intent. This matters most so retreating trolls don't pin themselves in corners.

**Attack telegraph.** During every wind-up, the monster pulses red (renderer tint, about 10 Hz) and `AttackTelegraphStarted` is emitted. Red is used **only** for telegraphs. Taking damage flashes **white** for 0.08 s and applies a small knockback (60 px/s impulse that decays over 0.1 s).

**Death.** At HP 0, the monster is removed and `MonsterDied` is emitted. The renderer plays a short visual-only poof.

## Wolf (×3)

- HP 4, speed 95 px/s (slower than the hero, so it can be kited). No contact damage; only the bite hurts.
- **Behaviour table:**

| Distance band | Intents (weights) |
|---|---|
| Outside attack range | `CHASE(±40°)` 55, `STRAFE` 20, `WANDER` 10, `STOP` 15 (STOP lasts 0.3–0.8 s) |
| Within attack trigger range and attack ready | start the attack (overrides the table) |

- **Attack state machine:** `MOVE → WINDUP → LUNGE → RECOVER → MOVE`.
  - Trigger: hero within 26 px (centre to centre) and attack cooldown ready.
  - `WINDUP`, 0.35 s: stops, flashes red, faces the hero. Facing tracks the hero for the first 0.20 s, then locks for the last 0.15 s.
  - `LUNGE`, 0.10 s: dashes 24 px along the locked facing. The bite hitbox is active for the whole lunge. Damage 1.
  - `RECOVER`, 0.5 s: stands still. This is the window to shoot it.
  - Then a 1.2 s cooldown before it can trigger again; it uses the behaviour table meanwhile.

## Troll (×3)

- HP 8, speed 55 px/s. Ranged unit with a bow.
- **Behaviour table:**

| Distance band | Intents (weights) |
|---|---|
| Far (> 220 px) | `WANDER` 60, `STOP` 25, `DRIFT_TOWARD` 15 |
| Preferred (120–220 px) | `WANDER` 25, `STRAFE` 25, `STOP` 50 |
| Close (< 120 px) | `RETREAT(±35°)` 60, `WANDER` 25, `STOP` 15 |

- **Attack state machine:** `MOVE → DRAW → MOVE`.
  - Trigger: attack cooldown ready, hero within 260 px, and clear line of sight (the segment from bow to hero's hurtbox centre doesn't cross a pillar or wall).
  - `DRAW`, 0.7 s: stands still and flashes red. The aim tracks the hero's hurtbox centre, then **locks for the final 0.15 s**.
  - At the end of `DRAW`, fires one arrow from the bow position along the locked aim. The arrow does no leading or prediction. Arrow speed 220 px/s, damage 1, lifetime 3.0 s. Line of sight is not rechecked at release.
  - Cooldown after firing: uniform random 1.8–2.5 s. The initial cooldown at spawn is uniform 0.5–2.5 s, so the trolls don't fire in sync.
- **Acceptance check (as a test):** an arrow fired at a stationary hero from 160 px hits. A hero moving perpendicular at full speed from the moment the aim locks avoids it.

## Game flow and HUD

- **Screens:** `TITLE → PLAYING ⇄ PAUSED → VICTORY | GAME_OVER`. Enter restarts with a new seed; `--seed N` on the command line fixes it.
- **Victory** happens on the step the last monster dies. **Game Over** happens on the step the hero's HP reaches 0. The simulation stops advancing after either.
- **HUD (logical pixels):**
  - HP pips at top-left;
  - ammo as `6/6` pips plus a reload bar above the hero while reloading;
  - a small dodge-cooldown indicator;
  - "Monsters: N" at top-right.
- Title, Pause, Victory and Game Over show centred text with key prompts. Victory also shows clear time and damage taken.

## Game feel (render-only; never affects the simulation)

- **Firing:** muzzle flash for 2 frames; camera kicks 2 px opposite the aim direction and recovers over about 0.08 s; screenshake adds 1.5.
- **Hero hurt:** screenshake adds 5, plus a short red screen-edge flash. This is the only other use of red, it is on the HUD layer and never on monsters.
- **Shake** decays quickly (multiply by about 0.85 per frame), is capped, and uses the renderer's own RNG.
- **Bullets** have a 2–3 px fading trail.

## Art (original pixel art generated in code)

- Define sprites in `render/sprite_art.py` (no pygame) as lists of equal-length strings plus a palette dict (char → RGBA; `.` = transparent), listed in its `SPRITES` table; `render/sprites.py` builds them into Surfaces. Validate at load time: rectangular grid, every char in the palette. Build `pygame.Surface`s once at startup and precompute horizontally flipped, white-flash and red-tint variants.
- Readable silhouettes: a 1-px dark outline on characters.
- **Sprites:**
  - **Hero:** a 16 × 16 stick figure (round head, line body and limbs), light colour on the dark floor. Idle, 4 walk frames, and 3 roll frames (curled ball rotating).
  - **Gun:** a separate small sprite, pivoting at the hero's hand and rotated toward the aim point. Flip it vertically when aiming left so it's never upside down. Draw it behind the hero when aiming upward, in front otherwise.
  - **Wolf:** 20 × 14, grey, four-legged. 2 run frames, 1 crouch frame (wind-up), 1 open-jaw bite frame. A brief white arc effect in front of the mouth during the lunge.
  - **Troll:** 24 × 24, bulky and green, carrying a brown bow. 2 walk frames, 1 bow-raised frame, 1 bow-drawn frame.
  - **Bullet:** 3 × 3, bright yellow with a white core.
  - **Arrow:** 9 × 3, brown shaft and grey head, rotated to its velocity direction (cache rotations in 16 or 32 angle buckets).
- **Environment:**
  - floor: 16 × 16 stone tiles, 3–4 variants (cracks, darker stones), chosen by a hash of the tile coordinates so the floor is stable;
  - walls: darker brick with a lighter top edge;
  - pillars: 2 × 2-tile stone blocks with shading and a drop shadow;
  - 4 wall torches with a 3-frame flicker and a soft warm light glow;
  - a dark vignette overlay.
  - The overall mood should feel like a dungeon: dark, cool stone, warm torchlight.
- **Draw order:**
  1. floor;
  2. y-sorted list of characters **and pillars**, sorted by the bottom of the body box (pillars by their base);
  3. projectiles;
  4. effects;
  5. vignette;
  6. HUD;
  7. debug boxes when H is on (green = body, blue = hurtbox, red = active hitboxes, yellow line = troll aim and line of sight while drawing).

## Headless environment, bots, evaluation

- **`env.py`:** `DungeonEnv(config=default)`, with `reset(seed) -> GameState` and `step(InputState) -> StepResult(state, events, done, outcome)`. It imports nothing from pygame and runs at thousands of steps per second.
- **Bots** implement `act(state) -> InputState` and see only the `GameState` (no private RNG access):
  - `RandomBot`: random movement, fires at a random monster.
  - `BasicBot`: aims at the nearest monster, keeps 100–180 px from wolves, reloads when empty, strafes.
  - `SkilledBot`: BasicBot plus:
    - dodges incoming arrows by moving perpendicular to their path when one is predicted to hit;
    - dodge-rolls through when an arrow will hit within 0.15 s or a wolf is in `WINDUP` within range;
    - prioritises a wolf that is recovering;
    - uses pillars to break troll line of sight.
- **`tools/eval.py`:**
  - runs N episodes per bot with seeds `0..N-1`, spread over a multiprocessing pool, with a step cap per episode (e.g. 3 minutes of game time; counts as a timeout);
  - reports win rate, timeout rate, mean and median clear time, mean damage taken, mean shots fired and accuracy, and per-monster-type damage dealt to the hero;
  - prints a table and writes JSON (`--out metrics.json`);
  - is deterministic: the same arguments produce the same JSON.

## Tests (pytest)

**Unit tests**
- Geometry: AABB overlap, minimum translation vector, segment against AABB and circle.
- Collision:
  - sliding along walls;
  - pillar blocking;
  - hero not pushed by monsters;
  - monster–monster 50/50 separation;
  - a fast bullet can't tunnel through a thin hurtbox or a wall.
- Gun:
  - the cooldown is enforced while fire is held;
  - the magazine empties after 6 shots;
  - reload takes 1.2 s;
  - no firing during reload;
  - auto-reload on empty;
  - R does nothing when the magazine is full;
  - reload continues during a roll.
- Dodge roll: duration, distance, i-frame window, cooldown, no firing while rolling, arrows pass through during i-frames and still exist afterwards.
- Combat:
  - one hit per attack instance;
  - post-hit i-frames block damage for 0.75 s;
  - no friendly fire;
  - HP never goes below 0.
- Wolf: state timings; facing locks for the last 0.15 s of the wind-up; the bite hitbox is active only during the lunge.
- Troll:
  - line of sight is blocked by a pillar, so no attack starts;
  - aim locks for the last 0.15 s;
  - the arrow hits a stationary hero and misses a hero moving perpendicular;
  - initial cooldowns differ across trolls for a given seed.
- Behaviour tables: with a fixed seed, sampled intent frequencies match the weights within tolerance.
- Game flow: Victory on the last kill, Game Over at HP 0, the simulation frozen afterwards.

**Invariant / property tests**
- Run `RandomBot` and `SkilledBot` for many seeds × a few thousand steps. After **every** step, assert:
  - no body-box overlaps beyond ε;
  - every body box is inside the floor;
  - no NaN or infinite positions;
  - every timer and HP is in range;
  - every entity id is unique;
  - no projectile is inside a wall.
- Determinism: same seed plus same recorded input sequence gives an identical final-state hash, and an identical event log, across two runs.
- Architecture: importing `dungeon.sim` and `dungeon.env` doesn't import pygame (check `sys.modules` in a subprocess).

**Smoke test**
- With `SDL_VIDEODRIVER=dummy`, construct the app, step about 120 frames with scripted input, and render without errors.

## Work order

Build in phases. Run `ruff`, `mypy` and `pytest` at the end of each phase and keep everything green before moving on.

1. Skeleton: `pyproject.toml`, package layout, config, geometry with tests.
2. Simulation core: room, hero movement and collision, gun, projectiles, dodge roll, combat, events, determinism. Tests included.
3. Monsters: behaviour-table machinery, steering, wolf, troll. Tests included.
4. Rendering and app: sprites, renderer, HUD, screens, game feel, debug overlay. Make sure it's playable.
5. Headless environment, bots, `tools/eval.py`, invariant and property tests.
6. README: setup, controls, architecture overview, how to add a new monster (a short walkthrough), how to run the evaluation.

When a detail here is ambiguous, pick the simplest reasonable option, keep it in config, and note the decision in `README.md` under "Design decisions". Finish by running the full test suite, then `python tools/eval.py` for every bot (e.g. 100 episodes each). Report the metrics. As a sanity check, `SkilledBot` should win clearly more often than `RandomBot`. If it doesn't, investigate before tuning numbers.

## Out of scope for now

Multiple rooms or procedural floors, items and pickups, multiple weapons, sound and music, saving, menus beyond the screens above, controller support.
