# studio_tools/render - clean renders with the REAL stud texture (three.js in headless Chromium)

quick_render.py is for iterations (no studs). Use this folder for anything the user will look at: hero stills,
variant lineups, turntables and animation GIFs. Tested in Update 3 on christmas_kaiju_v2 and gingerbread_kaiju.

## Setup (once per session, in a WORK folder outside the vault)
    W=<scratch>/render; mkdir -p $W && cp studio_tools/render/* $W/ && cd $W
    npm init -y && npm install three@0.160.0          # needs registry.npmjs.org; ask the user if the network blocks it
    (python3 -m http.server 8765 >/dev/null 2>&1 &); sleep 1
Playwright + Chromium must exist (require('playwright')). GL runs on SwiftShader (flags are inside shot.js / animshot.js).
Copy the GLBs you want into $W (e.g. $W/var/). Ignore "GPU stall due to ReadPixels" console lines.

## Stills (index.html + shot.js + finish_render.py)
    node shot.js "s=2600&yaw=-50&pitch=12&m=var/pet.glb" 2600 raw_hero.png     # 3/4 hero, head on the RIGHT (negative yaw)
    node shot.js "s=2600&yaw=-15&pitch=8&m=var/pet.glb"  2600 raw_front.png
    python3 finish_render.py raw_hero.png pet_render_hero.png 2048
Lighting: hemisphere 1.7 + key 2.3 (-2,4,5) + fill .55 + rim .7, NoToneMapping, sRGB. Render-only material rules:
studs roughness >= .85, metalness 0 (no grey glare on dark hides); untextured "flat" parts -> MeshBasicMaterial (eyes/lights glow).

## Variant lineup
    for n in normal golden shadow frost toxic rainbow; do node shot.js "s=900&yaw=-50&pitch=12&m=var/pet_$n.glb" 900 var/r_$n.png; done
    python3 lineup.py pet_variants_lineup.png 3 var/r_normal.png var/r_golden.png var/r_shadow.png var/r_frost.png var/r_toxic.png var/r_rainbow.png

## Animations (anim.html + animshot.js + frames2anim.py)
    node animshot.js var/pet.glb fr_turn turntable 480 36     # 360 turntable, 36 frames, 18 fps
    node animshot.js var/pet.glb fr_roar Roar@-35 480         # any clip by name (@yaw optional), 24 fps
    node animshot.js var/pet.glb fr_grow Grow@-35 480         # Grow gets a wider fixed framing automatically (fit 1.2)
    python3 frames2anim.py fr_turn pet_turn [#1d1b2e]         # -> pet_turn.webp (transparent) + pet_turn.gif (on the bg colour)
Camera is fixed for the whole clip. Look at a 4-frame strip once before sending (turntable 0/18, Roar mid, Grow ~0.7).
