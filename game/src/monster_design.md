# Monster design

What a monster in this game is made of, the two monsters the game ships with, and how a designer's qualitative description of how an attribute converts into numbers. 
These attributes apply to existing monsters and requested new monsters alike.

All distances are logical pixels (the starting room is 480 wide and 320 tall, walls included), speeds are pixels per second and times
are seconds. The simulation runs at 60 steps per second.

## Naming
Naming conventions for monsters in the codebase:
- A monster's name directly reflects its description, in lower case and underscores: a "winged snake" is `winged_snake`, a "pink slime" is `pink_slime`. Its sprites, its attack and everything else about it carry the same name.
- If a monster shoots projectiles, the projectile's name is in lower case and underscores: a winged snake that spits fireballs fires `fireball`s.

## Attributes of a monster

### Body

| Attribute | Scale |
|---|---|
| Health | tiny 1-2, low 3-4, medium 5-8, high 9-13, super high 14 or more |
| Move speed | very slow under 60, slow 60-112.5, medium 112.5-165, fast 165-225, very fast over 225 (the hero moves at 180) |
| Size: the longer side of the painted sprite | small up to 18, medium 19-27, large 28-39, very large 40 or more (the hero is 21). Monsters come in many shapes, so the shorter side can vary. |

**Hurtbox.** The area the monster can take damage stays within +/- 1 pixels of its painted edge on every side. The
painted edge is the sprite's coloured pixels, not the dark outline drawn around them. The hurtbox is measured
against the body: the frames the monster shows while it moves or stands between attacks. Attack poses (a crouch, a
lunge, a drawn bow) may reach past it.

### Attack phases

Every attack runs through the same phases:

1. **Move**: the monster goes about its movement until its attack is ready and its trigger is met.
2. **Wind-up**: the telegraph. The monster pulses red for the whole wind-up, and only then: red always means "about
   to attack". The monster's aim locks shortly before the wind-up ends.
3. **Active**: the bite, lunge, slam or shot happens.
4. **Recover** (optional): a pause after the attack before it moves again.
5. **Cooldown**: time until the next attack can start, counted from the end of the attack.

Attribute scales:

| Attribute | Scale |
|---|---|
| Damage per hit | normal 1, heavy 2-3, lethal 4-6 (the hero has 6 health) |
| Melee wind-up | fast under 0.35, medium 0.35-0.7, slow over 0.7 |
| Ranged wind-up | fast under 0.5, medium 0.5-0.8, slow over 0.8 |
| Cooldown | fast 0.25-1.5, medium 1.5-3, slow 3-5, very slow 5 or more. A cooldown described in words is drawn at random, uniformly, from its band each time the monster attacks. |

**Trigger.** A melee monster starts its wind-up when the hero comes within its trigger range (centre to centre); it
attacks only targets inside that range. A ranged monster starts when the hero is within its maximum range and it
can see the hero: walls and pillars block its line of sight.

**Melee hitbox.** The area that hurts the hero is where the attacking part of the sprite visibly reaches (the jaws
of a bite, the arc of a swipe) and is live only during the active phase.

**Projectiles.**

| Attribute | Scale |
|---|---|
| Projectile speed | very slow under 150, slow 150-300, medium 300-450, fast 450 or more (the hero's bullets fly at 900) |
| Projectile count | how many projectiles one attack releases |
| Projectile spread | the angle between projectiles of one attack: aimed straight at the hero, a fan around the aim, or a ring all around the monster |
| Projectile duration | how long a projectile flies before it disappears if it hits nothing |

A projectile's hitbox matches its sprite: a large fireball hits over its whole drawn size. A projectile flies along
its aim direction, hurts the hero once, and stops at walls and pillars unless the request says otherwise.

### Movement

Movement is a mix of intents the monster picks from, each held for a short while, weighted by how far away the
hero is:

- **chase**: toward the hero, with some wobble
- **keep distance**: back away when the hero is close
- **strafe**: sideways around the hero
- **wander**: in a random direction
- **drift**: slowly toward the hero
- **hold still**

Monsters can have different movement in each attack phase.

### Look and feedback

- The sprite can show which phase the monster is in: a distinct pose for the wind-up and for the attack, and a movement animation when it moves.
- The monster pulses red during its wind-up and flashes white for a moment whenever a bullet hits it.
- Monsters do no damage by touching the hero; only their attacks hurt.

## The default monsters

The game ships with 3 wolves and 3 trolls in the starting room.

### Wolf: a fast melee hunter

| Attribute | Value | In words |
|---|---|---|
| Health | 4 | low |
| Move speed | 142.5 | medium |
| Size | 27 wide, 16 tall | medium |
| Hurtbox | 27 wide, 15 tall | the body |
| Damage | 1 per bite | normal |
| Trigger range | 39 | must be almost touching the hero |
| Wind-up | 0.35 s standing still, crouched; it stops turning for the last 0.15 s | medium (melee) |
| Attack | lunges 36 px forward in 0.1 s and bites a 15 x 12 area just in front of its mouth | |
| Recover | 0.5 s standing still after the lunge | |
| Cooldown | 1.2 s, the same every time | fast |

**Movement:** it hunts. Mostly it chases the hero with some wobble; sometimes it strafes, wanders, or stops for a
moment.

**Look:** a grey wolf seen from the side with yellow eyes and white teeth: a 2-frame run, a crouch for the wind-up
and a bite pose for the lunge.

### Troll: a slow archer who keeps its distance

| Attribute | Value | In words |
|---|---|---|
| Health | 8 | medium |
| Move speed | 82.5 | slow |
| Size | 27 wide, 28 tall | large |
| Hurtbox | 27 wide, 27 tall | the body |
| Damage | 1 per arrow | normal |
| Trigger | the hero within 390 px and in sight | long range |
| Wind-up | 0.7 s standing still, drawing its bow; aim locks for the last 0.15 s | medium (ranged) |
| Attack | 1 arrow aimed at the hero, 330 px/s, radius 3, gone after 3 s or at a wall or pillar | medium speed |
| Recover | none: it moves again as soon as it fires | |
| Cooldown | random between 1.8 and 2.5 s after each shot (0.5-2.5 s before its first) | medium |

**Movement:** it keeps its distance. When the hero is closer than 180 px it mostly backs away; between 180 and
330 px it wanders, strafes or holds still; farther than 330 px it wanders, holds still or drifts closer.

**Look:** a large green troll with a bow: a walking animation, a bow-raised pose for the first half of the wind-up
and a bow-drawn pose for the second half. Its arrow is a thin 14 x 5 shaft.
