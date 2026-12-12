---
name: realtime-foliage-impostors
description: "Real-time foliage systems for 3D games: botanical tree geometry (species silhouettes, conifer branching, pointed apex), shader grass with a pixel-height LOD ladder, unified scene wind and falling leaves, and octahedral impostors with premultiplied 4-neighbour blending — plus glTF tree and impostor validators. Use for trees that read as blobs or cones, grass that speckles or pops, impostor halos/brightness mismatch/LOD flashes, wind that disagrees between grass and trees, or species/season choices. Companion to foliage (production architecture); this skill owns the geometry specs, shader formulas, and gates."
---

# Real-time foliage and impostors — botany, wind, and honest LODs

The `foliage` skill owns production architecture (element -> cluster
-> reuse -> budgets). This skill owns what the plants *are*: species
silhouettes, branching rules, grass/wind shader math, impostor
blending, and the validators that keep all of it honest at runtime.

## Trees: silhouette is species

A tree reads as its species from the silhouette profile: crown width
vs height, where the crown starts, how radius varies over 10 height
bands, and whether the top comes to a point. `data/species_ref.json`
holds those numbers for 20 species; `references/species-and-conifers.md`
holds the branching rules behind them (spruce limbs dip then upturn,
fir sprays are flat and two-ranked with jitter, larch carries spur
rosettes and turns gold). Gate every tree batch:

```bash
python3 scripts/gltf_tree_check.py trees/spruce_*.gltf \
  --species spruce --variants trees/ --max-tris 15000
```

It fails blunt conifer apexes (top band > 0.30 of widest), crowns
starting at the wrong height, profiles with any band off by > 0.30,
floating trunks, and variant sets without 3 distinct meshes. Branch
curvature is measured by an SVD center-line per stem (connected
components or `stem_id`): median path/chord must reach 1.010, and
generators should emit `branches.json` polylines (or stem IDs) so
merged meshes can be gated too — straight-cylinder limbs are the tell
of a lazy tree generator.

Non-negotiables for any generated tree:

- **Pointed apex on conical species**, taper through the top bands.
- **Curved limbs**: 2-3 sine crooks per limb (2% of length live,
  3.5% dead, 4-8% twigs); spruce dips then upturns, fir sprays stay
  near-flat with pitch/roll jitter (no "stack of paper" regularity),
  broadleaf limbs arch.
- **Crown base at the species height**: a pine with foliage to the
  ground is a different tree wearing a name tag.
- **Grounded**: `abs(min_y) <= 0.05`, root flare allowed, never
  floating.
- **≥3 real variants** per species per biome, distinct by mesh hash:
  vary yaw and uniform scale (0.7-1.2x, never squash X/Z unevenly) via
  deterministic uint32 hashes; proportions and profile differ, not
  just rotation. Never ship identical repeated trees or smooth
  blob/cone stand-ins.
- **Colour under live light, then rebake**: match foliage/grass/bark
  colour with `realtime-3d-lighting`'s `colour_gain_match.py`, then
  rebake impostor atlases whenever tree colours change so real trees
  and impostors stay one forest.

## Grass: a pixel-height LOD ladder, not a distance guess

Grass LOD switches on projected size, `h_px = H * focal_px / d`
(`focal_px = res_y / (2 * tan(vfov / 2))`, true 3D distance), because
a 30 cm blade and a 1 m tuft pop at different distances:

- **Near** (>= 12 px steep views, >= 3 px eye-level): real tapered,
  V-folded, twisted blades (meadow 0.30-0.84 m, lawn 0.04-0.09 m,
  pasture 0.08-0.26 m).
- **Thinning** (3 -> 1.5 px eye-level, 5 px steep): instanced tufts
  thinned smoothly — never a hard distance-wall cutoff.
