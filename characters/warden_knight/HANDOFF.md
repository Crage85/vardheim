# Warden Knight: hand-off to the game session

A finished character to add to the game **beside** what is there now. Do not replace or delete the current character unless the user asks. Do not remodel here: if the shape, paint or moves need changing, tell the user, and a modeling session will send a new package.

Look at `view.html` first (double-click), so you know what it should look like.

## Files

| File | Size | Triangles | Draw steps | Graphics memory |
|---|---|---|---|---|
| `warden_knight.glb` | 2.12 MB | 60,040 | 5 | 29.9 MB |
| `warden_knight_far.glb` | 0.74 MB | 19,396 | 5 | 7.5 MB |
| `warden_knight_farther.glb` | 0.34 MB | 8,748 | 5 | 1.9 MB |
| `plain/warden_knight.glb` | 4.92 MB | 60,040 | 5 | 29.9 MB |
| `plain/warden_knight_far.glb` | 1.56 MB | 19,396 | 5 | 7.5 MB |
| `plain/warden_knight_farther.glb` | 0.73 MB | 8,748 | 5 | 1.9 MB |

- The files in this folder need `loader.setMeshoptDecoder(MeshoptDecoder)`. The ones in `plain/` load without it.
- `facts.json` has the numbers below in a form code can read.
- `source/` and `work/` do not belong in the game.

## Facts

- 1.87 m tall as it stands. Origin between the feet, floor at y=0, facing +z. Use it at scale 1.
- Meshes: `mesh_body_1`, `mesh_body_2`, `mesh_body_3`, `mesh_shield`, `mesh_weapon`. All share one skeleton. Hide or swap `mesh_weapon` or `mesh_shield`, where present, without touching the body.
- At rest no joint is turned and limbs hang straight down, the same as the game's own bones.
- Joints the game already has: `hips`, `torso`, `head`, `armR`, `foreR`, `thighR`, `shinR`, `armL`, `foreL`, `thighL`, `shinL`, `cape`, `cape1`, `cape2`, `cape3`, `cape4`, `weapon`.
- Joints the game does not have: `beard` (on `head`), `skirtF` (on `hips`), `skirtB` (on `hips`), `skirtL` (on `hips`), `skirtR` (on `hips`), `padR` (on `torso`), `footR` (on `shinR`), `padL` (on `torso`), `footL` (on `shinL`), `shield` (on `foreL`).
- Moves inside the file: `idle` 3.40 s, `walk` 1.05 s, `run` 0.71 s, `jump` 0.97 s, `attack` 0.77 s, `attack2` 0.77 s, `hit` 0.57 s, `death` 1.77 s.

## Add it in this order, checking with the user after each

1. **Standing still.** Put `plain/warden_knight.glb` in the game's experiments yard, if this copy has one, or anywhere it can be seen next to the current character. Check height, facing, feet on the floor, and colour under the game's day and night light. If it looks too bright or dark, change `emissiveIntensity` on its materials, not the pictures.
2. **Moving.** Play the moves in the file with an `AnimationMixer`, chosen by the game's own state, with about 0.15 s of blending. Set walk and run playback speed from actual ground speed so feet do not slide. Clone with `SkeletonUtils.clone`, not `.clone()`. Set `frustumCulled=false` or give each mesh a generous bounding sphere.
3. **As a choice for the player,** or as an enemy type, behind a setting that is off at first. Use the far file beyond roughly 12 m and the farther file beyond roughly 30 m, or plug them into the game's own distance levels, and compare frame rate with the current character, alone and in a group.
4. **Only if the game must steer the body itself** (aiming, looking around, reacting to hits): copy each shared bone's rotation from the game's bones by name, add the hips' movement, and scale it by leg length. Joints the game does not have must be driven too. The rules are short and are in `humanoid()` in the modeling kit's `kit/moves.py`: shoulder pads take 55% of the arm's turn, skirt panels follow the thighs, feet level themselves, the beard cancels the head's nod.

## Check before calling it done

- Weapon trail, hit timing and any glow attached to the weapon still line up with the blade.
- Anything the game hangs on its characters (gear, rings, lights, name tags) sits right on this body.
- Shadows, the fall and getting up again, and a second copy on screen at once.
- The current character still works exactly as before.

## Results of the packaging checks

- Passed. Size: 1.87 m tall including horns and the like
- Passed. Feet on the ground: lowest point standing is 0.3 cm
- Passed. Joints: 28 joints
- Passed. The game's joint names: all present
- Passed. Detail: 60,040 triangles (limit 65,000), 5 draw steps
- Passed. Paint memory: 30 MB on the graphics card (limit 48)
- Passed. Download: 2.1 MB
- Passed. Move idle: deepest point 0.0 cm
- Passed. Move walk: deepest point -0.1 cm
- Passed. Move run: deepest point -0.6 cm
- Passed. Move jump: deepest point -0.0 cm
- Passed. Move attack: deepest point 0.0 cm
- Passed. Move attack2: deepest point 0.0 cm
- Passed. Move hit: deepest point -0.0 cm
- Passed. Move death: deepest point -0.0 cm

## Notes for this character

- This is the version the user approved: fresh paint everywhere, with the game's own moves.
- The moves were recorded from the built game (v0.32) and fitted to this body. They have the look the game has now, where the body seems led by the shoulders. The user noticed this and chose to leave it for now. A second set, built from the feet up, is saved in `warden-body-lab/moves/anims_new.json` and is not in these files.
- The current knight in the game has about 34,700 triangles and draws in one step. This one has about 60,000 and draws in five, so compare frame rate.
- Horn tips are the highest point. The helmet dome is lower, so line up name tags with the horns.
- The recorded swings turn the sword arm very fast at one point (about 137 degrees in one frame). That is how the game's own move is.
- The sword's blade, the rune on the outer side of each forearm and the eyes glow by themselves. The blade has no light source attached.
- The head was made first, as its own file (`source/head.glb`), and is joined in by the build. To change the head, start from `warden-head-lab/`.
- The scabbard is part of the body, on the left skirt panel.
