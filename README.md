# Transit Simulator

Free, non-commercial browser prototype for public transport simulation, covering eleven city/network modules.

The app started as a Stuttgart-only prototype and is now structured as a multi-city platform: 
Stuttgart was the first city module rather than a hard-coded one-off. 

New cities are added through a city catalog entry, a city definition, and city-specific route manifests while reusing the shared renderer, simulator, HUD, minimap, and route diagram. 
Transport modes and vehicle families are defined per city, so each city can expose a different set of modes and map those 
modes onto different vehicle and guideway behaviors.

![demo](./docs/assets/demo.gif)

## What's new

- **New Explore UI** — the app now opens straight into a running ride and picks up your last one when you return. Switch line, vehicle and stop from the destination sign, change the view with one tap, and choose the city on its own screen, on desktop and phone.

  <img src="./docs/assets/explore-ui-desktop.png" alt="New Explore UI on a Stadtbahn U12 ride" title="New Explore UI on a Stadtbahn U12 ride" width="400">
  <img src="./docs/assets/explore-ui-change-ride.png" alt="Changing vehicle, line and stop in the new Explore UI" title="Changing vehicle, line and stop in the new Explore UI" width="400">
  <img src="./docs/assets/explore-ui-phone.png" alt="New Explore UI on a phone" title="New Explore UI on a phone" width="116">

- **Upgraded vehicles** — new exterior look and detailed interiors for the Stuttgart Stadtbahn, S-Bahn, bus, Zacke and Seilbahn, as well as the Regionalbahn and the Karlsruhe S-Bahn.

  <img src="./docs/assets/stadtbahn-interior.png" alt="Interior of the Stuttgart Stadtbahn" title="Interior of the Stuttgart Stadtbahn" width="280">
  <img src="./docs/assets/sbahn-stuttgart.png" alt="Stuttgart S-Bahn" title="Stuttgart S-Bahn" width="280">
  <img src="./docs/assets/ssb-bus-stuttgart.png" alt="Stuttgart SSB bus" title="Stuttgart SSB bus" width="280">
  <img src="./docs/assets/zacke-stuttgart.png" alt="Stuttgart Zacke rack railway" title="Stuttgart Zacke rack railway" width="280">
  <img src="./docs/assets/seilbahn-stuttgart.png" alt="Stuttgart Seilbahn funicular" title="Stuttgart Seilbahn funicular" width="280">
  <img src="./docs/assets/sbahn-karlsruhe.png" alt="Karlsruhe S-Bahn (AVG)" title="Karlsruhe S-Bahn (AVG)" width="280">

- **Improved Stadtbahn stations** — Hauptbahnhof (Arnulf-Klett-Platz), Killesberg, Rotebühlplatz (Stadtmitte), Charlottenplatz and Schlossplatz rebuilt with much higher quality and detail. More stations will follow.

  <img src="./docs/assets/hauptbahnhof-stadtbahn-station.png" alt="Stuttgart Hauptbahnhof (Arnulf-Klett-Platz) Stadtbahn station" title="Stuttgart Hauptbahnhof (Arnulf-Klett-Platz) Stadtbahn station" width="280">
  <img src="./docs/assets/killesberg-stadtbahn-station.png" alt="Stuttgart Killesberg Stadtbahn station" title="Stuttgart Killesberg Stadtbahn station" width="280">
  <img src="./docs/assets/rotebuehlplatz-stadtbahn-station.png" alt="Stuttgart Rotebühlplatz (Stadtmitte) Stadtbahn station" title="Stuttgart Rotebühlplatz (Stadtmitte) Stadtbahn station" width="280">

- **Stuttgart heritage tram lines** — the oldtimer lines 21 and 23, served by historic SSB trams.

  <img src="./docs/assets/heritage-tram-stuttgart.png" alt="Stuttgart heritage tram on line 23" title="Stuttgart heritage tram on line 23" width="280">

- **Stop announcements** — the Stuttgart Stadtbahn now announces the next stop on the way there, with useful transfers, the exit side and the terminus, plus English at selected stops. They can be muted during the ride.

