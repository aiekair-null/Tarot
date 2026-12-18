# Veyra, redrawn (for the new animation)

Red hair, black beanie, 1920s pinstripes. Every figure is cut from the original green-screen sheets in
`sheets/` as a transparent PNG, trimmed to its outline. `manifest.json` lists every file with its size.

## Outfits (full body, 10 poses each)

| Folder | Outfit | Poses |
|---|---|---|
| `suit_tie/` | black pinstripe suit, black shirt, white tie, suspenders | stand, walk, back, sit_chair, sit_armchair_smoke, point, shrug, surprised, hand_chest, gesture |
| `pinstripe/` | navy double-breasted pinstripe suit, open collar | stand, walk, back, sit_armchair_pen, sit_chair, point, cheer, shrug, hand_chest, gesture |
| `coat/` | long pinstripe overcoat over a tweed vest | stand, walk, back, sit_crate_talk, sit_crate_think, point, argue, shrug, hand_chest, exasperated |
| `vest/` | tweed vest, rolled white sleeves, suspenders | hands_hips, walk, back, sit_crate_talk, sit_crate, point, shrug, surprised, hand_chest, gesture |

## Faces (`faces/`, six expressions per outfit)

`<outfit>_<expression>.png`, expressions: neutral, smirk, angry, surprised, skeptical, stern.
Example: `faces/coat_smirk.png`.

## Extra

`extra/poses_32/01..32.png`: the 32-pose sheet (more in-between poses: leaning, smoking, waving),
numbered left to right, top to bottom. `sheets/lineup_16.jpg` is kept as a sheet only (its poses are
the same as the outfit folders).

## Adding more sheets

    python3 tools/cut_sprites.py SHEET.jpg assets/veyra2/<folder> name1 name2 ...

It keys out the green, takes the green spill off the edges, and cuts one PNG per figure in reading order.
