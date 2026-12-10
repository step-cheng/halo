The game will be evaluated on three tasks: Monster creation, weapon creation, sprite drawing.

### Monster Creation
In src/monster_design.md, there will be a design doc for monster creation that explains the various different base attributes of monsters, and how natural language descriptions convert to quantitative values. The grader will grade all aspects of the monster’s attributes through quantifiable parameters through parallel simulations. The doc should specify that the new monster created should fit the name given by it in the prompt. If the monster shoots a projectile, that projectile should also fit the name given by it in the prompt. On the prompt side, we will ensure that different projectiles have different names from existing ones in codebase.

For monster creation, each prompt to the model should be written in natural language to have varying levels of natural language description. If a prompt leaves out a detail about a specific base attribute, then the other attributes are free to change. This encourages variation.

Monster have the following quantifiable parameters. For the RL reward, attributes specified by the prompt will be graded. The other attributes will not be graded. Each tested attribute will have a separate pygame environment, run in parallel to test. To find the created monster file, we simply grep for the file.

- Health: tiny (1-2), low (3-4), medium (5-8), high (9-13), super high (14+)
- Attack damage: normal (1), heavy (2-3), lethal (4-6)
- Hurtbox tracks the monster sprite and surrounds the whole sprite. It is within 2 pixels margin around the edge of the monster sprite.
- Attack projectile hitbox tracks the sprite
- Attack melee hitbox tracks the sprite
- Attack cooldown: very slow (5+), slow (3-5), medium (1.5-3), fast (0.25, 1.5) are given as the upper and lower bound of the uniform sampling range for attack cooldown
- Ranged attack windup time: slow (>0.8), medium (0.5-0.8), fast (<0.5)  in seconds
- Melee attack windup time: slow (0.7>), medium (0.35-0.7), fast (<0.35) in seconds
- Melee trigger range.
- Attack projectile speed: very slow (<100), slow (100-200), medium (200-300), fast (300+)
- Monster sprite is in sync with monster attack phases.
- Monster flashes when about to attack
- Monster flashes when taking damage
- Monster movement behavior when attacking: anchor is still, moves
- Monster movement behavior when windup: anchor is still, moves
- Monster movement behavior when not attacking: is still, moves
- Attack projectile count
- Attack projectile duration
- Attack projectile spread
- Monster movement speed


#### Additional tests
Tested by making sure the monster begins attacking within the specified trigger range
Monster pulses when in attack windup
Monster flashes when taking damage
Attack projectile direction: matches aim direction


During RL reward shaping for monster logic, there are the following reward gates as well. If any of these gates fail, the rollout receives 0 reward.
- Game renders
- Sprite renders
- Correct number of new monsters added
- Monster file cannot be found


#### Weapon creation
In src/weapon_design.md, there will be a design doc for weapon creation that explains the various different base attributes of the weapon class, and convert natural language descriptors into quantitative values. The grader will grade all aspects of the weapon’s attributes through quantifiable parameters through parallel simulations. The doc should specify that the new weapon and projectile created should each have a file name that matches the prompt, as well as the projectile file matching the prompt.

For weapon creation, each prompt to the model should be written in natural language to have varying levels of natural language description. If a prompt leaves out a detail about a specific base attribute, then the other attributes are free to change. This encourages variation. Additionally, since weapons can have many diffeent effects, many attributes will likely be untouched.

Weapons have the following quantifiable parameters. For the RL reward, attributes specified by the prompt will be graded. The other attributes will not be graded. Each tested attribute will have a separate pygame environment, run in parallel to test. To find the created weapon file, we simply grep for the file.

- Ammo
- Number of projectiles shot at once
- Projectile spread
- Projectile hitbox surrounds sprite
- Reload speed
- Projectile speed
- Projectile range
- Knockback
- Ricochet
- Charge up
- Pierce
- Area of Effect
- Damage over Time
- Sequential Burst


#### Additional tests
During RL reward shaping for weapon logic, there are the following reward gates as well. If any of these gates fail, the rollout receives 0 reward.
- Game renders and can run for 5 seconds without crashing
- Weapon sprite renders
- Weapon file and projectile can be found


### Sprite Quality
During RL training, the sprites will be judged pairwise by the decision models.

During final evaluation, the sprites will be compared pairwise between the three evaluations, and they will also have their own rubric of the details. We don’t use rubrics in training because it is too difficult to quantitatively judge art at scale, and it can be gamed. The rubrics will be on a per basis scale.

Monster qualitative sizes are relative to the hero. We want to have, small, medium, large, and very large. Since monsters come in different shapes, the verification of this should have a lot of leeway.


### Final Evaluation metrics:
1. Sprite art quality: collect the base model’s sprite, the trained model’s sprite, and a frontier model’s sprite. Prompt a judge to rate which sprite is better. The trained model should match or exceed the frontier model’s drawings. Each weapon/monster will also have rubrics to grade the presence of details.
2. Monster creation accuracy: use the monster creation reward
3. Weapon creation accuracy: use the weapon creation reward
4. How many reasoning tokens and tool calls are necessary to complete the task.

### Final evaluation benchmarks:
Monster creation: 30 unique monster prompts. The prompts may be written in different language styles, but they should have clear indicators of how they map to the monster attributes. Each eval monster prompt will now be a json containing the prompt as well as the different verifiers used for that monster prompt. In this way, for each of 30 prompts, they have the correct verifiers with expected results.
Weapons: 15 unique weapon prompts.
