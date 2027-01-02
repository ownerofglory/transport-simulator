import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { afterEach, describe, expect, it } from 'vitest';
import { liveSurfaceStations } from '../../../../features/live/LiveSurfaceStations';
import { makeProjection } from '../../../../features/live/liveProjection';
import type { GtfsRouteFeed } from '../../../../route';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { TrackSpreadProfile } from '../../../trackSpread';
import { islandSpreadZones } from '../../trackLayout';
import { conformSurfaceStation } from './surfaceStationModels';
import {
  SURFACE_STATIONS, liveTrackX, terminusAxes, surfaceStationAt, surfaceStationCenterM, surfaceStationDirection, surfaceStationNames,
  surfaceStationOverheadSpans, surfaceStationTrackX, surfaceStopName, type SurfaceStation
} from './surfaceStations';

const { routes } = JSON.parse(readFileSync('public/data/routes-stadtbahn.json', 'utf8')) as GtfsRouteFeed;
const serving = (name: SurfaceStation) => routes.filter(route => surfaceStationAt(route, surfaceStopName(name)) === name
  && route.stations.some(stop => stop.name === surfaceStopName(name)));
const stopOf = (route: (typeof routes)[number], name: SurfaceStation) => route.stations.find(stop => stop.name === surfaceStopName(name))!;
const distanceTo = (line: THREE.Line3) => line.closestPointToPoint(new THREE.Vector3(), true, new THREE.Vector3()).length();
const plain = (object: THREE.Object3D) => object.name.replace(/[^a-z]/gi, '');

async function readModel(asset: string) {
  const bytes = Uint8Array.from(gunzipSync(readFileSync(`public/data/stations/${asset}-stadtbahn.glb.gz`)));
  const { scene } = await new GLTFLoader().parseAsync(bytes.buffer, '');
  scene.updateMatrixWorld(true);
  return scene;
}

function conformed(model: THREE.Group, route: (typeof routes)[number], name: SurfaceStation, centerM: number, direction: 1 | -1) {
  conformSurfaceStation(model, {
    curve: new THREE.LineCurve3(new THREE.Vector3(), new THREE.Vector3(0, 0, route.routeLengthM)),
    route, normalAt: () => new THREE.Vector3(1, 0, 0)
  } as unknown as WorldLayerContext, name, centerM, direction, true);
  model.updateMatrixWorld(true);
  return [model.getObjectByName('Station')!, model.getObjectByName('Overhead')!];
}

// The raycasts block for longer than Vitest waits for its worker, so let it report between tests.
afterEach(() => new Promise<void>(resolve => setTimeout(resolve)));

const BUFFERS_M: Partial<Record<SurfaceStation, number>> = {
  'Flughafen/Messe': -22, 'Neckargröningen Remseck': -34, 'Mühlhausen (Stgt.) U14': -16, Gerlingen: -16, 'Giebel U16': -22, Neugereut: -34, Plieningen: -22, Hölderlinplatz: -22, Hedelfingen: -22, Botnang: -38, Stammheim: -18, Mönchfeld: -34, 'Fellbach Lutherkirche': -22, Dürrlewang: -32, 'NeckarPark (Stadion)': -38
};

