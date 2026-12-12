#!/usr/bin/env python3
"""Audit a heightmap world: spikes, stair-steps, slopes, water, grounding.

Pure Python + Pillow + NumPy. Coordinates are metres, +Y up: ground
plane is XZ, height is Y. Heightmap image row 0 maps to minimum Z
unless --flip-z; --origin center places (0,0) at the world centre.

Checks:
  spikes     cells deviating from their 3x3 median (bad sculpt strokes)
  terraces   8-bit stair-steps: equal-height runs ending in >=1 m jumps
  slopes     gradient statistics; optional path polylines gated at 34 deg
  water      bed carved below the surface, banks containing it, no
             surface steps along a strip
  entities   floating/sunk props, corner grounding, per-kind scale
             outliers (the 10x river boulder), dry-land connectivity

Water JSON accepts these shapes:
  {"strips": [{"points": [[x, z, y, width], ...]}]}     (carved ribbons:
             y is the absolute surface height, bed must sit below it)
  {"strips": [{"points": [[x, z, width, lift], ...]}]}  (draped ribbons:
             surface = carved bed + lift; auto-detected when the 4th
             element is a small lift and the 3rd a width, or forced
             with --water-mode draped)
  {"level": y, "polygons": [[[x, z], ...]]}             (lakes/ponds)
  {"segments": [{"points": [[x, z], ...], "level": y}]} (generic)

Entities JSON: [{"name": ..., "kind": "rock", "x": ..., "z": ...,
"y": optional, "radius": m, "height": m}]. Paths JSON: a list of
polylines, each a list of [x, z] points.

Usage:
    terrain_audit.py --heightmap heightmap.png --world-size 2200 \
        --height-scale 900 --origin center --water water.json \
        --entities entities.json

Exit codes: 0 = pass, 1 = gate failed, 2 = bad input.
"""
import argparse
import json
import math
import os
import sys
from collections import deque

import numpy as np
from PIL import Image


def load_heightmap(path, height_scale, encoding="auto"):
    if path.lower().endswith(".npy"):
        arr = np.load(path).astype(np.float64)
        return arr, 0
    with Image.open(path) as im:
        arr = np.asarray(im).astype(np.float64)
    if arr.ndim == 3 and arr.shape[2] >= 3:
        # 16-bit height packed across R (high byte) and G (low byte),
        # B unused: auto-detected when B is uniformly zero and R != G.
        packed = encoding == "rg16" or (
            encoding == "auto" and arr[..., 2].max() == 0
            and not np.array_equal(arr[..., 0], arr[..., 1]))
        if packed:
            v16 = arr[..., 0] * 256 + arr[..., 1]
            return v16 / 65535.0 * height_scale, 65536
        arr = arr[..., 0]
    maxval = 65535.0 if arr.max() > 255 else 255.0
    levels = 65536 if maxval > 255 else 256
    return arr / maxval * height_scale, levels


class Terrain:
    def __init__(self, heights, world_w, world_d, origin, flip_z):
        self.h = heights
        self.rows, self.cols = heights.shape
        self.cell_x = world_w / max(self.cols - 1, 1)
        self.cell_z = world_d / max(self.rows - 1, 1)
        self.ox = -world_w / 2 if origin == "center" else 0.0
        self.oz = -world_d / 2 if origin == "center" else 0.0
        self.flip_z = flip_z
        self.world_w, self.world_d = world_w, world_d

    def sample(self, x, z):
        u = (x - self.ox) / self.world_w * (self.cols - 1)
        v = (z - self.oz) / self.world_d * (self.rows - 1)
        if self.flip_z:
            v = (self.rows - 1) - v
        u = min(max(u, 0.0), self.cols - 1.001)
        v = min(max(v, 0.0), self.rows - 1.001)
        x0, y0 = int(u), int(v)
        fx, fy = u - x0, v - y0
        h = self.h
        return float(h[y0, x0] * (1 - fx) * (1 - fy)
                     + h[y0, x0 + 1] * fx * (1 - fy)
                     + h[y0 + 1, x0] * (1 - fx) * fy
                     + h[y0 + 1, x0 + 1] * fx * fy)

    def sample_max(self, x, z):
        """Max of the four surrounding texels (mesh vertices), which
        bilinear sampling underestimates at ridge peaks."""
        u = (x - self.ox) / self.world_w * (self.cols - 1)
        v = (z - self.oz) / self.world_d * (self.rows - 1)
        if self.flip_z:
            v = (self.rows - 1) - v
        u = min(max(u, 0.0), self.cols - 1.001)
        v = min(max(v, 0.0), self.rows - 1.001)
        x0, y0 = int(u), int(v)
        return float(self.h[y0:y0 + 2, x0:x0 + 2].max())

    def inside(self, x, z):
        return (self.ox <= x <= self.ox + self.world_w
                and self.oz <= z <= self.oz + self.world_d)


