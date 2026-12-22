# Kaiju cookbook (Update 3) - proven techniques, one line each
Source runs: christmas_kaiju_v2 (remake + eye revision), gingerbread_kaiju (new theme). Full detail: references/kaiju_workflow_full.txt.

## Geometry
- Body = lofts unioned with manifold3d (as_original keeps part ids); assert ONE component.
- Every add-on goes through add(): `(M(s) ^ whole).volume() > 1e-7` or it floats. Order matters: stems/bases before what sits on them.
- `loft()` running mostly along X: half_w -> vertical-ish, half_h -> DEPTH. Never build face details that way; use eye_plate (+Z facing).
- Decorations sit just outside the surface they decorate (centre = outer face + ~0.015 along the normal).
- Multicolour hard-edged piece: manifold solid for the check + `render=(V,F,cols)` mesh with duplicated verts per colour (peppermint()).
- Long pieces along the body (scarf bands, light wire, bulbs): `follow=True` = each vertex copies its nearest body vertex weights.
- Spiral things around a tube: tail_at(f) frame (point, u, v, half sizes) at .98 of the surface radius.
- Candy-cane horns: path points + per-span lofts, each pushed 6 % past the next point (overlap), colours alternating.
- Height budget ~2.95 for kaiju: hats sit up and back, horn tips <= ~2.83.

## Eyes (approved)
- socket (studs, 1.22-1.28x) -> iris (flat, rim/back/bright centre, dome .022) -> slit pupil across the axis (flat) -> white highlight
  spike with its base inside the iris. Angry slant: inner corner low. Contrast brows above.

## Animation
- One weight row per welded position (np.unique round 4) + 4 smoothing passes: seams cannot open.
- Move: Paw r = 20 sin a - 24 max(0,cos a) - 8 max(0,cos a)^2 keeps soles level; Hips bob .06+.03 cos(4 pi t) (never below rest).
- Roar/Idle: only upward hip translation. Result: lowest point -0.021 over 23 poses (original template -0.029).

## Materials / colour
- glbio "glow" adds white emissive: coloured lights use "flat".
- Variants: remap luma (p2..p98, optional lift) onto a ramp; keep metal <= .2 (no env map -> metal looks brown).
- Renders: studs roughness >= .85, metalness 0; flat parts unlit (MeshBasicMaterial) so eyes glow.

## Process
- Judge new designs with a clean render (studs, small parts visible), iterate with quick sheets.
- qa_all.py is the single final gate; quote its line.

## Update 4 (research-backed, measured)
- Capsule weighting: weight body verts by distance to bone SEGMENTS (seg_dist), not joints. Neck worst edge change 0.257 -> 0.197.
- Debug a joint: rotate one bone 40 deg, list the edges with the largest length change and print both vertices' bone weights;
  a far bone with high weight = weighting bug; similar weights but long edge = topology.
- More weight smoothing (8/16 passes) and extra neck loops alone did not reduce neck stretch: fix the weighting first.
- Overlapping action: tail(t,a,k) yaw = a*(.55+.2*i)*S(t,k,-.9*i) (tip lags and swings wider); head/jaw phase-delayed behind the
  chest in Idle (-1.1, -.8 rad) and behind the body bob in Move (-.8); Roar settle = 6*bump(t,.82,.07) head + 3 neck + 6*bump(t,.87,.05) jaw.
- Silhouette budget: ~17 % of a unioned kaiju is never visible (buried add-on roots). visibility_audit.py --cull frees it; verify with
  qa_all + a 4-angle render pixel diff.

## Update 6
- Skinned add-ons: follow=True anchored at the root, weights from trunk skin only (no leg / head-dominated vertices); one-part pieces bound to that bone.
- joint_stress.py --where: worst edge position + both vertices' weights per bone.
- Even fur: arc_points() in make_storm_ram.py (equal arc-length samples on the octagon outline, staggered rows).
