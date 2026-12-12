#!/usr/bin/env python3
"""Negative-control tests for the foliage/impostor gates.

A blunt-apex conifer, straight branch polylines, cloned variants, a
black-fringed atlas, a +15/255 card, and an LOD pop must fail red.
Run: python3 -m unittest discover -s tests
"""
import json
import math
import os
import struct
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
SPRUCE_PROFILE = [0.50, 1.0, 0.93, 0.82, 0.70, 0.57, 0.46, 0.35, 0.25,
                  0.17]


def run(script, *args):
    return subprocess.run([sys.executable, os.path.join(SCRIPTS, script),
                           *args], capture_output=True, text=True)


def write_tree_gltf(path, height=30.0, profile=None, top_radius=None):
    """Ring-stack conifer: ring per band at band centre, apex point."""
    profile = list(profile or SPRUCE_PROFILE)
    if top_radius is not None:
        profile[8], profile[9] = top_radius
    r_max = height * 0.32 / 2
    segs = 8
    verts, faces = [], []
    ring_start = []
    band_h = height / 10
    for i, pr in enumerate(profile):
        ring_start.append(len(verts))
        y = (i + 0.5) * band_h
        r = max(pr * r_max, 0.15)
        for s in range(segs):
            a = 2 * math.pi * s / segs
            verts.append((r * math.cos(a), y, r * math.sin(a)))
    apex = len(verts)
    verts.append((0.0, height, 0.0))
    base = len(verts)
    verts.append((0.0, 0.0, 0.0))
    for i in range(len(profile) - 1):
        a0, b0 = ring_start[i], ring_start[i + 1]
        for s in range(segs):
            s1 = (s + 1) % segs
            faces.append((a0 + s, b0 + s, b0 + s1))
            faces.append((a0 + s, b0 + s1, a0 + s1))
    top = ring_start[-1]
    for s in range(segs):
        faces.append((top + s, apex, top + (s + 1) % segs))
        faces.append((base, ring_start[0] + (s + 1) % segs,
                      ring_start[0] + s))
    pos = b"".join(struct.pack("<3f", *v) for v in verts)
    idx = b"".join(struct.pack("<H", i) for f in faces for i in f)
    blob = pos + idx
    gltf = {
        "asset": {"version": "2.0", "generator": "test make_tree.py"},
        "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [{"attributes": {"POSITION": 0},
                                    "indices": 1, "material": 0}]}],
        "materials": [{"pbrMetallicRoughness": {
            "baseColorFactor": [0.2, 0.4, 0.2, 1.0]}}],
        "buffers": [{"uri": os.path.basename(path) + ".bin",
                     "byteLength": len(blob)}],
        "bufferViews": [{"buffer": 0, "byteOffset": 0,
                         "byteLength": len(pos)},
                        {"buffer": 0, "byteOffset": len(pos),
                         "byteLength": len(idx)}],
        "accessors": [{"bufferView": 0, "componentType": 5126,
                       "count": len(verts), "type": "VEC3"},
                      {"bufferView": 1, "componentType": 5123,
                       "count": len(faces) * 3, "type": "SCALAR"}],
    }
    with open(path + ".bin", "wb") as f:
        f.write(blob)
    with open(path, "w") as f:
        json.dump(gltf, f)
    return path


def _cylinder(path_pts, radius=0.08, segs=6):
    # Subdivide into stations so SVD binning sees a center-line.
    stations = []
    for i in range(len(path_pts) - 1):
        a = np.array(path_pts[i], dtype=np.float64)
        b = np.array(path_pts[i + 1], dtype=np.float64)
        steps = max(2, int(np.linalg.norm(b - a) / 0.4))
        for s in range(steps):
            stations.append(tuple(a + (b - a) * s / steps))
    stations.append(tuple(path_pts[-1]))
    path_pts = stations
    verts, faces = [], []
    ring_start = []
    for (cx, cy, cz) in path_pts:
        ring_start.append(len(verts))
        for s in range(segs):
            a = 2 * math.pi * s / segs
            verts.append((cx, cy + radius * math.cos(a),
                          cz + radius * math.sin(a)))
    for i in range(len(path_pts) - 1):
        a0, b0 = ring_start[i], ring_start[i + 1]
        for s in range(segs):
            s1 = (s + 1) % segs
            faces.append((a0 + s, b0 + s, b0 + s1))
            faces.append((a0 + s, b0 + s1, a0 + s1))
    return verts, faces


