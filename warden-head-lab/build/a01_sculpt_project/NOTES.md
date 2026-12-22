# a01 sculpted parts + projected paint
Build: `geom.py` (parts traced from the pictures, as boxes in uneven sizes, curved cheek plates, slanted nose guard) -> `build.py` (surfaces, 4096 atlas, projection, Blender export to model.glb). `bash go.sh` rebuilds and compares.
- 28 named nodes under `warden_head` (dome, ridge_noseguard, brow_band, cheek_plate_L/R, horn_L/R, beard, side_braid_L/R, ...).
- Every surface faces front, side, back, up or down, so each takes paint straight on from one picture (side picture mirrored for the right side); picture seams land on real edges. A depth test stops paint landing on hidden surfaces; a colour test stops steel/hair bleeding across small misalignments.
- Texels no picture sees (step tops, undersides, behind horns/cheeks; about 45% of the surface, much of it hidden) get generated paint in the picture's colours with pixel mottling and computed shade.
- Material is mostly emissive (.62) plus some live light (.42) because the pictures already contain light.
Works: front/side/back near-identical; three-quarter, high and low angles hold together.
Fails/limits: step tops are guessed; dome front corner is busy at three-quarter; back view horns sit ~.1 off the back picture (pictures disagree); painted shadows do not move with game lights; no rounded edges, only painted ones; no rig.
