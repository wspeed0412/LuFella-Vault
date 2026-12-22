# Anime-style items (swords, weapons): research + rules used in Frostfang (Update 9)

Research: web search 2026-12 (sources at the end). No source gave an exact "anime sword" recipe; the rules below combine
what the stylized / hand-painted weapon breakdowns, toon-shader docs and Roblox DevForum threads agree on, and they were
tested on `examples/make_ice_sword.py`.

## What makes a sword read as anime / stylized
1. Colour BLOCKING, not noise. Each surface has one job (edge, body, inner panel, grip) and one colour family. Random colour per
   facet reads as a patchwork; it was the Frostfang v1 colouring bug.
2. Hard cel bands from ONE light. Two or three flat tones per surface (shadow / mid / lit), chosen by the facet normal against one
   fixed key light (upper left front). Toon shaders do this at runtime; on Roblox it has to be baked into the texture.
3. Gradient along the blade, light at the tip and deeper toward the guard. The crystal-sword breakdown laid a 3-colour light-to-dark
   gradient from the top of the blade. Use hard steps (8 here), not a smooth blur.
4. Exaggerated edge highlights. Stylized breakdowns drive bright highlights from curvature (the edges). Here the edge facets get the
   "rim" role, which never drops into the shadow band.
5. Cool shadows, light highlights. Shadows lean blue-violet, highlights lean cyan-white. Pure white only at tips and sparkles.
6. Dark inner panels with bright crack lines (crystal look): raised plates with a deep-blue top and rim-coloured bevels.
7. Keep detail low so the eye can rest; the silhouette carries the design.
8. Outlines (optional, anime look): inverted hull. Duplicate the mesh, push it out along the normals, flip the faces, and colour it
   dark. Guilty Gear (Arc System Works) uses this. On Roblox it works because MeshParts are single-sided. Not used on Frostfang,
   because the reference has no outline.
9. Glow: emissive is subtle (0.3 here). Bloom does the halo. Too much emissive or env reflection turns the colours white.

## Roblox specifics (DevForum, not verified here)
- Roblox has no emissive textures. Glow comes from the Neon material, particles or lights.
- A textured MeshPart does not glow with Neon. Users report vertex colours from Blender carry Neon, so a gradient-neon edge
  needs vertex paint, or a split mesh: a Neon edge mesh plus a textured inner mesh.
- Glow overlay: a slightly larger, transparent Neon copy of the blade, or particles + PointLight (the Frostfang script).

## Render lessons (three.js preview)
- ACES tone mapping washes saturated blues toward white. Use Linear tone mapping, exposure .75.
- Reflections (envMapIntensity) put a white sheen on big flat faces. Keep them around .2 for stylized items.
- Check WINDING. Every crystal was inside-out in v1 and only the back faces rendered. Test new primitives: for each triangle,
  the normal must point away from the part centre, and the signed volume must be > 0.

## Sources
- https://80.lv/articles/how-to-make-magical-hand-painted-crystal-sword-in-3d (gradient top->bottom, triangular facets, Linear Dodge edges)
- https://80.lv/articles/001agt-sculpting-texturing-a-stylized-sword (3D gradients, curvature edge highlights, cool shadows / warm base, don't over-detail)
- https://80.lv/articles/learn-to-craft-hand-painted-weapons-with-this-full-video-course (highlights, gradients, emission)
- https://www.docswell.com/s/ASW_Academy/5LVY67-GG-Toonline-Eng (Guilty Gear inverted-hull lines)
- https://docs.unity3d.com/Packages/com.unity.toonshader@0.12/manual/Rimlight.html (rim light from the normal vs view angle)
- https://devforum.roblox.com/t/how-can-i-achieve-a-gradient-neon-effect/1525904 (vertex colours + Neon)
- https://devforum.roblox.com/t/is-there-currently-a-way-to-add-a-neonglow-effect-to-meshparts/480477 (glow on MeshParts)
- https://devforum.roblox.com/t/how-to-have-functioning-emissive-textures/319192/18 (no emissive textures)
