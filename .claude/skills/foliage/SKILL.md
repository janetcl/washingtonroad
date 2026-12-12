---
name: foliage
description: "Tool-agnostic guidance for planning, building, or auditing real-time game foliage — trees, gameplay bushes, ground cover, and ivy — using Jobye Karmaker's modular vegetation method (Middle-earth: Shadow of War): separate leaf and branch assets, build a reusable cluster, instance it, optimize elements rather than whole plants, work in passes, and manage measured budgets. Use when someone asks about foliage, vegetation, game trees, bushes, grass, leaf cards, alpha overdraw, cluster instancing, LODs, impostors, propagation, biome variants, or covering many environments with a small team, regardless of engine or content tools. Not for offline film vegetation, botanical illustration, or tool-specific click-by-click instructions."
---

# Foliage — modular vegetation without tool lock-in

Source: Jobye Karmaker (Jobye-Kyle Karmaker), *Approaching Modular Vegetation in Games*, Digital Dragons (uploaded 2019-06-04). Video: https://www.youtube.com/watch?v=NuBMKTFLBFE — full auto-caption transcript in `references/transcript.md`, faithful talk notes in `references/karmaker-method.md`.

The products named in the talk are evidence of one production implementation, not requirements. This skill deliberately translates Karmaker's workflow into **operations, required properties, and checks** that can be implemented in any suitable modeling, texturing, procedural-generation, baking, placement, and rendering stack. Named tools belong in the source references, not in the advice.

## How to give tool-neutral advice

For every recommendation, state:

1. **Operation** — what transformation or production decision is needed.
2. **Required property** — what must be true of the result.
3. **Verification** — how to inspect or measure it.
4. **Fallback** — what changes if the current stack cannot provide that property.

Only add a product-specific implementation after those four items, and only when the user's stack is known or they explicitly ask for clicks/settings. Do not turn a tutorial's button sequence into the method. If a missing capability changes the result — clean alpha baking, instancing, mip control, deterministic regeneration, per-instance variation, or cost breakdowns — name the missing capability and the resulting trade-off.

Context that forced the source method: Karmaker joined Monolith mid-production as the only dedicated vegetation content artist and covered five open worlds in about twelve months with borrowed technical support. His own verdict was not that the result was groundbreaking, but that it was competently executed under constraint. This skill therefore optimizes for shippable coverage, reuse, and measurable cost — not for the most elaborate plant that can be authored once.

## The method in one sentence

**Separate a plant into reusable materials and repeated organic elements, assemble a small number of clusters from them, distribute those clusters everywhere, optimize the elements before the whole plant, and keep the system editable while measured budgets drive each pass.**

## Step 0 — Establish constraints before choosing tools

Decide whether a modular vegetation system is warranted from the production constraints, not from fashion or a preferred application:

- How many biomes, maps, species, variants, and states must be covered?
- Who owns vegetation, and how much time is actually available?
- From what distances and camera heights will plants be seen?
- What must vegetation do besides look present — conceal, block, guide, burn, bend, sway, be climbed, be traversed, or mark a boundary?
- What are the target frame, memory, streaming, shadow, and transparency budgets?
- Which parts need unique silhouettes because they are landmarks, and which can disappear into repeated populations?

Modular reuse pays when maps, variants, and ship pressure multiply. A single hero plant may be better as a mostly bespoke asset. State that judgment explicitly rather than forcing every plant through the same pipeline.

## Step 1 — Reference the plant as a system, then lock the design brief

Reference work must answer design questions at three scales:

1. **Whole-plant architecture:** silhouette, proportions, branching pattern, canopy volume, and how appearance changes with age or damage.
2. **Repeated elements:** leaf or frond shape, branchlets, flowers, dead material, bark character, and how elements attach and overlap.
3. **Population behavior:** spacing, clumping, edge falloff, ground litter, co-occurring species, and where the plant does and does not grow.

Search by **scientific name** as well as common name. Karmaker found that it returned higher-resolution botanical material and sometimes ready-made leaf scans. Gather large, small, mature, damaged, seasonal, and dead variants where the game needs them.

Organize the result into a style sheet per biome or region, covering trees, bushes, ground cover, overall compositions, and close details. Get design/art sign-off before production geometry. The purpose is not bureaucracy: it prevents every later asset from becoming a new visual argument.

## Step 2 — Build reusable surface materials and parts

Separate surface materials — bark, cut wood, mossy rock contact, leaf color variation — from assembled plants. A reusable material can then serve multiple species, sizes, and states.

A tool-neutral bark workflow is:

