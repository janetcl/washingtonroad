---
name: game-animation
description: Use when animating characters or scenes in any engine: animation clips and reset poses, state machines and blend spaces built in code, imported rigs (Mixamo, glTF), loop settings, retargeting and shared animation libraries, root motion, foot sliding, foot IK, tweens, spring-arm cameras, cutscenes; or when a character T-poses, slides, floats, freezes mid-blend, or a transition never fires. Engine-agnostic: principles, numbers, and checks that transfer; adapt the implementation to your engine's API.
license: MIT
---

# Game Animation (engine-agnostic)

Adapted from `scenario-godot-animation` (Scenario Labs, MIT) — the expert
knowledge distilled out of its Godot-specific implementation. The Godot
original proves each claim live in Godot 4.7.2 with measured numbers; this
version keeps the numbers and the checks, and leaves the API calls to your
engine.

## Stance

- **Measure motion, do not eyeball it.** A walk has one correct ground
  speed: the speed at which the planted foot stops sliding. Measure it
  from the clip and use that number for blend-space points and the
  controller. On a retargeted body the speed scales with the body's
  motion scale (a 1.15x body walked 1.38 m/s on a 1.2 m/s clip).
- **Code decides, the animation layer presents.** Gameplay owns velocity
  and state; the animation tree only reads them through expressions or
  parameters. The controller must still work with the tree removed.
- **Look at exact times.** Seek or step to fixed times and open a contact
  sheet. Real-time captures land on random frames.
- **A layer must say which bones it owns.** Partial clips do not stay
  partial: an export pads every clip with every animated joint, and an
  unfiltered one-shot layer under deterministic blending snaps every
  unlisted bone to the reset pose. Filters, not missing tracks, define
  layers.
- **Choose the driver per motion.** Velocity-driven locomotion with
  in-place clips keeps control responsive; root motion suits one-shot
  moves (dodge, climb, vault) where the feet must stay planted. A tree
  suits a normal locomotion set; very large move sets or many procedural
  layers favor code plus skeleton-modifier layers. Tweens for runtime
  values with unknown starts, an animation player for authored
  multi-property curves.
- **Silent failures are the norm here.** A bone map naming bones that do
  not exist, an expression transition in the wrong advance mode, a
  missing reset key: each produced no error. Audit after every import
  and every tree change.

## Establish first

1. Source of motion: Mixamo or other FBX, glTF, mocap, hand-keyed,
   procedural only.
2. Rig: humanoid or custom; T-pose or A-pose rest; real root bone or not.
3. Locomotion model: velocity-driven (in-place clips) or root motion;
   target speeds if the design fixes them.
4. Layers needed: upper-body actions, aim or look-at, foot IK on uneven
   ground, hit reactions.
5. Characters sharing clips, and their height range.
6. Cutscenes: length, camera count, whether gameplay must be frozen,
   dialogue system in use.
7. Physics tick, renderer and target hardware (for IK and modifier cost).

## Workflow with gates

1. **Kit and project.** Confirm the physics engine and the brief's
   renderer. Gate: the kit's jobs return ok.
2. **Import.** Name cycles with a loop hint, import once, then set
   options in the import settings and re-import. Turn on import-rest-as-
   reset. Gate: audit has no flags; every cycle loops; a reset pose
   exists.
3. **Retarget.** Build the bone map from the imported bone names. Gate:
   skeleton renamed to the shared profile, sampled poses within 2 mm of
   the source.
4. **Share.** Import clips as an animation library, give each body its
   own bone map. Gate: 0 unresolved tracks, identical track layout.
5. **Speeds.** Measure foot speed per cycle and per body. Gate:
   controller and blend-space speeds within 2 percent.
6. **Tree.** Build in code: blend tree root, state machine inside,
   1D blend space with sync, one-shot with a filter, time scale. Gate: a
   scripted drive gives the expected state list and times; tree audit
   clean. Transitions driven by an expression must use auto-advance mode
   (the default enabled/travel-only mode never auto-fires); guard
   expressions so two auto transitions cannot both be true in one frame
   (a jump that clears "on floor" went Ground to Fall, skipping JumpUp).
7. **Layers and IK.** One-shot filters, a foot placer plus two-bone IK.
   Gate: foot within 2 cm of the target on a step, a hole and a 15-degree
   slope, read after all modifiers. Modifiers run in child order, so the
   placer (targets and hips) goes before the solver. Lower influence
   while running and set it to 0 in the air, so authored motion shows
   through.
8. **Camera and cutscene.** Spring arm with a sphere shape; one animation
   timeline. Gate: call order and times, camera at checkpoints, finished
   signal, section playback.
9. **Look.** Pose sheets: T-pose front and side, 8 walk phases, each
   state, IK terrain, cutscene timeline. Gate: every sheet opened and
   described.

## Expert checklist (state these in the plan)

- **Modifier output is rolled back every frame.** Fine for post effects;
  when modifiers own the pose, put a restore modifier first and a
  snapshot modifier last: an incremental 5-degree modifier then reached
  60 degrees in 12 frames instead of staying at 5. Restore overrides the
  animation, so never use it on top of a playing clip.
- **IK solves position only.** Two-bone IK left the foot 12.1 degrees off
  a 15-degree slope; a copy-transform modifier after it (rotation only,
  an align node with the ground tilt) brought it to 0.0 degrees without
  moving the foot.
