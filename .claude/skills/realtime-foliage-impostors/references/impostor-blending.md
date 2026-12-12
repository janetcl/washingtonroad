# Impostor blending

Octahedral impostor math for real-time tree/vegetation cards, written
for a `cards.fs`-style shader with an offline card baker. The rules
that matter, in order: blend views continuously, blend in
premultiplied space, calibrate against the stand, and keep dynamic
lighting parity.

## Octahedral atlas layout

The view sphere is mapped to a 2D grid (e.g. 8x8 views over the upper
hemisphere plus lower rows if the game allows looking up). Each cell
renders the tree from that direction with the same framing (bounds
sphere fitted, same texel density), storing albedo + alpha, and for
dynamic lighting: view-space normal and a sun/ambient visibility pair.

## 4-neighbour bilinear blending

At runtime, map the view direction to continuous atlas coordinates.
Elevation: `r = clamp((e - e_low) / de, 0, N - 1)`, `r0 = floor(r)`,
`r1 = min(r0 + 1, N - 1)`, `fr = r - r0`. Azimuth wraps continuously
across +/-pi: `q = a / da + offset`, `q0 = floor(q)`, `fa = q - q0`,
`a0 = floored_mod(q0, M)`, `a1 = floored_mod(q0 + 1, M)`. Bilinear
weights: `w00 = (1-fr)*(1-fa)`, `w01 = (1-fr)*fa`, `w10 = fr*(1-fa)`,
`w11 = fr*fa`. Sample all 4 discrete atlas tiles — never interpolate
the tile index, and never snap (`ROUND`) to the nearest cell: snapping
produces a visible pop every cell boundary. For octahedral grids
(`cards.fs`), compute bilinear/barycentric weights over the 3 or 4
neighbouring octahedral texels of `octa_encode(dir)`.

```glsl
// w[4]: bilinear weights; P[i]: premultiplied colour; A[i]: coverage
vec3 P = w0*P0 + w1*P1 + w2*P2 + w3*P3;
float A = w0*A0 + w1*A1 + w2*A2 + w3*A3;
vec3 albedo = P / max(A, 1e-4);
```

## Premultiplied everything

Each tile sample produces premultiplied RGB `P_i = C_i.rgb * C_i.a`
and coverage `A_i = C_i.a` (confirm texture import does not
double-premultiply). Bake cards premultiplied with edge colour
dilated **12 passes** outward into transparent texels (`alpha < 0.5`)
during atlas generation, so mipmaps and bilinear fetches never pull
black/magenta background into leaf edges. Blend colour and coverage
separately as above, divide **once** at the end, and only when
`A > alpha_cutoff`. Straight-alpha blending averages the RGB of
transparent texels (often black) into edge pixels and every card
grows a dark fringe against sky — or a bright fringe against dark
ground. Generate mips in premultiplied space or the fringe returns at
distance.

Fog/aerial perspective blends in premultiplied space too:

```glsl
vec3 fogged = (1.0 - h) * P + h * A * airColor;  // h = fog factor
```

Blending fog after the divide double-counts coverage at edges.

## Stand-occlusion calibration

Isolated single-tree bakes come out 9-15/255 too bright compared to
real trees standing inside a forest, where neighbours occlude sky and
bounce. If the card is brighter than the real tree at the switch
distance, every switch flashes. Fix at the bake: bake with
ambient/neighbour shade occlusion (6 surrounding proxy cones at median
nearest-neighbour distance + 12 at 2x distance, or store an AO/cavity
channel in the atlas) so the card's crown brightness matches the real
crown within a few 1/255 steps. A constant runtime gain can only match
one sun angle and one distance; calibration matches by construction.
Verify with:

```bash
python3 scripts/impostor_verify.py parity frame.png \
  --real-box 200:180:100:50 --impostor-box 200:180:500:50
python3 scripts/impostor_verify.py atlas card.png
```

## Dynamic-lighting parity

Cards baked under one sun break at dusk. Two working options:

- Relight via baked world/object normal + depth parallax (`cards.fs`
  `normalTex` + `depthTex`) calibrated against real trees: store a
  normal lit by the same sun/ambient terms as real geometry
  (half-Lambert wrap matches the tree shading) plus paired sun/ambient
  visibility, so shadowed crown parts stay shadowed when the sun
  moves.
- Bake paired Combined `C` and Sun-only `S` components (each with its
  own alpha) and reconstruct at runtime:
  `P = sum(w_i*Cp_i) - sum(w_i*Sp_i) + D * sum(w_i*Sp_i)`, where `D`
  is live sun visibility.

Either way, re-run the parity check at dawn/noon/dusk — parity at noon
only is the constant-gain trap wearing a nicer hat.

## Verification rule

Capture short consecutive frame sequences orbiting across an
azimuth/elevation seam and pulling back into distant minification,
then run `impostor_verify.py` (atlas + parity) and
`motion_stability_check.py` (pop gate) on them. Sparse stills never
prove the absence of view-angle popping.

## Switch discipline

- Switch distance from projected size (same pixel-height logic as
  grass): switch where card texel density matches screen density,
  cross-fade or alpha-dither over a 2–4 m band.
- The card's silhouette is the tree's silhouette **including** the
  trunk to the ground line; floating card bottoms read instantly.
- Ground contact shadow/AO under the card matches the real tree's, or
  the switch pops in the shadow even when the crown matches.
- Budget: atlas memory and overdraw are foliage budgets (see the
  `foliage` skill); a card that needs a 2048 atlas per species has
  failed the budget conversation, not the art one.
