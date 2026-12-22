# a09_autofit: automatic fitting (inverse rendering, CPU torch)
Run: init.py -> fit.py 280 (about 7 min, 2 threads) -> blocks.py fit.npz -> mesh.py blocks.npz
1. init.py: rough hand-measured start shape (ellipses, plates, tubes) on a 0.05 grid, trimmed by the outlines.
2. fit.py: signed-distance + colour grid rendered from front/back/left/right; loss = outline + colour + depth steps allowed only
   on cube edges visible in the pictures + stay near start depth + symmetry + smoothness.
3. blocks.py: snaps each part to the cut planes the fit found (~0.19 unit blocks). Thin plates (band, cheek, guard, face) are weighted 70% start shape,
   30% fit; gold bands and eyes are start shape only, because the fit frayed them.
4. mesh.py: each face painted by the picture that looks straight at it; unseen faces get nearest same-material colour. 78% emissive / 22% lit.
Works: front/side/back read as the reference; chunky steps hold from in-between, top and low angles. Small file.
Fails: outlines lose a little to block snapping (gold tip, flare, beard front); cheek plate and eye corner are choppy at 3/4;
helmet top is invented; picture shading is baked in, so it barely reacts to game light; one mesh, no separate movable parts.
