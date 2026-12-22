#!/usr/bin/env python3
"""ref_vault.py - look things up in Animal_Reference_Vault/ instead of guessing (plain python).

    python studio_tools/ref_vault.py list                 # every animal: image count + source link
    python studio_tools/ref_vault.py find wolf            # fuzzy match -> folder, images, link
    python studio_tools/ref_vault.py show 03_Wolf         # image paths to open with `view`, source link

Images = .jpg .jpeg .png .webp .gif in the animal's folder (subfolders included). An EMPTY folder is normal in a fresh
vault: the zip ships links, not photos. Then ask the user to drop photos in, or (only if the sandbox has network access and
the user agrees) fetch a few from the Wikimedia Commons category in SOURCE_LINK.txt and keep the licence/attribution in
that folder. Never invent what an animal looks like from an empty folder: say it is unreferenced and mark it inferred.
"""
import os, re, sys
VAULT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Animal_Reference_Vault"))
EXT = (".jpg", ".jpeg", ".png", ".webp", ".gif")


def animals():
    return sorted(d for d in os.listdir(VAULT) if os.path.isdir(os.path.join(VAULT, d)))


def images(a):
    out = []
    for dp, _, fs in os.walk(os.path.join(VAULT, a)):
        out += [os.path.join(dp, f) for f in sorted(fs) if f.lower().endswith(EXT)]
    return out


def link(a):
    p = os.path.join(VAULT, a, "SOURCE_LINK.txt")
    m = re.search(r"https?://\S+", open(p, encoding="utf-8").read()) if os.path.exists(p) else None
    return m.group(0) if m else None


def match(q):
    q = re.sub(r"[^a-z0-9]", "", q.lower())
    return [a for a in animals() if q and q in re.sub(r"[^a-z0-9]", "", a.lower())]


def describe(a):
    im = images(a)
    return "%-16s %2d image(s)  %s" % (a, len(im), link(a) or "(no link)")


if __name__ == "__main__":
    v = sys.argv[1:]
    if not os.path.isdir(VAULT):
        print("Animal_Reference_Vault/ not found next to the vault root:", VAULT); sys.exit(2)
    if not v or v[0] == "list":
        for a in animals(): print(describe(a))
        total = sum(len(images(a)) for a in animals()); print("\ntotal images:", total, "(0 = the vault only has links so far)")
    elif v[0] in ("find", "show") and len(v) > 1:
        hits = [v[1]] if v[0] == "show" and v[1] in animals() else match(v[1])
        if not hits:
            print("no animal folder matches %r. Folders: %s" % (v[1], ", ".join(animals()))); sys.exit(1)
        for a in hits:
            print(describe(a))
            for p in images(a): print("   ", p)
            if not images(a): print("    EMPTY: no photos yet. Ask the user to add some; do not guess the animal from memory without saying so.")
    else:
        print(__doc__)
