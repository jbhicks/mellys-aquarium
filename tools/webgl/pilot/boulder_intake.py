#!/usr/bin/env python3
"""REEF-06a-P1: offline pre-vet of boulder intake candidates (trimesh).

Reads every glTF package under the intake dir (gltf + shared .bin + 1k maps,
fetched by boulder_intake_fetch.py) plus the repo baseline rock_09, and emits
one deterministic JSON report: per-asset topology metrics and a REJECT/PASS
verdict against the reef source laws, plus a render-free silhouette (C1)
proxy versus rock_09.

Laws and their calibration (measured this session, not guessed):
  * shard-cloud (the reef_scan failure mode): >=5 substantial parts where
    >=50% of face mass spans >=0.60 of the whole bbox on EVERY axis.
    Calibration: reef_head.glb / reef_scan_small.glb = 46 parts, 100% of mass
    at min-axis fraction >=0.60 -> fires. rock_09 = 7 realCap surface patches,
    max min-axis fraction 0.46, 0% mass -> does not fire.
  * single closed shell: the repo's production law. rock_09 (the ONLY accepted
    in-repo closed-exterior boulder) is itself 7 open patches that tile one
    body, so "closed" is measured as: exactly ONE spatial body (bbox-overlap
    cluster of substantial components) AND union boundary-edge fraction <= 5%
    of unique edges. rock_09's own union boundary fraction is re-measured in
    every report as the live calibration row.
  * slab (the 4.4x inflation law, BOARD 2026-11-21 / REEF-01): plan/height
    ratio > 2.5 in the authored Y-up orientation rejects.
  * normal map: files-API nor_gl/nor_dx present in meta or gltf images, else
    reject (REEF-03 material law).

Determinism: no timestamps in the compared JSON; floats rounded; all
iterations sorted; hulls from Qhull on byte-fixed input; scanline raster is
pure numpy. Two consecutive runs must be byte-identical.

Usage: .venv/bin/python tools/webgl/pilot/boulder_intake.py [OUT_JSON]
"""
import glob
import json
import math
import os
import re
import sys

import numpy as np
import trimesh

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
INTAKE_DIR = os.path.join(REPO, "tools", "webgl", "assets", "reef", "intake")
BASELINE = os.path.join(REPO, "tools", "webgl", "assets", "reef", "rock_09",
                        "rock_09_2k.gltf")
BASELINE_NAME = "rock_09"

# calibrated thresholds (see docstring)
SHARD_MIN_PARTS = 5
SHARD_AXIS_FRAC = 0.60
SHARD_MASS_FRAC = 0.50
BOUNDARY_FRAC_MAX = 0.05
SLAB_PLAN_HEIGHT_MAX = 2.5
BIG_BODY_SHARE = 0.80
RASTER = 96
WELD_DIGITS = 6
SIGNIFICANT_MIN_FACE_FRAC = 0.001


def r6(x):
    """Deterministic JSON float."""
    if x is None or not np.isfinite(x):
        return None
    return float(np.round(float(x), 6))


def weld(part):
    """Weld coincident vertices (float64 round), return Trimesh process=False."""
    v = np.round(np.asarray(part.vertices, dtype=np.float64), WELD_DIGITS)
    uniq, inv = np.unique(v, axis=0, return_inverse=True)
    f = inv[np.asarray(part.faces)]
    keep = ~((f[:, 0] == f[:, 1]) | (f[:, 1] == f[:, 2]) | (f[:, 0] == f[:, 2]))
    return trimesh.Trimesh(vertices=uniq, faces=f[keep], process=False)


def edge_stats(mesh):
    es = np.ascontiguousarray(np.asarray(mesh.edges_sorted))
    key = es.view(np.dtype((np.void, es.dtype.itemsize * es.shape[1])))
    _, cnt = np.unique(key, return_counts=True)
    boundary = int(np.count_nonzero(cnt == 1))
    nonmanifold = int(np.count_nonzero(cnt > 2))
    return boundary, nonmanifold, int(len(cnt))


