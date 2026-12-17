# Why Ratikka’s Helsinki feels more finished

16 December 2026 · Source comparison against Transit Simulator at `a236907`. The ranking below is a visual judgment. No GPU benchmark or controlled user test was run.

**The first impression comes from the shot. The lasting difference is how much information survives into an ordinary street.** Both projects use Three.js. Ratikka makes deliberate choices about what the player sees before moving, how physical features meet, and which details make a block recognizable.

On Line 12 at Rautatientori in the live [v1.12.4 game](https://ratikka.emiliarepo.dev/) at 22:26 in summer, the cab dashboard showed the next stop, distance, speed and doors. In chase view, pavers between the rails, shop signs, zebra crossings, overhead wire, varied lit windows, leafy trees and a kiosk made the street legible at several distances.

Compare the [U12 chase capture](assets/01_simulator_chase_view.png). The [outdoor chase camera](../src/engine/cameras/ChaseCameraRig.ts) sits 16 m above its reference point, exposing the roof and large areas of flat ground. The [desktop interface](../src/app/AppShell.tsx) puts setup controls, a route diagram, a minimap and credits around the train. Ratikka keeps most of that space clear. These are different routes and lighting conditions, so the comparison shows composition and detail rather than relative lighting quality.

## What changes the picture

| What the player sees | Evidence and likely effect |
| --- | --- |
| A scenic opening even if the player arrives at noon | The [stage](https://ratikka.emiliarepo.dev/view/stage.js) sets the title to a summer evening around 21:31 and repeats a 28-second tram movement. The [camera](https://ratikka.emiliarepo.dev/view/lens.js) changes composition across the loop. The [journey setup](https://ratikka.emiliarepo.dev/ui/pages.js) can use current Helsinki time. Compare gameplay separately from this deliberately staged intro. |
| Rooflines and streets that belong together | The [city compiler](https://github.com/emiliarepo/ratikka/blob/main/docs/city.md) combines municipal LoD2 buildings and fallback extrusions in 192 m tiles. It aligns routes with physical rails, fits terrain and deck landings to shared rail levels, and checks tree and prop placement against streets and platforms. Our [generic OSM scene](../src/osm-scene.ts) uses single-colour extruded buildings, uniform road and pavement materials and conical tree crowns. Most of a street can look schematic even when the vehicle is detailed. |
| A sense of place at human scale | Ratikka mixes [site-specific architecture](https://github.com/emiliarepo/ratikka/blob/main/docs/city.md) with [local encounters](https://github.com/emiliarepo/ratikka/blob/main/docs/events.md), such as a preschool group waving at Korkeasaari. A memorable silhouette or gesture gives a stop an identity. Its station district, theatre and Ateneum models achieve this without photographic textures. |
| Depth around objects and glow around light sources | Ratikka’s [optional optics](https://ratikka.emiliarepo.dev/optics/index.js) use HDR colour, depth, lighting and bloom buffers on supported hardware. [Settings](https://ratikka.emiliarepo.dev/ui/pages.js) expose sun shafts, contact shadows and reflections. We already have [ACES and sun shadows](../src/world.ts), with direct rendering in [simulation](../src/engine/core/TransitEngine.ts) and [Live 3D](../src/features/live/Live3DScene.ts). Extra effects can improve separation, but cannot supply missing roof shapes or windows. |

## First experiment

Use the [existing U15 showcase](visual-realism-roadmap.md) at Geroksruhe. Capture the same cab and chase frames at midday and low sun. First change just the framing and HUD. Then give one block windows, entrances, varied roofs, better tree silhouettes and continuous pavement edges. Check rail, platform and ground joins on a moving pass. Finally toggle contact shading separately and record frame time. This isolates what improves ordinary driving from what improves the opening shot.

Keep the reusable street details in shared scenery code. Supply surveyed geometry and landmark exceptions through a city provider, preserve generic coverage, and verify both simulation and Live 3D.