- **Far** (< 1.5 px): no geometry — the ground shader carries
  canopy-matched colour with 2-scale mottle (0.9 and 0.15 cycles/m)
  plus fine ~30 cm grain. Sparse geometry at this range forms a
  dotted speckle band, which reads worse than no blades at all.
  Steep views additionally enforce the coverage-floor density in the
  reference so fields do not dissolve into specks.

Scatter is deterministic: uint32 integer hash placement with Matérn-II
hard-core spacing (`min_dist = 0.38 / sqrt(density)`) and
signed-distance edge masks clearing paths/roads/creeks. Five tuft
archetypes (upright, compact, splayed, flopped, fine — multipliers in
the reference) cover most meadows; vary by palette and phase before
authoring a sixth.

## Wind: one weather system for the whole scene

Grass, trees, particles, and falling leaves must agree, or the scene
reads as several dioramas glued together:

- One global wind heading with slow ±10° drift; everything bends
  downwind only.
- Gusts advect: phase from `pos - wind_dir * speed * t`, so a gust
  visibly travels across the field instead of pulsing in place.
- Height-gated strength: lawn under ~12 cm barely moves, meadow grass
  reaches full sway by ~30 cm; tree sway follows branch hierarchy with
  `shape(u) = u^2` (u = normalized height along the branch) and
  vertical length compensation `-|D|² / (2H)` so bending does not
  stretch limbs.
- Falling leaves use a closed-form flight (sway + flutter + rotation,
  no physics bake), spawned from the same wind field.

## Impostors: premultiplied, blended, calibrated

Octahedral/billboard impostors fail at the edges and at the switch:

- **4-neighbour bilinear blending** over the octahedral atlas with
  wrapped azimuth and clamped elevation — never snap to the nearest
  view.
- **Premultiplied radiance**: blend `P = Σ wᵢPᵢ`, `A = Σ wᵢAᵢ`,
  divide once by `max(A, ε)`. Blend fog in premultiplied space too
  (`P_air = (1-h)P + h·A·air_color`) or distant cards gain dark/bright
  fringes. Dilate edge colour into transparent texels at bake time.
- **Stand-occlusion calibration**: bake with the occlusion the tree
  has *in its stand*, so card brightness matches the real tree at the
  switch distance. A constant gain hack matches at one distance and
  one sun angle only.
- **Dynamic-lighting parity**: cards carry normals (+ paired
  sun/ambient visibility) so day/night and weather change cards and
  real trees together.

Gate with `scripts/impostor_verify.py`: `atlas` (border black/magenta
collapse, bleed depth >= 4 px, mip coverage, premul halo simulation)
and `parity` (real-vs-impostor crown luma within ±8/255, hue within
10°), plus LOD-crossing frame pops. Capture orbit/pull-back sequences
across seams and run the motion gate too — sparse stills never prove
no view-angle popping. Derivations are in
`references/impostor-blending.md`.

## Seasons

Species data carries season behaviour (evergreen, deciduous, marcescent
— dead leaves held through winter, larch's gold-then-bare). Season
changes are palette + density + leaf-fall swaps on the same geometry
system; a winter tree that keeps summer's full green crown is a data
bug the species table prevents.

## Output when invoked on a foliage set

1. **Tree gate table** — per species: height, crown ratio/base,
   profile L1, apex, tri counts, variant distinctness.
2. **Grass ladder numbers** — switch distances from the pixel-height
   formula at the game's FOV/resolution, per archetype.
3. **Wind agreement** — the one wind field's parameters and where each
   system (grass, trees, particles, leaves) consumes it.
4. **Impostor evidence** — atlas/brightness/frame gate results at the
   real switch distances.

## Anti-patterns

- Cone trees with flat tops sold as spruces.
- Nearest-view impostor snapping (the pop is the product).
- Straight-alpha cards with black transparent texels (halo factory).
- Matching card brightness with a constant gain at one sun angle.
- Grass geometry kept past its pixel budget as a speckle band.
- Wind per-system: grass blowing east, trees swaying north.
- One tree rotated 40 times called a forest.