describe.each(surfaceStationNames)('%s surface stop', name => {
  const { hall, lines, ramp } = SURFACE_STATIONS[name];
  const directions = serving(name).map(route => ({ route, direction: surfaceStationDirection(route, name)! }));

  it('resolves every line in both directions, also on truncated trips', () => {
    // A timetable may leave out lines or whole stops, but the lines that do call have to know the model.
    const calling = routes.filter(route => stopOf(route, name)).filter(route => surfaceStationAt(route, surfaceStopName(name)) === undefined);
    expect(calling.map(route => route.id)).toEqual([]);
    for (const { route } of directions) expect(lines).toContain(route.line);
    if (!directions.length) return;
    expect(new Set(directions.map(({ direction }) => direction))).toEqual(new Set([1, -1]));
    for (const { route, direction } of directions) {
      // Lines that end here use one feed position for both directions.
      const { distanceM } = stopOf(route, name);
      if (SURFACE_STATIONS[name].terminus && (distanceM < 5 || distanceM > route.routeLengthM - 5)) continue;
      expect(surfaceStationDirection({ line: route.line, stations: [stopOf(route, name)] }, name), route.id).toBe(direction);
    }
  });

  it('points along the bundled shapes and has one Live model on each part', () => {
    const { center, headingRad } = SURFACE_STATIONS[name];
    const projection = makeProjection(center);
    const forward = new THREE.Vector3(Math.sin(headingRad), 0, Math.cos(headingRad));
    for (const { route, direction } of directions) {
      const points = route.geoPoints!.map(([lat, lon]) => projection.project(lat, lon).setY(0));
      const passing = points.slice(1).map((end, i) => new THREE.Line3(points[i], end)).filter(line => line.distance() > 0)
        .reduce((best, line) => distanceTo(line) < distanceTo(best) ? line : best);
      const travel = passing.delta(new THREE.Vector3()).normalize();
      expect(travel.dot(forward) * direction, route.id).toBeGreaterThan(.9);
      expect(liveSurfaceStations(projection, () => 0).filter(model => model.handles(route)).length)
        .toBeGreaterThanOrEqual(ramp ? 2 : 1);
    }
  });

  it.skipIf(!directions.length)('leaves the cars room and offers a platform on the right side in both directions', async () => {
    for (const wanted of [1, -1] as const) {
      const { route } = directions.find(({ direction }) => direction === wanted)!;
      const { distanceM } = stopOf(route, name);
      const centerM = surfaceStationCenterM(name, distanceM);
      const spread = new TrackSpreadProfile(islandSpreadZones(route.stations, 'stadtbahn', 2.1, 'vvs-stadtbahn', route.line));
      const parts = conformed(await readModel(SURFACE_STATIONS[name].asset), route, name, centerM, wanted);
      // These tracks end at buffers behind the stopped train.
      const startM = BUFFERS_M[name] ?? hall.startM + 2;
      for (const lane of [-2.1, 2.1]) {
        for (let along = startM; along <= hall.endM - 2; along += 4) {
          const z = centerM + wanted * along;
          const x = spread.laneOffsetAt(distanceM + z - centerM, lane);
          expect(x * wanted).toBeCloseTo(surfaceStationTrackX(name, lane < 0 ? 1 : -1, along) * (lane < 0 ? 1 : 1) * wanted, 4);
          for (const side of [-1.2, 0, 1.2]) {
            const hits = new THREE.Raycaster(
              new THREE.Vector3(x + side, .8, z), new THREE.Vector3(0, 1, 0), 0, 3.2).intersectObjects(parts);
            expect(hits.map(hit => plain(hit.object)), `lane ${lane} at ${along}`).toEqual([]);
          }
        }
      }
      // Trains to Vaihingen use the side platform at Vogelrain. The island there serves the other track and a siding.
      const island = surfaceStationTrackX(name, 1, 0) < -2.2 && !(name === 'Heslach Vogelrain' && wanted === -1);
      const lane = spread.laneOffsetAt(distanceM, -2.1);
      const deck = new THREE.Raycaster(
        new THREE.Vector3(lane + (island ? 1.7 : -1.7), 1.8, distanceM + 1.3), new THREE.Vector3(0, -1, 0)
      ).intersectObject(parts[0])[0];
      expect(deck.point.y).toBeCloseTo(.2 + .9, 1);
    }
  }, 30_000);
});

describe('stops with two track pairs', () => {
  const guests = surfaceStationNames.filter(name => SURFACE_STATIONS[name].liveHost);

  it.each(guests)('gives %s clear tracks in the one Live model of the stop', async name => {
    const host = SURFACE_STATIONS[name].liveHost!.station as SurfaceStation;
    const { asset, hall } = SURFACE_STATIONS[host];
    const model = await readModel(asset);
    const parts = [model.getObjectByName('Station')!, model.getObjectByName('Overhead')!];
    for (const route of serving(name)) {
      for (let along = hall.startM + 4; along <= hall.endM - 4; along += 4) {
        const x = liveTrackX(route, host, along)!;
        for (const side of [-1.1, 0, 1.1]) {
          const hits = new THREE.Raycaster(new THREE.Vector3(x + side, .8, along), new THREE.Vector3(0, 1, 0), 0, 3.2).intersectObjects(parts);
          expect(hits.map(hit => plain(hit.object)), `${route.id} at ${along}`).toEqual([]);
        }
      }
    }
  }, 30_000);
});