- **Deterministic IK** solves from scratch each frame; a one-iteration
  chain needs the angle limit at the full 180 degrees. Turn
  deterministic mode on for stepping legs.
- **Bezier and property tracks cannot blend**: the tree blends value,
  position, rotation and scale tracks.
- **Call-method tracks do not run in an editor preview**: test them in a
  run.
- **Capture update mode** blends from the current value to the first key:
  a property at 5 with a key 10 at 0.5 s read 7.5 at 0.25 s.
- **Cache track lookups** in a path-to-index map when scripts sample many
  tracks: measured 1.5x to 3x on large rigs. It needs one track layout
  across clips, so turn off removal of immutable tracks.
- **Gate one-shots** on the finished signal plus a flag, or the next
  frame's locomotion call replaces the hit clip. Measured: "hurt" held
  for its 0.4 s, then walk resumed.
- **Blender source.** Rigify limb segments 1 and game-friendly single
  root before export. An apply-root-scale import option bakes import
  scale into meshes and clips, root stays at 1.
- **BlendSpace2D** for 4-way sprites: points at plus or minus 1, axis
  range plus or minus 1.1 so diagonals snap to left and right; 2D up is
  negative Y.

## Numbers

| What | Value | Source |
| --- | --- | --- |
| Human walk, run ground speed | about 1.2 to 1.5 m/s walk, 3 to 4 m/s jog | measure the clip instead |
| No-slide speed measured | walk 1.200, run 3.504 m/s on clips built for 1.2 and 3.5 | measured |
| Foot-slide tolerance | planted foot under 0.1 m/s; speeds within 2 percent | baseline |
| Locomotion crossfade | 0.1 to 0.2 s; landing 0.05 s; Land to Ground at end with 0.15 s | measured |
| Import FPS | 30 (default animation fps) | importer |
| IK foot error | under 2 cm required, under 0.1 mm measured | measured |
| Foot placer ray | 0.5 m above to 1.0 m below the animated foot; hips drop clamp 0.35 m | measured |
| Spring arm | sphere r 0.2 stops 0.2 m plus margin 0.01 m short of a wall | measured |
| Tween stagger | 0.05 s per item, 0.2 s per tween | measured |
| Modifier cost | halved a 2 ms overlay with incremental global transforms | measured |

## Quality gates

Blocking: every track resolves; cycles loop and the reset pose covers
every animated path; speeds match the measured no-slide speeds; the tree
passes a scripted drive; a pose sheet was opened. Also: no deprecated
keys in import edits; no deprecated IK node in new code; IK results read
after all modifiers, never from the per-frame update.

## Common mistakes

- **Bone map with source names.** The importer renames bones (e.g.
  `mixamorig_Hips` becomes `mixamorig_Hips` with the prefix kept or
  stripped); the map matches nothing, every library track fails to
  resolve, and nothing is printed. Build the map from imported names;
  the audit flags a skeleton with no hips.
- **Expression transitions left in travel-only mode.** They never fire.
  Set auto-advance on every transition driven by an expression.
- **Two auto transitions true in one frame.** A jump that clears
  "on floor" went Ground to Fall, skipping JumpUp. Guard the expression
  or give the jump transition priority 0.
- **Unfiltered one-shot or additive layer with a partial clip.**
  Deterministic blending: unlisted bones go to reset, the character
  T-poses. Non-deterministic: they freeze. Filter the node.
- **No reset pose.** Imported files have none by default; blends and
  saved scenes then start from rest or zero. Import rest as reset, or
  author reset upstream.
- **Reading IK results in the per-frame update.** You get the animated
  pose. Read after all modifiers have run.
- **Root motion on the hips.** It wobbles; insert a real root bone.
  Velocity is root-motion displacement divided by delta.
- **Speed constants on retargeted bodies.** A taller body has a longer
  stride through motion scale; re-measure per body.
- **Tweens without a kill guard.** Two tweens on one property both write
  every frame. Keep a reference and kill it.
- **Method tracks in a skipped cutscene.** Deferred calls wait for a
  frame; a loop that never yields fires them all at the end. Use
  immediate calls, or yield frames.
- **Editing tree nodes at runtime.** They are shared by every instance of
  the scene; per-character values belong in parameters.
- **Ray-only spring arm.** The camera lands on the wall plane; give the
  arm a sphere shape.
- **Cameras keyed without a look target.** A cutscene camera whose
  rotation keys drift lost the hero for the last 5 s; check framing on
  the timeline sheet, not on the first and last key.
- **Library loaded on a body with its own clips.** Skip import on the
  second character's animation player so only the shared library plays.

## What this version drops (and why)

The Godot original's runnable layer is Godot-only and is intentionally
left out here: the `gd_anim` Python toolkit, GDScript AgentKit jobs
(`anim_tree`, `anim_ik`, `foot_placer`, `pose_persist`), `AnimationPlayer`
/ `AnimationTree` / `TwoBoneIK3D` / `SkeletonModifier3D` API calls, and
headless `godot` test runs. What remains is the part that transfers: the
no-slide speed discipline, the state-machine and layer rules, the IK
checklist, and the gates. If you later adopt a specific engine,
re-attach that engine's API to each check — the numbers don't change.
