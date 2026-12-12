# Species and conifers

The branching rules behind the numbers in `../data/species_ref.json`.
`gltf_tree_check.py` gates the silhouette; this file is how to make a
tree that passes for the right reasons.

## Reading the species data

- `height_m`: mature open-grown range. Young trees legitimately run
  shorter (the checker allows 0.6x by default) — but a 6 m "redwood
  forest" is a scale bug, not youth. Miniature-style packs use
  `--stylized-scale`.
- `crown_shape`: Spherical / Flame / Hemispherical / InverseConical /
  Conical / TaperedCylindrical / palm. Conical species (spruce, fir,
  larch) get the pointed-apex gate.
- `crown_base_frac`: where the crown (radius ≥ 25% of max) starts.
  Forest-grown trees carry higher crowns than open-grown; pick within
  the range by stand density and stay consistent per stand.
- `profile10`: normalized crown radius per height band (0 = no crown
  in that band). Shape your generator's radius-by-height curve to
  this before adding noise; the checker fails any band off by > 0.30.
- `habit`: evergreen_conifer / deciduous_conifer / deciduous /
  marcescent (holds dead leaves) / evergreen_broadleaf / palm.
- `phenology_offsets`: leaf-out / colour / fall timing as season
  fractions relative to the reference species (negative = earlier).
  `autumn_ramp`: sRGB colour progression for seasonal palette swaps.

## Conifer branching: spruce vs fir vs larch vs pine

These four read differently at 20 m, and the difference is branching,
not needle colour:

- **Spruce**: limbs turn 137.5° ± 20° around the trunk (golden-angle
  phyllotaxis). Heavy lower limbs **dip near the trunk then curl up**
  at the tips: start angle `30*(1-w) - 18*w*g ± 8` degrees where
  `w = (len/5.2)^2` and `g` is the gravity/droop factor. Curtains of
  hanging branchlets drop 15-45°, ending ~60° below level. Use 9-arm
  folded twig cards (~40 tris, arms folded ~30° up so they are never
  flat planes). Dense stands develop a bare dead lower zone; hanging
  tips stop 0.15 m above ground (0.25 m in snow).
- **Fir**: regular whorls of 4-6 level/slightly-rising limbs (4-14°)
  every 0.45-0.6 m, carrying **flat two-ranked sprays** (55-72°
  alternating). The failure mode is regularity: sprays stacked like
  sheets of paper. Raise card side arms 25° into a V, add ±18° pitch
  and ±20° roll jitter, alternate sprays 5 cm above/below the limb,
  and add arching upper/lower sprays every second station.
- **Larch** (deciduous conifer): open irregular cone, pendulous
  twigs, golden autumn needles (`#d9a531`), bare knobbly winter spurs
  with persistent 2-4 cm cones. Near (< 3 m) use needle rosettes on
  spurs; mid/far use crossed 9 cm fuzz sleeves along thin twigs —
  rosettes alone read see-through from afar (crown fill 0.62 vs 0.88).
- **Pine**: whorls of branches with bare trunk between, crown
  concentrated high (crown base 0.45-0.75 in the species data).
  Needles in tufts at branch ends, not along the whole limb.

Branch curvature rule for every species: add 2-3 sine-wave crooks
along every limb/branchlet/twig (0 at base, amplitude 2% of length on
live limbs, 3.5% dead, 4-8% twigs) so no limb reads as a straight
diagonal stick. The checker's SVD gate (median path/chord >= 1.010)
is the measurable form of this rule.

Stand spacing: place large-to-small keeping `k * (R_i + R_j)` apart
(k = 1.0-1.3 oak/maple/willow/pine, 0.8-1.2 fir/spruce/cypress; aspen
in clonal clumps of 8-22 stems, palms in groups of 3-8); carve ragged
forest edges with smooth macro noise (>30th percentile).

## Broadleaf notes

- **Oak**: massive, irregular, dead twigs retained in the crown;
  asymmetry is correct — a symmetric oak reads as a lollipop.
- **Ash**: open crown, light passes through; keep card density low and
  let the sky show in the profile gaps.
- **Birch/aspen**: fine twig curtains, pale trunks; the crown is
  translucent at edges. Aspen leaves tremble — high-frequency,
  low-amplitude crown shimmer in wind (see `grass-and-wind-glsl.md`),
  kept under the shimmer gate's tolerance by amplitude, not by luck.
- **Willow**: only at water. The curtain nearly reaches the ground;
  profile band 0 is wide, unlike every other broadleaf here.
- **Beech/hornbeam**: marcescent — young trees and hedges hold copper
  dead leaves all winter. A winter scene with bare beech saplings
  misses a readable detail.
- **Maple**: autumn colour starts at the top and outside of the crown;
  a uniform orange blob is the lazy version.

## Generator guidance

1. Start from the profile curve: radius-by-height from `profile10`,
   crown base from `crown_base_frac`, height sampled from the range.
2. Grow limbs with species curvature (spruce dip-upturn, fir flat
   sprays + jitter, broadleaf arch) and emit `branches.json` polylines
   alongside the mesh so `gltf_tree_check.py --branches` can gate
   curvature.
3. Place foliage clusters (per the `foliage` skill's cluster system)
   along limbs with density following the profile; vary cluster phase
   and palette per instance.
4. Generate ≥3 variants by sampling height, crown ratio within range,
   profile perturbation, and limb seeds — then run the checker with
   `--variants` to prove they differ.
5. Bake impostors from the *stand* context (neighbour occlusion
   included) per `impostor-blending.md`, and gate brightness parity.
