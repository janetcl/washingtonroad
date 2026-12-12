#!/usr/bin/env python3
"""Scaffold a tool-neutral vegetation plan/audit.

Usage:
    python3 make_foliage_plan.py "Project or biome" [-o OUT.md]

The template mirrors references/foliage-worksheet.md. It asks for
operations, required properties, verification, and fallbacks before
any product-specific implementation.
"""
import argparse
import datetime
import sys

TEMPLATE = """# Tool-neutral vegetation plan / audit — {name}

Project / biome / map: {name}
Team and available production time:
Required ship/milestone date:
Date: {date}
Known capabilities affecting fallbacks (instancing, alpha/mip control,
deterministic regeneration, per-instance data, profiler categories):
Current stack, only if an implementation mapping is requested:

Rule: state operation -> required property -> verification -> fallback.
Product-specific implementation comes only after those four items.
Every unique asset answers: "what reuse was rejected, and why?"

## 1. Verdict and constraints

Can this team cover the scope by the date? What breaks first?
Visibility (camera distances/heights):
Gameplay obligations (cover, traversal, blocking, guidance, state change):
Motion and lighting obligations:
Bespoke landmarks (and why modular is insufficient):
Populations that must be modular because of scale:

## 2. Kit inventory and design intent

| Species/class | Biomes/states | Architecture intent | Reference status | Sign-off |
|---|---|---|---|---|
| | | | | |

Missing reference scales (whole plant / repeated elements / populations):

## 3. Reuse architecture

Existing plants reused as-is:
Variants (proportion, palette, lifecycle, damage, accumulated growth):
Structures reused (trunks, branches, roots, patches):
Clusters reused within/across species:
Repeated elements reused with material/state changes:
New uniques — rejected reuse and visible/gameplay reason, per asset:

## 4. Tool-neutral operation map

| Operation | Required property | Implementation | Verification | Fallback |
|---|---|---|---|---|
| Tileable surface + relief | No obvious repeat; calibrated response | | Distance + lighting check | |
| Canonical repeated element | Silhouette/fold read at target size | | Orbit + distance check | |
| Sheet/atlas + material data | Clean alpha; coherent normals/aux | | Edge/mip/backlight checks | |
| Element/cluster geometry | Tight opacity; useful parallax; LOD path | | Overdraw/silhouette checks | |
| Cluster distribution | Reusable, controlled variation | | Population/landmark views | |
| Distance simplification | Preserves silhouette/value/color/motion | | Transition sweep | |

## 5. Class requirements

Large plants/trees (architecture, detail falloff, variants):
Gameplay bushes/volumes (affordance, readability, interaction, state, shadows):
Ground cover (primitive, patch size, aggregate shading, taper, blends, category costs):

## 6. LOD and transition ladder

| Stage | Representation | Entry/exit | Shadows | Verification |
|---|---|---|---|---|
| Near elements/clusters | | | | |
| Mid-distance aggregate | | | | |
| Far impostor/ground-only | | | | |

## 7. Budget and evidence (derive here; never import another game's targets)

| Class/biome | Render budgets | Memory/streaming | Measurement context | Result | Owner |
|---|---|---|---|---|---|
| | | | | | |

Profiler-aligned cost categories:
Baseline location and regression cadence:

## 8. Distribution and integration

Procedural background rules:
Art-directed composition:
Gameplay placement owner/cleanup:
Shared terrain/rock/plant color-value system:
Lighting-state verification:

## 9. Pass plan

Pass 1 — editable structure/coverage. Exit:
Pass 2 — authored identity/hand tuning. Exit:
Pass 3 — measured performance/finish. Exit:
Default-generator check:

## Decision log

Keep / transform / simplify / cut / save for later:
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Scaffold a tool-neutral foliage plan/audit.")
    parser.add_argument("name", help='Project or biome name, e.g. "Volcanic biome"')
    parser.add_argument("-o", "--out", help="Write to this file instead of stdout")
    args = parser.parse_args()

    text = TEMPLATE.format(name=args.name, date=datetime.date.today().isoformat())
    if args.out:
        with open(args.out, "w", encoding="utf-8") as handle:
            handle.write(text)
        print(f"wrote {args.out}", file=sys.stderr)
    else:
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
