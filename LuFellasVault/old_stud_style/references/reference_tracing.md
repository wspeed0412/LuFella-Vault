# Reference tracing (character sheets with FRONT / LEFT / BACK / RIGHT views)

Used for Gravemaw the Void Gorilla (`examples/make_gorilla.py`), Update 7.

1. Crop each view from the sheet into its own image (front.png, left.png, back.png, right.png).
2. Scale: pick one known height (ground line to the top of the head, in pixels) and set it to the target height
   (2.6 to 3.0 units). Gorilla: 312 px = 2.8 units, so about .009 units per pixel.
3. Trace row by row with PIL: for each pixel row, threshold the silhouette against the white background
   (sum of RGB < 640) and record the left and right edges. FRONT gives x widths, LEFT gives z depths.
   Front x = (px - centre_px) * scale. Side z = (centre_px - px) * scale.
4. Turn the traced rows into loft sections: one section per feature (deltoid, biceps, elbow, forearm, wrist), with the half-width
   from FRONT and the half-depth from LEFT at the same height. Joints (bones) go at the narrow rows (elbow, wrist, knee, ankle).
5. Use yloft (horizontal sections) for the torso so a hunched back does not tilt the sections.
6. Every few changes, render yaw 0 / 90 / 180 / -90 and paste them under the reference row (one comparison image),
   then fix the piece that differs most, one piece at a time.

## Lessons from the gorilla
- Painted patches (purple flames, white flicks) must face the camera of the view where the sheet shows them.
  A patch lying on top of the shoulder is edge-on from the front and nearly invisible; add a second patch on the
  front-outer side of the shoulder.
- Limbs must not overlap other limbs or the torso where they are not joined. The forearms overlapped the thighs and
  torso, so capsule weights mixed arm and leg bones (stretch 5.9, joint change .294). After moving the forearms out by .08
  and slimming the thighs, the worst joint was Chest .129.
- Knuckle walkers rest their fists on the ground: lift Hips a little in Move and Roar or no_ground_sink fails.
- Slimming a body piece can leave the patches on it floating: run the debug build (assert replaced by print) after every
  shape change.
- A patch whose base is placed at the section radius can end up buried: the shards lie along the surface, so put the base
  ON or slightly outside the traced outline (knee spots and forearm flicks were invisible until moved out by .07).
- Hide parts that only belong to an action (open-mouth interior, fangs) behind the rest-pose surface, so the rest pose
  matches the sheet (closed frown) and the Roar still shows them.
- Colours: take the ramp tip from the sheet's mid-tone, not a near-white highlight, or patches read pale and lavender.
