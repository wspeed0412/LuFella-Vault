# Animal Reference Vault

Reference library for building animal pets. 12 animals, one folder each:
`01_Lion 02_Tiger 03_Wolf 04_Red_Fox 05_Brown_Bear 06_Elephant 07_Deer 08_Horse 09_Bald_Eagle 10_Gorilla 11_Giraffe 12_Rabbit`

## Status: links, not photos
The folders ship with `SOURCE_LINK.txt` (a Wikimedia Commons category) and `ADD_IMAGES_HERE.txt`. **No photographs are included yet.**
Check what is actually there: `python studio_tools/ref_vault.py list` (image count per animal) or `find wolf` / `show 03_Wolf`.

## How the agent uses it
1. Building an animal that has a folder here: run `ref_vault.py show <folder>` and OPEN every listed image with `view` before modelling.
   Look for: full body front / side / rear / 3-4, face front + side, eyes, ears, muzzle/beak, feet, tail, fur/feather/scale pattern, markings.
2. The photo is anatomy and colour reference. The house style (chunky body, big head, studs, facets, shards, `style/STYLE.md`) is still applied on top.
   If the user supplied their own creature sheet, that sheet wins for identity; this vault only fills anatomy questions the sheet does not answer.
3. Folder empty? Say "no reference photos for this animal in the vault", ask the user to add some, and mark every proportion you take from memory as **inferred**.
   Only if the sandbox has network access AND the user agrees may you fetch a few photos from the folder's Commons link; keep each file's licence/attribution
   next to it (a `CREDITS.txt` in that folder). Check licence before any reuse. Never claim a photo was viewed if it was not opened.
4. Measure, don't eyeball: for photos with a clean side/front view, `animal_parts_kit/trace_reference.py` works on them too (plain background needed;
   real photos with busy backgrounds usually do not segment well, so say so if it fails).

## Adding photos (for the user)
Save images into the animal's folder (any file name; .jpg .jpeg .png .webp). Prefer clear real photographs, several angles, good light, one animal per photo.
To add a new animal, make a folder `13_Name` with a `SOURCE_LINK.txt` in the same style; the tools pick it up automatically.