def load_parts(path):
    """-> (parts[(name, welded world Trimesh)], gltf_json_or_None, excluded)
    LOD filtering: if several nodes carry LODn suffixes, keep the lowest LOD
    only (Poly Haven exports them for some assets, e.g. moon_rock_01)."""
    s = trimesh.load(path, process=False)
    raw = []
    j = None
    if isinstance(s, trimesh.Trimesh):
        raw.append((os.path.basename(path), np.eye(4), s))
    else:
        if path.endswith(".gltf"):
            with open(path, "r") as fh:
                j = json.load(fh)
        for n in s.graph.nodes_geometry:
            M, gn = s.graph[n]
            raw.append((str(n), np.asarray(M, dtype=np.float64), s.geometry[gn]))
    excluded = []
    lod = {nm: int(re.search(r"lod\s*(\d+)", nm, re.I).group(1))
           for nm, _, _ in raw if re.search(r"lod\s*(\d+)", nm, re.I)}
    parts = []
    if raw and len(lod) > 1:
        keep = min(lod.values())
        for nm, M, g in raw:
            if nm in lod and lod[nm] != keep:
                excluded.append(nm)
                continue
            parts.append((nm, M, g))
    else:
        parts = list(raw)
    baked = []
    for nm, M, g in raw if len(lod) <= 1 else parts:
        v = np.asarray(g.vertices, dtype=np.float64) @ M[:3, :3].T + M[:3, 3]
        baked.append((nm, weld(trimesh.Trimesh(vertices=v,
                                               faces=np.asarray(g.faces),
                                               process=False))))
    return baked, j, sorted(excluded)


def split_components(parts, tot_hint=0):
    """-> (significant, tiny, total_faces), significant sorted canonically."""
    comps = []
    for nm, part in parts:
        cs = part.split(only_watertight=False) or [part]
        for c in cs:
            if len(c.faces) == 0:
                continue
            b, nf, ue = edge_stats(c)
            comps.append(dict(node=nm, mesh=c, faces=len(c.faces),
                              verts=len(c.vertices), boundary=b,
                              nonmanifold=nf, unique_edges=ue,
                              euler=int(c.euler_number),
                              watertight=bool(c.is_watertight),
                              key=(*np.round(c.bounds[0], 4).tolist(),)))
    tot = sum(c["faces"] for c in comps)
    thr = max(16, math.ceil(SIGNIFICANT_MIN_FACE_FRAC * tot))
    sig = sorted([c for c in comps if c["faces"] >= thr],
                 key=lambda c: (-c["faces"], c["key"]))
    tiny = sorted([c for c in comps if c["faces"] < thr],
                  key=lambda c: (-c["faces"], c["key"]))
    return sig, tiny, tot


def cluster_bodies(comps, whole_diag):
    """Union-find on dilated AABB overlap -> spatial body count."""
    n = len(comps)
    parent = list(range(n))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    pad = 0.02 * whole_diag
    boxes = [c["mesh"].bounds for c in comps]

    def overlap(a, b):
        return (a[0][0] - pad <= b[1][0] and b[0][0] - pad <= a[1][0]
                and a[0][1] - pad <= b[1][1] and b[0][1] - pad <= a[1][1]
                and a[0][2] - pad <= b[1][2] and b[0][2] - pad <= a[1][2])

    for i in range(n):
        for j in range(i + 1, n):
            if overlap(boxes[i], boxes[j]):
                ri, rj = find(i), find(j)
                if ri != rj:
                    parent[ri] = rj
    groups = {}
    for i in range(n):
        groups.setdefault(find(i), []).append(i)
    bodies = []
    for root in sorted(groups):
        members = sorted(groups[root], key=lambda i: -comps[i]["faces"])
        pts = np.unique(np.round(
            np.vstack([comps[i]["mesh"].vertices for i in members]),
            WELD_DIGITS), axis=0)
        hull = trimesh.PointCloud(pts).convex_hull
        mn = np.min([boxes[i][0] for i in members], axis=0)
        mx = np.max([boxes[i][1] for i in members], axis=0)
        bodies.append(dict(components=len(members),
                           faces=sum(comps[i]["faces"] for i in members),
                           bbox_min=[r6(x) for x in mn],
                           bbox_max=[r6(x) for x in mx],
                           extents=[r6(x) for x in mx - mn],
                           hull_volume=r6(hull.volume),
                           hull_area=r6(hull.area),
                           mesh_area=r6(sum(comps[i]["mesh"].area
                                            for i in members))))
    bodies.sort(key=lambda b: -b["faces"])
    return bodies