def write_branchy_tree(path, curved):
    """Spruce ring-stack plus 3 branch-cylinder primitives."""
    height, segs = 30.0, 8
    r_max = height * 0.32 / 2
    band_h = height / 10
    verts, faces = [], []
    ring_start = []
    for i, pr in enumerate(SPRUCE_PROFILE):
        ring_start.append(len(verts))
        y = (i + 0.5) * band_h
        r = max(pr * r_max, 0.15)
        for s in range(segs):
            a = 2 * math.pi * s / segs
            verts.append((r * math.cos(a), y, r * math.sin(a)))
    apex = len(verts)
    verts.append((0.0, height, 0.0))
    base = len(verts)
    verts.append((0.0, 0.0, 0.0))
    for i in range(len(SPRUCE_PROFILE) - 1):
        a0, b0 = ring_start[i], ring_start[i + 1]
        for s in range(segs):
            s1 = (s + 1) % segs
            faces.append((a0 + s, b0 + s, b0 + s1))
            faces.append((a0 + s, b0 + s1, a0 + s1))
    top = ring_start[-1]
    for s in range(segs):
        faces.append((top + s, apex, top + (s + 1) % segs))
        faces.append((base, ring_start[0] + (s + 1) % segs,
                      ring_start[0] + s))
    prims = [(verts, faces)]
    for by in (8.0, 14.0, 20.0):
        if curved:
            pts = [(0.0, by, 0.0), (1.2, by - 0.5, 0.0),
                   (2.2, by + 0.3, 0.0), (3.0, by + 1.2, 0.0)]
        else:
            pts = [(0.0, by, 0.0), (3.0, by + 0.6, 0.0)]
        prims.append(_cylinder(pts))
    pos_all, idx_all, accessors, views, primitives = b"", b"", [], [], []
    for verts, faces in prims:
        pos = b"".join(struct.pack("<3f", *v) for v in verts)
        idx = b"".join(struct.pack("<H", i) for f in faces for i in f)
        views.append({"buffer": 0, "byteOffset": len(pos_all),
                      "byteLength": len(pos)})
        accessors.append({"bufferView": len(views) - 1,
                          "componentType": 5126, "count": len(verts),
                          "type": "VEC3"})
        pos_acc = len(accessors) - 1
        idx_off = len(pos_all) + len(pos)
        views.append({"buffer": 0, "byteOffset": idx_off,
                      "byteLength": len(idx)})
        accessors.append({"bufferView": len(views) - 1,
                          "componentType": 5123,
                          "count": len(faces) * 3, "type": "SCALAR"})
        primitives.append({"attributes": {"POSITION": pos_acc},
                           "indices": len(accessors) - 1,
                           "material": 0})
        pos_all += pos + idx
    gltf = {
        "asset": {"version": "2.0", "generator": "test make_tree.py"},
        "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": primitives}],
        "materials": [{"pbrMetallicRoughness": {
            "baseColorFactor": [0.2, 0.4, 0.2, 1.0]}}],
        "buffers": [{"uri": os.path.basename(path) + ".bin",
                     "byteLength": len(pos_all)}],
        "bufferViews": views, "accessors": accessors,
    }
    with open(path + ".bin", "wb") as f:
        f.write(pos_all)
    with open(path, "w") as f:
        json.dump(gltf, f)
    return path


class TreeCheckTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def check(self, *models, extra=()):
        return run("gltf_tree_check.py", *models, "--species",
                   "spruce", *extra)

    def test_spruce_profile_passes(self):
        tree = write_tree_gltf(os.path.join(self.tmp, "spruce.gltf"))
        proc = self.check(tree)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_blunt_apex_fails(self):
        tree = write_tree_gltf(os.path.join(self.tmp, "blunt.gltf"),
                               top_radius=(0.9, 0.8))
        proc = self.check(tree)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("blunt apex", proc.stdout)

    def test_clone_variants_fail(self):
        trees = [write_tree_gltf(os.path.join(self.tmp, f"c{i}.gltf"))
                 for i in range(3)]
        proc = self.check(*trees, extra=("--variants",))
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("distinct", proc.stdout)

    def test_varied_variants_pass(self):
        specs = [(30.0, None), (26.0, None),
                 (34.0, [0.45, 0.95, 0.9, 0.8, 0.68, 0.55, 0.44, 0.33,
                         0.22, 0.15])]
        trees = [write_tree_gltf(os.path.join(self.tmp, f"v{i}.gltf"),
                                 height=h, profile=p)
                 for i, (h, p) in enumerate(specs)]
        proc = self.check(*trees, extra=("--variants",))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_stylized_scale_passes_miniatures(self):
        tree = write_tree_gltf(os.path.join(self.tmp, "mini.gltf"),
                               height=9.0)
        proc = self.check(tree)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        proc = self.check(tree, extra=("--stylized-scale", "0.3"))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_straight_branches_fail_curved_pass(self):
        tree = write_tree_gltf(os.path.join(self.tmp, "spruce.gltf"))
        straight = os.path.join(self.tmp, "straight.json")
        with open(straight, "w") as f:
            json.dump([[[0, i, 0], [1, i + 0.1, 0], [2, i + 0.2, 0]]
                       for i in range(3)], f)
        proc = self.check(tree, extra=("--branches", straight))
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        curved = os.path.join(self.tmp, "curved.json")
        arcs = [[[math.sin(t) * 2, (1 - math.cos(t)) * 1.2 - 0.4 + i, 0]
                 for t in np.linspace(0, 1.6, 9)] for i in range(3)]
        with open(curved, "w") as f:
            json.dump(arcs, f)
        proc = self.check(tree, extra=("--branches", curved))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_svd_stems_straight_fail_curved_pass(self):
        straight = write_branchy_tree(
            os.path.join(self.tmp, "branchy_straight.gltf"), curved=False)
        proc = self.check(straight)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("branch curvature", proc.stdout)
        curved = write_branchy_tree(
            os.path.join(self.tmp, "branchy_curved.gltf"), curved=True)
        proc = self.check(curved)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


class ImpostorTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def save_atlas(self, name, transparent_rgb):
        size = 128
        rgba = np.zeros((size, size, 4), dtype=np.uint8)
        rgba[..., :3] = transparent_rgb
        y, x = np.mgrid[0:size, 0:size]
        disc = (x - 64) ** 2 + (y - 64) ** 2 < 45 ** 2
        rgba[disc] = [60, 110, 50, 255]
        path = os.path.join(self.tmp, name)
        Image.fromarray(rgba).save(path)
        return path

    def test_dilated_atlas_passes(self):
        path = self.save_atlas("good.png", [60, 110, 50])
        proc = run("impostor_verify.py", "--atlas", path)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_black_transparent_atlas_fails(self):
        path = self.save_atlas("bad.png", [0, 0, 0])
        proc = run("impostor_verify.py", "--atlas", path)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)

    def save_frame(self, name, value):
        path = os.path.join(self.tmp, name)
        Image.fromarray(np.full((100, 100, 3), value,
                                dtype=np.uint8)).save(path)
        return path

    def test_far_field_black_passes_edge_band(self):
        # Dilated ring near the disc, black far away: filtering near
        # the edge is clean, so the gate passes.
        size = 128
        rgba = np.zeros((size, size, 4), dtype=np.uint8)
        y, x = np.mgrid[0:size, 0:size]
        d2 = (x - 64) ** 2 + (y - 64) ** 2
        rgba[d2 < 52 ** 2] = [60, 110, 50, 0]
        rgba[d2 < 45 ** 2] = [60, 110, 50, 255]
        path = os.path.join(self.tmp, "ring.png")
        Image.fromarray(rgba).save(path)
        proc = run("impostor_verify.py", "--atlas", path)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_brightness_delta_15_fails_3_passes(self):
        real = self.save_frame("real.png", 100)
        card15 = self.save_frame("card15.png", 115)
        card3 = self.save_frame("card3.png", 103)
        box = ["--box", "10,10,80,80"]
        proc = run("impostor_verify.py", "--real", real, "--card",
                   card15, *box)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        proc = run("impostor_verify.py", "--real", real, "--card",
                   card3, *box)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_atlas_subcommand_and_parity(self):
        path = self.save_atlas("good.png", [60, 110, 50])
        proc = run("impostor_verify.py", "atlas", path)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        # split frame: left crown 100, right crown 115 (+15 fails)
        frame = np.zeros((100, 200, 3), dtype=np.uint8)
        frame[:, :100] = [80, 110, 60]
        frame[:, 100:] = [95, 125, 75]
        fpath = os.path.join(self.tmp, "split.png")
        Image.fromarray(frame).save(fpath)
        proc = run("impostor_verify.py", "parity", fpath,
                   "--real-box", "80:80:10:10",
                   "--impostor-box", "80:80:110:10")
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        frame[:, 100:] = [83, 113, 63]
        Image.fromarray(frame).save(fpath)
        proc = run("impostor_verify.py", "parity", fpath,
                   "--real-box", "80:80:10:10",
                   "--impostor-box", "80:80:110:10")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_lod_pop_fails(self):
        d = os.path.join(self.tmp, "frames")
        os.makedirs(d)
        for i in range(7):
            arr = np.full((96, 96, 3), 100, dtype=np.uint8)
            if i == 4:
                arr[20:70, 20:70] = 220
            Image.fromarray(arr).save(os.path.join(d, f"f{i:04d}.png"))
        proc = run("impostor_verify.py", "--frames", d)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("pop", proc.stdout)


if __name__ == "__main__":
    unittest.main()
