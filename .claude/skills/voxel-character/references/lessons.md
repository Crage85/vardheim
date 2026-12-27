# Lessons from the Warden Knight

## Working with the user
- The older knight in the game is not a reference. The user judged it badly made. Work from the pictures.
- The user decides by looking. Show pictures or `view.html` side by side with the reference, with a short plain explanation and no praise.
- Making one part first (the head) and getting it approved before the body saved a lot of rework.

## Shape
- Proportions decide likeness. Outline first, from every view, before any detail.
- Side and back views get neglected. Check them every round, not at the end.
- Thin things (trim, straps, cape) vanish or flicker if less than one block apart. Give them a full block.
- A detail that is right in the picture can be too bright on the model. The belt buckle became the first thing the eye went to. Compare at the size the player sees.

## Paint
- Pasting crops from the pictures bakes in their light and shadow, stretches at the sides and has nothing for hidden areas. Fresh paint avoids all three.
- Keep colours within 0..255 before saving. Overflow makes bright specks.
- Never mix ready-made pieces with different paint brightness without matching them under the same light. The Warden's head needed its own light setting.

## Joints and moves
- Test with moves early. Problems that do not show when standing: gaps at elbows and knees, a hand through the shield, skirt panels through thighs, a cape through the legs.
- A shield has to swing out as the fist turns. The kit pushes it out far enough for the hand to stay behind it.
- When the body falls, lowest points must be recomputed from the whole body or it sinks into the floor. A dangling panel can hold the whole body up.
- Check every frame for a joint that flips in one step. Still pictures do not show it. `check.py` reports it.
- The recorded moves lead from the shoulders, and the user noticed: the body looked "hung from the shoulders". A second set built from the feet up is in `warden-body-lab/moves/` of the Vardheim repository. The user chose to keep the game's own moves for now. Do not switch without asking.

## Files
- Pictures inside the file are most of its size, and take far more graphics memory than their file size. Four 4096-pixel pictures use about 350 MB of it. Shrink first, then judge how it looks.
- The compact format (meshopt) needs a decoder in the loader. A file already in quantized form must be undone before meshopt or parts disappear. `pack.py` handles this.
- One joined mesh with joints draws in 3 to 5 steps. The first Warden, in 54 separate parts, needed 54.
- After any change to packaging, load the final file and count the parts. Pieces have gone missing without an error.
- Run large builds one at a time.
