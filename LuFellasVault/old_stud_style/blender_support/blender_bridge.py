#!/usr/bin/env python3
"""blender_bridge.py - runs INSIDE Blender (3.6+ recommended, 4.x fine). Do not run with plain python.

Use it through the launcher (finds Blender for you):

    python blender_support/blender_run.py info      model.blend|glb|fbx|obj [--budget 5000] [--clips Idle,Move,Grow]
    python blender_support/blender_run.py import    model.glb|fbx|obj out.blend
    python blender_support/blender_run.py export-glb  in.blend|glb out.glb [--name Pet] [--height 2.0] [--no-join] [--budget N]
    python blender_support/blender_run.py export-fbx  in.blend|glb out.fbx        # Roblox route when GLB animations do not import
    python blender_support/blender_run.py render-sheet in.blend|glb sheet.png [--size 300] [--pose]
    python blender_support/blender_run.py parts     out.blend --parts horn_swoop,tail_hook | --all | --list
    python blender_support/blender_run.py add-armature in.blend out.blend --bones bones.json [--mesh NAME]

Every command prints one machine-readable line `LUFELLAS_JSON:{...}` (the launcher shows it) and exits non-zero on failure.

COORDINATES (important). The vault's GLBs are glTF: +Y up, +Z forward. Blender is Z up and a pet faces -Y.
The glTF importer/exporter converts between them for you (export_yup=True). So in Blender model the pet facing -Y
(the face you see in numpad-1 "Front" view), standing on Z = 0, feet at the ground. bones.json positions are given in
VAULT coordinates (x, y_up, z_forward, same numbers as rigkit/make_deer.py BONES) and are converted here:
    blender = (x, -z_forward, y_up)

Helper functions for your own scripts (import them inside a Blender script run with `blender_run.py exec my.py`):
    new_action, key_bone, close_loop, set_linear, finish_action   (animation)
    load_any, mesh_objects, collect_info, export_glb, render_sheet (scene)

NOT VERIFIED in real Blender by whoever wrote it: the code was syntax-checked and run against a stub `bpy` only.
Treat the first real run as a test and read the output.
"""
import sys, os, json, math

try:
    import bpy
    import mathutils
    from mathutils import Vector
except ImportError:  # lets tests/docs import this file outside Blender
    bpy = None
    mathutils = None
    Vector = None

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PARTS_DIR = os.path.join(ROOT, "animal_parts_kit", "parts")
MARK = "LUFELLAS_JSON:"
MAX_PRIMITIVES = 4          # vault rule: studs, eye, wing, glow
DEFAULT_CLIPS = ("Idle", "Move", "Grow")


def emit(d):
    print(MARK + json.dumps(d), flush=True)


def fail(msg, **extra):
    emit(dict(ok=False, error=msg, **extra))
    print("ERROR:", msg, file=sys.stderr, flush=True)
    sys.exit(1)


def script_args():
    a = sys.argv
    return a[a.index("--") + 1:] if "--" in a else []


# ------------------------------------------------------------------ scene io
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def _call_filtered(op, **kw):
    """Call an operator, dropping properties this Blender version does not have, and dropping enum values it rejects."""
    try:
        known = set(op.get_rna_type().properties.keys())
        kw = {k: v for k, v in kw.items() if k in known}
    except Exception:
        pass
    for _ in range(len(kw) + 1):
        try:
            return op(**kw)
        except TypeError as e:
            bad = [k for k in kw if k != "filepath" and ("'%s'" % k in str(e) or k in str(e).split(":")[0])]
            if not bad:
                raise
            print("note: dropping option", bad[0], "(", e, ")", file=sys.stderr)
            kw.pop(bad[0])
    return op(**kw)