def median3(h):
    padded = np.pad(h, 1, mode="edge")
    stack = np.stack([padded[dy:dy + h.shape[0], dx:dx + h.shape[1]]
                      for dy in range(3) for dx in range(3)])
    return np.median(stack, axis=0)


def terrace_stats(h, quantum_m):
    """Cells in equal-height runs (>=4) ending in a jump, on slopes."""
    terraced = np.zeros(h.shape, dtype=bool)
    jumps = []
    for axis in (0, 1):
        moved = np.moveaxis(h, axis, 0)
        tmask = np.zeros(moved.shape, dtype=bool)
        # Local range over a 5-wide window along the run axis.
        for row in range(moved.shape[0]):
            line = moved[row]
            start = 0
            for i in range(1, len(line) + 1):
                if i == len(line) or line[i] != line[start]:
                    run_len = i - start
                    if run_len >= 4:
                        before = line[start - 1] if start > 0 else line[start]
                        after = line[i] if i < len(line) else line[start]
                        jump = max(abs(line[start] - before),
                                   abs(after - line[start]))
                        lo = max(0, start - 3)
                        hi = min(len(line), i + 3)
                        local_range = line[lo:hi].max() - line[lo:hi].min()
                        if jump >= 0.8 * quantum_m and local_range > 2.5 * quantum_m:
                            tmask[row, start:i] = True
                            jumps.append(float(jump))
                    start = i
        terraced |= np.moveaxis(tmask, 0, axis)
    frac = float(terraced.mean())
    worst = float(np.median(jumps)) if jumps else 0.0
    return frac, worst


def parse_water(data, default_level, mode="auto"):
    """Normalize to (strips, polygons, level, draped).

    Carved strip point: (x, z, surface_y, width). Draped strip point:
    (x, z, width, lift) with surface = bed + lift.
    """
    strips, polygons, level = [], [], default_level
    draped = mode == "draped"
    if isinstance(data, dict) and "strips" in data:
        if mode == "auto" and data["strips"]:
            sample = [p for s in data["strips"] for p in s["points"][:5]
                      if len(p) > 3]
            if sample:
                med2 = float(np.median([p[2] for p in sample]))
                med3 = float(np.median([p[3] for p in sample]))
                # Draped: element 3 is a width, element 4 a lift of at
                # most a few metres, widths several times the lift.
                # Carved: element 3 is an absolute surface height.
                draped = med3 <= 3.0 and med2 >= 3 * med3
        for s in data["strips"]:
            pts = []
            for p in s["points"]:
                x, z = float(p[0]), float(p[1])
                if draped:
                    w = float(p[2]) if len(p) > 2 else 2.0
                    lift = float(p[3]) if len(p) > 3 else 0.3
                    pts.append((x, z, w, lift))
                else:
                    y = float(p[2]) if len(p) > 2 else default_level
                    w = float(p[3]) if len(p) > 3 else 2.0
                    pts.append((x, z, y, w))
            strips.append(pts)
    elif isinstance(data, dict) and "segments" in data:
        for s in data["segments"]:
            y = float(s.get("level", default_level))
            w = float(s.get("width", 2.0))
            strips.append([(float(p[0]), float(p[1]), y, w)
                           for p in s["points"]])
    elif isinstance(data, dict) and "polygons" in data:
        level = float(data.get("level", default_level))
        polygons = [[(float(p[0]), float(p[1])) for p in poly]
                    for poly in data["polygons"]]
    elif isinstance(data, list):
        strips = [[(float(p[0]), float(p[1]), default_level, 2.0)
                   for p in data]]
    return strips, polygons, level, draped


def in_polygon(x, z, poly):
    inside = False
    n = len(poly)
    for i in range(n):
        x1, z1 = poly[i]
        x2, z2 = poly[(i + 1) % n]
        if (z1 > z) != (z2 > z) and \
                x < (x2 - x1) * (z - z1) / (z2 - z1) + x1:
            inside = not inside
    return inside