describe('Mühlhausen', () => {
  it('parts the tracks around the U12 island only, and leaves the U14 its own track pair', () => {
    const offsetOf = (name: SurfaceStation) => {
      const route = serving(name)[0];
      const zones = islandSpreadZones(route.stations, 'stadtbahn', 2.1, 'vvs-stadtbahn', route.line);
      return Math.abs(new TrackSpreadProfile(zones).laneOffsetAt(stopOf(route, name).distanceM, 2.1));
    };
    expect(offsetOf('Mühlhausen (Stgt.)')).toBeCloseTo(3.7, 2);
    expect(offsetOf('Mühlhausen (Stgt.) U14')).toBeCloseTo(2.1, 2);
  });
});

describe('terminus surroundings', () => {
  it('keeps mapped buildings off both track pairs, whichever line is ridden', () => {
    for (const name of ['Möhringen Bf', 'Möhringen Bf U3'] as const) {
      const route = serving(name)[0];
      // Two track pairs at Möhringen and Vaihingen, one at Plieningen and Leinfelden, with three axes each.
      const pairs = 2 + (['Vaihingen Bf', 'Plieningen', 'Leinfelden Neuer Markt'] as const).reduce((sum, end) =>
        sum + (route.stations.some(stop => stop.name === end) ? { 'Vaihingen Bf': 2, Plieningen: 1, 'Leinfelden Neuer Markt': 1 }[end] : 0), 0);
      expect(terminusAxes(route, 'vvs-stadtbahn'), name).toHaveLength(pairs * 3);
    }
  });
});

describe('open cuttings', () => {
  it('sinks the rails at Vaihinger Straße below the street on every route, without a tunnel', () => {
    const { depth } = JSON.parse(readFileSync('src/world/stations/styles/vvs/configs/surface-stations.json', 'utf8'))['Vaihinger Straße'];
    for (const route of serving('Vaihinger Straße')) {
      const { distanceM } = stopOf(route, 'Vaihinger Straße');
      expect(route.tunnelRanges!.some(r => distanceM + 150 >= r.startM && distanceM - 150 <= r.endM), route.id).toBe(false);
      let travelledM = 0;
      const deepest = Math.max(...route.controlPoints.map((point, i) => {
        if (i) travelledM += Math.hypot(...point.map((v, axis) => v - route.controlPoints[i - 1][axis]));
        return Math.abs(travelledM - distanceM) < 150 ? route.surfaceHeightsM![i] - point[1] : 0;
      }));
      expect(deepest, route.id).toBeCloseTo(Math.max(...depth.map(([, m]: number[]) => m)), 1);
    }
  });
});

