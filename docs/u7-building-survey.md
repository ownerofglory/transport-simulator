# U7 building studies: Heumaden to Ruhbank

The building kit is `blender/buildings/u7-building-kit-complete.blend`, collection `U7 building kit - detailed`. These are generic studies, not surveyed replicas or instructions to replace particular OSM footprints. Positions below are approximate placement guidance; verify footprint size, orientation and roof form at each location before use.

| Area | Observed character | Suggested model |
| --- | --- | --- |
| Heumaden, around 48.7381, 9.2333 | Station, greenery and low residential buildings with red pitched roofs | House, on residential footprints beyond the station |
| Heumaden Bockelstraße, around 48.7398, 9.2270 | Major junction, greenery and a larger glazed building | Mixed-use block as a loose starting point for larger footprints; its shopfront is not a copy of the observed building |
| Schemppstraße, around 48.7421, 9.2174 | Detached pale houses, red roofs, dormers and hedges | House, on similarly sized residential footprints |
| Sillenbuch, around 48.7436, 9.2145 | Mixed street with shops and larger pale buildings | Mixed-use block for appropriate commercial footprints; house for nearby smaller residential footprints |
| Silberwald, around 48.7472, 9.2090 | Pale residential buildings, including a peach-coloured house with a pitched roof and dormer | House, with colour and roof adjustments; do not treat it as an exact replica |
| Ruhbank, around 48.7533, 9.1960 | Tracks in a wooded setting | Preserve woodland and use buildings only where supported by source footprints |

Google Street View was inspected at these points in December 2026; the imagery was dated August or September 2023. The views sample the length of the section but do not establish the appearance of every building, side street, or hidden rear façade. Rear and side windows in the kit are plausible generic detail, not verified reconstructions. Street View imagery is not included in the repository.

## Asset notes

Both meshes have a ground-level origin, metre-scale geometry, shared simple materials and detail on all four sides. The house has 1,316 triangles and the mixed-use block has 2,472 triangles. Each has seven material slots, so a renderer may make multiple draw calls; use batching or a material atlas when integrating many instances. The kit has not been exported, tested in the simulator, or given LODs, UV textures or collision meshes. The loose pieces overlap the building shells and are intended as visual geometry rather than watertight solids.