def check_water_draped(terrain, strips, args, exempt=()):
    """Draped ribbons: surface = bed + lift. Gate lift range and bank
    containment; surface steps and edge hanging are warnings (falls and
    runtime bank clipping legitimately produce both). Samples inside an
    exempt polygon (a lake the strip runs under) skip bank/hanging."""
    failures, warnings = [], []
    stats = {"bed_violations": 0, "bank_violations": 0,
             "surface_steps": 0, "hanging_edges": 0, "samples": 0,
             "draped": True, "warnings": warnings}
    cell = max(terrain.cell_x, terrain.cell_z)
    for si, strip in enumerate(strips):
        prev_surface = None
        for i, (x, z, w, lift) in enumerate(strip):
            if not 0 < lift <= args.max_lift:
                failures.append(
                    f"water strip {si} at ({x:.0f},{z:.0f}): lift "
                    f"{lift} m outside (0, {args.max_lift}]")
            bed = terrain.sample(x, z)
            surface = bed + lift
            if prev_surface is not None and \
                    abs(surface - prev_surface) > max(
                        args.max_water_step, 2.5):
                stats["surface_steps"] += 1
            prev_surface = surface
            if i % 3:
                continue
            stats["samples"] += 1
            if any(in_polygon(x, z, poly) for poly in exempt):
                continue
            j = min(i + 1, len(strip) - 1)
            k = max(i - 1, 0)
            dx, dz = strip[j][0] - strip[k][0], strip[j][1] - strip[k][1]
            norm = math.hypot(dx, dz) or 1.0
            px, pz = -dz / norm, dx / norm
            for sign in (1, -1):
                ex, ez = x + sign * px * w / 2, z + sign * pz * w / 2
                if terrain.inside(ex, ez) and \
                        surface - terrain.sample(ex, ez) > args.hang_tol:
                    stats["hanging_edges"] += 1
                    break
            # Containment: scan outward from the edge for terrain at or
            # above the surface (a raised bank ridge counts; a fixed
            # offset sample false-positives inside the channel slope).
            for sign in (1, -1):
                contained = False
                best = None
                off = w / 2
                limit = w / 2 + max(16.0, 8 * cell)
                while off <= limit:
                    bx, bz = x + sign * px * off, z + sign * pz * off
                    if not terrain.inside(bx, bz):
                        contained = True
                        break
                    hgt = terrain.sample_max(bx, bz)
                    best = hgt if best is None else max(best, hgt)
                    if hgt >= surface - args.bank_tol:
                        contained = True
                        break
                    off += cell / 2
                if not contained:
                    stats["bank_violations"] += 1
                    if len(failures) < 8:
                        failures.append(
                            f"water strip {si} at ({x:.0f},{z:.0f}): no "
                            f"containing bank within {limit:.0f} m "
                            f"(best {best:.2f} m vs surface "
                            f"{surface:.2f} m; leak/undercut)")
                    break
    if stats["surface_steps"]:
        warnings.append(
            f"water: {stats['surface_steps']} surface step(s) > "
            f"{args.max_water_step} m (falls or unclipped joints?)")
    if stats["hanging_edges"]:
        warnings.append(
            f"water: {stats['hanging_edges']} sampled edge(s) hang > "
            f"{args.hang_tol} m above ground (runtime bank clipping "
            "must cover these)")
    return failures, stats