1. Start from captured, scanned, painted, or synthesized source material.
2. Make it tile without a visible repeat at expected viewing distances.
3. Derive relief from that source, even if the first height/relief pass is rough.
4. Use the relief to establish large and medium forms; do not spend the schedule sculpting detail that will never resolve.
5. Add fine detail and clean the color response so material values remain plausible across the game's lighting range.
6. Verify tiling, relief, color, and specular behavior from gameplay distance under representative lighting — not only in an isolated material preview.

Orientation matters more than application choice. Tall, narrow trunks can benefit from a vertically biased tiling layout because it reduces visible repetition, but any non-square or directional layout must be checked for seams and stretching on real geometry.

Use the same relief data to generate simple reusable parts where possible. Karmaker's useful pattern was to displace simple paths or low-detail forms with bark relief to create a small root kit instead of modeling every root. The general rule is: **derive simple parts from existing data before sculpting new ones**.

Do not adopt an unfamiliar material pipeline in the middle of production unless it provides a required property the current one cannot. Fluency and iteration speed are production properties, not excuses.

## Step 3 — Separate leaves from branches and build the cluster

This is the central modular operation. A traditional merged canopy card bakes branches and leaves into one large, inefficient surface. Karmaker's alternative keeps the repeated leaf or frond independent from its supporting branch structure.

### Canonical repeated element

Create one high-quality repeated element per family — a leaf, needle spray, frond, blade bundle, or equivalent — rather than many unique versions. Model or sculpt the forms that affect silhouette, thickness, folding, and light response. Leave detail below the expected texel or screen size to textures. Variations should begin with scale, bend, orientation, color, age, and damage state before new geometry is considered.

### Sheet or atlas composition

Compose repeated elements along branch structures explicitly. Generate color, transparency, normal/relief, and any auxiliary material data through a process that preserves:

- accurate alpha silhouettes;
- normals that describe the three-dimensional arrangement rather than a flat card;
- clean color in transparent padding;
- consistent scale and texel density across elements that will share geometry;
- room for lifecycle/state variants and a simplified distant representation.

Whatever renderer, baker, or capture path is used, judge it by these outputs. “The tool has a foliage preset” is not a quality criterion.

### Alpha and minification discipline

Most foliage that looks noisy, haloed, or disappears with distance has an image and filtering problem, not a modeling problem.

- Extend or dilate edge colors into transparent regions so filtered samples do not pull in an unrelated background color.
- Inspect every relevant mip level, especially for needles, thin blades, and sparse leaves.
- Avoid import or compression settings that aggressively sharpen alpha-covered color into sparkle or premature disappearance.
- Test against bright sky, dark ground, backlight, and the expected minimum and maximum viewing distances.
- Treat authored or adjusted lower-resolution levels as legitimate art assets when automatic reduction destroys coverage.

### Element geometry and clusters

Cut geometry tightly around meaningful opacity. Minimize invisible quad area while retaining enough bends or crossed planes for parallax and changing silhouettes. LOD the individual elements and their spacing before resorting to indiscriminate whole-plant decimation.

Assemble one or two reusable clusters per family, then distribute instances with controlled variation in orientation, scale, reflection where appropriate, color, phase, and state. The cluster is the unit of reuse, optimization, and variation. Unique placement of every leaf is production waste unless the plant is a close-up hero.

At distances where internal cluster parallax no longer reads, replace it with a simpler aggregate surface or impostor. Reserve atlas and geometry space for that representation from the beginning. Transition quality — silhouette, lighting, color, and motion — matters more than the name of the simplification feature used to produce it.

### Verify the trade

Compared with merged cards, decoupled clusters should buy some combination of:

- higher effective leaf resolution;
- stronger three-dimensional breakup;
- less transparent overdraw;
- cheaper variant creation.

They often cost more vertices or instances. Measure both sides. If the project receives none of the benefits, the modular construction is not justified for that plant class.

## Step 4 — Trees and other large plants

Build large plants as architecture plus population:

1. Primary trunk and major limbs establish identity and silhouette.
2. Secondary branching establishes canopy volume and attachment zones.
3. Reusable clusters provide surface density and breakup.
4. Distinctive bends, breaks, lean, root flare, and damage are applied as art-directed structure, not left to generic randomness.

Reduce structural and canopy detail with distance from the expected viewer and with height when the viewer is normally below. Near-ground roots and lower trunk deserve more care than a canopy top that is only read as silhouette.

Create variants through proportions, branching, cluster ratios, lifecycle state, color, and accumulated growth such as snow, ash, moss, flowers, or deadwood. A biome variant is a controlled transformation of a proven plant, not a second production from zero.

Budgets must reflect local density. A forest seen as hundreds of overlapping canopies needs a cheaper unit than a sparse landmark tree. Karmaker's densest map forced his cheapest trees; that inversion is the lesson, not his exact counts.

