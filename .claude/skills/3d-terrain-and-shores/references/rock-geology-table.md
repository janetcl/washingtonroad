# Rock geology table

Name the geology before sculpting (Rule 1 in `../SKILL.md`). Mid-band
features are 0.3-3 m; feature scales are game-world metres for a
human-scale (1.8 m) player. Talus is the angle loose debris rests at;
slopes steeper than talus shed rock, gentler slopes accumulate it.
Palettes are sRGB starting points under neutral noon light — re-gain
them under the game's lighting with `realtime-3d-lighting`.

| Rock type | Mid band (0.3-3 m) | Macro form | Starting sRGB palette |
|---|---|---|---|
| Massive sandstone (canyons, towers, mesas) | Few thick units (5-40 m), 1-3 strong partings, vertical joints, rounded spall scars/alcoves (0.3-1.5 m) | Vertical walls over 30-38° talus/shale, flat or domed caps | `#8e4a2c`, `#a65c38`, `#b8734a`, dark desert-varnish streaks |
| Thin-bedded sandstone / shale / siltstone | Strata steps 0.2-0.8 m, recessive soft beds | Stair-stepped canyon walls, benches, banded slopes | Per-layer +/-8%; shale greyer, sandstone warmer |
| Limestone / karst | Bedding steps 0.2-2 m, joint grooves (grikes) 0.3-2 m deep, solution runnels | Vertical cliffs, karst pavements, overhangs | `#b8b2a4`, `#9c9688`, grey-black water streaks |
| Granite (domes, tors, boulder fields) | Widely spaced orthogonal joints (2-10 m), exfoliation sheets (0.3-2 m), corestones | Rounded domes, tors, angular boulder piles | `#9a948c`, `#7c766e`, pink feldspar `#a08070`, lichen |
| Basalt (columns, volcanic islands) | Hexagonal columns (0.3-1 m) with stepped tops, 5-20 m flow tiers | Stepped plateaus, columnar sea cliffs and stacks | `#3a3836`, `#2e2c2a`, rusty `#5a4032` weathering |
| Chalk cliffs | Near-vertical faces, dark flint bands every 0.5-2 m, rockfall scars 0.3-1.5 m | White cliffs over wave-cut platforms, rounded turf tops | `#e8e4d8`, `#d8d4c8`, green algae at base |
| Glacially scoured bedrock | Smooth stoss whalebacks, plucked lee steps 0.3-2 m, joints | Roches moutonnées, rock lake basins | `#8a8a84`, wet dark, lichen patches |
| Slate / schist | Steep foliation plates 0.1-0.5 m, jagged edges | Sawtooth ridges | `#5a5a5c`, `#6a6458` |

## Mud preset baseline

For wet dirt roads, paths, and gateways (`farm_track`): half-width
1.7 m, ruts at +/-0.74 m (width 0.40 m, depth 0.03-0.15 m), water
offset -0.088 m, wet base 0.42. Palette: dark `#2b1f15`, mid
`#4c3826`, clay `#6b5139`, silt `#6a5c4b`, crust `#8f775a`, wet brown
`#3a2513`, trampled verge `#352a1c`. Relief bands: 1-6 cm crumbs/lugs,
6-40 cm clods/prints/slabs, 0.4-2 m ruts; `terrain_audit.py
--mud-window` gates the fine/mid band RMS on close-ground grids.

## Using the table

1. **Pick by place, not by texture.** A logging valley in granite
   country has blocky jointed outcrops and angular talus; the same
   valley in sandstone has fins and benches. The geology decides what
   the sculpting tools are even for.
2. **Feature scale is a budget.** River boulders are sized from the
   geology's block scale and the stream's competence, then audited
   (`terrain_audit.py --rock-max-height`, scale outliers). A 15 m
   boulder in a 2 m creek is wrong in every geology.
3. **Talus is a slope rule.** Slopes above the talus angle must show
   bare rock or active scree; slopes below accumulate debris and soil.
   Attribute shading (slope -> rock/scree/soil) implements this
   directly.
4. **Weathering follows structure.** Streaks run down joint lines,
   lichen favours pole-facing aspects, cavity darkening collects in
   joints. Random grunge noise is not weathering.
5. **Stylization keeps the skeleton.** A faceted low-poly granite keeps
   joint blocks, talus angles, and block scale; it simplifies the
   surface finish. Silhouette and proportion carry the geology read.

## Mountain checklist

- Crest structure from ridged multifractal `(1 - |n|)^2` (6-8 octaves,
  domain warp 0.3, thermal passes ~40°), not fBm domes.
- Distant LODs coarsened by `max(cell)` (crest-preserving), never
  averaged.
- Snow: `smoothstep(s - 100, s + 100, y + 150*noise) * (1 -
  smoothstep(35°, 50°, slope))`; snowline 200-400 m lower on poleward
  aspects; strata follow warped altitude bands.
- Talus aprons at cliff bases at the table's angle, fading into soil.
- Aerial haze `exp(-d/L)` toward the horizon colour, each ridge layer
  paler and bluer.
- Skyline heights from bearing/elevation
  (`height = dist * tan(elev) + cam_y`), checked against the 1.8 m
  player.
