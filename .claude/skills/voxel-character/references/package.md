# The package

`pack.py` fills the character's folder:

| File | For |
|---|---|
| `<name>.glb`, `_far.glb`, `_farther.glb` | the game. Small files that need the meshopt decoder |
| `plain/` | the same three without it, for a loader that has no decoder |
| `HANDOFF.md`, `facts.json` | the game session: sizes, joints, moves, checks, how to try it |
| `view.html`, `preview.png` | the user. Double-click, no internet needed |
| `source/` | the next modeling session. `NOTES.md` here is copied into the hand-off |
| `work/` | scratch output, not committed |

Save finished packages in the Vardheim repository's `characters/` folder on a branch. Do not put them on `main`: that branch is the live public site. The repository is public, so tell the user before pushing their reference pictures. Push only when the user asks.

## Limits

| | Triangles close up | Paint memory |
|---|---|---|
| Player character | 65,000 | 48 MB |
| Boss, one at a time | 65,000 | 48 MB |
| Enemy in groups | 45,000 | 24 MB |

`pack.py` picks the largest paint picture that fits. For a sense of scale, a bulky armoured human with 0.3 blocks comes to about 13,000 triangles, and the Warden with 0.2 blocks to 60,000.

The far version has blocks twice as big and roughly a third of the triangles. The farther version has blocks four times as big and roughly a tenth. For groups these two matter more than the close one. To cut triangles: larger blocks on big plain pieces with `G(...,c=.3)`, less fur, and nothing sculpted where it is never seen.

For scale: the current knight has about 34,700 triangles, and the game's orc brute has 76,700, 33,000, 8,200 and 3,100 at its four distances, each drawn in one step. The limits here have not been measured in the game with a crowd. If the game session reports slowness, use its numbers.

## What is known about the game
Learned from the built game (v0.32). Its source project was not available, so the game session should confirm these.
- Three.js. Characters stand on y=0 and face +z, in metres.
- 21 bones: `body, hips, torso, head, armL, foreL, armR, foreR, thighL, shinL, thighR, shinR, weapon, extra, cape, stringT, stringB, cape1..cape4`. At rest none is turned, and limbs hang straight down. This kit exports the same way.
- An experiments yard shows models on plinths, with an entry type that takes plain .glb files. Its loader has no meshopt decoder.
- Current characters are built by the game's code, with distance levels and crowd drawing.
