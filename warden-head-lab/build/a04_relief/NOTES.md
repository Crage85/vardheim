# a04_relief: raised relief (one depth map per picture, fused)
Build: `python depth.py` (depth maps + fusion), `python mesh.py` (surface, colour bake, model.glb). grid.py/big.py are viewing helpers.
- Depth per picture = hand-set depth per region (helmet facets, band, cheek plate, sockets, moustache, beard) + limits from the other views' outlines + shading cue (darker brick = recessed).
- Fusion: 0.04-unit volume, keeps only what front, back, side and mirrored side all allow; then facets are snapped to the grid lines visible in the pictures. Brow band and neck guard use one agreed corner profile.
- Cheek plate and nose guard steps are pulled onto a true slope after meshing.
- Colour: each face takes the picture that sees it; hidden faces reuse nearby picture paint, darkened by occlusion. Material 80% emissive + 24% lit, so it reacts only weakly to game lights.
Works: front/side/back very close; free angles hold together as one solid head; 8.4k triangles, 1 material.
Fails: beard is busier than the picture from 3/4; dome top is guessed and slightly streaky; ear/neck-guard corner is cluttered; a few slim corner studs were dropped because two pictures showed the same stud; front/side regions rely on hand-set numbers, so this would be repeated per body part.
