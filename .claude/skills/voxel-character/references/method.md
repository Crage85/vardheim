# Method: from pictures to a finished model

## 1. Measure the pictures

Open every picture at full size, then crop and enlarge parts of it. Do not sculpt from the shrunken version you see first.

For each view find four things and put them in `VIEWS`: the file, the x pixel of the body's middle, the y pixel of the ground under the feet, and pixels per unit. Choose units so the character is about 30 tall, which makes one 0.2 block about 1/150 of the height, the Warden's block size. Views in one sheet often have slightly different ground lines and scales: measure each one.

Pictures with perspective will never line up exactly, because the kit compares with a flat view. Use the ground under the middle of the body, not the nearest toe, and expect near parts to look up to 10% too big.

If the pictures show clear square blocks, measure one and call `blocks(size)` before the first piece. The default is 0.2.

Then write a table in units, from the front and side views: heights of ankle, knee, crotch, waist, shoulder, chin and top; half-widths and front/back depths at each; limb thickness; how far the arms lean out. These numbers become the joints and the outlines. A body that is wrong here cannot be rescued with detail.

Axes while sculpting: **x = the character's own LEFT, y = BACK, z = UP**, ground at z=0. In a front view the character's left is on the right of the picture. The face looks toward -y.

## 2. Joints

`joint(name, parent, position, rotation)` places each joint where it is in the picture. Inside a limb's own space the limb always hangs straight down (-z), so sculpt a leaning arm as if it were vertical and let the rotation lean it. `below('armR', 4.6)` gives the point 4.6 down that limb, for the next joint. For bent arms and angled weapons do not guess degrees: read the start and end point from the front and side pictures and use `aim(start, end, front)`.

**The moves throw away the picture turns of the game's joints.** A hunch, bent back or tilted shoulder plate made by turning `torso` or `arm` disappears as soon as the character moves. Sculpt it into the piece itself.

Use these names for anything human-shaped, because the game's moves are keyed to them:
`hips, torso, head, armL/R, foreL/R, thighL/R, shinL/R` and `weapon` (on `foreR`, blade along its own +z).
Optional, driven automatically when present: `footL/R`, `padL/R` (shoulder armour), `skirtF/B/L/R`, `beard`, `cape, cape1..cape4`, `shield` (on `foreL`, facing its own -y).

| Optional joint | Hangs on | Put its pivot |
|---|---|---|
| `footL/R` | `shinL/R` | ankle |
| `padL/R` | `torso` | same point and turn as the arm |
| `skirtF/B/L/R` | `hips` | waist, or right at that side's edge for a stiff apron |
| `beard` | `head` | under the chin |
| `cape` | `torso` | between the shoulders, behind the back. `cape1` hangs on `cape`, `cape2` on `cape1`, evenly down |
| `shield` | `foreL` | centre of the shield |

Decide what is a separate joint by asking "what would tear or poke through if this moved?" Hanging cloth, shoulder plates, long beards and tails need their own.

## 3. Sculpt big to small

A piece is `g=G('torso','torso',(x0,x1),(y0,y1),(z0,z1))`, a box of blocks measured from its joint. Fill it with conditions on `g.x, g.y, g.z`:

- `sec(x,y,halfwidth,front,back,p)` is a rounded-box outline, below 0 inside. `p` 2 is an oval, 4 is boxy. Widths may change with height through `I(z,[heights],[widths])`. This is the main tool.
- `g.put(condition,'material',tint)` fills. Later puts cover earlier ones, so go skin, cloth, armour, trim, straps.
- A layer is the same outline a little further out: `(s<.25)&(z>2)`. Keep layers at least one block (0.2) apart or they vanish into each other.
- `ball(x,y,z,a,b,c)` is an ellipsoid, below 1 inside. `g.bar(p,q,r,mat)` is a square rod between two points. `g.cut(condition)` removes.
- `g.fur(field,'fur',amp,length)` makes hanging tufts with an uneven edge, for fur, hair and beards. `g.noise(kx,ky,kz)` and `g.strand(length)` give randomness for ragged hems and tone.
- `g.scatter('steel','rust',.2,(5,5,3))` turns a share of one material into another in patches: rust, rivets, moss, spots.
- `mirror('armR','armL','armL')` copies the right side to the left. Then change what differs in the pictures.

Order of work: all outlines in one or two plain materials, until `overlay` agrees from every view. Then armour plates and garments. Then edges, straps, buckles, rivets. Then face. Then paint and drawings.

What makes it read as the picture and not as a toy: bright raised trim along plate edges, overlapping plates that each cast a shadow, uneven hems, straps that wrap the whole way round, tone that changes from tuft to tuft, and a face with real depth (brow over eyes, nose in front, cheeks, sunken sockets).

**Heads.** The head gets looked at most. Give it smaller blocks with `G(...,c=.1)`, its own enlarged pictures, and its own rounds of comparison. Eyes, brow, nose and mouth position matter more than any other detail.

Limb ends must overlap inside the next piece by about the limb's half-width, or gaps open when joints bend.

## 4. Paint: "fresh paint" is the standard

The user compared pasting picture crops onto the model, a mix, and painting from scratch, and chose painting from scratch everywhere. The kit does this from each material's `kind`: metal gets brushed streaks and bright worn edges, mail gets rings, fur gets strands, leather gets grain, wood gets planks, crystal glows. It also darkens corners and brightens exposed edges.

So your part is picking the right base colours. Sample the picture in mid-tone areas, not in highlights or shadows. The kit shows a base colour almost unchanged. If the pictures are dark screenshots from the game, go about halfway lighter, because the game's light will darken the model again. Define them: `material('rust',(120,78,52),'metal')`. A fourth value from 0 to 1 makes it glow in the dark. Use up to 1 for large areas such as a blade, but .3 to .4 for small marks, which blur when they glow strongly. Use `tint` for variation within a material.

For drawings such as runes, war paint or a shield emblem, define `decal(piece,p,mat,ax,sg,col,glow)` in `character.py`. It is called for each group of painted faces: `p` holds texel positions on the piece, `mat` material names, `ax` and `sg` the facing direction; change `col` (0..255) and `glow` (0..1) in place. A group may contain none of your material, so test `.any()` first. The Warden shows both a drawn rune and an emblem traced from its picture.

## 5. Settings in character.py

| Name | Meaning |
|---|---|
| `NAME`, `TITLE` | file name and display name |
| `METRES` | size of one unit in the game (Warden .0588, giving 1.87 m with horns) |
| `VIEWS`, `FACES`, `HERO`, `TALL` | for the comparison pictures. `FACES` is the way the side view looks, 'left' or 'right' |
| `WIDE` | width of the comparison frame in units, when a weapon or wings run out of it |
| `BUDGET` | triangle limit. 45000 or less also sets the smaller paint limit for group enemies |
| `SEPARATE` | joints whose pieces become their own mesh, to hide or swap: `dict(weapon=['weapon'])` |
| `GRIP` | elbow to grip, only if the weapon sits wrong in the hand |
| `MOVES='own'` | no recorded moves, for bodies that do not move like a human |
| `clips()` | moves of your own. On a human body, each one replaces the recorded move of the same name |
| `LONG` | body length in units, for four-legged shapes, so film pictures fit |
| `ADD` | brings in a finished .glb piece made elsewhere |