## Step 5 — Gameplay bushes and interactive volumes

Design bushes as readable volumes with gameplay obligations:

- The exterior must read full enough to justify concealment or collision.
- The interior and close-camera behavior must not hide the player, enemies, objectives, or exits unintentionally.
- Movement through the volume should part, bend, fade, dim, or otherwise respond without distracting popping or camera-filling leaves.
- A destroyed, burned, frozen, or otherwise disabled bush must stop visually affording the gameplay it no longer provides.

A cluster-based bush can be one reusable cluster repeated into a small number of size classes. Vary biome and condition through palette, lifecycle mix, density, added growth, and accumulated material. Put the full relevant state range — healthy through senescent or dead — in the source data so ratios can be art-directed per cluster and biome.

For directional state change, encode progression in material data such as a gradient or threshold and preview the full transition before shipping it. Karmaker used this principle for burn direction; the tool-neutral rule applies to burning, wilting, freezing, infection, seasonal loss, or magical decay.

Include shadow cost separately. If full shadow casting is unaffordable at distance, define which LODs cast, simplify the shadow representation, or bake/staticize where the lighting model permits. Never discover the shadow bill after the visible mesh is approved.

## Step 6 — Ground cover: protect the frame from the smallest assets

Ground vegetation is propagated at a scale where unit cost dominates. It usually should not receive the same geometric richness as trees or hero bushes.

- Use the smallest primitive that reads correctly — often a single triangle or minimal crossed geometry per blade/element, depending on shading and motion.
- Size patches around traversal, reaction, culling, and streaming granularity. Oversized patches react implausibly when crushed, crossed, or partially occluded.
- Bias normals toward the aggregate ground lighting direction while retaining enough variation to avoid a flat sheet. Verify that self-shadowing or ambient occlusion does not make the base look dirty or detached.
- Taper height and density toward patch boundaries so paths, clearings, and biome transitions do not end in a wall.
- Cross-mix source colors between adjacent populations. If green and dry grasses must blend, include some of each hue/value family in both source sets.
- LOD by removing elements, reducing patch complexity, and handing appearance back to the ground material before the population becomes subpixel noise.
- Count atlas, material, mesh, shader-variant, and instance-category overheads in the actual engine. Splitting content by region is not free if every sheet or type consumes a scarce runtime category.

Ground foliage succeeds as a continuous surface system, not as thousands of individually interesting plants.

## Step 7 — Distribution and world integration

Separate three placement responsibilities:

1. **Ecological background:** broad procedural or rule-based distribution for non-critical populations.
2. **Art-directed composition:** deliberate framing, landmarks, paths, clearings, sightlines, and biome transitions.
3. **Gameplay placement:** cover, navigation, hazards, resources, traversal markers, and encounter readability, owned jointly with level design.

Distribution rules should include inclusion areas, exclusion areas, density falloff, spacing/clumping, scale/orientation ranges, surface alignment, and state ratios. Add multi-scale irregularity so populations do not look uniformly sprinkled or tiled. Keep vegetation out of trunks, paths, doors, collision volumes, and other authored objects unless intentional.

A practical production flow is an automatically generated first population, followed by targeted hand correction. For very large worlds, increase procedural responsibility so humans spend their time on landmark composition, gameplay spaces, and visible failures rather than placing background instances.

Design the ground material and foliage as one visual system. Share color/value notes, litter, moss, soil exposure, and species hints between terrain, rocks, trunks, and ground cards. Karmaker's strongest terrain result came from a loop in which the terrain artist laid down values first, the vegetation matched them, and the terrain then echoed the vegetation back. The names of the applications used for that loop are irrelevant; the shared value system is the method.

Finally, verify calibrated materials at the brightest, darkest, and most color-shifted lighting states the game allows. Physically based ranges only help if the source values really stay in range.

## Step 8 — Work in passes with explicit exit criteria

### Pass 1: structure and coverage

Keep source assets editable and procedural enough to generate variants quickly. Placeholder surfaces are acceptable if scale, silhouette, distribution, and gameplay volumes can be judged. Exit when every required biome and plant class exists in rough form and can be traversed and profiled.

### Pass 2: identity and art direction

Replace placeholders with authored materials, parts, and clusters. Hand-tune silhouettes from relevant viewpoints, canopy breakup, overdraw, color/state ratios, and biome identity. Use lessons from later assets to revisit early weak ones; the pass structure exists partly so first attempts are not permanent.

### Pass 3: performance and finish

Apply measured reductions, simplify distant representations, tune transitions and shadows, and finish material response against near-final lighting. Exit only when visual targets and budgets are met on target hardware or a defensible proxy.

