# a08_carve: carve from outlines
Build: `carve.py` (pictures -> 0.05-unit voxel volume, vox.npz) then `mesh.py` (volume -> model.glb). `run.sh` does both and scores.
- Each part is carved on its own from its front and side outline: dome, crest, nose guard, brow band, cheek plates, visor, neck guard, skin core, horns, sockets, jaw beard, plait, side braids, moustache, back hair.
- Cross-sections are rounded ovals stepped in ~0.2 blocks. Horn thickness is inflated from the front outline. Eye sockets, mouth and dark beard crevices are cut in.
- Paint: faces a picture can see use that picture directly (front, side mirrored, back). Hidden faces and tops use shaded material tiles. 74% self-lit, 30% game-lit.
Works: front, side and back are close to the pictures; solid from every angle; one mesh, one material, one texture.
Fails: cheek/temple area is busy and broken-up at 45 degrees; far-side eye slot looks ragged; crest hardly stands out on top;
thin strips of the wrong colour on some inner edges; corner studs show as two plates; relief is carved from tone, so it is approximate.
Part shapes use hand-read coordinates, so a new picture needs new numbers.