def check_water(terrain, strips, polygons, level, args):
    """Carved water: bed below surface, shore boundary in contact
    (FAIL if >0.5% of boundary vertices have ground below the surface
    by >0.002 m — floating/cut edge), ribbons never rise uphill."""
    failures, stats = [], {"bed_violations": 0, "bank_violations": 0,
                           "surface_steps": 0, "samples": 0,
                           "shore_vertices": 0, "shore_undercut": 0}
    for si, strip in enumerate(strips):
        prev_y = None
        for i, (x, z, y, w) in enumerate(strip):
            if prev_y is not None and y > prev_y + 0.02:
                stats["surface_steps"] += 1
                if len(failures) < 5:
                    failures.append(
                        f"water strip {si} at ({x:.0f},{z:.0f}): ribbon "
                        f"rises uphill {prev_y:.2f} -> {y:.2f} m")
            prev_y = y
            stats["samples"] += 1
            bed = terrain.sample(x, z)
            if bed > y + args.bed_tol:
                stats["bed_violations"] += 1
                if len(failures) < 5:
                    failures.append(
                        f"water strip {si} at ({x:.0f},{z:.0f}): bed "
                        f"{bed:.2f} m is above surface {y:.2f} m "
                        "(water tears/dries here)")
            j = min(i + 1, len(strip) - 1)
            k = max(i - 1, 0)
            dx, dz = strip[j][0] - strip[k][0], strip[j][1] - strip[k][1]
            norm = math.hypot(dx, dz) or 1.0
            px, pz = -dz / norm, dx / norm
            for sign in (1, -1):
                bx, bz = x + sign * px * w / 2, z + sign * pz * w / 2
                if not terrain.inside(bx, bz):
                    continue
                stats["shore_vertices"] += 1
                if terrain.sample(bx, bz) < y - 0.002:
                    stats["shore_undercut"] += 1
    for pi, poly in enumerate(polygons):
        for x, z in poly:
            stats["samples"] += 1
            stats["shore_vertices"] += 1
            bed = terrain.sample(x, z)
            if bed > level + args.bed_tol:
                stats["bed_violations"] += 1
                if len(failures) < 5:
                    failures.append(
                        f"water polygon {pi} edge ({x:.0f},{z:.0f}): bed "
                        f"{bed:.2f} m above level {level:.2f} m")
            if bed < level - 0.002:
                stats["shore_undercut"] += 1
    if stats["shore_vertices"]:
        frac = stats["shore_undercut"] / stats["shore_vertices"]
        stats["shore_undercut_frac"] = round(frac, 5)
        stats["bank_violations"] = stats["shore_undercut"]
        if frac > 0.005:
            failures.append(
                f"water shore: {frac:.1%} of boundary vertices "
                f"undercut (ground below surface by >0.002 m; "
                f"allowed 0.5%)")
    return failures, stats


def check_mud(terrain, window):
    """Relief-band RMS in a close-ground window (FFT band-pass).

    Bands by wavelength: fine 0.01-0.06 m (FAIL < 0.8 mm RMS), mid
    0.06-0.40 m (FAIL < 2.5 mm), coarse 0.40-2.0 m (reported). Needs
    centimetre-scale cells; coarser heightmaps report unresolvable.
    """
    x0, z0, size_m = window
    cell = min(terrain.cell_x, terrain.cell_z)
    failures, stats = [], {}
    if cell > 0.03:
        stats["mud"] = (f"unresolvable at {cell:.2f} m cells "
                        "(needs <= 0.03 m close-ground grid)")
        return failures, stats
    n = max(16, int(size_m / cell))
    xs = x0 + np.arange(n) * terrain.cell_x
    zs = z0 + np.arange(n) * terrain.cell_z
    grid = np.array([[terrain.sample(float(x), float(z)) for x in xs]
                     for z in zs])
    yy, xx = np.mgrid[0:n, 0:n]
    plane = np.polyfit(xx.ravel(), grid.ravel(), 1)
    grid = grid - (np.polyval(plane, xx) - plane[1])
    grid = grid - grid.mean()
    win = np.outer(np.hanning(n), np.hanning(n))
    power = np.abs(np.fft.fft2(grid * win)) ** 2
    fx = np.fft.fftfreq(n, d=terrain.cell_x)
    fz = np.fft.fftfreq(n, d=terrain.cell_z)
    fmag = np.sqrt(fx[None, :] ** 2 + fz[:, None] ** 2)
    with np.errstate(divide="ignore"):
        wavelength = np.where(fmag > 0, 1.0 / np.maximum(fmag, 1e-9), 0)
    bands = {"fine": (0.01, 0.06, 0.0008), "mid": (0.06, 0.40, 0.0025),
             "coarse": (0.40, 2.0, 0.0)}
    stats["mud"] = {}
    win_power = float((win ** 2).sum())
    for name, (lo, hi, min_rms) in bands.items():
        m = (wavelength >= lo) & (wavelength < hi)
        # Parseval: band variance = sum|F|^2 / (N * sum(win^2))
        rms = float(np.sqrt(power[m].sum() / (n * n * win_power))) \
            if m.any() else 0.0
        stats["mud"][name + "_rms_mm"] = round(rms * 1000, 3)
        if min_rms and rms < min_rms:
            failures.append(
                f"mud {name} band RMS {rms * 1000:.2f} mm < "
                f"{min_rms * 1000:.1f} mm (relief too smooth at "
                f"{lo}-{hi} m wavelength)")
    return failures, stats


