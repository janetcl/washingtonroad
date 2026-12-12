#!/usr/bin/env python3
"""Verify impostor cards: alpha fringes, brightness parity, LOD pops.

Pure Python + Pillow + NumPy. Three independent gates, run any subset:

  atlas      a baked card/atlas PNG: simulates naive (straight-alpha)
             vs premultiplied-correct downsampling. If filtered edge
             pixels diverge, transparent texels carry the wrong colour
             and the card will halo against sky/ground. Also checks
             transparent-pixel colour pollution directly.
  brightness real-tree frame vs card frame, same crown box: mean luma
             must match within a few 1/255 steps or every LOD switch
             flashes. Calibrate the bake (stand occlusion), do not
             paper over it with a constant gain.
  frames     consecutive frames across the LOD switch distance: one
             pair changing far beyond the sequence median is a pop.

Usage:
    impostor_verify.py atlas CARD_ATLAS.png [--min-bleed-px 4]
    impostor_verify.py parity FRAME.png --real-box w:h:x:y \
        --impostor-box w:h:x:y [--max-luma-delta 8.0]
    impostor_verify.py --atlas CARD.png        (legacy flag form)
    impostor_verify.py --real R.png --card C.png --box x,y,w,h
    impostor_verify.py --frames captures/lod_crossing/  (pop gate)

Atlas gate: transparent border texels (alpha <= 0.02, adjacent to
opaque) must not collapse to pure black or unbled magenta; colour
bleed depth must reach --min-bleed-px; mip coverage loss > 40% by
mip 2 warns. Parity gate: Rec.709 mean luma delta <= 8/255 and hue
diff <= 10 deg between real and impostor crowns.

Exit codes: 0 = pass, 1 = gate failed, 2 = bad input.
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image


def load_rgba(path):
    with Image.open(path) as im:
        return np.asarray(im.convert("RGBA"), dtype=np.float64)


def load_luma(path):
    with Image.open(path) as im:
        rgb = np.asarray(im.convert("RGB"), dtype=np.float64)
    return 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] + 0.0722 * rgb[..., 2]


def parse_box(text):
    vals = [int(v) for v in text.split(",")]
    if len(vals) != 4:
        raise ValueError("box must be x,y,w,h")
    return vals


def downsample2(arr):
    h, w = arr.shape[:2]
    h2, w2 = h // 2 * 2, w // 2 * 2
    return arr[:h2, :w2].reshape(h2 // 2, 2, w2 // 2, 2, -1) \
        .mean(axis=(1, 3))


def check_atlas(path, args):
    rgba = load_rgba(path)
    rgb, alpha = rgba[..., :3], rgba[..., 3] / 255.0
    failures = []
    stats = {}
    opaque = alpha > 0.98
    transparent = alpha < 0.02
    stats["opaque_frac"] = round(float(opaque.mean()), 4)
    stats["transparent_frac"] = round(float(transparent.mean()), 4)
    if not opaque.any():
        return ["atlas has no opaque pixels"], stats
    interior = np.array([rgb[..., c][opaque].mean() for c in range(3)])
    # Transparent colour pollution, measured in the band filtering
    # actually touches: transparent texels within a few pixels of
    # opaque ones. Far-field transparent colour is reported only.
    if transparent.any():
        stats["transparent_colour_delta"] = round(
            float(np.abs(rgb[transparent] - interior).mean()), 2)
        # Propagate opaque colour outward 4 steps; each newly reached
        # transparent texel should already carry that local colour
        # (dilation), not the global foliage mean.
        known = opaque.copy()
        propagated = rgb.copy()
        deltas = []
        for _ in range(4):
            neigh_sum = np.zeros_like(rgb)
            neigh_cnt = np.zeros(rgb.shape[:2])
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                shifted = np.roll(propagated, (dy, dx), axis=(0, 1))
                shifted_known = np.roll(known, (dy, dx), axis=(0, 1))
                if dy == 1:
                    shifted_known[0, :] = False
                elif dy == -1:
                    shifted_known[-1, :] = False
                if dx == 1:
                    shifted_known[:, 0] = False
                elif dx == -1:
                    shifted_known[:, -1] = False
                neigh_sum += np.where(shifted_known[..., None], shifted, 0)
                neigh_cnt += shifted_known
            frontier = transparent & ~known & (neigh_cnt > 0)
            if not frontier.any():
                break
            expected = neigh_sum / np.maximum(neigh_cnt, 1)[..., None]
            deltas.append(np.abs(rgb[frontier]
                                 - expected[frontier]).mean())
            propagated[frontier] = expected[frontier]
            known |= frontier
        if deltas:
            poll = float(np.mean(deltas))
            stats["edge_band_colour_delta"] = round(poll, 2)
            if poll > args.max_pollution:
                failures.append(
                    f"edge-band transparent texels average {poll:.0f}"
                    f"/255 from their nearest foliage colour "
                    f"(> {args.max_pollution}); dilate edge colour "
                    "into transparent texels or filtering will halo")
    # Border collapse: transparent texels adjacent to opaque ones must
    # carry dilated colour, not pure black or unbled magenta.
    border = transparent.copy()
    for _ in range(1):
        grown = opaque.copy()
        grown[1:, :] |= opaque[:-1, :]
        grown[:-1, :] |= opaque[1:, :]
        grown[:, 1:] |= opaque[:, :-1]
        grown[:, :-1] |= opaque[:, 1:]
        border = grown & transparent
    if border.any():
        b_rgb = rgb[border]
        black_frac = float((b_rgb.max(axis=1) <= 2).mean())
        magenta_frac = float(((b_rgb[:, 0] > 200) & (b_rgb[:, 1] < 60)
                              & (b_rgb[:, 2] > 200)).mean())
        stats["border_black_frac"] = round(black_frac, 4)
        stats["border_magenta_frac"] = round(magenta_frac, 4)
        if black_frac > 0.5:
            failures.append(
                f"transparent border collapses to pure black "
                f"({black_frac:.0%} of border texels); dilate edge "
                "colour during atlas bake")
        if magenta_frac > 0.5:
            failures.append(
                f"transparent border is unbled magenta "
                f"({magenta_frac:.0%} of border texels)")
    # Bleed depth: how far dilated colour reaches into transparency.
    known = opaque.copy()
    propagated = rgb.copy()
    bleed_px = 0
    for step in range(1, 17):
        neigh_sum = np.zeros_like(rgb)
        neigh_cnt = np.zeros(rgb.shape[:2])
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            shifted = np.roll(propagated, (dy, dx), axis=(0, 1))
            shifted_known = np.roll(known, (dy, dx), axis=(0, 1))
            if dy == 1:
                shifted_known[0, :] = False
            elif dy == -1:
                shifted_known[-1, :] = False
            if dx == 1:
                shifted_known[:, 0] = False
            elif dx == -1:
                shifted_known[:, -1] = False
            neigh_sum += np.where(shifted_known[..., None], shifted, 0)
            neigh_cnt += shifted_known
        frontier = transparent & ~known & (neigh_cnt > 0)
        if not frontier.any():
            bleed_px = step - 1
            break
        expected = neigh_sum / np.maximum(neigh_cnt, 1)[..., None]
        delta = float(np.abs(rgb[frontier] - expected[frontier]).mean())
        if delta <= args.max_pollution:
            bleed_px = step
        propagated[frontier] = expected[frontier]
        known |= frontier
    else:
        bleed_px = 16
    stats["bleed_px"] = bleed_px
    if bleed_px < args.min_bleed_px:
        failures.append(
            f"colour bleed depth {bleed_px}px < --min-bleed-px "
            f"{args.min_bleed_px}; dilate edge colour further during "
            "atlas bake (12 passes recommended)")
    # Mip coverage: thin foliage must not vanish by mip 2 (4x).
    cov0 = float((alpha > 0.5).mean())
    if cov0 > 0:
        a = alpha
        covs = []
        for _ in range(3):
            a = downsample2(a[..., None])[..., 0]
            covs.append(float((a > 0.5).mean()))
        stats["mip_coverage"] = [round(c, 4) for c in covs]
        if covs[1] < 0.6 * cov0:
            stats.setdefault("warnings", []).append(
                f"mip coverage drops {1 - covs[1] / cov0:.0%} by mip 2 "
                "(> 40%); thin foliage will vanish at distance")
    # Premul simulation: 2x downsample both ways, composite over mid-grey,
    # compare where coverage is partial.
    naive = downsample2(rgba)
    premul = rgba.copy()
    premul[..., :3] = rgb * alpha[..., None]
    premul_down = downsample2(premul)
    a_down = premul_down[..., 3:4] / 255.0
    correct = np.where(a_down > 1e-4,
                       premul_down[..., :3] / np.maximum(a_down, 1e-4),
                       0.0)
    bg = 128.0
    naive_comp = naive[..., :3] * (naive[..., 3:4] / 255.0) \
        + bg * (1 - naive[..., 3:4] / 255.0)
    correct_comp = correct * a_down + bg * (1 - a_down)
    partial = (a_down[..., 0] > 0.05) & (a_down[..., 0] < 0.95)
    if partial.any():
        halo = float(np.abs(naive_comp - correct_comp)[partial].mean())
        stats["halo_delta"] = round(halo, 2)
        if halo > args.max_halo:
            failures.append(
                f"edge halo delta {halo:.1f}/255 after filtering "
                f"(> {args.max_halo}); bake premultiplied with dilated "
                "edge colour")
    return failures, stats


def check_brightness(real_path, card_path, box, args):
    x, y, w, h = parse_box(box)
    real = load_luma(real_path)[y:y + h, x:x + w]
    card = load_luma(card_path)[y:y + h, x:x + w]
    if real.size == 0 or card.size == 0:
        raise ValueError("box outside frame")
    delta = float(card.mean() - real.mean())
    failures = []
    if abs(delta) > args.max_delta:
        failures.append(
            f"card crown is {delta:+.1f}/255 vs real tree "
            f"(allowed +/-{args.max_delta}); recalibrate the bake, "
            "not a constant gain")
    return failures, {"luma_delta": round(delta, 2),
                      "real_mean": round(float(real.mean()), 2),
                      "card_mean": round(float(card.mean()), 2)}


def check_frames(directory, args):
    names = sorted(f for f in os.listdir(directory)
                   if f.lower().endswith(".png"))
    if len(names) < 3:
        raise ValueError("need at least 3 frames")
    lumas = [load_luma(os.path.join(directory, n)) for n in names]
    fracs = []
    for i in range(1, len(lumas)):
        d = np.abs(lumas[i] - lumas[i - 1])
        fracs.append(float((d > args.diff_thresh).mean()))
    med = float(np.median(fracs))
    failures, pops = [], []
    for i, frac in enumerate(fracs):
        if frac > args.pop_frac and frac > med + 0.04 \
                and frac > 3 * max(med, 1e-9):
            pops.append({"pair": [names[i], names[i + 1]],
                         "changed_frac": round(frac, 5)})
    if pops:
        failures.append(f"LOD pop: {pops} (median change {med:.2%})")
    return failures, {"median_changed_frac": round(med, 5), "pops": pops}


def parse_whxy(text):
    """w:h:x:y or legacy x,y,w,h -> (x,y,w,h)."""
    if ":" in text:
        w, h, x, y = (int(v) for v in text.split(":"))
        return x, y, w, h
    x, y, w, h = (int(v) for v in text.split(","))
    return x, y, w, h


def check_parity(frame_path, real_box, impostor_box, args):
    with Image.open(frame_path) as im:
        rgb = np.asarray(im.convert("RGB"), dtype=np.float64)
    luma = 0.2126 * rgb[..., 0] + 0.7152 * rgb[..., 1] \
        + 0.0722 * rgb[..., 2]

    def box_stats(box):
        x, y, w, h = parse_whxy(box)
        patch = rgb[y:y + h, x:x + w]
        lu = luma[y:y + h, x:x + w]
        if patch.size == 0:
            raise ValueError(f"box {box} outside frame")
        mx = patch.max(axis=2)
        mn = patch.min(axis=2)
        sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0)
        r, g, b = patch[..., 0], patch[..., 1], patch[..., 2]
        hue = np.degrees(np.arctan2(np.sqrt(3) * (g - b),
                                    2 * r - g - b)) % 360
        m = sat >= 0.08
        if m.any():
            ang = np.radians(hue[m])
            mean_hue = float(np.degrees(np.arctan2(
                np.sin(ang).mean(), np.cos(ang).mean())) % 360)
        else:
            mean_hue = 0.0
        return float(lu.mean()), mean_hue

    real_luma, real_hue = box_stats(real_box)
    imp_luma, imp_hue = box_stats(impostor_box)
    delta = imp_luma - real_luma
    hd = abs(imp_hue - real_hue) % 360
    hd = min(hd, 360 - hd)
    failures = []
    if abs(delta) > args.max_luma_delta:
        failures.append(
            f"impostor crown is {delta:+.1f}/255 vs real tree "
            f"(allowed +/-{args.max_luma_delta}); recalibrate the "
            "bake with stand occlusion, not a constant gain")
    if hd > args.max_hue_delta:
        failures.append(
            f"impostor hue off by {hd:.1f} deg "
            f"(> {args.max_hue_delta})")
    return failures, {"luma_delta": round(delta, 2),
                      "hue_delta_deg": round(hd, 2),
                      "real_mean": round(real_luma, 2),
                      "impostor_mean": round(imp_luma, 2)}


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    argv = list(argv)
    mode = None
    if argv and argv[0] in ("atlas", "parity"):
        mode = argv.pop(0)
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("target", nargs="?",
                    help="atlas PNG (atlas mode) or frame PNG (parity)")
    ap.add_argument("--atlas")
    ap.add_argument("--real")
    ap.add_argument("--card")
    ap.add_argument("--box", help="legacy crown box x,y,w,h")
    ap.add_argument("--real-box")
    ap.add_argument("--impostor-box")
    ap.add_argument("--frames")
    ap.add_argument("--min-bleed-px", type=int, default=4)
    ap.add_argument("--max-pollution", type=float, default=40.0)
    ap.add_argument("--max-halo", type=float, default=6.0)
    ap.add_argument("--max-luma-delta", "--max-delta",
                    dest="max_luma_delta", type=float, default=8.0)
    ap.add_argument("--max-hue-delta", type=float, default=10.0)
    ap.add_argument("--diff-thresh", type=float, default=16.0)
    ap.add_argument("--pop-frac", type=float, default=0.08)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    args.max_delta = args.max_luma_delta

    failures, report = [], {}
    try:
        if mode == "atlas" or args.atlas:
            f, s = check_atlas(args.atlas or args.target, args)
            failures.extend(f)
            report["atlas"] = s
        if mode == "parity":
            if not args.target or not args.real_box \
                    or not args.impostor_box:
                print("error: parity needs FRAME --real-box "
                      "--impostor-box", file=sys.stderr)
                return 2
            f, s = check_parity(args.target, args.real_box,
                                args.impostor_box, args)
            failures.extend(f)
            report["parity"] = s
        if args.real and args.card:
            if not args.box:
                print("error: brightness check needs --box",
                      file=sys.stderr)
                return 2
            f, s = check_brightness(args.real, args.card, args.box, args)
            failures.extend(f)
            report["brightness"] = s
        if args.frames:
            f, s = check_frames(args.frames, args)
            failures.extend(f)
            report["frames"] = s
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if not report:
        print("error: give atlas/parity subcommand, --atlas, "
              "--frames, or --real/--card", file=sys.stderr)
        return 2
    report["failures"] = failures
    if args.json:
        print(json.dumps(report, indent=1))
    else:
        for key in ("atlas", "parity", "brightness", "frames"):
            if key in report:
                print(f"{key}: {report[key]}")
        for fail in failures:
            print(f"FAIL: {fail}")
        print("PASS" if not failures else "GATE FAILED")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
