# Lessons (each one was seen in a render or caught by check.py)
**Shape**
- Fur is big overlapping leaves, not spikes: width about 0.8 of visible length, a raised ridge, darker root, lighter tip. Few and large beats many and small.
- A leaf with its root on the surface floats. `shard` sinks the root; `check.py` lists any piece still loose with its position. Check the side without accessories too: a flower hid a loose ear tuft.
- Leaves that rise away from the skull look like lids from behind. Comb them along the surface (`shingle` does this).
- Tails: 6-gon rings, every second ring turned half a step, fattest at 60 %, last ring under half the widest, tip pulled off the line so it hooks.
- Leg fur: two or three chunky tufts. More reads as a comb.
- Toes need a flat top and a sloped nail face; a centre ridge makes pyramids.
- Petals are widest at a third and still wide at two thirds; one mid point gives a spiky star.

**Paint**
- Eyes: outline from curved chains that meet in sharp corners. A closed smooth curve rounds the corners off and the look turns cute and surprised. Leave a thick dark upper lid.
- Put soft violet, never grey, in the shadows: the ramp's dark end is a hue, not black.
- Lighten faces that point down on the muzzle, or the chin goes muddy.
- `chips()` splits a triangle into several painted cut planes. Keep it under .10 or it turns to noise.
- Lines and markings are drawn from distances in 3D, so they cross triangle edges cleanly. Sample tail centre lines densely (200 per segment) or bands get stair steps.
- Emblems on a mirrored part appear on both sides; that is the point. One-sided ones need `mirror=False`.

**Motion**
- Paws need their own ankle bone. It counter-rotates in stance so soles stay flat; `ground_lock` then sets hip height per frame (before: toes 0.06 under the floor).
- Chains lag joint by joint and tail by tail (`sway`), otherwise the fan moves as a board.

**Process**
- Compare against the sheet at the same scale after every round; memory flatters the model.
- `--fast` is for shaping only. Judge paint on the full build.
