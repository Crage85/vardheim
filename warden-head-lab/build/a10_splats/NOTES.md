# #10 Gaussian splats
Build: `mkdir -p tmp; build_surface.py -> build_splats.py -> refine.py 4` (run from this folder). Runtime files: scene.js + splats.bin only.
- build_surface: estimates a closed surface from the pictures (hand-traced part profiles, carved by the front/side outlines).
- build_splats: 197k flat Gaussian splats on that surface, coloured by the picture that faces them; unseen areas filled from the same material. Cheek plates and goggle sides use smooth, tilted splats.
- refine: 4 rounds of render in three.js -> compare -> push the colour error back into the splats (colours only; positions/sizes are fixed).
- scene.js: own renderer (instanced quads, Gaussian falloff, 16-bit counting sort per view). Caller must run update(camera) every frame.
Works: front/side/back very close; no see-through; edges stay crisp; 2.4 MB; about 2.5 ms sort, 94k splats drawn per view, about 180 ms/frame at 600px in software rendering.
Fails: light is baked in, so it ignores game lights and casts no shadow; horn undersides and beard get choppy between angles;
side view eye socket is hazier than the picture; helmet top and inner horns are guessed; splats are slightly soft in extreme close-up;
semi-transparent drawing without depth write means other transparent effects can sort wrongly against it; no skinning.
