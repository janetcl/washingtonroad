#!/usr/bin/env python3
"""Validate glTF trees against botanical species references.

Pure Python + NumPy. Measures what a player reads from a tree
silhouette and gates it against data/species_ref.json:

  grounding       abs(min_y) <= 0.05 m (or explicit --root-depth)
  height          species range (x --stylized-scale, slack for young
                  trees, or --height-range override)
  crown base      height fraction where the crown begins
  profile         10-band crown-radius profile; FAIL if max band
                  error > 0.30
  apex            Conical species: top band <= 0.30 x widest band
  branch curve    SVD center-line per stem (connected components or
                  stem_id): FAIL if median path/chord < 1.010 or
                  >60% of stems are straight
  budget          triangle count <= --max-tris (default 15000)
  variants        >= 3 distinct meshes (bounding/vertex hashes)

Branch stems come from generator-emitted branches.json polylines when
given, else from mesh connected components / stem_id attributes. A
merged single-component mesh has no recoverable stems; the check then
warns instead of guessing.

Usage:
    gltf_tree_check.py MODEL.gltf --species spruce \
        [--species-ref data/species_ref.json] [--max-tris 15000] \
        [--variants dir/] [--out report.json]

Exit codes: 0 = PASS, 1 = FAIL, 2 = bad args.
"""
import argparse
import glob
import hashlib
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gltfutil import GltfError, load_model  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_REF = os.path.join(HERE, "..", "data", "species_ref.json")
STRAIGHT = 1.01
FAIL_BELOW = 1.010
FAIL_SHARE = 0.60
WARN_BELOW = 1.013
MIN_LEVELS = 3


def measure_tree(model):
    pos = model["positions"]
    bmin, bmax = model["bounds_min"], model["bounds_max"]
    height = float(bmax[1] - bmin[1])
    band_h = height / 10 if height > 0 else 1.0
    low = pos[pos[:, 1] < bmin[1] + band_h]
    axis = low.mean(axis=0) if len(low) else pos.mean(axis=0)
    radius = np.hypot(pos[:, 0] - axis[0], pos[:, 2] - axis[2])
    profile = []
    for i in range(10):
        lo = bmin[1] + i * band_h
        hi = lo + band_h
        m = (pos[:, 1] >= lo) & (pos[:, 1] < hi if i < 9
                                 else pos[:, 1] <= hi)
        profile.append(float(radius[m].max()) if m.any() else 0.0)
    max_r = max(profile) or 1.0
    profile = [r / max_r for r in profile]
    crown_base = 1.0
    for i, r in enumerate(profile):
        if r >= 0.25:
            crown_base = i / 10
            break
    return {
        "height_m": round(height, 3),
        "min_y": round(float(bmin[1]), 4),
        "crown_width_m": round(2 * max_r, 3),
        "crown_ratio": round(2 * max_r / height, 3) if height else 0.0,
        "crown_base_frac": crown_base,
        "profile10": [round(r, 3) for r in profile],
        "tri_count": model["tri_count"],
    }


def check_tree(measure, species, args):
    failures = []
    if measure["min_y"] > 0.05 or measure["min_y"] < -args.root_depth:
        failures.append(
            f"grounding: min_y {measure['min_y']} m outside "
            f"[-{args.root_depth}, 0.05]")
    if args.height_range:
        lo, hi = (float(v) for v in args.height_range.split(","))
    else:
        lo, hi = (v * args.stylized_scale for v in species["height_m"])
        lo, hi = lo * args.height_slack_lo, hi * args.height_slack_hi
    if not lo <= measure["height_m"] <= hi:
        failures.append(
            f"height {measure['height_m']} m outside {lo:.1f}-{hi:.1f} m")
    lo, hi = species["crown_base_frac"]
    if not lo - 0.15 <= measure["crown_base_frac"] <= hi + 0.15:
        failures.append(
            f"crown base at {measure['crown_base_frac']} of height, "
            f"expected {lo}-{hi}")
    errs = np.abs(np.array(measure["profile10"])
                  - np.array(species["profile10"], dtype=np.float64))
    max_err = float(errs.max())
    if max_err > args.max_profile_err:
        failures.append(
            f"silhouette profile max band error {max_err:.3f} > "
            f"{args.max_profile_err} (band {int(errs.argmax())}: "
            f"{measure['profile10'][int(errs.argmax())]} vs "
            f"{species['profile10'][int(errs.argmax())]})")
    if species.get("crown_shape") == "Conical":
        top = measure["profile10"][9]
        if top > 0.30:
            failures.append(
                f"blunt apex: top band {top} of widest band "
                "(conical species must come to a point, <= 0.30)")
    if args.max_tris and measure["tri_count"] > args.max_tris:
        failures.append(f"{measure['tri_count']} tris > budget "
                        f"{args.max_tris}")
    return failures, round(max_err, 4)


