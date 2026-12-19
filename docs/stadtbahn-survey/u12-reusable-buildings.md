# U12 reusable building studies

The editable kit is `blender/buildings/u12-reusable-buildings.blend`. Its four collections are
compact gabled house, elongated residential row, modern office block and
stepped apartment block. Coordinates and dimensions are metres, and each mesh
has its origin at ground level. The presentation positions are for review.

The footprint sample covers six processed OSM extracts in the U12 southern
corridor, with tile origins 507/5396, 509/5396, 509/5398, 511/5396,
511/5398 and 511/5400. Features were deduplicated by OSM ID. Of 1,878 mapped
buildings, 1,684 had usable outlines after filtering footprints below 25 m²,
depths below 3 m and invalid geometries. The groups are approximate, based on
the minimum rotated rectangle and footprint area.

| Form | Count | Median width × depth |
| --- | ---: | --- |
| Compact rectangular | 1,194 | 11.9 × 8.9 m |
| Large irregular | 232 | 27.8 × 18.2 m |
| Elongated rectangular | 169 | 23.7 × 11.4 m |
| Compact irregular | 89 | 14.0 × 11.5 m |

Reproduce the counts using `tools/analyze-u12-building-footprints.py` with the
six processed tile JSON files as arguments. The source pipeline and its OSM and
LGL credits are described in `tools/process-u12-osm-tile.py` and the U12 survey.

The styles use the observations in `u12-south.md`, `u12-central.md` and
`u12-wallgraben.md`. They are generic, not surveyed copies. The sample does not
cover the whole line, and many buildings lack recorded roof or storey tags.
Rear elevations are simplified. The stepped block approximates an irregular form
rather than matching a particular footprint.

## Simulator placement

The four exported meshes are included in the streamed Stuttgart scenery kit.
On U12, documented station-area styles are selected within 220 m of the relevant
stop. Houses are used around Sonnenberg, Riedsee and Vaihinger Straße, the row
near Bopser and Möhringen, and the office near Degerloch Albstraße, Löwentor
and Lapp Kabel. The stepped apartment is eligible near Möhringen only if the
mapped footprint closely matches its L-shaped plan. Footprint size, height,
orientation and ground-slope checks must also pass. Other buildings retain the
usual OSM scenery, including areas where the survey did not resolve facades.

The 2026-12-18 map-tile checks confirmed houses, rows and offices. No compatible
stepped apartment was observed in the four station views checked. The station
rules are illustrative and do not establish the appearance of every footprint.