def hull_metrics(verts):
    cloud = trimesh.PointCloud(np.unique(np.round(verts, WELD_DIGITS), axis=0))
    h = cloud.convex_hull
    sph = ((36 * math.pi * h.volume ** 2) ** (1.0 / 3.0)) / h.area \
        if h.volume > 0 else None
    return h, sph


def scanlines_alpha(verts, faces, views, size=RASTER):
    """Coverage-union scanline silhouette per yaw view -> (nviews, size, size)
    bool. Orthographic horizontal views (yaw 0/90/180/270 around Y); the point
    cloud is bbox-normalized, so the comparison is scale- and translation-
    invariant. Row 0 = bbox bottom; same convention for every asset.
    (Parity/even-odd fill is wrong for closed meshes - front and back faces
    cancel - so each triangle's scanline section is taken as an interval and
    rows are filled by coverage count > 0.)
    Limits: orientation-dependent (authored yaw), no pigment, and convex-ish
    blobs score similar - a queue, not a verdict."""
    mn, mx = verts.min(axis=0), verts.max(axis=0)
    scale = float((mx - mn).max())
    if scale <= 0 or len(faces) == 0:
        return np.zeros((len(views), size, size), dtype=bool)
    p = (verts - (mn + mx) / 2.0) / scale
    centers = np.arange(size) + 0.5
    alphas = []
    for th in views:
        u = (p[:, 0] * math.cos(th) + p[:, 2] * math.sin(th) + 0.5) * (size - 2) \
            + 1.0
        v = (p[:, 1] + 0.5) * (size - 2) + 1.0
        u0, u1, u2 = u[faces[:, 0]], u[faces[:, 1]], u[faces[:, 2]]
        v0, v1, v2 = v[faces[:, 0]], v[faces[:, 1]], v[faces[:, 2]]
        edges = [(v0, u0, v1, u1), (v1, u1, v2, u2), (v2, u2, v0, u0)]
        img = np.zeros((size, size), dtype=bool)
        for j in range(size):
            yc = j + 0.5
            xs_lo = np.full(len(faces), np.inf)
            xs_hi = np.full(len(faces), -np.inf)
            any_hit = np.zeros(len(faces), dtype=bool)
            for va, ua, vb, ub in edges:
                msk = ((va <= yc) & (vb > yc)) | ((vb <= yc) & (va > yc))
                if not msk.any():
                    continue
                x = ua[msk] + (yc - va[msk]) * (ub[msk] - ua[msk]) \
                    / (vb[msk] - va[msk])
                idx = np.nonzero(msk)[0]
                np.minimum.at(xs_lo, idx, x)
                np.maximum.at(xs_hi, idx, x)
                any_hit[idx] = True
            valid = any_hit & np.isfinite(xs_lo) & (xs_hi >= xs_lo)
            if not valid.any():
                continue
            lo = np.searchsorted(centers, xs_lo[valid], side="left")
            hi = np.searchsorted(centers, xs_hi[valid], side="right")
            delta = np.zeros(size + 1, dtype=np.int32)
            np.add.at(delta, lo, 1)
            np.add.at(delta, np.minimum(hi, size), -1)
            img[j] = np.cumsum(delta[:size]) > 0
        alphas.append(img)
    return np.array(alphas)