def check_entities(terrain, entities, args):
    failures = []
    by_kind = {}
    for e in entities:
        by_kind.setdefault(e.get("kind", "prop"), []).append(e)
    for e in entities:
        name = e.get("name", e.get("kind", "entity"))
        x, z = float(e["x"]), float(e["z"])
        if not terrain.inside(x, z):
            failures.append(f"{name}: outside terrain at ({x},{z})")
            continue
        ground = terrain.sample(x, z)
        r = float(e.get("radius", 0.5))
        yaw = math.radians(float(e.get("yaw_deg", 0.0)))
        corners = []
        for dx, dz in ((-r, -r), (r, -r), (-r, r), (r, r)):
            rx = dx * math.cos(yaw) - dz * math.sin(yaw)
            rz = dx * math.sin(yaw) + dz * math.cos(yaw)
            corners.append(terrain.sample(x + rx, z + rz))
        kind = e.get("kind", "prop")
        base_y = float(e["y"]) if "y" in e else ground
        if base_y - max(corners) > args.float_tol:
            failures.append(
                f"{name}: floating {base_y - max(corners):.2f} m above "
                f"ground at ({x:.0f},{z:.0f})")
        if kind in ("rock", "boulder", "stump"):
            hgt = float(e.get("height", 0) or 0)
            embed = min(corners) - base_y
            if base_y - min(corners) > args.float_tol:
                failures.append(
                    f"{name}: lowest corner floats "
                    f"{base_y - min(corners):.2f} m above ground")
            elif hgt > 0 and embed < 0.10 * hgt and \
                    max(corners) - min(corners) > args.float_tol:
                failures.append(
                    f"{name}: embed {embed:.2f} m is under 10% of "
                    f"height {hgt:.2f} m on a slope (sink it 10-30%)")
            if hgt > args.rock_max_height:
                failures.append(
                    f"{name}: rock height {hgt:.2f} m exceeds "
                    f"--rock-max-height {args.rock_max_height} m "
                    "(1.8 m player reference)")
        if kind == "building" and "y" in e:
            sill = base_y - max(corners)
            if sill > 0.35:
                failures.append(
                    f"{name}: sill {sill:.2f} m above grade "
                    "(> 0.35 m; add foundation/steps)")
        if "y" not in e and kind not in ("rock", "boulder", "stump"):
            spread = max(corners) - min(corners)
            if spread > args.corner_tol:
                failures.append(
                    f"{name}: footprint spans {spread:.2f} m of height "
                    f"at ({x:.0f},{z:.0f}); corners will float/sink")
        if e.get("height"):
            h = float(e["height"])
            peers = [float(p["height"]) for p in
                     by_kind[e.get("kind", "prop")] if p.get("height")]
            if len(peers) >= 3:
                med = float(np.median(peers))
                if med > 0 and (h / med > args.scale_outlier
                                or h / med < 1 / args.scale_outlier):
                    failures.append(
                        f"{name}: height {h:.2f} m is {h / med:.1f}x the "
                        f"{e.get('kind')} median {med:.2f} m "
                        "(scale outlier)")
    return failures


