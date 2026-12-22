# a02_sculpt_repaint: hand-traced parts, fresh paint
- parts.py: ~1,100 bevelled blocks and slanted plates placed by hand from gridded crops (dome, ridge, nasal, brow band, eye mask, cheek plates, neck guard, sockets, horns, face, moustache, braids, bands, back hair).
- build.py: drops hidden faces, packs one 2048 atlas, ray-casts ambient occlusion and paints steel/bone/hair/gold/skin (stains, chips, cracks, edge wear). Outputs base colour, roughness/metal/AO and emissive maps. No reference pixels are used; only average colours per material (colors.json, tuned with calib.py).
- Six named meshes (helmet, horns, gold, face, eyes, beard) sharing one PBR material, so parts can be moved or recoloured.
- Works: reacts to game light, consistent from every angle, light on triangles.
- Fails: reads cleaner and more toy-like than the picture; surface marks are similar, not the same; beard weave and back hair are approximations; contrast from the front is flatter.
- Rebuild: OMP_NUM_THREADS=2 ROOT/v/bin/python build.py 60 (~1 min).
