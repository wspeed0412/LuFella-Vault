#!/usr/bin/env python3
"""blender_run.py - find Blender and run the vault's Blender commands headless. Plain python, no extra packages.

    python blender_support/blender_run.py find                      # where is Blender? (exit 0 found, 3 not found)
    python blender_support/blender_run.py version
    python blender_support/blender_run.py <command> <args...>       # info, import, export-glb, export-fbx, render-sheet, parts, add-armature
    python blender_support/blender_run.py exec my_script.py [args]  # run your own bpy script (it can `import blender_bridge`)

Finding Blender, in order: env BLENDER or BLENDER_PATH (full path to the executable), `blender` on PATH, the usual
install folders on Windows / macOS / Linux (+ snap and flatpak). If none works the launcher says so and exits 3.
It NEVER installs or downloads anything. Without Blender the vault still works: the pure-Python pipeline
(studio_tools/, animal_parts_kit/) needs no Blender at all.

Output: Blender's own log is hidden unless something fails or you pass --verbose; the result line
`LUFELLAS_JSON:{...}` is parsed and pretty-printed. Exit code is non-zero on failure.
"""
import os, sys, glob, json, shutil, subprocess, platform, re

HERE = os.path.dirname(os.path.abspath(__file__))
BRIDGE = os.path.join(HERE, "blender_bridge.py")
MARK = "LUFELLAS_JSON:"
COMMANDS = {"info", "import", "export-glb", "export-fbx", "render-sheet", "parts", "add-armature"}


def _usable(path):
    return bool(path) and os.path.isfile(path) and os.access(path, os.X_OK)


def candidates():
    """Yield (command list, where it came from)."""
    for k in ("BLENDER", "BLENDER_PATH"):
        v = os.environ.get(k)
        if v:
            yield [v], "env " + k
    w = shutil.which("blender")
    if w:
        yield [w], "PATH"
    sysname = platform.system()
    pats = []
    if sysname == "Windows":
        for base in (os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")):
            pats.append(os.path.join(base, "Blender Foundation", "Blender*", "blender.exe"))
        pats.append(os.path.expanduser(r"~\AppData\Local\Programs\Blender Foundation\Blender*\blender.exe"))
    elif sysname == "Darwin":
        pats += ["/Applications/Blender.app/Contents/MacOS/Blender", os.path.expanduser("~/Applications/Blender.app/Contents/MacOS/Blender")]
    else:
        pats += ["/usr/bin/blender", "/usr/local/bin/blender", "/snap/bin/blender", "/opt/blender*/blender",
                 os.path.expanduser("~/blender*/blender"), os.path.expanduser("~/Downloads/blender*/blender"),
                 os.path.expanduser("~/.local/share/flatpak/exports/bin/org.blender.Blender"),
                 "/var/lib/flatpak/exports/bin/org.blender.Blender"]
    for p in pats:
        for hit in sorted(glob.glob(p), reverse=True):   # newest folder name first
            yield [hit], "install folder"
    if shutil.which("flatpak"):
        try:
            if subprocess.run(["flatpak", "info", "org.blender.Blender"], capture_output=True, timeout=15).returncode == 0:
                yield ["flatpak", "run", "org.blender.Blender"], "flatpak"
        except Exception:
            pass


def find_blender():
    tried = []
    for cmd, src in candidates():
        tried.append("%s (%s)" % (" ".join(cmd), src))
        exe = cmd[0]
        if len(cmd) > 1 or _usable(exe) or shutil.which(exe):
            return cmd, src, tried
    return None, None, tried


def version(cmd):
    try:
        out = subprocess.run(cmd + ["--version"], capture_output=True, text=True, timeout=60).stdout
        m = re.search(r"Blender\s+(\d+)\.(\d+)(?:\.(\d+))?", out)
        return (tuple(int(x) for x in m.groups() if x), out.strip().splitlines()[0]) if m else (None, out.strip()[:80])
    except Exception as e:
        return None, "could not run: %s" % e


def not_found(tried):
    print("BLENDER NOT FOUND.")
    print("Looked at:", "; ".join(tried) if tried else "env BLENDER/BLENDER_PATH, PATH, standard install folders")
    print("What to do: (1) ask the user to install Blender (free, blender.org) or to set BLENDER to the executable path,")
    print("            (2) or use the pure-Python pipeline, which needs no Blender (see MOST_IMPORTANT.md),")
    print("            (3) or give the user the exact command to run on their own machine.")
    print("This launcher never installs anything. Never claim a Blender step ran if it did not.")
    return 3


def run(cmd, args, verbose=False):
    full = cmd + ["-b", "--factory-startup", "-noaudio", "--python-exit-code", "1", "--python", BRIDGE, "--"] + args
    p = subprocess.run(full, capture_output=True, text=True)
    result = None
    for line in p.stdout.splitlines():
        if line.startswith(MARK):
            try:
                result = json.loads(line[len(MARK):])
            except ValueError:
                pass
    if verbose or p.returncode != 0 or result is None:
        sys.stdout.write(p.stdout)
        sys.stderr.write(p.stderr)
    if result is not None:
        print(json.dumps(result, indent=1))
    if p.returncode == 0 and result is None:
        print("Blender exited 0 but printed no result line: treat the step as NOT VERIFIED.")
        return 4
    return p.returncode


def run_script(cmd, script, args, verbose=True):
    """Run your own script in Blender. HERE is put on sys.path so the script can `import blender_bridge as B`."""
    boot = "import sys; sys.path.insert(0, %r); sys.argv = [sys.argv[0], '--'] + sys.argv[sys.argv.index('--') + 1:]; exec(compile(open(%r).read(), %r, 'exec'), {'__name__': '__main__'})" % (HERE, script, script)
    full = cmd + ["-b", "--factory-startup", "-noaudio", "--python-exit-code", "1", "--python-expr", boot, "--"] + args
    p = subprocess.run(full, text=True)
    return p.returncode


def main(argv):
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    verbose = "--verbose" in argv
    argv = [x for x in argv if x != "--verbose"]
    c = argv[0]
    cmd, src, tried = find_blender()
    if c == "find":
        if not cmd:
            return not_found(tried)
        v, line = version(cmd)
        print("FOUND:", " ".join(cmd), "|", src, "|", line)
        if v and v < (3, 6):
            print("WARNING: Blender older than 3.6; glTF export may lack the per-action animation mode. 3.6+ recommended.")
        return 0
    if not cmd:
        return not_found(tried)
    if c == "version":
        print(version(cmd)[1])
        return 0
    if c == "exec":
        if len(argv) < 2 or not os.path.exists(argv[1]):
            print("usage: blender_run.py exec my_script.py [args]")
            return 2
        return run_script(cmd, os.path.abspath(argv[1]), argv[2:])
    if c not in COMMANDS:
        print("unknown command %r. Commands: %s, find, version, exec" % (c, ", ".join(sorted(COMMANDS))))
        return 2
    return run(cmd, argv, verbose)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
