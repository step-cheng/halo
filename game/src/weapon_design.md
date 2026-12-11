# Weapon design

What the hero's weapon in this game is made of, the gun the game ships with, and how a designer's qualitative
description of an attribute converts into numbers. These attributes apply to the existing gun and requested new
weapons alike.

All distances are logical pixels (the starting room is 480 wide and 320 tall, walls included), speeds are pixels per second and times
are seconds. The simulation runs at 60 steps per second.

## Naming
Naming conventions for weapons in the codebase:
- A weapon's name directly reflects its description, in lower case and underscores: a "rocket launcher" is
  `rocket_launcher`. Its sprite, its file and everything else about it carry the same name.
- The projectile it fires is named the same way: a rocket launcher that fires rockets fires `rocket`s, and the
  projectile's sprite and file carry that name.

## Attributes of a weapon

### Body

| Attribute | Scale |
|---|---|
| Size: the longer side of the painted sprite | small up to 15, medium 15-20, large 20-25, very large 25 or more (the hero is 21). Weapons come in many shapes, so the shorter side can vary. |

### Firing

| Attribute | Scale |
|---|---|
| Ammo: shots in a full magazine | low 1-3, medium 4-6, high 7 or more |
| Reload time | fast under 1.5, medium 1.5-2.5, slow over 2.5 |
| Time between shots | how soon after a shot the next one can fire while the trigger is held |
| Projectiles per shot | how many projectiles one shot releases; a shot uses one round however many it releases |
| Projectile spread | the angle between neighbouring projectiles of one shot: a fan around the aim, or a ring all around the hero |
| Scatter | how far, at random, each shot may stray to either side of the aim |
| Sequential burst | one pull of the trigger fires a set number of shots one after the other, a set time apart |

### Projectiles

| Attribute | Scale |
|---|---|
| Damage per hit | any positive amount, fractions included: 0.5 takes two hits to remove 1 health |
| Projectile speed | slow under 300, medium 300-450, fast 450 or more. These words mean faster speeds than they do for monster projectiles. |
| Range | how far a projectile flies before it disappears if it hits nothing. Every projectile has a limited range. |

**Hitbox.** A projectile's hitbox stays within +/- 1 pixels of its painted edge: a rocket hits over its whole
drawn size. A projectile flies along the aim, hurts a monster once, and stops at the first monster it hits and at
walls and pillars unless the weapon says otherwise.

### On hit

| Attribute | Scale |
|---|---|
| Knockback: how far a hit pushes a monster | none under 4.5, small 4.5-9, large over 9 |
| Pierce | how many different monsters one projectile can hit; it deals its full damage to each and is used up by the last |
| Ricochet | how many times a projectile bounces off walls and pillars, like light off a mirror, before the next wall stops it |
| Area of effect | where a projectile hits a monster or a wall it explodes: every monster within a radius of that point takes a set damage. Explosions never hurt the hero. |
| Damage over time | a monster that is hit keeps taking a set damage at a set interval for a set duration |

## The default weapon

The hero starts with a pistol.

### Pistol

| Attribute | Value | In words |
|---|---|---|
| Size | 14 wide, 6 tall | small |
| Ammo | 6 | medium |
| Reload time | 1.2 s, started by hand or by firing an empty magazine | fast |
| Time between shots | 0.2 s | |
| Projectiles per shot | 1, straight at the aim, with no scatter | |
| Damage | 1 per bullet | |
| Projectile speed | 900 | fast |
| Range | 900 px: a bullet disappears after 1 s | |
| Knockback | 3.75 px | none |
| Pierce, ricochet, area of effect, damage over time | none | |

**Look:** a small grey pistol held in the hero's hand and pointing along the aim. Its `bullet` is a 5 x 5 yellow
dot with a white centre and a short glowing trail, and its hitbox is a circle of radius 3.
