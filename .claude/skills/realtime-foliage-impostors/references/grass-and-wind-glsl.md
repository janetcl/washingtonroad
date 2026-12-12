# Grass and wind GLSL

Formulas and shader fragments for the grass LOD ladder and the unified
wind field. Coordinates +Y up; `focal_px` is the projection focal
length in pixels: `focal_px = (screen_height / 2) / tan(fovy / 2)`.

## Pixel-height LOD ladder

Projected blade height in pixels: `h_px = H * focal_px / d`, with
`focal_px = res_y / (2 * tan(vfov / 2))`, `H` the blade/tuft height in
metres, and `d` the true 3D camera distance. Switch ranges (per
archetype, by its own H):

| Representation | h_px range | Notes |
|---|---|---|
| Real blades (tapered, V-folded, twisted) | >= 12 px steep views, >= 3 px eye-level | meadow 0.30-0.84 m, lawn 0.04-0.09 m, pasture 0.08-0.26 m |
| Thinning tufts | 3 -> 1.5 px eye-level (5 px steep) | thin smoothly, never a hard distance wall |
| Ground shader only | < 1.5 px | canopy-matched colour, 2-scale mottle (0.9 and 0.15 cycles/m), fine ~30 cm grain |

Convert to distances at your FOV: at 1080p, fovy 60°, `focal_px ≈
935`; a 0.3 m blade hits 12 px at ~23 m and 1.5 px at ~187 m. The far
ground shader must match the tuft population's average colour *under
the same lighting* — sample the tuft palette into the ground material,
not a separate "grass green", or sparse instances form a dotted
speckle band.

Steep/overhead views need a coverage floor or the field dissolves
into dark 2-px specks: density
`rho >= -ln(1 - C) / (pi*(0.45*h)^2 + 0.45*h^2*cot(g))` with
`C = 0.9` and grazing angle `g = asin(cam_y / d)`.

## Scatter: deterministic hash + minimum spacing

```glsl
uint hash2(uvec2 p) {
    uint h = p.x * 374761393u + p.y * 668265263u;
    h = (h ^ (h >> 13)) * 1274126177u;
    return h ^ (h >> 16);
}
```

Place tufts on a jittered grid (cell ≈ tuft spacing), one candidate per
cell from the hash, then reject a candidate if a neighbour lands within
`min_dist = 0.38 / sqrt(density)` (Matérn-II hard-core). This kills
both grid ghosts and clump-on-clump doubling, identically on every GPU
and every run — placement is data, not a dice roll. Density is
modulated by signed-distance edge masks (> 0 where grass grows;
clears paths, roads, bridges, creeks, scree above treeline) and the
terrain `cover`/`wetness` attributes (see `3d-terrain-and-shores`).

## Tuft archetypes

Five shapes cover most meadows. Multipliers for
lean / droop / width / blade_count:

| Archetype | lean | droop | width | count |
|---|---|---|---|---|
| upright | 1 | 1 | 1 | 1 |
| compact | 0.7 | 1.05 | 1 | 0.8 |
| splayed | 1.6 | 0.9 | 1 | 1 |
| flopped | 1 | 1.8 | 1.1 | 0.9 |
| fine | 0.9 | 1 | 0.7 | 1.4 |

Each archetype has its own H for the LOD ladder and its own wind
amplitude factor. Palettes (sRGB deep / mid / light / tip / straw /
soil):

- Meadow: `#253f0f / #557f1c / #9fae3a / #c8b46a / #9c8450 / #2a2113`
- Lawn: `#485f24 / #7f9a42 / #b4c268 / #dcd794 / #a28c5a / #4a4424`
- Pasture: `#3a4a17 / #6f8a2a / #a9b14a`
- Tussock (dry bunchgrass, 45% dry blades): `#5a4a2a / #9a8350 / #cbb685`

## Unified wind field

One heading with slow drift, advected gusts, downwind-only bend:

```glsl
uniform vec2 windDir;      // xz, normalized
uniform float windSpeed;   // gust travel speed, m/s
uniform float time;

// heading: H(t) = H0 + 10deg * smoothstep(0.3, 0.7, noise1D(t / 9.0))
float gust(vec3 worldPos) {
    float phase = dot(worldPos.xz - windDir * windSpeed * time,
                      windDir);
    return 0.5 + 0.5 * sin(phase * 0.08)
         + 0.25 * sin(phase * 0.23 + 1.7);
}
```

Gust features are >= 10 m (noise scale <= 0.1) so short grass does not
flicker at 3 Hz. Offsetting the sample position by
`-wind_dir * speed * t` makes gusts travel downwind across the field.
Bend is downwind-only (angle >= 0). Every consumer (grass vertex
shader, tree sway, falling leaves, sky dust) samples the same
`gust()` with the same uniforms. Per-system wind constants are the bug
this prevents.

Height gate: 0 below 0.12 m (lawns never sway), full at 0.30 m, up to
1.3x for tall tufts; peak tilt <= 0.25 rad (else sink the base by
`tuft_radius * sin(angle)`). Within a blade, bend grows with the
square of normalized blade height, pinned at the root.

## Tree sway

Branch-hierarchy sway: `disp = sum_levels(u^2 * state(level, branch,
t))` (u = normalized distance from branch base; trunk 0.3-0.5 Hz,
limbs 1 Hz, twigs 2-4 Hz), minus the vertical arc drop
`|disp.xz|^2 / (2 * height)` so branches bend without stretching.
Weight by the same `gust()` field so a gust crosses grass and canopy
together.

## Falling leaves (closed form)

No physics bake: each leaf is a particle with spawn point, fall speed,
sway phase, and spin, all from the spawn hash:

```glsl
float t_air = min(max(age, 0.0), (pivot_y - ground_y) / fall_speed);
vec3 offset = wind_dir * drift * t_air
            + wind_side * swing * (sin(omega * t_air + phase) - sin(phase))
            - vec3(0.0, fall_speed * t_air, 0.0);
```

Leaves spawn where the gust field is strong (gusts shed leaves), drift
with the same heading, and recycle at ground level. Counts in the
hundreds read as weather; thousands read as confetti.

## Verification

- Locked-camera sequence across a gust front:
  `3d-lookdev-loop`'s `motion_stability_check.py` (shimmer gate) —
  grass aliasing crawl fails here first.
- LOD crossing: capture the approach path and run
  `impostor_verify.py --frames` (pop gate) for tuft/impostor switches.
- Wind agreement: one screenshot mid-gust; grass lean, tree sway, and
  leaf drift must share a heading. If they disagree, a consumer has
  its own constants — find and delete them.
