# U12 scenery tile previews

The Blender files in `blender/scenery/u12-tiles-preview/` are **intermediate previews**, not the requested finished scenery layer. Each file covers a 2 km LGL archive sheet in EPSG:25832. The scene stores its easting/northing origin as custom properties; object Z values are absolute heights in metres above NHN. OSM features are restricted to 170 m from the feed route. Feature IDs and source tags are stored on Blender objects.

The preview ground samples DGM1 every 10 m; features use the nearest 1 m DGM1 sample at their anchor. The coarse preview surface can differ from feature elevations between grid points. Buildings are simple OSM-footprint extrusions with estimated heights when OSM has no height. They are **not** the U12 building kit or survey-based facade reconstructions. The terrain, building foundations and roof shapes require further fitting; source LoD2 archives have been downloaded but are not yet used by this preview builder.

Only individually mapped OSM trees, street lamps, benches and waste baskets are represented with exported Stuttgart.blend models. The mapped traffic-signal and bus-stop positions are empties, because OSM signal nodes can be on the road and do not reliably give pole position, orientation or the existence of a shelter. Trees and lamps also have unverified facing and size. Woods mapped as polygons are not populated. These previews include all feed route segments, including tunnel-adjacent areas, and must not be used as evidence that the route is at ground level.

The Blender assets are not wired into the simulator; tiled streaming, proper lifecycle/disposal, conflict checks with existing scenery and visual review remain outstanding. They should not be treated as final placement or quality.

## Sources and reproduction

- VVS route feed: attribution in `public/data/routes-stadtbahn.json` (CC BY 4.0).
- Terrain: LGL Baden-Württemberg DGM1, [dl-de/by-2-0](https://www.govdata.de/dl-de/by-2-0), www.lgl-bw.de. LoD2 archives are separately downloaded for later use.
- Features: © OpenStreetMap contributors, ODbL. `node/` and `way/` IDs are preserved.
- Blender street models: exported from the existing `Stuttgart.blend` using `tools/export-stuttgart-models.py`.

Run `tools/plan-stuttgart-u12-tiles.py`, `tools/download-u12-scenery-sources.py`, and `tools/process-u12-osm-tile.py` in that order. Build each preview with `tools/build-u12-blender-tile.py`; each script's header documents arguments. Downloaded source data and processed JSON are cached under `/private/tmp/u12data` and `/private/tmp/u12processed` for this session and may be removed by the operating system.

## Revised single-tile experiment

`blender/scenery/u12-scenery-revised-preview.blend` is a newer experiment for sheet 507/5396. The current builder adds generic window frames and glazing to OSM footprint volumes, reuses the Stuttgart stop sign at mapped bus-stop points, and estimates signal-pole locations only when the OSM node has a direction and belongs to a mapped road. The signal estimate is offset to the right-hand kerb and checked against the mapped track and buildings. Six of eight signal nodes in this tile had usable candidates; the others remain markers. These are estimates requiring visual and traffic-direction checks, not verified positions. A local render showed the generic facade treatment still falls short of the survey; the rest of the 18 tile previews have not been regenerated with this experiment.

The exporter now includes the existing Stuttgart stop and shelter models. A shelter is not automatically placed at every bus stop: a mapped bus-stop point alone does not establish a shelter footprint or orientation.
