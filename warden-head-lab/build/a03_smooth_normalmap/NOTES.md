# a03 smooth shape + fake depth
Done: smooth lofts/plates/tubes (geom.py, no steps in geometry), hidden faces culled, one UV atlas. build.py samples front/side/back pictures per texel
(best-facing visible view, colour-class check, side mirrored), removes ~75% of large-scale shading, and derives normal/AO/roughness from fine brightness changes.
Eyes emissive. calib.py matched brightness per material (gains.json; its last update came before the final build). run.sh rebuilds in ~2 min.
Result: 9,237 tris, 1 mesh, 1 material, 3.8 MB (3072 colour+normal, 1536 ORM+emissive).
Works: very light; relief reads well at front/side/back and most in-between angles; reacts to game light.
Fails: outlines are smooth curves, not stepped (worst on horns, dome, beard ends). Block pattern is flat at grazing angles and curves/warps
on the dome and beard. Beard is one smooth mass, so braids lack real depth. Two pictures' patterns meet at ~45 deg without lining up.
Helmet top and hidden areas are filled from neighbours (soft smears near the crest). Some baked crevice shadow remains (dark hair spots).