def load_any(path, keep_scene=False):
    """Open a .blend or import .glb/.gltf/.obj/.fbx into a fresh scene (unless keep_scene)."""
    path = os.path.abspath(path)
    if not os.path.exists(path):
        fail("file not found: " + path)
    ext = os.path.splitext(path)[1].lower()
    if ext == ".blend":
        bpy.ops.wm.open_mainfile(filepath=path)
        return
    if not keep_scene:
        reset_scene()
    if ext in (".glb", ".gltf"):
        bpy.ops.import_scene.gltf(filepath=path)
    elif ext == ".fbx":
        bpy.ops.import_scene.fbx(filepath=path)
    elif ext == ".obj":
        if hasattr(bpy.ops.wm, "obj_import"):      # Blender 3.2+
            bpy.ops.wm.obj_import(filepath=path)
        else:
            bpy.ops.import_scene.obj(filepath=path)
    else:
        fail("unsupported file type: " + ext)


def objects(kind):
    return [o for o in bpy.context.scene.objects if o.type == kind]


def mesh_objects():
    return objects("MESH")


def ensure_object_mode():
    try:
        if bpy.context.object and bpy.context.object.mode != "OBJECT":
            bpy.ops.object.mode_set(mode="OBJECT")
    except Exception:
        pass


def select_only(objs, active=None):
    ensure_object_mode()
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    if active is not None:
        bpy.context.view_layer.objects.active = active
    elif objs:
        bpy.context.view_layer.objects.active = objs[0]


# ------------------------------------------------------------------ measuring
def tri_count(obj):
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    me = ev.to_mesh()
    try:
        return sum(max(len(p.vertices) - 2, 0) for p in me.polygons)
    finally:
        ev.to_mesh_clear()


def world_bounds(objs):
    lo = [1e18] * 3
    hi = [-1e18] * 3
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            for i in range(3):
                lo[i] = min(lo[i], w[i])
                hi[i] = max(hi[i], w[i])
    return lo, hi


def has_colors(obj):
    me = obj.data
    if hasattr(me, "color_attributes") and len(me.color_attributes):
        return True
    return bool(getattr(me, "vertex_colors", []) and len(me.vertex_colors))


def collect_info(budget=None, clips=None):
    sc = bpy.context.scene
    meshes, arms = mesh_objects(), objects("ARMATURE")
    tris = sum(tri_count(o) for o in meshes)
    mats = []
    for o in meshes:
        for s in o.material_slots:
            if s.material and s.material.name not in mats:
                mats.append(s.material.name)
    actions = [dict(name=a.name, frames=[round(a.frame_range[0]), round(a.frame_range[1])]) for a in bpy.data.actions]
    r = dict(ok=True, problems=[], warnings=[], tris=int(tris), meshes=[o.name for o in meshes],
             armatures=[o.name for o in arms], bones=sum(len(a.data.bones) for a in arms),
             materials=mats, actions=actions, fps=sc.render.fps, blender=bpy.app.version_string)
    if meshes:
        lo, hi = world_bounds(meshes)
        r["bounds"] = dict(min=[round(x, 3) for x in lo], max=[round(x, 3) for x in hi],
                           height_z=round(hi[2] - lo[2], 3))
        r["feet_on_ground"] = abs(lo[2]) < 0.02
        if not r["feet_on_ground"]:
            r["warnings"].append("lowest point is at Z=%.3f (pet should stand on Z=0)" % lo[2])

    def bad(m):
        r["ok"] = False
        r["problems"].append(m)
    if not meshes:
        bad("no mesh objects")
    if len(meshes) != 1:
        r["warnings"].append("%d mesh objects; export-glb joins them into 1 (vault rule: one mesh)" % len(meshes))
    if len(arms) > 1:
        bad("%d armatures (want at most 1)" % len(arms))
    if len(mats) > MAX_PRIMITIVES:
        bad("%d materials; vault allows at most %d primitives (studs, eye, wing, glow)" % (len(mats), MAX_PRIMITIVES))
    for o in meshes:
        if not o.data.uv_layers:
            bad("mesh %s has no UV map" % o.name)
        if not has_colors(o):
            r["warnings"].append("mesh %s has no vertex colours (the vault pipeline paints with COLOR_0)" % o.name)
        if any(abs(v - 1) > 1e-4 for v in o.scale):
            r["warnings"].append("mesh %s has unapplied scale %s (export-glb applies it)" % (o.name, tuple(round(v, 3) for v in o.scale)))
        if arms and not any(m.type == "ARMATURE" for m in o.modifiers):
            r["warnings"].append("mesh %s has no Armature modifier (not skinned)" % o.name)
    if budget is not None:
        r["budget"] = budget
        if tris > budget:
            bad("%d tris over budget %d" % (tris, budget))
    if arms and not actions:
        bad("armature but no actions (need clips)")
    if clips:
        names = {a["name"] for a in actions}
        for c in clips:
            if c not in names:
                bad("missing action " + c)
    r["not_verified"] = ["Roblox Studio import", "stud look (render in the vault preview, not Blender Workbench)"]
    return r


