# {{TITLE}}: hand-off to the game session

A finished character to add to the game **beside** what is there now. Do not replace or delete the current character unless the user asks. Do not remodel here: if the shape, paint or moves need changing, tell the user, and a modeling session will send a new package.

Look at `view.html` first (double-click), so you know what it should look like.

## Files

| File | Size | Triangles | Draw steps | Graphics memory |
|---|---|---|---|---|
{{TABLE}}

- The files in this folder need `loader.setMeshoptDecoder(MeshoptDecoder)`. The ones in `plain/` load without it.
- `facts.json` has the numbers below in a form code can read.
- `source/` and `work/` do not belong in the game.

## Facts

- {{HEIGHT}} m tall as it stands. Origin between the feet, floor at y=0, facing +z. Use it at scale 1.
- Meshes: {{MESHES}}. All share one skeleton. Hide or swap `mesh_weapon` or `mesh_shield`, where present, without touching the body.
- At rest no joint is turned and limbs hang straight down, the same as the game's own bones.
- Joints the game already has: {{KNOWN}}.
- Joints the game does not have: {{NEW}}.
- Moves inside the file: {{MOVES}}.

## Add it in this order, checking with the user after each

1. **Standing still.** Put `plain/{{NAME}}.glb` in the game's experiments yard, if this copy has one, or anywhere it can be seen next to the current character. Check height, facing, feet on the floor, and colour under the game's day and night light. If it looks too bright or dark, change `emissiveIntensity` on its materials, not the pictures.
2. **Moving.** Play the moves in the file with an `AnimationMixer`, chosen by the game's own state, with about 0.15 s of blending. Set walk and run playback speed from actual ground speed so feet do not slide. Clone with `SkeletonUtils.clone`, not `.clone()`. Set `frustumCulled=false` or give each mesh a generous bounding sphere.
3. **As a choice for the player,** or as an enemy type, behind a setting that is off at first. Use the far file beyond roughly 12 m and the farther file beyond roughly 30 m, or plug them into the game's own distance levels, and compare frame rate with the current character, alone and in a group.
4. **Only if the game must steer the body itself** (aiming, looking around, reacting to hits): copy each shared bone's rotation from the game's bones by name, add the hips' movement, and scale it by leg length. Joints the game does not have must be driven too. The rules are short and are in `humanoid()` in the modeling kit's `kit/moves.py`: shoulder pads take 55% of the arm's turn, skirt panels follow the thighs, feet level themselves, the beard cancels the head's nod.

## Check before calling it done

- Weapon trail, hit timing and any glow attached to the weapon still line up with the blade.
- Anything the game hangs on its characters (gear, rings, lights, name tags) sits right on this body.
- Shadows, the fall and getting up again, and a second copy on screen at once.
- The current character still works exactly as before.

## Results of the packaging checks

{{CHECKS}}

## Notes for this character

{{NOTES}}
