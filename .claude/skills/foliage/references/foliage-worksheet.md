# Tool-neutral vegetation plan / audit — foliage

Copy this file or run `python3 scripts/make_foliage_plan.py "Project or biome"`.

Rule for every recommendation: state the **operation**, the **required property**, how it will be **verified**, and the **fallback** if the current stack cannot provide that property. Add product-specific implementation only after those four items. Every proposed unique asset must answer: “what reuse was rejected, and why?”

Project / biome / map:
Team and available production time:
Required ship/milestone date:
Known capabilities that affect fallbacks (instancing, alpha/mip control, deterministic regeneration, per-instance data, profiler categories):
Current stack, only if an implementation mapping is requested:

## 1. Verdict and constraints

Can this team cover the scope by the date? What breaks first?
Visibility (camera distances/heights):
Gameplay obligations (cover, traversal, blocking, guidance, state change):
Motion and lighting obligations:
Which plants are bespoke landmarks, and why is modular treatment insufficient there?
Which populations must be modular because of scale?

## 2. Kit inventory and design intent

| Species/class | Biomes and states | Architecture / silhouette intent | Reference status | Style-sheet sign-off |
|---|---|---|---|---|
| | | | Scientific + common names? Overall/close/population? | |

Missing reference scales (whole plant / repeated elements / population behavior):

## 3. Reuse architecture

Existing plants reused as-is:
Variants through proportion, palette, lifecycle, damage, or accumulated growth:
Trunks/branches/roots or other structures reused:
Clusters reused within and across species:
Repeated elements reused with material/state changes:
New unique assets — for each, rejected reuse and visible/gameplay reason:

## 4. Tool-neutral operation map

| Operation | Required property | Project implementation | Verification | Fallback / trade-off |
|---|---|---|---|---|
| Create tileable surface material and relief | No obvious repeat; credible large/medium relief; calibrated response | | Gameplay-distance tiling and lighting check | |
| Author canonical repeated element | Correct silhouette/fold at target texel size; controlled variation | | Orbit + closest/farthest view | |
| Compose sheet/atlas and material data | Clean alpha; coherent normals/aux data; lifecycle + distant form reserved | | Edge, mip, backlight, and distance checks | |
| Cut element/cluster geometry | Tight to opacity; enough form for parallax; element-level LOD path | | Overdraw and silhouette checks | |
| Assemble and distribute clusters | Reusable variants; controlled non-repetitive variation | | Population and landmark views | |
| Simplify for distance | Aggregate/impostor preserves silhouette, value, color, and motion well enough | | Transition sweep at gameplay speeds | |

## 5. Class requirements

### Large plants / trees
Primary-to-secondary architecture and silhouette controls:
Detail falloff by viewer distance/height:
Variant transformations:

### Gameplay bushes / volumes
Exterior affordance (cover/blocking):
Interior and close-camera readability:
Movement/interaction response:
State progression and “no longer affords gameplay” appearance:
Shadow representation by LOD:

### Ground cover
Minimum readable primitive and patch granularity:
Aggregate normals/shading approach:
Boundary taper and population color cross-mixing:
Density/LOD handoff to ground material:
Runtime category overheads counted (atlas/material/mesh/instance/shader variants):

## 6. LOD and transition ladder

| Stage | Representation | Entry/exit condition | Shadow policy | Transition verified how? |
|---|---|---|---|---|
| Near elements/clusters | | | | |
| Mid-distance aggregate | | | | |
| Far impostor/ground-only | | | | |

## 7. Budget and evidence

Derive targets from this project's density, view, and hardware. Do not import another game's numbers.

| Class/biome | Rendering budgets | Memory/streaming budgets | Measurement view/build | Current result | Owner |
|---|---|---|---|---|---|
| | GPU, vertices/tris, overdraw, draws/instances, shadows | Textures, geometry, build/streaming | | | |

Cost categories aligned to profiler breakdown:
Baseline location and regression cadence:
Last engine/pipeline change re-measured:

## 8. Distribution and integration

Procedural background rules (inclusion, exclusion, clumping, falloff, scale/orientation/state):
Art-directed composition responsibilities:
Gameplay placement owner and cleanup pass:
Terrain/rock/plant shared color and value system:
Lighting-state verification (brightest, darkest, strongest color shift):

## 9. Pass plan

Pass 1 — editable structure and coverage. Exit criteria:
Pass 2 — authored identity and hand tuning. Exit criteria:
Pass 3 — measured performance and finish. Exit criteria:
Default-generator check (custom silhouette, palette, distribution, random ranges; landmarks hand-finished):

## Decision log

Keep:
Transform into variants:
Simplify:
Cut:
Save for a later project:
