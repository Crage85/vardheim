# Warden Knight body

The finished character is `models/warden_knight.glb`: head, body, named joints and two sets of 8 moves (idle, walk, run, jump, attack, attack2, hit, death) in one file. 60,040 triangles, 7.4 MB. Units: 1 unit is about 0.0588 m in the game.

## Joints
Game joints: body, hips, torso, head, armL/R, foreL/R, thighL/R, shinL/R, weapon, cape, cape1 to cape4.
Added joints, which the game does not have yet: beard, padL/R, skirtF/B/L/R, footL/R, shield. Their motion is computed in `kit/anim.py`.

## The two sets of moves
- `grounded_idle`, `grounded_walk` and so on: new moves from `kit/motion.py`. Feet are placed first and stay fixed to the floor while they carry weight, the hips move over them, and the legs are solved to fit. The chest, arms, cape, skirt and beard react to that.
- `idle`, `walk` and so on: the game's own moves, fitted to this body by `kit/anim.py`.

For the feet to stay put, the floor must pass at the speed the clip was made for: 13.97 units a second for `grounded_walk` and 47.37 for `grounded_run`. To move at another speed, play the clip faster or slower by the same ratio. `grounded_jump` contains its own height (about 6.5 units), so the game must not add a second lift. The swings step forward and back in place.

`motion.py` prints foot slide, depth below the floor and sword height for every move. `snap.py` lists the largest turn of any joint in one frame. `film.py` renders film strips.

## The three versions of each part
- A, picture paint: sculpted blocks, painted from the character sheet.
- B, raised relief: the same, with blocks pushed in and out by the picture's light and dark.
- C, fresh paint: the same blocks, painted from scratch with softened edges.

The best version of each part is set by `PICK` in `kit/final.py`.

## Rebuilding
The kit expects to sit in a folder called `body`, next to the head's `work/b1_beard/model.glb`, with the pictures in `body/ref` (`sheet.jpg`, `hero.jpg`), outputs in `body/out`, and Three.js under `kit/node_modules` beside it.
1. `node record.cjs` steps the built game's own character code with this body's joints and writes `out/moves.json`.
2. `python anim.py` fits those moves to every joint. `python motion.py` writes the new set to `out/anims_new.json`.
3. `python build.py A`, then `B`, then `C`. Run them one at a time, because each needs several GB of memory.
4. `python export.py A` (and B, C), then `python pack.py`, then `python thumbs.py`.

`page/` is the source of the review page. Its model files (`base.json`, `parts/*.json`) are left out for size. `pack.py` writes them again. Its `vendor/` folder is the same as the one in `warden-head-lab/page`.