def front_profile(alpha, bins=16):
    a = np.asarray(alpha)
    widths = a.sum(axis=1).astype(float)
    nz = np.nonzero(widths)[0]
    if len(nz) == 0:
        return None
    seg = widths[nz[0]:nz[-1] + 1]
    prof = np.array([seg[i * len(seg) // bins:(i + 1) * len(seg) // bins].mean()
                     for i in range(bins)])
    if prof.max() <= 0:
        return None
    return prof / prof.max()


def vet_asset(name, gltf_path):
    parts, j, excluded = load_parts(gltf_path)
    sig, tiny, tot = split_components(parts)
    nodes_identity = 0
    s = trimesh.load(gltf_path, process=False)
    if not isinstance(s, trimesh.Trimesh):
        nodes_identity = sum(
            1 for n in s.graph.nodes_geometry
            if np.allclose(np.asarray(s.graph[n][0]), np.eye(4), atol=1e-9))
    if sig:
        allv = np.vstack([c["mesh"].vertices for c in sig])
        allf = np.vstack([np.asarray(c["mesh"].faces) for c in sig])
        # faces index into per-component vertex arrays; remap to allv offsets
        offs, acc = [], 0
        for c in sig:
            offs.append(acc)
            acc += len(c["mesh"].vertices)
        allf = np.vstack([np.asarray(c["mesh"].faces) + o
                          for c, o in zip(sig, offs)])
    else:
        allv = np.zeros((3, 3))
        allf = np.zeros((0, 3), dtype=np.int64)
    mn, mx = allv.min(axis=0), allv.max(axis=0)
    ext = (mx - mn).astype(float)
    diag = float(np.linalg.norm(ext))
    shard_mass = sum(c["faces"] for c in sig
                     if np.all(c["mesh"].extents / np.maximum(ext, 1e-12)
                               >= SHARD_AXIS_FRAC))
    boundary = sum(c["boundary"] for c in sig + tiny)
    ue = sum(c["unique_edges"] for c in sig + tiny)
    bfrac = boundary / ue if ue else 1.0
    bodies = cluster_bodies(sig, diag) if sig else []
    hull, sph = hull_metrics(allv)
    area_total = float(sum(c["mesh"].area for c in sig + tiny))
    roundness = area_total / hull.area if hull.area else None
    plan_y = float(max(ext[0], ext[2]))
    ph_yup = plan_y / float(ext[1]) if ext[1] > 0 else None
    srt = np.sort(ext)[::-1]
    ph_best = float(srt[0] / srt[2]) if srt[2] > 0 else None
    tex = {}
    if j:
        tex["gltf_images"] = sorted(os.path.basename(i.get("uri", ""))
                                     for i in j.get("images", []))
    mp = os.path.join(os.path.dirname(gltf_path), "meta.json")
    if os.path.exists(mp):
        with open(mp) as fh:
            meta = json.load(fh)
        tex["maps_available"] = sorted((meta.get("maps_available") or {}).keys())
    else:
        tex["maps_available"] = sorted(
            os.path.basename(p) for p in glob.glob(
                os.path.join(os.path.dirname(gltf_path), "textures", "*")))
    has_normal = any("nor" in k.lower() for k in
                     tex.get("maps_available", [])
                     + [x.lower() for x in tex.get("gltf_images", [])])
    res = dict(
        name=name,
        path=os.path.relpath(gltf_path, REPO),
        nodes=len(parts),
        nodes_identity=nodes_identity,
        lod_nodes_excluded=excluded,
        faces=tot,
        verts=int(sum(len(c["mesh"].vertices) for c in sig + tiny)),
        components_total=len(sig) + len(tiny),
        components_significant=len(sig),
        components_tiny=len(tiny),
        tiny_component_max_faces=max((c["faces"] for c in tiny), default=0),
        bodies=len(bodies),
        body_faces_shares=[r6(b["faces"] / tot) if tot else None
                           for b in bodies],
        watertight_any=bool(any(c["watertight"] for c in sig)),
        largest_component=dict(
            faces=sig[0]["faces"],
            watertight=sig[0]["watertight"],
            euler=sig[0]["euler"],
            boundary_edges=sig[0]["boundary"],
            nonmanifold_edges=sig[0]["nonmanifold"],
        ) if sig else None,
        union_boundary_edge_frac=r6(bfrac),
        euler_largest_genus_proxy=r6((2 - sig[0]["euler"]) / 2.0) if sig
        else None,
        bbox_min=[r6(x) for x in mn],
        bbox_max=[r6(x) for x in mx],
        extents=[r6(x) for x in ext],
        plan_height_ratio_yup=r6(ph_yup),
        plan_height_ratio_best=r6(ph_best),
        hull_volume=r6(hull.volume),
        hull_area=r6(hull.area),
        mesh_area=r6(area_total),
        hull_sphericity=r6(sph),
        roundness_vs_hull=r6(roundness),
        shard_cloud_mass_frac=r6(shard_mass / tot if tot else 0.0),
        maps=tex,
        has_normal_map=bool(has_normal),
    )
    res["_sil"] = (allv, allf)
    return res


def verdict(res):
    reasons = []
    if res["components_total"] == 0:
        reasons.append("empty")
    if res["bodies"] != 1:
        reasons.append(f"{res['bodies']} spatial bodies, not one closed shell")
    elif res["body_faces_shares"] and \
            res["body_faces_shares"][0] < BIG_BODY_SHARE:
        reasons.append("dominant body carries <80% of face mass")
    if res["union_boundary_edge_frac"] is not None and \
            res["union_boundary_edge_frac"] > BOUNDARY_FRAC_MAX:
        reasons.append(f"open shell: union boundary edge fraction "
                       f"{res['union_boundary_edge_frac']} > "
                       f"{BOUNDARY_FRAC_MAX}")
    if res["components_total"] > 3 and res["bodies"] > 1:
        reasons.append(f"{res['components_total']} disconnected components "
                       f"across {res['bodies']} bodies (>3 law)")
    if (res["nodes"] >= SHARD_MIN_PARTS
            or res["components_significant"] >= SHARD_MIN_PARTS) \
            and res["shard_cloud_mass_frac"] >= SHARD_MASS_FRAC:
        reasons.append("shard cloud: parts span the whole bbox volume "
                       f"(mass frac {res['shard_cloud_mass_frac']}) - "
                       "reef_scan failure mode")
    ph = res["plan_height_ratio_yup"]
    if ph is not None and ph > SLAB_PLAN_HEIGHT_MAX:
        note = ""
        if res["plan_height_ratio_best"] is not None and \
                res["plan_height_ratio_best"] <= SLAB_PLAN_HEIGHT_MAX:
            note = (f" (re-orientable: best-orientation ratio "
                    f"{res['plan_height_ratio_best']})")
        reasons.append(f"slab: plan/height {ph} > "
                       f"{SLAB_PLAN_HEIGHT_MAX}{note}")
    if not res["has_normal_map"]:
        reasons.append("no normal map available")
    res["verdict"] = "REJECT" if reasons else "PASS"
    res["reject_reasons"] = reasons


def iou_views(a, b):
    inter = np.logical_and(a, b).sum(axis=(1, 2)).astype(float)
    union = np.logical_or(a, b).sum(axis=(1, 2)).astype(float)
    return [r6(i / u) if u else None for i, u in zip(inter, union)]


def c1_proxy(res, base_alpha, base_prof, base):
    allv, allf = res.pop("_sil")
    views = [0.0, math.pi / 2, math.pi, 3 * math.pi / 2]
    alpha = scanlines_alpha(allv, allf, views)
    ious = iou_views(alpha, base_alpha)
    finite = [i for i in ious if i is not None]
    prof = front_profile(alpha[2])
    out = dict(view_ious=ious,
               mean_iou=r6(sum(finite) / len(finite)) if finite else None,
               silhouette_distance=None,
               front_profile_cosine_distance=None,
               feature_distance=None)
    out["silhouette_distance"] = r6(1 - sum(finite) / len(finite)) \
        if finite else None
    if prof is not None and base_prof is not None:
        dp = float(np.dot(prof, base_prof)
                   / (np.linalg.norm(prof) * np.linalg.norm(base_prof)))
        out["front_profile_cosine_distance"] = r6(1 - dp)
    fa = np.concatenate([
        np.array(res["extents"]) / max(np.array(res["extents"])),
        [res["hull_sphericity"] or 0.0, res["roundness_vs_hull"] or 0.0]])
    fb = np.concatenate([
        np.array(base["extents"]) / max(np.array(base["extents"])),
        [base["hull_sphericity"] or 0.0, base["roundness_vs_hull"] or 0.0]])
    out["feature_distance"] = r6(float(np.linalg.norm(fa - fb)))
    res["c1_vs_rock_09"] = out


def main():
    out_path = sys.argv[1] if len(sys.argv) > 1 else \
        "/tmp/opencode/reef06a/boulder_intake_report.json"
    targets = [(os.path.basename(os.path.dirname(g)), g)
               for g in sorted(glob.glob(os.path.join(INTAKE_DIR, "*", "*.gltf")))
               if os.path.basename(os.path.dirname(g)) != BASELINE_NAME]
    baseline_res = vet_asset(BASELINE_NAME, BASELINE)
    verdict(baseline_res)
    results = []
    for name, path in targets:
        res = vet_asset(name, path)
        verdict(res)
        results.append(res)
    views = [0.0, math.pi / 2, math.pi, 3 * math.pi / 2]
    bv, bf = baseline_res["_sil"]
    base_alpha = scanlines_alpha(bv, bf, views)
    base_prof = front_profile(base_alpha[2])
    base = {k: baseline_res[k] for k in ("extents", "hull_sphericity",
                                         "roundness_vs_hull")}
    c1_proxy(baseline_res, base_alpha, base_prof, base)
    for res in results:
        c1_proxy(res, base_alpha, base_prof, base)
    report = dict(
        laws=dict(
            shard_min_parts=SHARD_MIN_PARTS,
            shard_axis_frac=SHARD_AXIS_FRAC,
            shard_mass_frac=SHARD_MASS_FRAC,
            boundary_frac_max=BOUNDARY_FRAC_MAX,
            slab_plan_height_max=SLAB_PLAN_HEIGHT_MAX,
            calibration_note="reef_head.glb shard calibration (2026-11-22): "
                             "46 parts, 100% of mass at min-axis bbox "
                             "fraction >=0.60; rock_09 patches max 0.46.",
            c1_proxy_limits="bbox-normalized even-odd scanline silhouettes "
                             "at yaw 0/90/180/270; scale/translation "
                             "invariant but AUTHORING-YAW DEPENDENT; ignores "
                             "pigment and relief; convex-ish blobs score "
                             "similar. Queue signal only - the 0.90 IoU "
                             "clone gate stays in reef_density_probe.",
        ),
        assets=sorted([baseline_res] + results, key=lambda r: r["name"]),
    )
    with open(out_path, "w") as fh:
        json.dump(report, fh, indent=2, sort_keys=True)
    print("wrote", out_path)
    for res in report["assets"]:
        print("%-24s %-6s bodies=%s comps=%-3s ph=%-6s bnd=%-8s sph=%-6s "
              "c1=%.3f" % (
                  res["name"], res["verdict"], res["bodies"],
                  res["components_total"], res["plan_height_ratio_yup"],
                  res["union_boundary_edge_frac"], res["hull_sphericity"],
                  res["c1_vs_rock_09"]["silhouette_distance"] or -1))


if __name__ == "__main__":
    main()
