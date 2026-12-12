---
name: game-performance
description: Use when a game stutters, drops frames, hitches when entering new areas, overheats a phone, or must ship in any engine: profiling and performance monitors, CPU or GPU bound, draw calls, instancing, occlusion culling, LOD, shader compilation hitches, or export to desktop, mobile, web, or a store (signing, size budgets, verification). Engine-agnostic: principles, numbers, and checks that transfer; adapt the implementation to your engine's API.
license: MIT
---

# Game Performance (engine-agnostic)

Adapted from `scenario-godot-performance-export` (Scenario Labs, MIT) —
the expert knowledge distilled out of its Godot-specific implementation.
The Godot original proves each claim live in Godot 4.7.2 with measured
numbers; this version keeps the numbers and the checks, and leaves the API
calls to your engine.

Expert level here means every claim about speed comes with a before and
after number from the same harness, every build is verified as a file
before anyone calls it shipped, and the agent knows which numbers the
engine reports wrongly. The stance: measure, classify the bound, fix the
biggest cost, re-measure, compare pictures, then ship builds you have
opened, run and listed.

## Stance (the expert delta)

1. **Classify before fixing.** Frame time is the slower of CPU and GPU,
   so a fix on the other side gains nothing. Live: cutting draw calls
   from 2,501 to 2 dropped CPU from 2.7 to 0.35 ms and left the GPU at
   6.2 ms; only the shadow budget moved the GPU (to 1.7 ms). Run a
   half-resolution pass: when GPU time does not fall, resolution is not
   the problem. First log the video adapter name: a hybrid laptop may
   run on its integrated GPU.
2. **Nodes cost before pixels do.** Per-node update callbacks, thousands
   of nodes and redundant physics objects are the usual CPU cost (one
   case: 115 ms to about 8 ms with render-server items). Replace repeats
   with instanced meshes and a shader, and centralize ticking. Live:
   2,000 mesh instances created in 2.3 ms, 0.6 ms through the render
   server directly.
3. **Spread periodic work.** Random phase per poller, forced raycast
   updates on a disabled ray. Live: 600 agents, worst tick 1.93 to
   0.64 ms, spike frames 62 to 16.
4. **Hand-sized occluders, judged by objects drawn.** Box occluders per
   big wall beat a whole-scene bake (about 300 to 80 fps baked versus
   350 with boxes). Occlusion is a CPU raster: judge by objects drawn
   from several camera spots.
5. **Hitches are loading, pipelines and runtime bakes.** Load AND
   instantiate off the main thread, ship a warm pipeline cache, and log
   pipeline-compilation deltas per frame so each hitch is classed as load
   or compile. Navmesh bakes and reflection probes on "always" at area
   boundaries are the other suspects. Live worst frame: synchronous
   453 ms cold, threaded load plus instantiate 230 ms cold, 9.6 ms warm.
6. **Test on the real target, long enough.** A debug build does not slow
   the game; throttling shows only on long runs. Soak a phone 30 minutes
   in the heaviest area and gate on minutes 20 to 30. Clean build for
   every perf report: a stale cache hid a perf bug for weeks.
7. **Exports fail on environment and credentials, not on the engine.**
   Templates per exact version, JDK and SDK paths, texture compression,
   bundle ids, signing identities, server headers. Credentials go in
   environment variables, never in the export preset file.
8. **Web is the compatibility renderer and single-threaded by default.**
   Threads need cross-origin isolation headers over HTTPS. Live: the
   threaded build without headers does not start.
9. **A written plan must run without your tooling.** Next to every tool
   call, give the engine code or CLI it wraps: the logger, the headless
   export command, the env vars, the packaging tools. Blind grading
   docked plans a reader could not run.

## Establish first

