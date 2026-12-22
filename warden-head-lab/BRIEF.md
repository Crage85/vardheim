# Warden head bake-off: shared brief
ROOT = /tmp/claude-0/s/076148211845/scratchpad   (python: ROOT/v/bin/python, has bpy(Blender), torch CPU, cv2, scipy, skimage, trimesh, numpy)
Goal: a 3D head that, rendered in three.js, looks like the reference pictures from front, side, back AND holds up from in-between angles. How it is built does not matter; "voxel" is only the look. Head + helmet + horns + beard only.

## References (kit/, 2200x2200, orthographic, aligned to one scale)
{front,side,back}_color.png (colour bled past the edge), _mask.png, _rgba.png, _labels.png (coarse, noisy: 1 steel 2 horn 3 hair 4 gold 5 skin 6 glow).
200 px per unit. Pixel(col i,row j) -> u = -5.5+(i+.5)/200, z = -0.5+(2200-j-.5)/200. Beard tip z=0, horn tip z=10.
Blender space (Z up, face looks toward -Y): front u=+X; side u=+Y (seen from +X, face at left); back u=-X.
glTF/three space: (x, z, -y): Y up, face toward +Z. One reference voxel is roughly 0.2 units.
Side picture is the character's left; mirror it for the right (the head is close to symmetric).
Known mismatches between pictures: a few px between front and side; back picture shows the beard below the hair because it hangs further forward.
Pictures contain baked shading (light from upper left, dark crevices). If you project them, avoid lighting them twice (e.g. mostly emissive/unlit, or de-shaded albedo).

## Deliver in work/<name>/ (write only there)
model.glb (single file, textures embedded, <=8 MB, <=150k triangles) OR scene.js: `export async function build(THREE,{base,renderer,scene})` returning Object3D or {object, update(camera)}; load side files relative to `base`; <=12 MB total, no network, no imports other than 'three' / 'three/addons/...'.
Plus your build script(s) and NOTES.md (<=15 lines: what was done, what works, what fails).
Check with: `ROOT/v/bin/python ROOT/kit/compare.py ROOT/work/<name>` -> sheet.png (row1 reference, row2 ours, row3 free angles), scores.json, shots/{q1,q2,q3,top,low}.png. Look at sheet.png and zoomed crops yourself; scores are only a hint, your eyes decide. Free angles matter as much as the three reference angles.
Do not edit kit/. Do not touch /home/user/vardheim or git. Do not copy another approach's output; stay true to your method so the comparison means something.

## Machine: 4 cores / 15 GB shared by 8 workers
Use at most 2 threads (OMP_NUM_THREADS=2, torch.set_num_threads(2), Cycles threads 2 fixed), <1.5 GB RAM, commands under ~1 min each where possible. Kill only your own processes.
Do several look -> compare -> fix rounds; stop when rounds stop giving visible gains.
