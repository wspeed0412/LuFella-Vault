#!/usr/bin/env python3
"""joint_stress.py - weight hygiene + "one joint at a time" deformation test for a skinned GLB.
python3 studio_tools/joint_stress.py VAULT_DIR pet.glb [--deg 40] [--where]
1 weights: every vertex's 4 weights sum to 1 (+-1e-3), none negative, joint indices inside the skin.
2 per bone: rotate ONLY that bone by --deg about X and about Y (children follow), skin, and measure the worst edge stretch
  (posed length / rest length) and worst squash over all edges of triangles that bone influences. --where also prints, per bone,
  the rest-pose midpoint of its worst edge and both end vertices' top weights (find WHICH part tears and why). Collapsing joints
  (candy-wrapper, pinching) show as squash << 1, tearing/rubber as stretch >> 1. Prints the 5 worst bones.
Returns dict via check(); qa_all.py calls it."""
import sys, os, argparse, numpy as np
MIN_EDGE = 0.02   # edges shorter than this (union slivers) are not measured

def check(vault, path, deg=40.0):
    sys.path.insert(0, os.path.join(os.path.abspath(vault), "studio_tools")); import glbio
    g, b = glbio.read_glb(path); acc = lambda i: np.asarray(glbio.accessor(g, b, i), float)
    prims = g["meshes"][0]["primitives"]; skin = g["skins"][0]; joints = skin["joints"]; nb = len(joints)
    IBM = acc(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
    par = {c: i for i, n in enumerate(g["nodes"]) for c in n.get("children", [])}
    P = [acc(p["attributes"]["POSITION"]) for p in prims]; F = [acc(p["indices"]).astype(int).reshape(-1, 3) for p in prims]
    J = [acc(p["attributes"]["JOINTS_0"]).astype(int) for p in prims]; W = [acc(p["attributes"]["WEIGHTS_0"]) for p in prims]
    allw = np.vstack(W); allj = np.vstack(J)
    hyg = dict(max_sum_err=float(np.abs(allw.sum(1)-1).max()), negative=int((allw < -1e-6).sum()), bad_index=int((allj >= nb).sum()))
    hyg["ok"] = hyg["max_sum_err"] < 1e-3 and hyg["negative"] == 0 and hyg["bad_index"] == 0
    def rot(axis, d):
        a = np.radians(d); c, s = np.cos(a), np.sin(a)
        return {"x": np.array([[1, 0, 0], [0, c, -s], [0, s, c]]), "y": np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])}[axis]
    def world(local_rot):
        Wm = {}
        def w(j):
            if j in Wm: return Wm[j]
            L = np.eye(4); L[:3, 3] = g["nodes"][j].get("translation", [0, 0, 0]); L[:3, :3] = local_rot.get(j, np.eye(3))
            Wm[j] = (w(par[j]) @ L) if par.get(j) in joints else L; return Wm[j]
        return np.array([w(j) @ IBM[i] for i, j in enumerate(joints)])
    edges = []
    for k in range(len(prims)):
        e = F[k][:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2); edges.append(e)
    res = []
    for bi, node in enumerate(joints):
        name = g["nodes"][node].get("name", str(bi)); worst_s, worst_q, worst_d = 1.0, 1.0, 0.0; where = None
        for ax in ("x", "y"):
            Mx = world({node: rot(ax, deg)})
            for k in range(len(prims)):
                infl = (J[k] == bi) & (W[k] > .05); vm = infl.any(1)
                if not vm.any(): continue
                S = np.einsum("nk,nkab->nab", W[k], Mx[J[k]]); p2 = np.einsum("nab,nb->na", S[:, :3, :3], P[k]) + S[:, :3, 3]
                e = edges[k][vm[edges[k][:, 0]] | vm[edges[k][:, 1]]]
                if not len(e): continue
                l0 = np.linalg.norm(P[k][e[:, 0]]-P[k][e[:, 1]], axis=1); ok = l0 > MIN_EDGE      # ignore boolean-union slivers
                if not ok.any(): continue
                l1 = np.linalg.norm(p2[e[ok, 0]]-p2[e[ok, 1]], axis=1); r = l1/l0[ok]
                worst_s = max(worst_s, float(r.max())); worst_q = min(worst_q, float(r.min())); dd = np.abs(l1-l0[ok]); i = int(dd.argmax())
                if dd[i] > worst_d:
                    worst_d = float(dd[i]); a_, b_ = e[ok][i]
                    tw = lambda v: {g["nodes"][joints[int(J[k][v][t])]].get("name", "?"): round(float(W[k][v][t]), 2) for t in np.argsort(-W[k][v])[:3] if W[k][v][t] > .02}
                    where = dict(axis=ax, prim=k, mid=((P[k][a_]+P[k][b_])/2).round(3).tolist(), rest=round(float(l0[ok][i]), 3), a=tw(a_), b=tw(b_))
        res.append(dict(bone=name, stretch=round(worst_s, 3), squash=round(worst_q, 3), max_change=round(worst_d, 3), where=where))
    res.sort(key=lambda r: -r["max_change"])      # absolute change: ratios on short edges are noisy
    return dict(weights=hyg, joints=res, deg=deg)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("vault"); ap.add_argument("glb"); ap.add_argument("--deg", type=float, default=40); ap.add_argument("--where", action="store_true"); a = ap.parse_args()
    r = check(a.vault, a.glb, a.deg); w = r["weights"]
    print("weights %s  (max |sum-1| %.2e, negative %d, bad index %d)" % ("OK" if w["ok"] else "BAD", w["max_sum_err"], w["negative"], w["bad_index"]))
    print("worst joints at %g deg (stretch = longest/rest, squash = shortest/rest):" % a.deg)
    for j in r["joints"][:5]:
        print("  %-8s stretch %.2f  squash %.2f  max length change %.3f" % (j["bone"], j["stretch"], j["squash"], j["max_change"]))
        if a.where and j["where"]: w_ = j["where"]; print("           worst edge at %s (rest %.3f, prim %d, axis %s)  weights %s | %s" % (w_["mid"], w_["rest"], w_["prim"], w_["axis"], w_["a"], w_["b"]))