| Input | Why it changes the plan | Default if unknown |
| --- | --- | --- |
| Target hardware and frame budget | 16.67 ms at 60 fps, 33.33 at 30, 11.11 at 90 (VR), 8.33 at 120 | 60 fps on the lowest named device |
| Renderer per platform | auto-instancing, occlusion, features differ; web forces the compatibility renderer | high-end desktop, mobile on phones, compatibility on web |
| Where it is slow | steady low fps versus hitches when loading or turning | profile both |
| Platforms and stores | signing, ids, size limits, APK vs AAB | ask; each store needs account steps |
| Download budget | wasm, pack, APK sizes | the bytes the host really serves |
| Who holds credentials | keystores, Apple team, Steam builder | the agent never invents or stores secrets |

## Workflow

1. **Baseline on a clean project copy.** Clone it, install the tooling,
   rename the project (clones otherwise share one user-data folder and
   shader cache). Read the project file back: physics engine and
   renderer confirmed. Audit the heavy scene. GATE: audit saved,
   physics engine and renderer confirmed.
2. **Measure windowed, per variable.** Profile per-frame CSVs: visible
   and shadow draw calls, scene update time from sentinel nodes; compare
   settings, toggles or renderer variants. Never use a per-frame
   performance monitor: it holds one value for about a second. One GPU
   API reports GPU 0 on some platforms; use the driver that reports it.
   Windowed frame time is capped at the refresh; judge GPU and CPU ms.
   Deeper: a GPU profiler, the visual profiler, the script profiler
   (read self time, not inclusive), RenderDoc or the vendor tool for one
   frame. GATE: two runs within 10%.
3. **Classify.** GATE: a written verdict (CPU scripts, CPU render, GPU
   fill, GPU geometry or shadows) backed by numbers.
4. **Fix one thing, re-measure, look.** Fixes: share materials, use
   instanced meshes, set a shadow budget, add box occluders, set
   visibility ranges, strip per-node update callbacks once a shader does
   their work. Apply a 5% and 0.1 ms noise floor to comparisons. Capture
   before and after, contact sheet, open it. Resolution scale below an
   agreed floor (0.67) needs sign-off. GATE: metric improved beyond
   noise, nothing regressed, mean luma difference under 0.02 or the
   change approved.
5. **Hitch pass.** Profile with a fresh private home directory for a cold
   shader cache. GATE: worst frame under 2x the budget on a warm cache,
   pipeline compilations off gameplay frames.
6. **Ship builds.** Presets plus export env vars in a private home.
   Verify each artifact: code signature, APK signer, Xcode project,
   pack listing, size report, web smoke test. GATE: per platform below.
7. **Run what you exported.** Run the exported binary with a frame
   logger; web through headless Chrome. GATE: boot log shows the
   expected tags and renderer, p95 within budget, no errors.
8. **Release audit and handover.** Write signing, notarization and
   upload steps for the human holding the accounts. GATE: no high flag;
   account steps listed as "not run" with the reason.

**Phones.** Mobile renderer, or compatibility for the widest low-end
reach; a fallback renderer changes the look, so capture the fallback
too. Low tier: render scale 0.67 to 0.8, max fps 30, physics tick 30
with interpolation on. Apply the safe area on Android too: current
Android draws edge to edge. Android build: keystore in env vars, size
with the bundle tool. Thermal soak: log thermal state every 10 s;
on-device game metrics via custom monitors. Wire a crash reporter and
test the next OS beta before launch. iOS: export writes an Xcode
project, then archive and export; create the App Store Connect record
before the first upload, raise the build number each time, no simulator
for high-end renderers. In-app purchases: store plugins and accounts,
never faked.

**Web.** Single-threaded unless threads were measured to matter. The
host serves files as uploaded (no on-the-fly compression), so budget the
bytes it sends. Background tabs pause the update loop and drop
networked games; HTTP requests have no chunked responses and one
progress step per frame; a stale service worker can show another
project. Once isolated, cross-origin fetches need CORS or CORP. C#
projects cannot export to web in some engines. Leaderboard read-only in
the browser.

## Engine-only frame logger (no toolkit)

Write a small autoload that, when run with a `--bench` flag, logs one CSV
row per frame: frame ms, render CPU ms, GPU ms, draw calls, pipeline
compilations. Pipeline counters are cumulative: a hitch row whose total
rose is a compile. GPU time reads 0 for the first frames. Remove the
custom monitor on exit.