# ------------------------------------------------------------------ export
GLTF_OPTS = dict(
    export_format="GLB", export_yup=True, export_apply=True, use_selection=False,
    export_texcoords=True, export_normals=True, export_materials="EXPORT", export_image_format="AUTO",
    export_colors=True, export_vertex_color="ACTIVE", export_active_vertex_color_when_no_material=True,
    export_skins=True, export_all_influences=False, export_def_bones=False,
    export_animations=True, export_animation_mode="ACTIONS", export_nla_strips=True,
    export_force_sampling=True, export_frame_range=False, export_optimize_animation_size=False,
    export_cameras=False, export_lights=False, export_extras=False, export_morph=False,
)


def apply_transforms(objs):
    select_only(objs)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def join_meshes(meshes):
    if len(meshes) < 2:
        return meshes[0] if meshes else None
    select_only(meshes, active=meshes[0])
    bpy.ops.object.join()
    return bpy.context.view_layer.objects.active


def scale_to_height(height):
    meshes = mesh_objects()
    lo, hi = world_bounds(meshes)
    cur = hi[2] - lo[2]
    if cur <= 1e-9:
        return
    f = height / cur
    roots = [o for o in bpy.context.scene.objects if o.parent is None]
    for o in roots:
        o.scale = (o.scale[0] * f, o.scale[1] * f, o.scale[2] * f)
    bpy.context.view_layer.update()


def prepare_for_vault(name=None, height=None, join=True):
    ensure_object_mode()
    if height:
        scale_to_height(height)
    meshes = mesh_objects()
    arms = objects("ARMATURE")
    if arms:
        # applying the armature object's own transform is safe when it is uniformly scaled
        apply_transforms(arms + meshes)
    else:
        apply_transforms(meshes)
    if join:
        meshes = [join_meshes(mesh_objects())]
    if name and meshes and meshes[0]:
        meshes[0].name = name
        meshes[0].data.name = name
    return meshes


def export_glb(out, name=None, height=None, join=True):
    prepare_for_vault(name, height, join)
    # make every action exportable: keep it alive and on an NLA track
    for arm in objects("ARMATURE"):
        if arm.animation_data is None:
            arm.animation_data_create()
    out = os.path.abspath(out)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    _call_filtered(bpy.ops.export_scene.gltf, filepath=out, **{k: v for k, v in GLTF_OPTS.items() if k != "filepath"})
    return out


def export_fbx(out, name=None, height=None, join=True):
    prepare_for_vault(name, height, join)
    out = os.path.abspath(out)
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    _call_filtered(bpy.ops.export_scene.fbx, filepath=out, object_types={"ARMATURE", "MESH"}, add_leaf_bones=False,
                   bake_anim=True, bake_anim_use_all_actions=True, bake_anim_use_nla_strips=False,
                   bake_anim_force_startend_keying=True, bake_anim_simplify_factor=0.0, path_mode="COPY",
                   embed_textures=True, apply_unit_scale=True, apply_scale_options="FBX_SCALE_ALL",
                   axis_forward="-Z", axis_up="Y", use_mesh_modifiers=True, mesh_smooth_type="FACE")
    return out


# ------------------------------------------------------------------ render sheet
def _setattr_safe(obj, **kw):
    for k, v in kw.items():
        try:
            setattr(obj, k, v)
        except Exception as e:
            print("note: could not set", k, e, file=sys.stderr)


