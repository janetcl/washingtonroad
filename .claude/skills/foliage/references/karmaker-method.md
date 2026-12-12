# Karmaker's modular vegetation — faithful notes from the talk

Talk: Jobye Karmaker (full name Jobye-Kyle Karmaker, per the video description), *Approaching Modular Vegetation in Games*, Digital Dragons. Video https://www.youtube.com/watch?v=NuBMKTFLBFE (44:23, uploaded 2019-06-04 per yt-dlp metadata). His "first talk ever [in] gamedev," by his own opening. Bio per description + talk: Senior Environment Artist, 9+ years; started on multiplayer Source Engine mods; Ubisoft Toronto ~5 years (Rainbow Six, Splinter Cell, Far Cry incl. Far Cry Primal); Monolith Productions ~1.5 years shipping Middle-earth: Shadow of War (2017); at talk time, ~2 years at Respawn Entertainment wrapping up Star Wars Jedi: Fallen Order, doing mostly hard-surface work.

These notes follow talk order. Anything in [brackets] is a caption correction or an unknown, not Karmaker's wording. Full text: `transcript.md` in this folder.

## Caption corrections used throughout

YouTube automatic captions (English, original) systematically garble proper nouns and technical terms. Corrections below are certain from context unless marked [unverified]:

- "Joe be" → Jobye; "Joe being carmaker" (host outro) → Jobye Karmaker
- "respond entertainment" → Respawn Entertainment; "Manos productions / Mollet / mullet / monoliths engine" → Monolith Productions / Monolith's engine
- "shadow of war / shine of war / shadow four / shadow war" → Middle-earth: Shadow of War; "shadow of mordor" → Middle-earth: Shadow of Mordor (previous game)
- "speech tree / speech we / Petri(e) / bee tree" → SpeedTree (incl. SpeedTree Compiler for impostors); "Judy C / judi see" → GDC
- "endo" → nDo; "internal marmoset render" → Marmoset [Toolbag] render; "purif" → PureRef
- "tries" → tris (triangles); "LEDs / L OD'ing / a loading" → LODs / LODing
- "omit mapping / custom map map / nib sharpening / deterring" → mipmapping / custom mips / mip sharpening / dithering
- "dinner in fact / dinners" → dimmer effect (bush dims/thins near camera so the player stays visible)
- "Graham voyage / grandpa Legion / ground fold / Gram" → ground foliage / grass, by context
- "who do you need" (propagation improvement) → Houdini
- "quark is Virginia no" → the live oak's Latin name [southern live oak binomial is *Quercus virginiana*; the exact words he spoke are not recoverable beyond "Latin name" — do not quote a pronunciation]
- Spanish moss Latin name: he declines to attempt it ("I don't even want to try to [say] the Latin name") — nothing to recover.
- "Steven Oberman overhead sucker punch / Steven over men" → a Sucker Punch artist credited for the bark workflow; spoken as "over at Sucker Punch." Name spelling **unverified from captions** — cite as "Steven Oberman [spelling as captioned]" or just "a Sucker Punch bark workflow."
- "Jane Inge from her Judy C talk" → the recurring "hot tips" slide gimmick is credited to a woman's GDC talk; **her name is not recoverable from captions.** Do not name her.
- "large making small dead maybe" (reference variants) → one word unrecoverable; safe reading: size and life-state variants including dead.
- "classified support" (help list), "MOT" (leaf close-up), "Ching"-like fragments, and the closing links' "Riv groped script" [possibly a script name] are unrecoverable. Build nothing on them.
- Q&A question 2's "mass that you created" → mask(s) for spawning.
- Slide images, trailer footage, demo videos, portfolio shots, stats slides, and the links slide's URLs are **not** in the transcript. All visual descriptions here are only what he says while showing them. The two music/trailer breaks (Shadow of War trailer early; Jedi: Fallen Order trailer near the end, incl. captioned trailer dialogue "trust only in the Force," "66") carry no method content.
- Numbers below are as spoken (rounded, from memory, on stage). Treat every count/cost as a Shadow of War anecdote, never a specification.