## Numbers

| Value | Relative to | Source |
| --- | --- | --- |
| Hitch = frame over 2x the median | per run | toolkit |
| 2,501 to 33 draw calls | 2,500 cubes, 8 shared materials, high-end renderer | live, auto-instancing |
| 2,501 to 2,501 | same on mobile renderer | live: no auto-instancing |
| 400 transparent cubes: 1 draw, 2 alternating materials: 117 (opaque: 2) | high-end renderer | live: depth sorting breaks batches |
| 400 labels: 800 draws; one shared text mesh: 1 | high-end renderer | live: outline plus text, never instanced |
| Omni shadow: cube (default) 19 draws, dual paraboloid 2 | high-end renderer, 400 casters | live; mobile reversed (124 vs 220) |
| 6.6 to 1.7 ms GPU | 16 to 4 shadowed omni lights | live |
| 1,260 to 90 objects | one box occluder | live, all three renderers |
| 38.1 MB raw, 9.7 gzip, 7.8 brotli | web export, small 3D scene | live; wasm dominates |
| 26.5 to 28.3 MB | Android arm64 APK, release / debug | live; engine library 24 MB |

## Quality gates

- **Measured:** p95 frame or GPU time within budget on the target
  class; worst frame on area load; comparison shows the intended metric
  moved and none regressed; scene audit has no high flag.
- **Visual:** before and after contact sheet (1600 px max) opened;
  occluder debug capture; web canvas screenshot.
- **macOS:** code signature verifies, debugging entitlement off, both
  architectures; Gatekeeper accepts only after notarization.
- **Android:** APK signer verifies, signer SHA-256 equals the keystore,
  version code raised, release not debuggable, planned ABIs, no password
  in presets.
- **iOS:** Xcode project with scheme, bundle id and team; unsigned build
  passes once the iOS platform is installed.
- **Web:** boots in headless Chrome as served; cross-origin isolated
  true if threaded; no page errors; served size within budget.
- **Packs:** base pack holds no excluded content; DLC loads without
  replacing files; demo tag only in the demo.

## Common mistakes

| Mistake | What it looks like | Fix |
| --- | --- | --- |
| Per-frame timing from the monitor CSV | the same value on 120 rows | sentinel timing |
| GPU numbers on an API that reports 0 | gpu_ms 0 | use the reporting driver |
| Headless frame times | "60 fps" with nothing drawn | windowed runs |
| Instanced mesh built in a headless job | saved scene has no instances | write the instance buffer |
| Shared materials on mobile | draw calls unchanged | instanced meshes |
| Mixed transparent materials in one area | draw calls climb with object count | fewer transparent materials; split mixed opaque and alpha surfaces |
| Per-label text nodes for nameplates or damage numbers | 2 draws per label | shared text mesh or one text node |
| Lights left dynamic beside baked lightmaps | dynamic light cost on baked areas | static bake mode; directional light stays dynamic |
| Custom monitor as a lambda | stays at its first value; crashed at exit | bind a method; remove the monitor on exit |
| Occlusion on, no occluders | objects drawn unchanged | occluder boxes |
| Threaded web build on itch without headers | "cross-origin isolation missing" | single-threaded, headers, or PWA workaround |
| DLC mounted with replace-files true | old scripts override new ones | load the resource pack without replacing |
| Passwords in export presets | secrets in git | env vars |

## What this version drops (and why)

The Godot original's runnable layer is Godot-only and is intentionally
left out here: the `gd_perf` Python toolkit, GDScript AgentKit code
(`perf_bench`, `perf_fixes`, `perf_audit`, `perf_logger`), `RenderingServer`
/ `Performance` API calls, `export_presets.cfg` and `godot --export`
commands, and headless `godot` test runs. What remains is the part that
transfers: the classify-first discipline, the draw-call and occlusion
numbers, the hitch taxonomy, and the per-platform ship gates. If you
later adopt a specific engine, re-attach that engine's API to each check
— the numbers don't change.