def render_sheet(out, size=300, rest_pose=True):
    import numpy as np
    sc = bpy.context.scene
    meshes = mesh_objects()
    if not meshes:
        fail("no meshes to render")
    if rest_pose:
        for a in objects("ARMATURE"):
            _setattr_safe(a.data, pose_position="REST")
    bpy.context.view_layer.update()
    lo, hi = world_bounds(meshes)
    center = Vector([(lo[i] + hi[i]) / 2 for i in range(3)])
    ext = max(hi[i] - lo[i] for i in range(3))
    sc.render.engine = "BLENDER_WORKBENCH"
    _setattr_safe(sc.render, resolution_x=size, resolution_y=size, resolution_percentage=100, film_transparent=False)
    _setattr_safe(sc.render.image_settings, file_format="PNG", color_mode="RGB")
    _setattr_safe(sc.view_settings, view_transform="Standard")
    sh = sc.display.shading
    _setattr_safe(sh, light="STUDIO", show_cavity=False, show_shadows=False, show_object_outline=False,
                  color_type="VERTEX" if any(has_colors(o) for o in meshes) else "MATERIAL")
    w = bpy.data.worlds.new("lufellas_bg")
    w.color = (0.87, 0.91, 0.95)
    sc.world = w
    cd = bpy.data.cameras.new("lufellas_cam")
    cd.type = "ORTHO"
    cd.ortho_scale = ext * 1.2
    cd.clip_start, cd.clip_end = 0.01, ext * 20 + 10
    cam = bpy.data.objects.new("lufellas_cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    # the pet faces -Y in Blender (= +Z in glTF), so "front" is a camera at -Y looking +Y
    views = [("front", (0, -1, 0)), ("side", (1, 0, 0)), ("back", (0, 1, 0)), ("3/4", (0.55, -0.75, 0.35))]
    tmpdir = os.path.dirname(os.path.abspath(out)) or "."
    shots = []
    for i, (vn, d) in enumerate(views):
        d = Vector(d).normalized()
        cam.location = center + d * (ext * 3 + 1)
        cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
        p = os.path.join(tmpdir, "_sheet_%d.png" % i)
        sc.render.filepath = p
        bpy.ops.render.render(write_still=True)
        shots.append(p)
    tiles = []
    for p in shots:
        img = bpy.data.images.load(p)
        w_, h_ = img.size
        px = np.empty(w_ * h_ * 4, np.float32)
        img.pixels.foreach_get(px)
        tiles.append(px.reshape(h_, w_, 4))
        bpy.data.images.remove(img)
        os.remove(p)
    sheet = np.concatenate(tiles, axis=1)
    im = bpy.data.images.new("lufellas_sheet", sheet.shape[1], sheet.shape[0], alpha=False)
    im.pixels.foreach_set(sheet.reshape(-1))
    im.filepath_raw = os.path.abspath(out)
    im.file_format = "PNG"
    im.save()
    return dict(path=os.path.abspath(out), views=[v for v, _ in views], tile=size)


# ------------------------------------------------------------------ kit parts
def import_parts(names):
    man_path = os.path.join(PARTS_DIR, "parts_manifest.json")
    man = json.load(open(man_path)) if os.path.exists(man_path) else {}
    done = []
    for n in names:
        p = os.path.join(PARTS_DIR, n + ".glb")
        if not os.path.exists(p):
            fail("no such part: %s (try --list)" % n)
        before = set(bpy.context.scene.objects)
        bpy.ops.import_scene.gltf(filepath=p)
        new = [o for o in bpy.context.scene.objects if o not in before]
        col = bpy.data.collections.new("part_" + n)
        bpy.context.scene.collection.children.link(col)
        for o in new:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            col.objects.link(o)
            o["lufellas_part"] = n
            o["attach_bone"] = man.get(n, {}).get("attach_bone", "")
        done.append(dict(part=n, objects=[o.name for o in new], attach_bone=man.get(n, {}).get("attach_bone", ""),
                         triangles=man.get(n, {}).get("triangles")))
    return done


def list_parts():
    man = json.load(open(os.path.join(PARTS_DIR, "parts_manifest.json")))
    have = sorted(f[:-4] for f in os.listdir(PARTS_DIR) if f.endswith(".glb"))
    return [dict(part=n, triangles=man.get(n, {}).get("triangles"), bone=man.get(n, {}).get("attach_bone"),
                 paired=man.get(n, {}).get("paired"), note=man.get(n, {}).get("note")) for n in have]


# ------------------------------------------------------------------ armature
def to_blender(p):
    """vault/glTF (x, y_up, z_forward) -> Blender (x, -z_forward, y_up)."""
    return Vector((p[0], -p[2], p[1]))


def add_armature(bones, mesh_name=None, name="Armature"):
    meshes = mesh_objects()
    if mesh_name:
        meshes = [o for o in meshes if o.name == mesh_name]
    if len(meshes) != 1:
        fail("add-armature needs exactly one target mesh (join first or pass --mesh NAME); found %d" % len(meshes))
    mesh = meshes[0]
    ensure_object_mode()
    arm_data = bpy.data.armatures.new(name)
    arm = bpy.data.objects.new(name, arm_data)
    bpy.context.scene.collection.objects.link(arm)
    select_only([arm], active=arm)
    bpy.ops.object.mode_set(mode="EDIT")
    heads = [to_blender(b[2]) for b in bones]
    kids = {i: [] for i in range(len(bones))}
    for i, b in enumerate(bones):
        if b[1] >= 0:
            kids[b[1]].append(i)
    lo, hi = world_bounds([mesh])
    short = max(hi[2] - lo[2], 0.1) * 0.06
    eb = []
    for i, b in enumerate(bones):
        e = arm_data.edit_bones.new(b[0])
        e.head = heads[i]
        if kids[i]:
            tail = sum((heads[k] for k in kids[i]), Vector((0, 0, 0))) / len(kids[i])
            if (tail - heads[i]).length < 1e-4:
                tail = heads[i] + Vector((0, 0, short))
        else:
            par = bones[i][1]
            d = (heads[i] - heads[par]) if par >= 0 else Vector((0, 0, 1))
            d = d.normalized() if d.length > 1e-6 else Vector((0, 0, 1))
            tail = heads[i] + d * short
        e.tail = tail
        e.roll = 0.0
        eb.append(e)
    for i, b in enumerate(bones):
        if b[1] >= 0:
            eb[i].parent = eb[b[1]]
            eb[i].use_connect = False
    bpy.ops.object.mode_set(mode="OBJECT")
    # skin: heat-map weights first, envelope weights if the mesh is too messy for heat
    method = "ARMATURE_AUTO"
    select_only([mesh, arm], active=arm)
    try:
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    except RuntimeError as e:
        print("note: automatic weights failed (%s); using envelope weights" % e, file=sys.stderr)
        method = "ARMATURE_ENVELOPE"
        select_only([mesh, arm], active=arm)
        bpy.ops.object.parent_set(type="ARMATURE_ENVELOPE")
    return dict(armature=arm.name, bones=len(bones), weights=method, mesh=mesh.name)


# ------------------------------------------------------------------ animation helpers (use inside your own scripts)
def new_action(arm, name, fps=30):
    bpy.context.scene.render.fps = fps
    if arm.animation_data is None:
        arm.animation_data_create()
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    arm.animation_data.action = act
    return act


def key_bone(arm, bone, frame, rot=None, loc=None, scale=None):
    """rot = euler DEGREES in the bone's local axes; loc/scale are tuples. Inserts keys at `frame` (30 fps clips)."""
    pb = arm.pose.bones[bone]
    if rot is not None:
        pb.rotation_mode = "XYZ"
        pb.rotation_euler = tuple(math.radians(v) for v in rot)
        pb.keyframe_insert("rotation_euler", frame=frame)
    if loc is not None:
        pb.location = loc
        pb.keyframe_insert("location", frame=frame)
    if scale is not None:
        pb.scale = scale
        pb.keyframe_insert("scale", frame=frame)


def _fcurves(action):
    fc = getattr(action, "fcurves", None)
    if fc is None:
        print("note: this Blender has no action.fcurves (layered actions); loop/linear helpers skipped", file=sys.stderr)
        return []
    return fc


def set_linear(action):
    for fc in _fcurves(action):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"


def close_loop(action, first, last):
    """Make the key at `last` equal the key at `first` on every channel (seamless loop; vault rule for Idle/Move)."""
    for fc in _fcurves(action):
        fc.keyframe_points.insert(last, fc.evaluate(first))


def finish_action(arm, action):
    """Park the action on its own NLA track so the exporter writes it as a separate clip, then clear the active action."""
    set_linear(action)
    track = arm.animation_data.nla_tracks.new()
    track.name = action.name
    start = int(action.frame_range[0])
    track.strips.new(action.name, start, action)
    arm.animation_data.action = None


# ------------------------------------------------------------------ commands
def _opt(a, k, default=None, cast=str):
    if k in a:
        i = a.index(k)
        v = cast(a[i + 1])
        del a[i:i + 2]
        return v
    return default


def _flag(a, k):
    if k in a:
        a.remove(k)
        return True
    return False


def main():
    a = script_args()
    if not a:
        fail("no command (see the docstring at the top of blender_bridge.py)")
    cmd, a = a[0], a[1:]
    if bpy is None:
        fail("run this inside Blender via blender_run.py")

    if cmd == "info":
        budget = _opt(a, "--budget", None, int)
        clips = _opt(a, "--clips", None)
        load_any(a[0])
        emit(collect_info(budget, clips.split(",") if clips else None))

    elif cmd == "import":
        load_any(a[0])
        out = os.path.abspath(a[1])
        bpy.ops.wm.save_as_mainfile(filepath=out)
        emit(dict(ok=True, saved=out, **{k: v for k, v in collect_info().items() if k in ("tris", "meshes", "armatures", "bones")}))

    elif cmd in ("export-glb", "export-fbx"):
        name = _opt(a, "--name")
        height = _opt(a, "--height", None, float)
        budget = _opt(a, "--budget", None, int)
        clips = _opt(a, "--clips", ",".join(DEFAULT_CLIPS))
        join = not _flag(a, "--no-join")
        load_any(a[0])
        pre = collect_info(budget, clips.split(",") if clips and cmd == "export-glb" and objects("ARMATURE") else None)
        if not pre["ok"]:
            emit(dict(pre, exported=False))
            fail("pre-export check failed: " + "; ".join(pre["problems"]))
        out = (export_glb if cmd == "export-glb" else export_fbx)(a[1], name, height, join)
        emit(dict(pre, exported=True, path=out, bytes=os.path.getsize(out),
                  next="python studio_tools/validate_glb.py %s --budget N --clips Idle,Move,Grow" % out if cmd == "export-glb" else
                  "Roblox: Avatar > Import 3D. Not verified in Studio."))

    elif cmd == "render-sheet":
        size = _opt(a, "--size", 300, int)
        pose = _flag(a, "--pose")
        load_any(a[0])
        emit(dict(ok=True, **render_sheet(a[1], size, rest_pose=not pose)))

    elif cmd == "parts":
        if _flag(a, "--list"):
            emit(dict(ok=True, parts=list_parts()))
            return
        names = [p["part"] for p in list_parts()] if _flag(a, "--all") else (_opt(a, "--parts", "") or "").split(",")
        names = [n for n in names if n]
        if not names:
            fail("give --parts a,b | --all | --list")
        reset_scene()
        done = import_parts(names)
        out = os.path.abspath(a[0])
        bpy.ops.wm.save_as_mainfile(filepath=out)
        emit(dict(ok=True, saved=out, parts=done))

    elif cmd == "add-armature":
        bones_path = _opt(a, "--bones")
        mesh_name = _opt(a, "--mesh")
        if not bones_path:
            fail("--bones bones.json is required")
        raw = json.load(open(bones_path))
        bones = raw["bones"] if isinstance(raw, dict) else raw
        load_any(a[0])
        res = add_armature(bones, mesh_name)
        out = os.path.abspath(a[1])
        bpy.ops.wm.save_as_mainfile(filepath=out)
        emit(dict(ok=True, saved=out, **res))

    else:
        fail("unknown command: " + cmd)


if __name__ == "__main__":
    main()
