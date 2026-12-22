# WORKFLOW (follow this; it wins over older workflow text)

**Core rule: Every stage must have a purpose. No unnecessary analysis, excessive detailing, wasted credits, or iterations that don't meaningfully improve the model.**

## 1. Reading Reference & Tracing
- Save Credits
- Short Processing Time
- Analyze Reference Structure
- Identify Main Shapes & Proportions
- Trace Important Silhouettes
- Identify Materials, Colors & Textures
- Establish Modeling Priorities

_In this vault:_ `animal_parts_kit/trace_reference.py`. Mark anything unmeasured as inferred.

## 2. Judging Reference & Notes
- Note Down What Can Be Fixed
- Identify Missing Details
- Criteria On The Reference (What Can Be Done Better)
- Identify Unrealistic or Inconsistent Features
- Create a Small Improvement Checklist
- Separate Essential Details From Optional Details

_In this vault:_ Keep the checklist short. Keep the creature's identity; design changes need the creator's approval.

## 3. Modeling & Animating
- Build Primary Geometry First
- Establish Correct Proportions
- Keep Geometry Clean & Optimized
- Prevent Floating or Disconnected Pieces
- Add Secondary Details
- Apply Materials & Colors
- Create Natural Movement & Animations
- Maintain Consistency With Reference

_In this vault:_ Style order: `style/STYLE.md`. Rigging: `references/rigging.md`.

## 4. Iteration System
- 1–5 Iterations Per Model
- Each Iteration Must Improve Something
- Compare Against Original Reference
- Identify Remaining Issues
- Fix Proportions, Geometry & Details
- Avoid Unnecessary Changes
- Keep Previous Versions Available

_In this vault:_ Save each version as `name_v1.glb`, `name_v2.glb` and so on. Never overwrite one.

## 5. Creator Approval
- Creator Reviews 1 Out Of 5 Iterations
- Creator Selects Preferred Direction
- Record Requested Changes
- Use Feedback To Guide Finalization
- Do Not Finalize Without Approval

_In this vault:_ Read as: of up to 5 iterations, show the creator one for review.

## 6. Quality Assurance
- Check Model From Every Angle
- Inspect Silhouette & Proportions
- Check For Floating Geometry
- Check For Intersections
- Verify Materials & Textures
- Inspect Animation Transitions
- Confirm Nothing Is Missing
- Ensure Reference Accuracy

_In this vault:_ `studio_tools/validate_glb.py`, `studio_tools/quick_render.py`. Say what was not checked.

## 7. Optimization
- Reduce Unnecessary Geometry
- Remove Hidden or Unused Parts
- Optimize Polygon Distribution
- Reuse Materials Where Possible
- Keep File Sizes Reasonable
- Maintain Visual Quality

_In this vault:_ Stay at or under the triangle budget.

## 8. Final Delivery
- Export Final Model
- Verify Export Integrity
- Organize Model Files
- Include Textures & Materials
- Include Animations
- Save Final Approved Version
- Record Final Changes & Notes

_In this vault:_ Rigged GLB, preview, short report.

## 9. Continuous Improvement
- Record Common Modeling Mistakes
- Improve Future Reference Analysis
- Track Successful Modeling Methods
- Build Reusable Modeling Techniques
- Reduce Credit Consumption
- Reduce Unnecessary Iterations
- Improve Quality With Every Model

_In this vault:_ Add one line to the log below when something is worth remembering.

## Log: mistakes and methods
- Spikes must start at their root. A base ring partway along leaves floating tips.
- Check close-ups from six angles; a connectivity test alone missed the gaps.
- Faces must wind outward: the stud material is single-sided.
- `glbio` material `glow` adds a near-white emissive, so colored eyes or lights may import pale. Use `flat` to keep their color.
- (Update 3) A loft that runs along X maps its height to depth: face details built that way read as thin lines. Build them facing +Z (eye_plate).
- (Update 3) Add a supporting piece (stem, base) before the piece that sits on it, or the floating check fails.
- (Update 3) Decorations must sit on the outer face of what they decorate, not inside it; check with a clean render, not the quick sheet.
- (Update 3) Move clip: counter-rotate paws and keep the hip bob upward, or the toes sink up to 0.23 below the ground.
- (Update 3) Writing vertex colours back into a GLB: convert to float32 before taking the byte length.
- (Update 3) Without an environment map, metallic > ~.2 renders muddy; keep golden variants at metal .2 with a brightened ramp.
- (Update 4) Nearest-JOINT weighting gave the chest front 53 % Head weight; use bone-SEGMENT (capsule) distance. Find it with joint_stress.py.
- (Update 4) Unioned add-ons bury ~17 % of triangles; visibility_audit.py finds them. Spend triangles on what shows.
- (Update 4) Loops: give tails/heads follow-through (lag + amplitude ramp, a settle after big actions); re-run qa_all after any clip change.
- (Update 5) Paths that turn > 90 deg (spiral horns): use a parallel-transport tube, loft() frames flip and twist.
- (Update 5) Debug dark stripes / unknown parts with a false-colour build (replace palette with pure colours, render, revert).
- (Update 6) SKINNED MESH: pieces lying on a bending area (fur, fringe) are skinned per vertex (follow=True, trunk skin only, root-anchored); never one averaged rigid weight. references/skinned_mesh.md.
- (Update 6) Surface placement must use the REAL section shape (octagon), and sections must be vertical (vloft) if the body line rises/drops.
- (Update 6) Work one piece at a time against the matching reference view.
