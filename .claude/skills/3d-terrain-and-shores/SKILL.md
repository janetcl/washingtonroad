---
name: 3d-terrain-and-shores
description: "Heightmap terrain, geology, mountains, water, and shorelines for real-time 3D games: name the rock before sculpting, band-limited relief, crest-preserving mountain coarsening, level water in carved beds with contained banks, walkable-slope and dry-land connectivity invariants, and measured heightmap audits. Use for terrain that reads bumpy/dome-like, stair-stepped ground, floating or tearing water, missing shoreline banks, wrong-scale river rocks, or unwalkable paths in Raylib/Afterhours games. Not for foliage distribution (foliage) or ground texture detail (procedural-3d-surfaces)."
---

# 3D terrain and shores — geology first, water level, ground honest

Terrain defects are usually contract violations, not art misses: water
above its bed, a path at 50°, a boulder the size of a house. This skill
states the contracts and audits them from the heightmap data itself.
Coordinates are metres, +Y up; slope is `1 - N.y`, walkability is a
number, and every prop's corners are sampled, not eyeballed.

## Rule 1: name the geology before sculpting

"We need mountains" produces domes. "Thin-bedded sandstone, 34° talus,
strata benches every 3 m" produces a place. Pick from
`references/rock-geology-table.md` (massive sandstone, thin-bedded
strata, limestone/karst, granite, basalt columns, chalk, glacial
bedrock, slate) and write the choice, feature scales, talus angle, and
starting palette into the map's design notes before height work starts.
Where the art style specifies faceted stylization (angular granite
planes instead of weathered rounds), the geology still governs scale
and structure — stylization changes the finish, not the proportions.
Two failure shapes this prevents: smooth egg/dome mountains (no ridge
structure) and river boulders at building scale (no feature scale).

## Rule 2: band-limited relief, faded at outlines

Build relief in three bands, each band-limited to the vertex spacing
`c` so detail never aliases into speckle while walking:

- **Landform (> 3 m)**: distance profiles + domain-warped fBm (3-5
  octaves) + ridged uplands + thermal erosion (shed above ~34°) +
  flow-accumulation drainage.
- **Mid band (0.3-3 m)**: rock-type ledges, joints, spall scars,
  basalt steps (from the geology table).
- **Fine band (< 0.3 m)**: cracks, gravel, pebbles — normal/detail
  shader maps beyond close range.

Band-limit every height term: multiply by
`keep = smoothstep(0.3 * lambda, 0.15 * lambda, c)` (detail of
wavelength `lambda` fades out as cell size approaches it). Fade
mid/fine relief at traced outlines — shorelines, cliffs, road treads,
arch rims — by `smoothstep(0, w, |d|)` with `w = 1..3 m`, so authored
silhouettes stay crisp instead of being chewed by noise. The same rule
applies to shader detail octaves: fade by screen-space footprint or
distance, never let fine relief alias into a dotted band.

## Rule 3: mountains keep their crests

- True scale first: skyline height from bearing and elevation
  (`height = dist * tan(elev) + cam_y`), not from what fits the
  heightmap range; tiny close mounds have wrong parallax.
- Ridged multifractal for ridge structure: `(1 - |n|)^2` weighted by
  the previous octave, 6-8 octaves, domain warp 0.3, thermal passes at
  ~40°, V-shaped gullies. Plain fBm gives domes.
- Crest-preserving coarsening: when a distant mountain mesh is
  decimated or a heightmap downsampled, take `max(cell)`, never the
  average. Averaging rounds crests into domes — this is the single
  most common cause of "our mountains look like hills".
- Snow by altitude and slope:
  `snow = smoothstep(s - 100, s + 100, y + 150*noise) * (1 - smoothstep(35°, 50°, slope))`
  — steep faces stay dark rock, the snowline sits 200-400 m lower on
  poleward aspects, and gully streaks run down 30-45° channels. Strata
  bands follow altitude with noise-warped boundaries.
- Aerial haze: blend distant terrain toward horizon sky colour with
  `exp(-d / L)`, each ridge layer paler and bluer; without it, far
  mountains read as nearby models.

## Rule 4: shade ground from attributes, not from hope