def centerline_metrics(pts):
    """path/chord and turn rate for one center-line polyline."""
    pts = np.asarray(pts, dtype=np.float64)
    segs = np.diff(pts, axis=0)
    lengths = np.linalg.norm(segs, axis=1)
    path_len = float(lengths.sum())
    chord = float(np.linalg.norm(pts[-1] - pts[0]))
    if chord <= 0 or path_len <= 0:
        return None
    turn = 0.0
    for i in range(1, len(segs)):
        a, b = segs[i - 1], segs[i]
        denom = np.linalg.norm(a) * np.linalg.norm(b)
        if denom > 0:
            cosang = np.clip(float(a @ b) / denom, -1, 1)
            turn += math.degrees(math.acos(cosang))
    return {"ratio": path_len / chord,
            "turn_deg_per_m": turn / path_len if path_len else 0.0,
            "span": chord}


def stem_metrics(pts):
    """SVD center-line metrics for one stem point set (span >= 0.5 m)."""
    pts = np.asarray(pts, dtype=np.float64)
    if len(pts) < 4:
        return None
    center = pts.mean(axis=0)
    _u, _s, vt = np.linalg.svd(pts - center, full_matrices=False)
    axis = vt[0]
    proj = (pts - center) @ axis
    span = float(proj.max() - proj.min())
    if span < 0.5:
        return None
    nb = max(6, min(40, int(span / 0.2)))
    edges = np.linspace(proj.min(), proj.max(), nb + 1)
    line = []
    for i in range(nb):
        m = (proj >= edges[i]) & (proj < edges[i + 1] if i < nb - 1
                                  else proj <= edges[i + 1])
        if m.any():
            line.append(pts[m].mean(axis=0))
    if len(line) < 3:
        return None
    metrics = centerline_metrics(np.array(line))
    if metrics is None:
        return None
    radial = np.linalg.norm((pts - center)
                            - np.outer(proj, axis), axis=1)
    metrics["radius"] = float(radial.mean())
    metrics["span"] = span
    return metrics