def check_connectivity(terrain, level, spawn, entities):
    h = terrain.h
    land = h > level
    if not land.any():
        return ["connectivity: no land above water level"]
    su = int((spawn[0] - terrain.ox) / terrain.world_w
             * (terrain.cols - 1))
    sv = int((spawn[1] - terrain.oz) / terrain.world_d
             * (terrain.rows - 1))
    if terrain.flip_z:
        sv = terrain.rows - 1 - sv
    su = min(max(su, 0), terrain.cols - 1)
    sv = min(max(sv, 0), terrain.rows - 1)
    if not land[sv, su]:
        return [f"connectivity: spawn ({spawn[0]},{spawn[1]}) is under "
                f"water level {level}"]
    seen = np.zeros_like(land)
    queue = deque([(sv, su)])
    seen[sv, su] = True
    while queue:
        cy, cx = queue.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = cy + dy, cx + dx
            if 0 <= ny < terrain.rows and 0 <= nx < terrain.cols \
                    and land[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True
                queue.append((ny, nx))
    failures = []
    for e in entities:
        x, z = float(e["x"]), float(e["z"])
        u = int((x - terrain.ox) / terrain.world_w * (terrain.cols - 1))
        v = int((z - terrain.oz) / terrain.world_d * (terrain.rows - 1))
        if terrain.flip_z:
            v = terrain.rows - 1 - v
        if 0 <= v < terrain.rows and 0 <= u < terrain.cols \
                and land[v, u] and not seen[v, u]:
            failures.append(
                f"connectivity: {e.get('name', 'entity')} at "
                f"({x:.0f},{z:.0f}) is land not reachable from spawn "
                "without crossing water")
    return failures


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--heightmap", required=True)
    ap.add_argument("--world-size", default="100",
                    help="metres, W or WxD")
    ap.add_argument("--height-scale", type=float, default=1.0,
                    help="metres at maximum heightmap value")
    ap.add_argument("--origin", choices=("corner", "center"),
                    default="corner")
    ap.add_argument("--flip-z", action="store_true")
    ap.add_argument("--height-encoding", choices=("auto", "gray", "rg16"),
                    default="auto",
                    help="rg16: 16-bit height packed in R+G channels")
    ap.add_argument("--water")
    ap.add_argument("--water-mode", choices=("auto", "carved", "draped"),
                    default="auto")
    ap.add_argument("--water-level", type=float, default=0.0)
    ap.add_argument("--max-lift", type=float, default=3.0,
                    help="draped mode: maximum surface lift above bed")
    ap.add_argument("--hang-tol", type=float, default=0.25,
                    help="draped mode: edge hanging tolerance")
    ap.add_argument("--exempt-polygons",
                    help="JSON polygons (lakes) inside which draped "
                         "bank/hanging checks are skipped")
    ap.add_argument("--entities")
    ap.add_argument("--paths")
    ap.add_argument("--spawn", help="x,z for connectivity")
    ap.add_argument("--connect-level", type=float,
                    help="water level for connectivity BFS "
                         "(default: polygon level or --water-level)")
    ap.add_argument("--spike-m", type=float, default=2.0)
    ap.add_argument("--terrace-step-m", type=float, default=1.0)
    ap.add_argument("--max-terrace-frac", type=float, default=0.02)
    ap.add_argument("--max-path-slope", type=float, default=34.0)
    ap.add_argument("--max-water-step", type=float, default=1.0)
    ap.add_argument("--bed-tol", type=float, default=0.35)
    ap.add_argument("--bank-tol", type=float, default=0.35)
    ap.add_argument("--float-tol", type=float, default=0.05)
    ap.add_argument("--corner-tol", type=float, default=0.3)
    ap.add_argument("--scale-outlier", type=float, default=3.0)
    ap.add_argument("--rock-max-height", type=float, default=4.5)
    ap.add_argument("--mud-window", help="x,z,size_m close-ground "
                                          "relief-band window")
    ap.add_argument("--out", help="write JSON report to this file")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    try:
        if "x" in args.world_size:
            ww, wd = (float(v) for v in args.world_size.split("x"))
        elif "," in args.world_size:
            ww, wd = (float(v) for v in args.world_size.split(","))
        else:
            ww = wd = float(args.world_size)
        heights, levels = load_heightmap(args.heightmap,
                                         args.height_scale,
                                         args.height_encoding)
        terrain = Terrain(heights, ww, wd, args.origin, args.flip_z)
        entities, strips, polygons, level = [], [], [], args.water_level
        draped = False
        if args.water:
            with open(args.water, encoding="utf-8") as f:
                strips, polygons, level, draped = parse_water(
                    json.load(f), args.water_level, args.water_mode)
        if args.entities:
            with open(args.entities, encoding="utf-8") as f:
                entities = json.load(f)
                if isinstance(entities, dict):
                    entities = entities.get("entities", [])
    except (OSError, ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    failures = []
    h = terrain.h
    dev = np.abs(h - median3(h))
    # Isolated spikes only: a ridge crest deviates from its 3x3 median
    # too, but its along-ridge neighbours share its height. A spike
    # stands above (or below) ALL eight neighbours.
    padded = np.pad(h, 1, mode="edge")
    neigh = np.stack([padded[dy:dy + h.shape[0], dx:dx + h.shape[1]]
                      for dy in range(3) for dx in range(3)
                      if (dy, dx) != (1, 1)])
    isolated = ((h - neigh.max(axis=0) > args.spike_m * 0.5)
                | (neigh.min(axis=0) - h > args.spike_m * 0.5))
    spike_mask = (dev > args.spike_m) & isolated
    spike_cells = int(spike_mask.sum())
    stats = {"cells": int(h.size), "levels": levels,
             "spike_cells": spike_cells,
             "max_spike_m": round(float(dev.max()), 3)}
    if spike_cells:
        worst = np.unravel_index(
            int((dev * spike_mask).argmax()), dev.shape)
        failures.append(
            f"spikes: {spike_cells} cell(s) deviate > {args.spike_m} m "
            f"from 3x3 median (worst {dev.max():.2f} m at row "
            f"{worst[0]}, col {worst[1]})")
    if levels and levels <= 256:
        quantum = args.height_scale / 255.0
        frac, worst_step = terrace_stats(h, quantum)
        stats["terrace_frac"] = round(frac, 5)
        stats["terrace_median_jump_m"] = round(worst_step, 3)
        stats["quantum_m"] = round(quantum, 4)
        if frac > args.max_terrace_frac and \
                worst_step >= args.terrace_step_m:
            failures.append(
                f"terraces: {frac:.1%} of cells in 8-bit stair-steps "
                f"with median jump {worst_step:.2f} m; use a 16-bit "
                "heightmap or smooth the steps")
    gy, gx = np.gradient(h, terrain.cell_z, terrain.cell_x)
    slope = np.degrees(np.arctan(np.hypot(gx, gy)))
    stats["slope_p95_deg"] = round(float(np.percentile(slope, 95)), 2)
    stats["slope_max_deg"] = round(float(slope.max()), 2)
    stats["steep_frac_over_35"] = round(float((slope > 35).mean()), 5)

    if args.paths:
        with open(args.paths, encoding="utf-8") as f:
            paths = json.load(f)
            if isinstance(paths, dict):
                paths = paths.get("paths", [])
        for pi, path in enumerate(paths):
            pts = [(float(p[0]), float(p[1])) for p in path]
            for i in range(1, len(pts)):
                dist = math.hypot(pts[i][0] - pts[i - 1][0],
                                  pts[i][1] - pts[i - 1][1])
                if dist < 1e-6:
                    continue
                dh = abs(terrain.sample(*pts[i])
                         - terrain.sample(*pts[i - 1]))
                deg = math.degrees(math.atan2(dh, dist))
                if deg > args.max_path_slope:
                    failures.append(
                        f"path {pi} segment {i}: slope {deg:.1f} deg "
                        f"> {args.max_path_slope} (unwalkable)")
                    break
    water_stats = None
    if draped and strips:
        exempt = []
        if args.exempt_polygons:
            with open(args.exempt_polygons, encoding="utf-8") as f:
                data = json.load(f)
            polys = data.get("polygons", data) \
                if isinstance(data, dict) else data
            exempt = [[(float(p[0]), float(p[1])) for p in poly]
                      for poly in polys]
        wf, water_stats = check_water_draped(terrain, strips, args,
                                             exempt)
        failures.extend(wf)
    elif strips or polygons:
        wf, water_stats = check_water(terrain, strips, polygons,
                                      level, args)
        failures.extend(wf)
    if entities:
        failures.extend(check_entities(terrain, entities, args))
    spawn = None
    if args.spawn:
        spawn = tuple(float(v) for v in args.spawn.split(","))
    else:
        for e in entities:
            if e.get("kind") == "spawn":
                spawn = (float(e["x"]), float(e["z"]))
                break
    if spawn and entities:
        clevel = args.connect_level if args.connect_level is not None \
            else level
        failures.extend(check_connectivity(terrain, clevel, spawn,
                                           entities))

    if args.mud_window:
        window = tuple(float(v) for v in args.mud_window.split(","))
        mf, mstats = check_mud(terrain, window)
        failures.extend(mf)
        stats.update(mstats)
    report = {"stats": stats, "water": water_stats,
              "failures": failures}
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=1)
    if args.json:
        print(json.dumps(report, indent=1))
    else:
        print(f"terrain {terrain.cols}x{terrain.rows} cells, "
              f"slope p95 {stats['slope_p95_deg']} deg, "
              f"spikes {spike_cells}")
        if water_stats:
            print(f"water: {water_stats['samples']} samples, "
                  f"bed violations {water_stats['bed_violations']}, "
                  f"bank violations {water_stats['bank_violations']}")
            for warn in water_stats.get("warnings", []):
                print(f"WARN: {warn}")
        for fail in failures:
            print(f"FAIL: {fail}")
        print("PASS" if not failures else "GATE FAILED")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
