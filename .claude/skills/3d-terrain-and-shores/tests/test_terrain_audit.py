#!/usr/bin/env python3
"""Negative-control tests for terrain_audit.

A spike, an 8-bit terraced ramp, a steep path, water above its bed, a
10x rock, and a landlocked-by-water entity must each fail red.
Run: python3 -m unittest discover -s tests
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.join(HERE, "..", "scripts")
SIZE = 128
WORLD = 100.0


def run(*args):
    return subprocess.run(
        [sys.executable, os.path.join(SCRIPTS, "terrain_audit.py"),
         *args], capture_output=True, text=True)


def hill():
    y, x = np.mgrid[0:SIZE, 0:SIZE]
    return 5 + 3 * np.exp(-(((x - 40) / 25.0) ** 2
                            + ((y - 40) / 25.0) ** 2))


class TerrainAuditTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def save_npy(self, name, arr):
        path = os.path.join(self.tmp, name)
        np.save(path, arr)
        return path

    def audit(self, heightmap, *extra):
        return run("--heightmap", heightmap, "--world-size", str(WORLD),
                   *extra)

    def test_smooth_hill_passes(self):
        proc = self.audit(self.save_npy("h.npy", hill()))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_spike_fails(self):
        h = hill()
        h[60, 60] += 8
        proc = self.audit(self.save_npy("h.npy", h))
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("spikes", proc.stdout)

    def test_terraced_8bit_fails(self):
        x = np.arange(SIZE)[None, :]
        vals = np.repeat(((x // 8) * 2).astype(np.uint8), SIZE, axis=0)
        path = os.path.join(self.tmp, "terraced.png")
        Image.fromarray(vals).save(path)
        proc = run("--heightmap", path, "--world-size", str(WORLD),
                   "--height-scale", "255")
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("terraces", proc.stdout)

    def test_rg16_packed_heightmap(self):
        # Smooth ramp packed R=high byte, G=low byte, B=0: the loader
        # must see centimetre steps, not 8-bit terraces.
        x = np.linspace(0, 1, SIZE)[None, :]
        v16 = np.repeat((x * 65535).astype(np.int64), SIZE, axis=0)
        img = np.zeros((SIZE, SIZE, 3), dtype=np.uint8)
        img[..., 0] = (v16 >> 8).astype(np.uint8)
        img[..., 1] = (v16 & 255).astype(np.uint8)
        path = os.path.join(self.tmp, "packed.png")
        Image.fromarray(img).save(path)
        proc = run("--heightmap", path, "--world-size", str(WORLD),
                   "--height-scale", "900", "--json")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        self.assertIn('"levels": 65536', proc.stdout)

    def test_steep_path_fails(self):
        x = np.linspace(0, 60, SIZE)[None, :]
        h = np.repeat(x, SIZE, axis=0)  # ~31 deg over 100 m? steepen:
        h = h * 2.0                     # ~50 deg
        paths = os.path.join(self.tmp, "paths.json")
        with open(paths, "w") as f:
            json.dump([[[5, 50], [50, 50], [95, 50]]], f)
        proc = self.audit(self.save_npy("h.npy", h), "--paths", paths)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("path", proc.stdout)

    def channel_terrain(self):
        # Bank height 5.4, bed 4.6: shoreline (h=5.0) at |x-50| = 1.25
        x = np.arange(SIZE)[None, :] / (SIZE - 1) * WORLD
        h = 5.4 - 0.8 * np.exp(-(((x - 50) / 1.5) ** 2))
        return np.repeat(h, SIZE, axis=0)

    def write_water(self, y, width=2.6):
        path = os.path.join(self.tmp, "water.json")
        pts = [[50, z, y, width] for z in range(10, 95, 10)]
        with open(path, "w") as f:
            json.dump({"strips": [{"kind": "river", "points": pts}]}, f)
        return path

    def test_ridge_crest_is_not_a_spike(self):
        h = hill()
        h[:, 64] += 6  # sharp ridge line, neighbours share its height
        proc = self.audit(self.save_npy("h.npy", h))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_draped_water_passes_and_bad_lift_fails(self):
        path = os.path.join(self.tmp, "draped.json")
        pts = [[50, z, 3.0, 0.3] for z in range(10, 95, 10)]
        with open(path, "w") as f:
            json.dump({"strips": [{"kind": "river", "points": pts}]}, f)
        proc = self.audit(self.save_npy("h.npy", self.channel_terrain()),
                          "--water", path)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        pts = [[50, z, 3.0, 5.0] for z in range(10, 95, 10)]
        with open(path, "w") as f:
            json.dump({"strips": [{"kind": "river", "points": pts}]}, f)
        proc = self.audit(self.save_npy("h.npy", self.channel_terrain()),
                          "--water", path, "--water-mode", "draped")
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("lift", proc.stdout)

    def test_water_in_carved_bed_passes(self):
        proc = self.audit(self.save_npy("h.npy", self.channel_terrain()),
                          "--water", self.write_water(5.0))
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_undercut_shore_fails(self):
        h = self.channel_terrain()
        # drop the banks below water level for z in [38, 54] metres
        zrows = np.arange(SIZE) / (SIZE - 1) * WORLD
        h[(zrows >= 38) & (zrows <= 54), :] -= 0.6
        proc = self.audit(self.save_npy("h.npy", h),
                          "--water", self.write_water(5.0))
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("shore", proc.stdout)

    def test_uphill_ribbon_fails(self):
        path = os.path.join(self.tmp, "uphill.json")
        pts = [[50, z, 5.0 + 0.1 * i, 2.5]
               for i, z in enumerate(range(10, 95, 10))]
        with open(path, "w") as f:
            json.dump({"strips": [{"kind": "river", "points": pts}]}, f)
        proc = self.audit(self.save_npy("h.npy", self.channel_terrain()),
                          "--water", path)
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("uphill", proc.stdout)

    def test_mud_bands(self):
        n = 256
        x = np.linspace(0, 4, n)[None, :]
        z = np.linspace(0, 4, n)[:, None]
        relief = (0.003 * np.sin(2 * np.pi * x / 0.04)
                  + 0.005 * np.sin(2 * np.pi * z / 0.2))
        rough = 5 + relief
        path = self.save_npy("mud.npy", rough)
        proc = run("--heightmap", path, "--world-size", "4",
                   "--mud-window", "0,0,4")
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        flat = np.full((n, n), 5.0)
        proc = run("--heightmap", self.save_npy("flat.npy", flat),
                   "--world-size", "4", "--mud-window", "0,0,4")
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("mud", proc.stdout)

    def test_rock_max_height_fails(self):
        rocks = [{"name": "boulder", "kind": "rock", "x": 50, "z": 50,
                  "y": 4.0, "radius": 0.5, "height": 10.0}]
        flat = np.full((SIZE, SIZE), 5.0)
        proc = self.audit(self.save_npy("h.npy", flat),
                          "--entities", self.write_entities(rocks))
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("rock-max-height", proc.stdout)

    def test_water_above_bed_fails(self):
        proc = self.audit(self.save_npy("h.npy", self.channel_terrain()),
                          "--water", self.write_water(4.0))
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("bed", proc.stdout)

    def write_entities(self, entities):
        path = os.path.join(self.tmp, "entities.json")
        with open(path, "w") as f:
            json.dump(entities, f)
        return path

    def test_scale_outlier_rock_fails(self):
        rocks = [{"name": f"rock{i}", "kind": "rock", "x": 20 + i * 5,
                  "z": 20, "y": 5.0, "radius": 0.5, "height": h}
                 for i, h in enumerate([1.0, 1.1, 0.9, 10.0])]
        flat = np.full((SIZE, SIZE), 5.0)
        proc = self.audit(self.save_npy("h.npy", flat),
                          "--entities", self.write_entities(rocks))
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("scale outlier", proc.stdout)

    def test_floating_entity_fails(self):
        flat = np.full((SIZE, SIZE), 5.0)
        ents = [{"name": "crate", "kind": "prop", "x": 50, "z": 50,
                 "y": 6.0, "radius": 0.5}]
        proc = self.audit(self.save_npy("h.npy", flat),
                          "--entities", self.write_entities(ents))
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("floating", proc.stdout)

    def test_disconnected_land_fails(self):
        h = np.full((SIZE, SIZE), 6.0)
        h[60:68, :] = 4.0  # water channel across the whole map
        ents = [{"name": "spawn", "kind": "spawn", "x": 50, "z": 10,
                 "y": 6.0, "radius": 0.5},
                {"name": "dock", "kind": "prop", "x": 50, "z": 90,
                 "y": 6.0, "radius": 0.5}]
        proc = self.audit(self.save_npy("h.npy", h),
                          "--entities", self.write_entities(ents),
                          "--connect-level", "5.0")
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        self.assertIn("connectivity", proc.stdout)


if __name__ == "__main__":
    unittest.main()