def branch_gate(metrics_list):
    failures, warnings = [], []
    usable = [m for m in metrics_list if m]
    if len(usable) < MIN_LEVELS:
        warnings.append(
            f"branch curvature: only {len(usable)} stem(s) with "
            f"span >= 0.5 m (< {MIN_LEVELS} levels); emit branches.json "
            "or stem_id from the generator to gate curvature")
        return failures, warnings, None
    ratios = np.array([m["ratio"] for m in usable])
    median = float(np.median(ratios))
    straight_share = float((ratios < STRAIGHT).mean())
    thickest = sorted(usable, key=lambda m: -m.get("radius", 0))
    thick_n = max(5, len(usable) // 7)
    thick_share = float(np.mean(
        [m["ratio"] < STRAIGHT for m in thickest[:thick_n]]))
    if median < FAIL_BELOW:
        failures.append(
            f"branch curvature: median path/chord {median:.4f} < "
            f"{FAIL_BELOW} (straight-cylinder limbs)")
    if straight_share > FAIL_SHARE or thick_share > FAIL_SHARE:
        failures.append(
            f"branch curvature: {straight_share:.0%} of stems "
            f"straight (thickest {thick_share:.0%}; limit "
            f"{FAIL_SHARE:.0%})")
    if not failures and median < WARN_BELOW:
        warnings.append(
            f"branch curvature: median path/chord {median:.4f} "
            f"below warn threshold {WARN_BELOW}")
    return failures, warnings, round(median, 4)


def check_branches(path):
    with open(path, encoding="utf-8") as f:
        branches = json.load(f)
    metrics = []
    for branch in branches:
        m = centerline_metrics(np.array(branch, dtype=np.float64))
        if m and m["span"] >= 0.5:
            m["radius"] = 0.0
            metrics.append(m)
    return branch_gate(metrics)


def mesh_hash(model):
    rounded = np.round(model["positions"], 3)
    return hashlib.sha256(rounded.tobytes()).hexdigest()[:16]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("models", nargs="+")
    ap.add_argument("--species", required=True)
    ap.add_argument("--species-ref", "--ref", dest="ref",
                    default=DEFAULT_REF)
    ap.add_argument("--variants", nargs="?", const=True, default=None,
                    help="variant set: a directory, or flag for the "
                         "positional models")
    ap.add_argument("--branches", help="branches.json polylines")
    ap.add_argument("--max-tris", type=int, default=15000)
    ap.add_argument("--max-profile-err", type=float, default=0.30)
    ap.add_argument("--max-profile-l1", type=float, default=None,
                    help="(legacy alias: also gate mean band error)")
    ap.add_argument("--height-range", help="lo,hi metres override")
    ap.add_argument("--root-depth", type=float, default=0.05,
                    help="allowed min_y below ground, metres")
    ap.add_argument("--stylized-scale", type=float, default=1.0,
                    help="world stylization factor for height ranges")
    ap.add_argument("--height-slack-lo", type=float, default=0.6)
    ap.add_argument("--height-slack-hi", type=float, default=1.15)
    ap.add_argument("--min-branch-curve", type=float, default=FAIL_BELOW,
                    help="(legacy; SVD gate uses FAIL_BELOW)")
    ap.add_argument("--out", help="write JSON report to this file")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    with open(args.ref, encoding="utf-8") as f:
        ref = json.load(f)["species"]
    if args.species not in ref:
        print(f"error: unknown species {args.species}; "
              f"known: {', '.join(sorted(ref))}", file=sys.stderr)
        return 2
    species = ref[args.species]
    paths = []
    for p in args.models:
        if os.path.isdir(p):
            paths.extend(sorted(glob.glob(os.path.join(p, "*.gltf"))
                                + glob.glob(os.path.join(p, "*.glb"))))
        else:
            paths.extend(sorted(glob.glob(p)) if any(c in p for c in "*?[")
                         else [p])
    variant_paths = None
    if isinstance(args.variants, str):
        variant_paths = sorted(
            glob.glob(os.path.join(args.variants, "*.gltf"))
            + glob.glob(os.path.join(args.variants, "*.glb")))
        paths = variant_paths or paths
    if not paths:
        print("error: no models", file=sys.stderr)
        return 2

    reports, failures, warnings = [], [], []
    models = {}
    for path in paths:
        try:
            model = load_model(path)
        except (GltfError, OSError, KeyError, IndexError) as exc:
            print(f"error: {path}: {exc}", file=sys.stderr)
            return 2
        models[path] = model
        measure = measure_tree(model)
        tree_failures, max_err = check_tree(measure, species, args)
        if args.max_profile_l1 is not None:
            l1 = float(np.mean(np.abs(
                np.array(measure["profile10"])
                - np.array(species["profile10"], dtype=np.float64))))
            if l1 > args.max_profile_l1:
                tree_failures.append(
                    f"silhouette profile L1 {l1:.3f} > "
                    f"{args.max_profile_l1}")
        measure["file"] = path
        measure["profile_max_err"] = max_err
        measure["mesh_hash"] = mesh_hash(model)
        measure["failures"] = tree_failures
        reports.append(measure)
        failures.extend(f"{path}: {f}" for f in tree_failures)

    branch_median = None
    if args.branches:
        bf, bw, branch_median = check_branches(args.branches)
        failures.extend(bf)
        warnings.extend(bw)
    else:
        metrics = []
        for model in models.values():
            for stem in model.get("stems", []):
                m = stem_metrics(stem)
                # Wood stems only: a merged crown/trunk component has
                # metre-scale radius and is not a limb.
                if m and m["radius"] <= 0.35:
                    metrics.append(m)
        if len(models) == 1:
            bf, bw, branch_median = branch_gate(metrics)
            failures.extend(bf)
            warnings.extend(bw)
        elif metrics:
            bf, bw, branch_median = branch_gate(metrics)
            failures.extend(bf)
            warnings.extend(bw)

    if args.variants:
        hashes = {r["mesh_hash"] for r in reports}
        if len(reports) < 3 or len(hashes) < 3:
            failures.append(
                f"variants: need >= 3 distinct meshes, got "
                f"{len(reports)} model(s) / {len(hashes)} distinct "
                "hash(es)")

    report = {"species": args.species, "trees": reports,
              "branch_median_ratio": branch_median,
              "warnings": warnings, "failures": failures}
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=1)
    if args.json:
        print(json.dumps(report, indent=1))
    else:
        for r in reports:
            print(f"{r['file']}: h {r['height_m']} m ratio "
                  f"{r['crown_ratio']} base {r['crown_base_frac']} "
                  f"profile max err {r['profile_max_err']}")
        for w in warnings:
            print(f"WARN: {w}")
        for fail in failures:
            print(f"FAIL: {fail}")
        print("PASS" if not failures else "GATE FAILED")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