Do not collapse these passes into “make final art, then optimize if time remains.” Optimization information from pass 1 should change what pass 2 builds.

## Step 9 — Own reuse and cost as production systems

### Reuse from macro to micro

Before authoring anything new, search in this order:

1. an existing plant that can be reused as-is;
2. a variant through proportions, state, palette, or accumulated growth;
3. an existing trunk, branch, root, or ground-patch structure;
4. an existing cluster with a new distribution or ratio;
5. an existing repeated leaf/element with new material state;
6. only then, a new source asset.

Every proposed unique must answer: **what reuse was rejected, and why?** “More variety” is not enough unless the exact visible repetition or gameplay ambiguity is identified.

### Measure cost continuously

Maintain a living record by plant class, biome, and map. Record the dimensions the target renderer actually charges for, which may include GPU time, vertex/triangle throughput, transparent overdraw, instance or draw count, shadow passes, texture memory, streaming, CPU placement/culling, and build size.

Align materials and asset categories with the available profiler's breakdown so the expensive category can be named. Re-measure after content changes, after optimization, and after engine or pipeline changes made by other people. Karmaker caught an unrelated engine change that roughly doubled vegetation cost because he had a baseline; without one, the regression would have looked like an art problem.

### Avoid the default-generator look

Any procedural plant system becomes recognizable when its default species, branching curves, distributions, materials, and random ranges ship untouched. Avoid that outcome through custom reference, silhouettes, state palettes, distribution rules, constrained random ranges, and hand-finished landmarks. Keep parameters editable early so variants and late budget cuts are regenerations or controlled adjustments, not remodels.

## Required output

When invoked on a specific project or asset set, deliver a **vegetation plan/audit** in this shape (worksheet in `references/foliage-worksheet.md`; or run `python3 scripts/make_foliage_plan.py "Project or biome"`):

1. **Verdict.** Can this team cover the scope by the required date? Where does it break first?
2. **Constraints.** Visibility, gameplay obligations, lighting/motion/state needs, target budgets, and which plants warrant bespoke treatment.
3. **Kit inventory.** Species/classes per biome, existing assets, reference/style-sheet status, and design sign-off.
4. **Reuse architecture.** Macro-to-micro reuse map; biome/state transformations; every unique asset with the reuse it rejected and why.
5. **Cluster and material specification.** For each operation: required property, project implementation, verification, and fallback. Do not answer with product names alone.
6. **Class plans.** Separate requirements for large plants/trees, gameplay bushes/volumes, and ground cover.
7. **LOD and transition ladder.** Element, cluster, aggregate, and impostor stages; shadow policy and transition checks.
8. **Budget and evidence table.** Project-derived targets and measurements. State the hardware/build/view used, and never import another game's numbers as targets.
9. **Distribution plan.** Procedural background, authored composition, gameplay placement, exclusions, and terrain color/value integration.
10. **Pass and profiling plan.** Exit criteria for passes 1–3, measurement cadence, category breakdown, and regression baseline.

If the user's stack is known, add a clearly separated implementation mapping after the tool-neutral plan. If it is unknown, ask only for the capabilities needed to choose among fallbacks — instancing, alpha/mip control, procedural regeneration, per-instance data, and profiler categories — rather than demanding a brand name.

## Anti-patterns

- Teaching a product's default workflow instead of the operation and required output.
- Merged branch-and-leaf mega-cards that starve leaf resolution and inflate transparent area.
- Unique leaves, barks, trunks, and plants authored before reuse and controlled variation are exhausted.
- Unpadded alpha, unexamined mips, and distance sparkle blamed on “the engine.”
- Optimizing an assembled plant at the end instead of LODding elements and clusters from the start.
- Ground populations with hero-plant geometry, wall-like edges, flat or dirty aggregate shading, and hues that cannot blend.
- Bushes that visually swallow the player or still look like cover after their gameplay state is gone.
- Uniform procedural sprinkling, especially where gameplay placement should be authored.
- Vegetation and terrain developed in separate color worlds and expected to blend at contact.
- A single opaque cost category that prevents the profiler from naming what became expensive.
- Adopting unfamiliar software mid-production without a required capability and measured benefit.
- Shipping generator defaults and attributing the recognizable result to the generator.

## References

- `references/karmaker-method.md` — faithful notes in talk order, including the original tool-specific implementation as source evidence, caption corrections, and unknowns. Read it before citing a detail that this tool-neutral version generalizes.
- `references/transcript.md` — full auto-caption transcript. Read when a claim needs checking against what Karmaker actually said.
- `references/foliage-worksheet.md` — blank tool-neutral vegetation plan/audit matching Required output.