Bake or compute per-vertex/per-texel attributes and let the lighting
shader combine them: `slope` (`1 - N.y`), `aspect` (direction the
slope faces), `cavity` (height minus blurred height at 0.3 m and 3 m
scales — collects dirt and moisture), `wetness` (low cavity + near
water + flow accumulation), `stratum` (rock band), `cover`
(grass/soil/rock blend). Attribute-driven shading is what makes a
slope read as scree instead of stretched grass texture: steep slope
-> rock, cavity + wetness -> dark soil, flat + dry -> grass. Steep
faces sample rock triplanar (see `procedural-3d-surfaces`), never
stretched heightmap UVs.

## Rule 5: water is level, beds are carved, banks contain

- One water surface per body: a level plane (lakes/ponds/puddles) or a
  monotonic downhill ribbon (rivers/creeks: 0 self-crossings, 0 folded
  rows, 0.0 m flush joint into lakes, never rising uphill).
- The bed is carved **below** the surface everywhere the water goes,
  extended 1 cell under the banks, so the surface never floats above
  terrain or tears at the edge. The audit gates the shore boundary:
  ground below the surface at >0.5% of boundary vertices is a
  floating/cut edge.
- Mud/wet tracks: isotropic noise only (no washboard stripes across
  paths, no brushed streaks along them); 3 relief bands (1-6 cm
  crumbs/lugs, 6-40 cm clods/prints/slabs, 0.4-2 m ruts); settle
  pooled floors under water so noise never pokes through as speckle
  islands. Wet mud is dark brown (`#2b1f15` to `#3a2513`, never black
  plastic) with grazing-faded coat; the mud-to-grass edge within ~1 m
  squashes grass height to 40%, splays width +50%, leans <= 30°, and
  dirties the lower 25-75% of blade UV v (including translucency).
  The `farm_track` preset in the geology reference is the baseline.

## Rule 6: gameplay grounding invariants

- `max_slope_angle = 35°`; grade authored paths/roads/ramps <= 34°
  or build stairs.
- Eliminate single-pixel heightmap spikes and 8-bit quantization
  stair-steps: if the heightmap quantum (height range / 255) exceeds
  ~0.5 m, visible terraces are guaranteed; use 16-bit (or packed
  RG16, which the audit reads natively).
- Dry-land BFS connectivity (`h >= 0.4 m` counts as land) reaches
  every town/landside prop from spawn without crossing water (bridges
  are authored exceptions, listed as such).
- Footprint corner sampling (centre + rotated corners): embed rocks,
  stumps, retaining walls, and stair posts 10-30% below the *lowest*
  corner; add foundations/steps when building sills sit > 0.35 m
  above grade. A prop placed by centre height floats a corner on any
  slope.
- Prop scale is audited per kind and against the 1.8 m player: river
  rocks over `--rock-max-height` (default 4.5 m) or 3x the median rock
  height are bug reports, not variety.

## The audit

```bash
python3 scripts/terrain_audit.py \
  --heightmap resources/textures/valley_heightmap.png \
  --world-size 2200 --height-scale 900 --origin center \
  --water resources/maps/valley/water.json \
  --entities entities.json --paths paths.json
```

It gates spikes (cells deviating from their 3x3 median), 8-bit
terraces (equal-height runs ending in ≥1 m jumps), path slopes, water
bed/bank containment and surface steps, entity floating/corner/scale
outliers, and dry-land connectivity from spawn. Run it on every map
before a terrain change is called done; a new defect class becomes a
new audit check, per the `3d-lookdev-loop` rule.

## Output when invoked on a map

1. **Geology call** — rock type, feature scales, talus, palette, and
   where stylization overrides realism.
2. **Audit report** — the gate numbers per check, with worst-offender
   coordinates.
3. **Fixes by rule** — relief, crest, attribute, water, grounding —
   each with before/after audit numbers.
4. **Shoreline evidence** — close shots of banks/verges at gameplay
   distance, not just the audit passing.

## Anti-patterns

- Sculpting mountains with no named geology ("make it look natural").
- Averaging heightmaps down for distant terrain (dome factory).
- Snow painted by altitude alone, sticking to vertical cliffs.
- Water planes laid over uncarved terrain, edges hidden by hope.
- Props placed by centre height on slopes, corners floating.
- 8-bit heightmaps over a 900 m range (3.5 m stair-steps everywhere).
- Boulders scaled by eye next to no human reference.