There is also a [native desktop rewrite of this simulator (written in QtQuick/QML, QtQuick 3D and Rust)](https://github.com/ownerofglory/transport-simulator-native) (currenly only available on MacOS and only with Stuttgart data, work-in-progress).

The repository currently includes eleven city modules:

- **Stuttgart** — Stadtbahn, bus, S-Bahn, Zacke and Seilbahn; also the only city with [live mode](#live-mode) (real-time VVS traffic)
- **Ulm/Neu-Ulm** — SWU tram lines 1 and 2 plus bus line 5
- **Odesa** — tram line 28, trolleybus line 7, and bus line 117
- **Zurich** — VBZ tram, bus, S-Bahn and funicular
- **Freiburg** — RVF tram, S-Bahn, bus and rail
- **Lviv** — tram and bus
- **Mexico City** — metro, tram, rail, Cablebús, trolleybus and bus
- **Baden-Württemberg Rail** — regional and inter-regional trains across the state
- **Wuppertal** — the Wuppertaler Schwebebahn suspended railway
- **Vancouver** — TransLink SkyTrain rapid transit
- **Karlsruhe** — AVG/KVV tram-train and Stadtbahn services

The app uses:

- **TypeScript + Three.js** for browser rendering
- **Leaflet** for the live minimap
- **Go + WebAssembly** for simulator state, station stops, dwell time, speed and braking logic
- **Vite** as the local dev server and bundler

## Screenshots

| | |
|---|---|
| ![Simulator chase view](docs/assets/01_simulator_chase_view.png) Chase-camera view of a Stadtbahn U12 service at Löwentor | ![Simulator passenger view](docs/assets/02_simulator_passenger_view.png) Passenger ride view on the Stadtbahn U6 |
| ![Simulator tunnel](docs/assets/03_simulator_tunnel.png) Underground Stadtbahn station Hauptbahnhof (Arnulf-Klett-Platz) | ![Simulator photo mode](docs/assets/04_simulator_photo_mode.png) Photo mode, Stadtbahn U12 at Budapester Platz |
| ![Simulator S-Bahn](docs/assets/05_simulator_s-bahn.png) S-Bahn S1 service at Bad Cannstatt | ![Live mode 3D map](docs/assets/06_live_mode_3d_map.png) Live mode, 3D map |
| ![Live mode 2D top view](docs/assets/07_live_mode_2d_map_top_view.png) Live mode, 2D top-down map | ![Live mode follow view](docs/assets/08_live_mode_follow_view.png) Live mode, follow view |
| ![Karlsruhe underground station](docs/assets/09_underground_station_karlsruhe.png) Karlsruhe Kombilösung underground Stadtbahn station | ![Stuttgart underground S-Bahn station](docs/assets/10_underground_sbahn_station_stuttgart.png) Stuttgart Stammstrecke underground S-Bahn station Stadtmitte |

## Requirements

- Go 1.23+ with WebAssembly support
- Node.js 20+
- npm

## Run the built app without npm

The repository includes a refreshed `dist/` build. If dependencies are hard to install behind a proxy, serve the built app with Go:

```bash
go run ./tools/serve
```

Then open:

```text
http://127.0.0.1:5174
```

## Run locally

```bash
npm install
npm run dev
```

Then open the Vite URL printed in the terminal.

`npm run dev` starts Vite. Use `npm run build` to rebuild both Go/WASM and the production bundle.

## Build production bundle

```bash
npm run build
npm run preview
```

## Realtime API types

The realtime tools (journey/stop search, departures) call the
`transit-simulator-backend` TRIAS service. Its TypeScript contracts are
generated from the backend's OpenAPI spec, checked in at `api/openapi.yaml`.
After updating that spec, regenerate the types:

```bash
npm run gen:api
```

This rewrites `src/features/realtime/generated/api-types.ts` (do not edit it by
hand). `src/features/realtime/types.ts` renames those wire types to the app's
vocabulary. Set `VITE_REALTIME_API_BASE` (see `.env.example`) to the backend
URL; in dev Vite proxies `/api` there to sidestep CORS.

## Deploy to Vercel

The repository includes the generated Go WebAssembly runtime in `public/`, so Vercel only needs Node.js for its build:

```bash
npm run build:vercel
```

Import the repository into Vercel or run `vercel`. The checked-in `vercel.json` selects the Vite preset, runs the cloud-safe build command, publishes `dist/`, and serves `sim.wasm` with the WebAssembly MIME type. After changing the Go simulator, run `npm run wasm:build` and commit the refreshed `public/sim.wasm` and `public/wasm_exec.js` artifacts before deploying.

## Deploy with Docker

The multi-stage Docker build compiles the Go WebAssembly simulator and the Vite client, then serves the production files with Nginx:

```bash
docker build -t stuttgart-transit-simulator .
docker run -d \
  --name stuttgart-transit-simulator \
  --restart unless-stopped \
  -p 8080:8080 \
  stuttgart-transit-simulator
```

Open `http://your-server:8080`. The container exposes `/healthz` for Docker, reverse-proxy, and hosting-platform health checks. For a public deployment, place the container behind Caddy, Nginx, Traefik, or another HTTPS reverse proxy and forward traffic to port `8080`.

To update the deployment after pulling new code:

```bash
docker build -t stuttgart-transit-simulator .
docker rm -f stuttgart-transit-simulator
docker run -d \
  --name stuttgart-transit-simulator \
  --restart unless-stopped \
  -p 8080:8080 \
  stuttgart-transit-simulator
```

## Update the Stuttgart timetable

VVS publishes a new timetable every few weeks, each valid for about three months. The rides in `public/data/routes-*.json` are made from it.

```bash
npm run gtfs:check    # report what a new timetable would change
npm run gtfs:update   # download it and update public/data
npm test
```

The update needs Node.js 24. Rides whose stops and course are unchanged keep their track, with its surveyed tunnels and bridges. New rides on known tracks are joined from the existing ones, and only the rest is built anew. If VVS renamed a stop that has a station model, add the name to `tools/vvs-stop-names.json` and run the update again. `public/data/route-manifest.json` says which timetable is in use and until when it is valid.

The GitHub Actions workflow `Update VVS timetable` does the same every Monday, or when started by hand on the Actions tab. It opens a pull request with the report and the test results, and never changes `main` itself. For this, "Allow GitHub Actions to create and approve pull requests" must be on under Settings → Actions → General.

The heritage trams 21 and 23 come from another feed and are not updated. The backend keeps its own schedule database, which has to be imported there.

## Project structure

```text
.
├── public/
│   ├── data/demo-route.json
│   ├── data/cities.json      # available cities and their route manifests
│   ├── sim.wasm              # generated
│   └── wasm_exec.js          # copied from Go toolchain
├── scripts/build-wasm.sh
├── src/
│   ├── main.ts               # app bootstrap and HUD
│   ├── cities/               # city catalog + per-city definitions
│   ├── domain/transport.ts   # transport-mode definitions, vehicle kinds and guideway profiles
│   ├── minimap.ts            # Leaflet map and vehicle marker
│   ├── osm-scene.ts          # streamed OSM buildings and surface objects
│   ├── route.ts              # route packages and geometry
│   ├── terrain.ts            # Terrarium DEM decoding and ground deformation
│   ├── wasm.ts               # Go/WASM loader and typed bridge
│   ├── world.ts              # Three.js world, train, stations
│   └── style.css
├── tools/import-vvs-gtfs.mjs # GTFS-to-route-package importer
├── tools/enrich-route-terrain.mjs # DEM profile and OSM tunnel enrichment
├── tools/serve/main.go       # no-npm static server for dist/
└── wasm/sim/
    ├── domain/types.go       # simulation entities
    ├── usecase/simulator.go  # ride/driver use cases
    └── main.go               # thin browser/WASM adapter
```

## Design note

The prototype keeps the simulation deterministic and compact: JavaScript requests one Go/WASM tick per animation frame, then renders the selected vehicle at the returned `distanceM`. The Go domain/use-case/adapter split keeps browser APIs out of simulation rules and leaves room for mode-specific operating behavior.

The WASM build script writes Go's build cache to `.cache/go-build`, keeping builds self-contained in restricted workspaces.

Real-world scenery uses OpenFreeMap's public OpenMapTiles-compatible vector tiles. Attribution: OpenFreeMap, © OpenMapTiles, data from © OpenStreetMap contributors.

Relief uses the open Mapzen Terrain Tiles dataset hosted through AWS Open Data. Route packages store a pre-generated smoothed terrain/rail profile; the visible ground remains untextured geometry rather than a photographic raster surface. Tunnel classification comes from the OpenMapTiles `transportation` layer's `brunnel=tunnel` geometry near each rail GTFS shape.

## License

Original project source code is licensed under the [MIT License](LICENSE).
Copyright (c) 2026 ownerofglory.

Third-party software, OpenStreetMap/OpenFreeMap data, Mapzen terrain data, and GTFS datasets retain their respective licences and attribution requirements; they are not relicensed under MIT. Preserve their notices and credits when reusing or distributing them.

The non-commercial description refers to this prototype. The MIT licence permits commercial reuse of the original project code.
