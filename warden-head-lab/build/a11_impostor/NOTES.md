# a11_impostor: flat pictures that swap with the viewing angle
- One camera-facing quad (2 triangles). The shader picks the 2-3 pictures nearest the viewing angle (front, left, back, mirrored left) and shifts/blends their pixels using a rough depth card per picture.
- Depth cards are hand-written layer tables (dome, cheeks, nose strip, beard, braids, hair, horns), not a reconstruction. side_under.webp is a second side layer with the horn removed, so the dome behind it can be seen.
- Closer to "2.5D" than to a pure card swap: the depth cards do real work at in-between angles.
Works: straight-on views are the pictures themselves. 20-70 deg turns hold up; no large jumps in 12 sampled angles.
Fails: from ~55 deg above, warped and smeared (no top picture). Neck gap behind the cheek plate is muddled from the rear quarter. Nose strip tip and horn edges ragged up close. Eye glow slightly doubled around 45-60 deg.
Lighting is baked in: ignores game lights, casts no useful shadow, cannot bend or animate (whole head can move/rotate). Uneven scaling untested.
Shader is heavy per pixel (4 rays, up to 170 steps each). Real GPU speed NOT measured; only run on a software renderer.
Files: build.py makes the images; turn.cjs renders a turntable; turntable_check.png is the result, incl. small sizes.
Scores (front/side/back): outline 1.0/.9994/1.0, colour diff 1.40/1.20/1.41. High partly by construction: these angles replay the source pictures.