describe('tunnel mouths beside the surface stops', () => {
  const cases: [SurfaceStation, number, number][] = [['Olgaeck', 232, 7], ['Bopser', -31, 4.55], ['Silberwald', -42, 6.1],
    ['Fasanenhof', -51.4, 6.1], ['Echterdingen Messe West', -138, 5.2],
    ['Bottroper Straße', -37.7, 7], ['Budapester Platz', 130.5, 1.8], ['Löwentor U13', 147, 6.3],
    ['Föhrich', 66, 2.5], ['Rastatter Straße', 81, 5.5], ['Gerlingen Siedlung', -108, 5.6], ['Gerlingen', 43, 6.8], ['Landauer Straße', -174, 0],
    ['Stöckach', 129.5, 5.5], ['Hauptfriedhof', -59, 3.9], ['Steinhaldenfeld', 16.6, 8.1],
    ['Herderplatz', -35.4, 5.1], ['Herderplatz', 41.4, 12], ['Lindpaintnerstraße', -62.4, 5.1],
    ['Salzwiesenstraße', 65, 5.2], ['Zuffenhausen Rathaus', -33.6, 4.2]];

  it.each(cases)('%s opens at the surveyed mouth on every route', (name, mouthM, depthM) => {
    for (const route of serving(name)) {
      const direction = surfaceStationDirection(route, name)!;
      const { distanceM } = stopOf(route, name);
      const at = (along: number) => distanceM + direction * along;
      const covered = (along: number) => route.tunnelRanges!.some(r => at(along) >= r.startM && at(along) <= r.endM);
      expect(covered(0), route.id).toBe(false);
      expect(covered(mouthM - Math.sign(mouthM) * 6), route.id).toBe(false);
      expect(covered(mouthM + Math.sign(mouthM) * 14), route.id).toBe(true);

      const lengths = [0];
      route.controlPoints.forEach((p, i) => {
        if (i) lengths.push(lengths[i - 1] + Math.hypot(...p.map((v, axis) => v - route.controlPoints[i - 1][axis])));
      });
      const scale = route.routeLengthM / lengths.at(-1)!;
      const nearest = lengths.map((d, i) => [Math.abs(d * scale - at(mouthM)), i]).sort((a, b) => a[0] - b[0])[0][1];
      expect(route.surfaceHeightsM![nearest] - route.controlPoints[nearest][1], route.id).toBeCloseTo(depthM, 0);
    }
  });

  it('runs in one tunnel from Messe West to the airport, and reaches it below street level', () => {
    for (const route of serving('Flughafen/Messe')) {
      const airport = stopOf(route, 'Flughafen/Messe').distanceM;
      const messe = stopOf(route, 'Echterdingen Messe West').distanceM;
      const end = airport < messe ? 0 : route.controlPoints.length - 1;
      expect(route.surfaceHeightsM![end] - route.controlPoints[end][1], route.id).toBeCloseTo(7.8, 1);
      const [from, to] = [Math.min(airport, messe), Math.max(airport, messe)];
      const covering = route.tunnelRanges!.filter(range => range.startM < to && range.endM > from);
      expect(covering, route.id).toHaveLength(1);
      expect(Math.abs((airport < messe ? covering[0].endM : covering[0].startM) - airport)).toBeGreaterThan(530);
    }
  });

  it('keeps the Olgaeck ramp open to the sky, clear of its walls and closed around the portal', async () => {
    const { ramp } = SURFACE_STATIONS.Olgaeck;
    const route = serving('Olgaeck').find(candidate => surfaceStationDirection(candidate, 'Olgaeck') === 1)!;
    const { distanceM } = stopOf(route, 'Olgaeck');
    const parts = conformed(await readModel(ramp!.asset), route, 'Olgaeck', distanceM, 1);
    const above = (along: number, x: number, reach: number) => new THREE.Raycaster(
      new THREE.Vector3(x, .8, distanceM + along), new THREE.Vector3(0, 1, 0), 0, reach).intersectObjects(parts);
    for (const lane of [-2.1, 2.1]) {
      for (let along = 86; along < 239; along += 4) {
        for (const side of [-1.2, 0, 1.2]) expect(above(along, lane + side, 3.2), `${lane} at ${along}`).toEqual([]);
      }
      expect(above(235, lane, 6).length).toBeGreaterThan(0);
    }
    for (const height of [.5, 3, 5]) {
      for (const side of [-1, 1]) {
        const across = new THREE.Raycaster(new THREE.Vector3(0, height, distanceM + 200.3), new THREE.Vector3(side, 0, 0), 0, 6);
        expect(across.intersectObjects(parts)[0]?.point.x).toBeCloseTo(side * 3.82, 1);
      }
    }
  });

  it('strings no second set of wires over modelled stops', () => {
    const route = serving('Dobelstraße').find(candidate => candidate.line === 'U12')!;
    expect(surfaceStationOverheadSpans(route, 'vvs-stadtbahn')).toHaveLength(32);
    expect(surfaceStationOverheadSpans(route)).toEqual([]);
  });
});
