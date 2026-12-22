# Research: web (non-YouTube) modelling techniques, Update 5 (2026-12)
Method and limits (honest): web search result snippets only. Forum pages (devforum.roblox.com, polycount.com, 80.lv) could not be
opened from the sandbox (host not allowed), so nothing below is quoted from a full page; each line says what the search snippet said
and what the vault did with it.

| Idea (snippet) | Source | Used in the vault |
|---|---|---|
| Cartoon fur: make clumps bigger and clumpier; small clumps look spiky, not fluffy | https://devforum.roblox.com/t/feedbacksuggestions-on-creating-fur-on-low-poly-animalscreatures/2874173 | leaf tufts w .2-.25 in make_storm_ram.py (v1 thin spikes -> v2 big leaves) |
| Fur reads mostly at the silhouette | https://www.hhoppe.com/fur.pdf | tufts on the outline (cheek ruff, crest, belly fringe, cuffs) |
| Low-poly fur = plain base mesh + bent tuft panels on top | https://community.secondlife.com/forums/topic/494106-low-poly-fur/ | barrel loft + leaf tufts with buried roots |
| Horns: spiral path + cross-section + taper (three curves) | https://blenderartists.org/t/horns-sheep-ram-horns/601101 | tube(): spiral path, 8-sided section, radius taper .18 -> .07, ridge bands |
| Hooved animals walk on the tips; foot roll pivots at the tip; weights down to the end of the limb | https://schoolofmotion.com/blog/how-to-rig-quadrupeds-animation ; https://app.learn-one.autodesk.com/learn/ondemand/tutorial/completing-the-leg-weight-painting | Paw bone owns hoof + cuff; Move clip keeps the sole level (paw counter-rotation) |
| Test skinning with a walk/run, not a static pose | https://gamedeveloper.com/art/animating-four-legged-beasts | qa_all 23 posed checks + Move render |
| Shape language: read through primary forms before detail; uniform detail reads as no detail | https://rocketbrush.com/blog/shape-language-in-game-character-design-how-to-make-characters-readable-and-consistent ; https://80.lv/articles/character-design-shape-language-and-readability/ | big-medium-small order in skill 08 |