## 1. Intro: person, team, project state

- Talk structure (his roadmap): (1) intro — him, the team, project state when he joined; (2) the modular approach and why, broken down for trees, gameplay bushes, ground foliage, with key takeaways; (3) conclusion, links, Q&A. Throughout: pros and cons for every method ("no solution's perfect," always room for improvement) and random "hot tips" [gimmick credited per corrections above; the captions' numbering of hot tips is inconsistent — "hot set/hot tip number one" recurs; do not cite tip numbers].
- 9-year industry veteran, mostly AAA; productions back-to-back — Star Wars was his first proper pre-production. Self-described working style: pragmatic, big-picture, "we have that ship date, we gotta always be shipping."
- First professional vegetation work was mid-career, on Far Cry Primal (Ubisoft Toronto), with mentoring/crash course from Ubisoft Montreal counterparts on their SpeedTree pipeline ("we got to speed really quick").
- Moved to Seattle/Monolith for Shadow of War specifically wanting to carry that vegetation knowledge over, because the team wanted to improve vegetation. "There was no vegetation team really — I was the only content artist dedicated to vegetation in the game." He touched modeling, texturing, technical setup, technical profiling/optimization, and world propagation — but stresses heavy borrowed support: tech art, programming, and others [one support type garbled]. On-screen thank-you list not read aloud [names unrecoverable].
- Joined Monolith in February 2016, mid-production (production had started ~6 months earlier), as the team wrapped its vertical-slice reveal demo (due out a few months later). Only one portion of one world was near-shippable (initial vegetation pass included); everything else was blank/blockout — his before shot: blockout maps with rough tech-art test trees from their early pipeline.
- The mandate: "building all the vegetation for five of their open worlds in twelve months, just on my own" — daunting, his word. Team desire to improve over Shadow of Mordor, whose two open-world maps had one vegetated and one sparse map; the studio invested in supporting tech (wind systems, foliage instancing) that he references throughout. [Description adds: sole dedicated content artist on vegetation for Shadow of War's 5 open-world levels.]

## 2. Why modular, and what changed vs. Mordor

- "The timeline demanded it": 12 months required something flexible that he already knew from Far Cry, adapted to Monolith's workflow/pipeline/engine as best he could.
- Key difference from standard/Mordor workflow: Mordor canopy combined branches and leaves merged together [on cards]; the Far Cry lesson applied to Shadow of War was to **decouple branch and leaf**. Benefits previewed: much more texture resolution for leaves (he contrasts leaf size on sheet, Mordor vs. War), and by proxy a nicer 3D look; overall flexibility.
- Rollout order: started modular with trees, migrated to bushes, then ivy — "an overall modular approach and philosophy to everything I was doing."
- Mordor baseline he was improving on [presented as Monolith's first open-world stab, kept simple]: basically one grass type (plus some bushes peppered in), really one tree type rotated/scaled around with a unique-baked bark; stylized, very thick/huge grass. War targets: more tree variety in shapes/sizes, more grass composition variety, more realistic sizing/thickness. Their densest vegetation map included a dense forest he was "constantly on top of" through production, complicated by gameplay/art-direction asks like riding a mount / running over roots.
- Portfolio montage claims while showing final maps (lush map, ivy in volcanic region, cave region, city map, snow map from the vertical slice where he redid trees and polished their ground foliage): you can see leaf shape breakup and lining [one word garbled] as the modular benefit made visible.

## 3. Process step 1 — Reference

- "As with anything in environment art," start with reference: really detailed shots of leaves and bark, overall tree silhouette, and how it is distributed/grows in the world.
- **Hot tip — scientific names:** start googling from the scientific/Latin name (live oak example; Spanish/hanging moss for the dense forest as second example). Yield: much higher-res reference; if lucky, botanist leaf scans usable as texture reference.
- Gather variants of the same species, especially trees [large / ? / small / dead — see corrections].
- Organize in Photoshop/PureRef into a **style sheet**. Shown: a eucalyptus style-sheet slice for the lush map (his first pass followed it closely); overview example breaks two regions of one map into trees/bushes/grass with overall + close shots. "Don't try to read the small text" [style-sheet text unrecoverable]. Reference the sheet throughout production.
- [Stated later, belongs here:] doing the style sheet up front gets sign-off from lead artist/art director so you are not wishy-washy about what you're doing.

## 4. Process step 2 — Trunk/bark texture

- Workflow: Photoshop + nDo + ZBrush, inspired by [Sucker Punch bark workflow — corrections above] "with some tweaks"; he praises its energy breakdown [wording garbled: "really nice energy breaking" — sense only: a good published breakdown existed and is in his links].
- Explicitly **not** Substance: joined mid-production, no time to ramp/learn it properly to be fast within ~3 months; stuck to what he knew and made it fast.
- Steps as spoken: (a) bark photo — a calibrated texture he "already had taken" in the example, or take one online; make it tile; need not be PBR-friendly yet (large dark out-of-range spots acceptable). (b) Generate a really rough, dirty heightmap — "not pretty, almost embarrassing to show." (c) Displace a plane with it in a 3D package; use as sculpt guide in ZBrush; clean up, pull out shapes, focus large + medium detail; small detail deferred to Photoshop. (d) Micro detail quickly in nDo; finalize/clean diffuse to be PBR-friendly. Shown end state: internal Marmoset render.
- Pros: quick turnaround — near-final bark in half a day to a day depending on complexity; really clean heightmap and normals for blending or tessellation; tessellation in fact used for the PC version.
- Cons: his preferred 2:1 trunk texture ratio (chosen because vertical trees then need less tiling) causes non-square tiling sculpt issues in ZBrush; tiling cleanup required.
- Room for improvement: workflow maps really well to Substance Designer (height in Designer) or Painter (bakes in Painter); photogrammetry option for realistic pushes — unique 0–1 bark at the bottom, tiled version of same bark up top; SpeedTree has features supporting that.
- **Hot tip (recent on Star Wars) — displaced roots:** displace low/mid-poly geometry with your heightmap. Shown roots (a separate gameplay root kit players can jump over, not part of the tree) were "just a simple spline displaced with the height map — super quick, super easy." Total kit: the seven parts shown plus one more [8 pieces] covered all five open worlds — reused smartly. [Gameplay context from §2: mounts/running over roots was an art-direction ask.]

## 5. Process step 3 — Leaves, sheets, clusters (trees)

- Production mindset stated plainly: "you don't have to do a million leaves — just do one really nice one and use that and recolor it."
- High-poly leaf: simple cuts, outline not finished in the model; large/medium detail only; small detail and outline come later (Photoshop). "Always trying to keep production and efficiency in mind."
- Bringing it together: bake texture sheets in SpeedTree [captions "Petri"], because 3D packages aren't great with alphas unless using V-Ray-class renderers. Recipe: take the leaf you created + your branch texture, compose leaves onto branches on the sheet, bake out — yields really clean alphas and clean normal maps, really quick. This is why the branch comes first: sheet output is then trivial to pump out.
- **Hot tip — mips/dithering:** first time foliage goes in without custom mips, pulling away produces weird dithering — that's mipmapping. Fixes: author custom mips (go into later mips with a one-pixel brush and fill, or level them out), or — found on this project — with DDS, **turn off mip sharpening** and largely get away with it; definitely useful for sub-pixel pine needles; holds up at distance without pixelization.
- **Hot tip — bled edges:** super important; on Far Cry he did it without thinking, on War he learned why. A roughly-matching flat background color fails: as you mip out, that color bleeds into leaf/grass color and distance color no longer matches the texture. Shown fix uses a script shared in his links [identified in links recap as a Photoshop dilation script; URL unrecoverable].
- From sheet to geometry: individually model and LOD each element; models are pretty simple; keep dead pixels to a minimum; keep geo really low. "In the end you're not optimizing your whole tree — you're just optimizing the individual elements."
- Cluster assembly in SpeedTree: vs. the standard one big subdivided cut-up card, elements stay tight around the alpha — more optimal, nice 3D look. Export tree: bring clusters in, make 1–2 variants, instance the same base cluster across trunk/branches (spawned, not uniquely placed).
- Pros (his list): really good texture resolution — 2–3×, sometimes 4× more depending; nice 3D look from clusters; bonus reduced overdraw (his quick team example: standard cards vs. tighter-spread clusters).
- Con: generates more tri count. Examples as spoken: the lush map's trees "had to be some of the most optimal" at 7–10k tris because of density; sparser city-map trees were among the most expensive at ~17k tris ("a lot for one tree").
- Room for improvement: bake later LODs down to a simpler card — keep room in the texture sheet for that baked card to LOD down to; SpeedTree simplify functions make it easy. Furthest push: Ubisoft built their whole vegetation system around cluster instancing (memory/render cost paid at cluster level; same SpeedTree nodes instance clusters in-game) — covered in their GDC talk in his links [talk title/speakers not spoken; unrecoverable].
- Impostors: Shadow of War used SpeedTree Compiler impostors — "okay," lots of hand-tuning at the end to look decent with the trees. Definitely benefit to a one-button in-engine solution (Far Cry's engine had one, also covered in that GDC talk); he had no time to push for it on Monolith's engine.
- **Hot tip — geo falloff with height:** good practice to reduce geo resolution as you go up the tree — player is on the ground at the roots; the top is a simple four-sided cylinder. "Super simple, easy optimizing trick."
- Results montage (speech only): lush/dense "spiny forest" [adjective as captioned], general open world, city map, two parts of one map, volcanic area, snowy area.

## 6. Gameplay bushes

- Why a new method: (a) many issues with previous game's bushes; (b) leverage modular approach to make variants for all five relatively-unique open worlds; (c) improve quality/fuller look; (d) previous bushes were really expensive — optimize; (e) leverage new Monolith instancing tech; (f) new dimmer effect to leverage; (g) fire propagation added for gameplay — burnt bushes must look right and must not look hide-able.
- Before (Mordor): stylized, really poppy movement; camera crushes leaves; you lose the player; construction was essentially a hollow dome with leaves around it — "a bit of a weird way to build it, but it worked at the time."
- After (War): much fuller; moving through them feels more natural; pulling the camera in, the dimmer keeps the player visible without impeding gameplay. He was overall happy with it.
- Build (same leaf/branch decoupled process, not re-walked): one **reusable leaf layout across all five worlds**. Examples: top-left layout used across two, almost three maps; snowy version = second layout with color tweaks (more muted, more aggressive); volcanic = ashy; lush = more vibrant/saturated + flowers added "for good measure." Little tweaks make them feel per-map.
- Variety tip stated here: have the **full leaf lifecycle on the texture sheet** (green → mid-range → dead) so cluster assembly can vary ratios.
- Assembly: cut up sheet, LOD it, assemble one cluster (~700 tris, "fairly cheap") — "honestly that was the bush, essentially, just that cluster." Two prefabs (large and small bush), cluster instanced 20–30× each, leveraging instancing tech so draw calls were not a problem. Kept to that one cluster.
- Costs as spoken: previous bushes 15–20k [tris]; new roughly matched that total (less relevant under instancing) but looked much fuller at same res [word as captioned]. Called one of his biggest project wins for creation speed — fast variants for all five worlds. Surprise bonus: **GPU performance 50% cheaper profiling on console**, credited to the new tech. Cluster construction also reads more natural when burned and when moving through it.
- Con: shadow performance got expensive. Optimization taken: shadows off for later LODs, on for LOD0 only. Improvement path: simplify later LODs or make clusters half as cheap [captions "half as cheap"], then shadows could probably survive the full range.
- **Hot tip — fire gradients:** with fire propagation, use gradients in/for the alpha to define burn direction — keep a white core it burns down to; test the burn beforehand with a Photoshop [special] filter. Demo described: one patch burns down very fast ("blink and you'll miss it") using gradients; design intent — all bushes are stealth cover, so burnt ones must neither give cover nor feel like cover when walked through.
- Portfolio examples mentioned: dense forest, cavernous-area exit, volcanic area.

## 7. Ground foliage

- Framing: "honestly here there's no modular approach really — pretty standard atlas creation," because ground foliage is mass-propagated far more than trees/bushes; pushing poly count would probably tank performance on most engines.
- **Hot tip — type limits:** realized mid-production that the new instancing tech had an upper vegetation-type limit (~30), and **texture sheets counted against that limit**. His first maps split vegetation per region (one sheet for a "wilder" area, one for the city map) — wasteful, since each sheet burned a type; hurts performance. "Might be the case for other engines, I'm not sure."
- Construction: most elements mapped to a **single triangle** for density (a quad being doubly expensive); example patch = 25 tris; LOD by removing single triangles. Diameter kept to ~1m: when walking/crushing through, 2–3m+ patches look goofy — 1m was the happy medium.
- **Normals lesson:** Far Cry's engine handled grass mesh normals automatically (taken for granted); first grass in Monolith's engine had really bad/ugly self-AO — "what the hell" debugging with programmers ended at "have you checked your mesh normals?" Fix: point them up-ish — not fully up (then no shading), just biased as shown. Keep in mind if your engine doesn't do it.
- **Hot tip 1 — taper edges:** taper grass scale toward patch edges (rough triangle shape) so termination at e.g. a path edge reads as a gradient, not a wall of grass; blends nicer.
- **Hot tip 2 — cross-blend colors:** when blending green and yellow grass, include a bit of each in both texture and model (bit of yellow in the green grass), so mixtures blend better.

## 8. Propagation and placement

- Mass propagation system on heightmap terrain: tech artist does initial World Machine pass to propagate everything; Karmaker then hand-paints a lot and sculpts terrain so spawning behaves — feasible because maps were big but not *that* big.
- He then took the painted grass layer (really painting the terrain texture) into **Substance Designer** — his one slight use of it here, super-basic functions: noise masks to break up spawning, feel more natural, avoid spawning inside tree trunks etc.
- Trees and gameplay bushes: **all hand-placed** (level design needed control). Design does initial placement pass; he goes behind them and cleans up.
- Room for improvement: bigger open worlds should leverage Houdini to get ~80% there, humans focus on last 20%.

## 9. Tuning with the terrain texture artist

- Last step: if you have a dedicated texture artist, have them do a first pass on the underlying terrain texture you spawn grass on. Worked example with Josh Lynch (portfolio shown; their shared map "particularly successful"): Lynch did first texture pass → in engine → Karmaker built his cards on top using the same colors/values (the texture already had bushes/plants painted notes) → Lynch saw it and echoed those same color notes in his texture → blends together nicely and harmoniously. Recommended way to work with texture artists.
- Improvement: combine/shared texture artistry across terrain + vegetation + environment (e.g. rocks) so the same moss appears on terrain, tree bark, and rocks — consistent across biomes.
- Result on that map: grass/terrain blend with little visible difference between bottom [terrain] and top [cards]; also pumped out really quick (one of the last maps worked on). Followed by asset breakdowns/stats from different maps [stats visuals unrecoverable; his spoken summary: that's pretty much all the unique foliage per map, reuse maximized, all pumped out in the twelve months].

## 10. Key takeaways (his four, in his order)

**1. Reuse is your friend.** He couldn't have done the volume without the modular mindset, thought through macro→micro: trees started it, translated to bushes to ivy; reusing trees and bushes across maps, bark across multiple trees/variants, the same cluster along one tree and across different plants. Push the mindset to the extreme: uniquely sculpting every bark/whole trunk would have been particularly inefficient. Example: pine tree built first (top, for another map) → snowy version for snow map by throwing snow on it, leaves a bit heavier, done. [Captions garble one summary phrase ("Sowell textures") — sense: tileable/shared textures + maximal reuse; do not quote.]

**2. Be proactive.** Vegetation teams are typically one person or a couple, but the work's GPU/CPU effect is huge — keep on top of it. He kept an Excel sheet of vegetation cost for the whole project, with frequent pre-optimization and post-optimization profiling passes to see gains. Story: came in one day, all vegetation suddenly 2× as expensive ("what the hell, look what happened" [profanity garbled]); chased it with a programmer to an unrelated engine change; **without his stats/data backing him up they'd have been stuck not knowing what to do** — a good catch. Corollaries: work closely with tech art/programmers on debugging; keep vegetation rendering features up to date. **Hot tip in this vein:** don't use one master material for all vegetation — separate by shader type (leaves, trunks, grass, bushes) because console profiling typically breaks down by shader, so you can see exactly where cost comes from.

**3. Work in passes.** A given for environment art, especially important for vegetation as the world builds around it; applies inside SpeedTree too. Pass 1: initial models/textures, kept loose and procedural in SpeedTree to generate variants fast (shown eucalyptus still on default SpeedTree textures). Pass 2: swap in your own textures/models/bark; heavy hand-tuning — unique silhouettes as the tree turns, overdraw, curve tweaking. He was really unhappy with that tree's pass 2 — which argues *for* passes: a later chance to apply lessons from later vegetation; big difference between its pass 2 and 3. Pass 3: minor things — performance refinements (profiling feeds this), micro-detail polish, normals popping more as lighting finalizes, SSS pickup etc.

**4. The SpeedTree look is totally avoidable.** SpeedTree and World Machine get flack ("that's a World Machine mountain," "that's a SpeedTree tree") — true only if you stick to defaults; the power is customizing everything. By end of a tree's life cycle it is heavily hand-tuned: his curvy trees were all inside SpeedTree (no custom trunk model — curves curved up in the tree, branches used creatively and bent down). Benefits for LODs/optimization down the line "save your life" when a programmer demands vegetation cost cuts — doable really fast. Keep procedural early for variants, gradually whittle down: same big-to-small principle as environment art.

## 11. Close and Q&A

- Pride statement (paraphrase-free sense): proud of the volume pumped out in that time without the dedicated team a bigger studio might have; "I'm not kidding myself — the work I did wasn't groundbreaking or like changed the bar visually or anything, but I take pride in the fact that I executed on it competently and made the best of just being alone."
- Two vegetation projects in a row → wanted new challenges out of that niche → Respawn; on Star Wars mostly hard-surface for ~2 years, barely touched vegetation [trailer plays]. Hiring notes (2019-context, stale): Monolith hiring; Respawn hiring across Apex Legends, Star Wars, and a VR project. Do not treat as current.
- Links promised [all URLs unrecoverable from transcript]: his slides; the Photoshop dilation script; the Far Cry GDC talk [Ubisoft cluster-instancing system]; the Sucker Punch bark workflow; one more random script [name garbled]. Socials for unanswered questions [handles unrecoverable].
- Q&A 1 — day/night, low/high light process differences? Not really since the PBR switch (that's the point of PBR): keep diffuses calibrated/in-range and foliage works day and night; he always checked against that.
- Q&A 2 — spawn-mask rules vs. nature's patterns (circles around trees etc.)? The mass-propagation system defined spawn ranges: a radius (multiple radii for different bushes etc.) evaluated against the mask; not particularly nature-precise — mostly by eye.
- Host outro only; no further content.

## What the transcript cannot tell you

- Any slide text, style-sheet contents, spreadsheet columns, stats/breakdown numbers shown visually, demo specifics beyond his narration, trailer content, portfolio image details, thank-you names, and every promised link/URL/handle.
- Exact readings where captions collapse (flagged inline): the hot-tip originator's name, the Sucker Punch artist's name spelling, one reference-variant word, one support-department word, the final random script's name, and a handful of adjectives. Never build a claim on a flagged word.
- Whether spoken numbers (tris, 50% GPU, ~30 types, 20–30 instances) are LOD0 or whole-asset, console SKU, or build-specific — he does not say. Carry them only as his reported experience.
- Tool versions and current (post-2019) equivalents: never stated. SKILL.md's tool-neutral translations and any current-stack implementation suggestions are adaptation, not talk content.
