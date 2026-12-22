#!/usr/bin/env python3
"""read_all.py - print EVERYTHING in the vault that an agent must read, in the right order (plain python).

    python studio_tools/read_all.py            # full text of every .md/.txt/.json doc + signature/docstring of every script
    python studio_tools/read_all.py --code     # ALSO the complete source of every script (long: ~130 KB)
    python studio_tools/read_all.py --out all.txt

Order: MOST_IMPORTANT.md, SKILL.md, references/, style/, thisishowyouuseyourtris/, textures/, animal_parts_kit/README.md,
blender_support docs, Animal_Reference_Vault/README.md, CHANGELOG, then every other text file, then every script's
docstring + function list, then the list of binary files (images/GLBs) with the ones you must OPEN yourself.
It prints. It does not look at images for you: open the listed images with the `view` tool.
"""
import os, sys, ast, json
ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
TEXT = (".md", ".txt", ".json", ".html")
SKIP_DIRS = {"__pycache__", ".git"}
FIRST = ["MOST_IMPORTANT.md", "WORKFLOW.md", "SKILL.md", "references/rigging.md", "references/roblox.md", "references/blender.md", "style/STYLE.md",
         "style/style_profile.json", "thisishowyouuseyourtris/README.md", "textures/README.md", "animal_parts_kit/README.md",
         "animal_parts_kit/parts/parts_manifest.json", "Animal_Reference_Vault/README.md", "skills/README.md",
         "references/kaiju_cookbook.md", "studio_tools/render/README.md", "CHANGELOG.md"]
OPEN_IMAGES = ["thisishowyouuseyourtris/smoothness_reminder.png", "style/refs_contact.jpg", "textures/studs.png",
               "animal_parts_kit/previews/creature_parts_preview.png", "animal_parts_kit/previews/tail_hook_preview.png",
               "gallery/christmas_kaiju_v2_render_hero.png", "gallery/gingerbread_kaiju_render_hero.png"]


def rel(p): return os.path.relpath(p, ROOT).replace(os.sep, "/")


def walk():
    for dp, dn, fn in os.walk(ROOT):
        dn[:] = sorted(d for d in dn if d not in SKIP_DIRS)
        for f in sorted(fn): yield os.path.join(dp, f)


def banner(t): return "\n" + "=" * 78 + "\n## " + t + "\n" + "=" * 78 + "\n"


def py_summary(p):
    src = open(p, encoding="utf-8").read()
    try: t = ast.parse(src)
    except SyntaxError as e: return "(syntax error: %s)" % e
    out = [ast.get_docstring(t) or "(no module docstring)", ""]
    for n in ast.walk(t):
        if isinstance(n, (ast.FunctionDef, ast.ClassDef)) and getattr(n, "col_offset", 1) == 0:
            args = ", ".join(a.arg for a in n.args.args) if isinstance(n, ast.FunctionDef) else ""
            d = (ast.get_docstring(n) or "").splitlines()
            out.append("  %s %s(%s)%s" % ("def" if isinstance(n, ast.FunctionDef) else "class", n.name, args, ("  - " + d[0]) if d else ""))
    return "\n".join(out)


def main(a):
    code = "--code" in a
    outp = a[a.index("--out") + 1] if "--out" in a else None
    buf = []; w = buf.append
    allf = [rel(p) for p in walk()]
    w("VAULT ROOT: " + ROOT + "\n\nFILE TREE (%d files)\n" % len(allf) + "\n".join("  " + f for f in allf))
    docs = [f for f in FIRST if f in allf] + [f for f in allf if f.lower().endswith(TEXT) and f not in FIRST and not f.endswith(("preview_template.html", "ADD_IMAGES_HERE.txt", "SOURCE_LINK.txt", "kaiju_workflow_full.txt", "render/index.html", "render/anim.html"))]
    for f in docs:
        w(banner(f)); w(open(os.path.join(ROOT, f), encoding="utf-8", errors="replace").read())
    w(banner("SCRIPTS (%s)" % ("full source" if code else "docstring + function list; run with --code for full source")))
    for f in allf:
        if f.endswith(".py"):
            w("\n--- " + f); w(open(os.path.join(ROOT, f), encoding="utf-8").read() if code else py_summary(os.path.join(ROOT, f)))
    w(banner("BINARY FILES - open the IMAGES yourself with `view`"))
    for f in allf:
        if f.lower().endswith((".png", ".jpg", ".jpeg", ".glb")):
            w("  %-70s %8d bytes%s" % (f, os.path.getsize(os.path.join(ROOT, f)), "   <-- OPEN THIS" if f in OPEN_IMAGES else ""))
    w("\nREFERENCE VAULT STATUS:")
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import ref_vault
        for an in ref_vault.animals(): w("  " + ref_vault.describe(an))
    except Exception as e: w("  (could not read: %s)" % e)
    w("\nDONE. You have now read the vault. Next: follow MOST_IMPORTANT.md section 'Every task'.")
    text = "\n".join(buf)
    if outp: open(outp, "w", encoding="utf-8").write(text); print("wrote", outp, len(text), "chars")
    else: print(text)


if __name__ == "__main__":
    main(sys.argv[1:])
