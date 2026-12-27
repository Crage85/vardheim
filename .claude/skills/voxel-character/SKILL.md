---
name: voxel-character
description: Builds game-ready 3D characters and enemies for Vardheim from reference pictures, in the blocky "painted voxel" look of the Warden Knight, with joints and moves. Use when asked to model, sculpt, fix or restyle a character, enemy, creature, boss, weapon or armour piece for the game, to turn a picture into a 3D model, to give a model moves, or to package one for the game session.
---

# Voxel character

You sculpt a character in code out of small blocks by reading its pictures, and the kit paints it, joints it, moves it and packs it. No outside modeling service is used. "Voxel" is only the look: small square blocks everywhere, but real shapes, folds, straps and layers underneath.

**The boundary.** A modeling session makes a package folder and stops there. It never edits the game's own files. A separate game session picks the package up through its `HANDOFF.md`.

## First time on a computer

`KIT` below means the `kit` folder next to this file.

1. `python -m pip install -r KIT/requirements.txt`
2. `npm install` inside `KIT`
3. `python KIT/doctor.py`, then open the picture it names. It needs Python 3.10+, Node 20+ and Chrome or Edge.

## Steps

1. **Pictures.** Ask for front, side and back on a plain background, standing upright, arms a little away from the body. Best is one set without weapon, shield or cape, plus separate pictures of those, plus a large picture of the head. If views are missing, say which surfaces you will be guessing.
2. **Agree the basics** when the user has not said: finished height, hero or group enemy (sets the triangle limit), what it carries, and whether it moves like a human.
3. **Start.** `python KIT/new.py <characters folder>/<name>` and put the pictures in `source/ref/`.
4. **Measure, then sculpt.** Read [references/method.md](references/method.md) before editing `source/character.py`. The example there is a complete working humanoid.
5. **Build, look, fix.** Repeat until the pictures match:
   - `python KIT/build.py <folder> --draft` takes a few seconds
   - `python KIT/look.py <folder> overlay` checks outline and proportions first
   - `python KIT/look.py <folder> compare` checks parts and colour
   - `python KIT/look.py <folder> close head 8` checks details
   Open each picture and write down the three biggest differences before changing anything. Judge colour only after a build without `--draft`, which smears small marks. Expect 6 to 15 rounds for the body and as many again for a head seen up close.
6. **Moves.** A human-shaped body gets the game's eight moves automatically. Anything else needs its own: [references/moves.md](references/moves.md). Check with `look.py <folder> film walk -90`, and `film attack 30`, `film death -90`.
7. **Check the distant versions:** `python KIT/build.py <folder> --far 4`, then `look.py <folder> turn --far 4`. Thin parts get thicker there. Then **show the user** the comparison and `turn` picture before packing. Name what still differs from the pictures.
8. **Pack.** Put anything the game session must know in `source/NOTES.md`, then `python KIT/pack.py <folder>`. Resolve every `CHECK` line or explain it. Open `view.html` and try it.

## Read before you start

- [references/method.md](references/method.md): measuring, joints, sculpting, paint, settings
- [references/lessons.md](references/lessons.md): what went wrong on the Warden and how to avoid it
- [references/moves.md](references/moves.md): how the moves fit, optional joints, moves for other bodies
- [references/package.md](references/package.md): package contents, limits, what is known about the game

The finished Warden (`characters/warden_knight/source/character.py` in the Vardheim repository) is the fullest worked example. Use it for technique. Do not copy its shapes onto other characters.
