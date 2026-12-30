import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { afterEach, describe, expect, it } from 'vitest';
import { liveOpenSBahnStations } from '../../../../features/live/LiveOpenSBahnStations';
import { makeProjection } from '../../../../features/live/liveProjection';
import type { GtfsRouteFeed } from '../../../../route';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { TrackSpreadProfile } from '../../../trackSpread';
import { islandSpreadZones } from '../../trackLayout';
import { conformOpenStation } from './openStationModels';
import {
  OPEN_STATIONS, openStationAt, openStationCenterM, openStationDirection, openStationEndsRoute, openStationLateralAt, openStationNames, openStationOverheadSpans,
  openStationTrackSpread, openStationTrackX, openStopName, orientOpenSpan, type OpenStation
} from './openStations';
import { STAMMSTRECKE_STYLE } from './stammstreckeStations';

const { routes } = JSON.parse(readFileSync('public/data/routes-s-bahn.json', 'utf8')) as GtfsRouteFeed;
const stopOf = (route: (typeof routes)[number], name: OpenStation) => route.stations.find(stop => stop.name === openStopName(name))!;
const serving = (name: OpenStation) => routes.filter(route => stopOf(route, name) && openStationAt(route, openStopName(name)) === name);
const spreadOf = (route: (typeof routes)[number]) => new TrackSpreadProfile([
  ...islandSpreadZones(route.stations, 's-bahn', 2.35, STAMMSTRECKE_STYLE, route.line), ...openStationTrackSpread(route, STAMMSTRECKE_STYLE)]);
const plain = (object: THREE.Object3D) => object.name.replace(/[^a-z]/gi, '');

async function readModel(name: OpenStation) {
  const bytes = Uint8Array.from(gunzipSync(readFileSync(`public/data/stations/${OPEN_STATIONS[name].asset}-sbahn.glb.gz`)));
  const { scene } = await new GLTFLoader().parseAsync(bytes.buffer, '');
  scene.updateMatrixWorld(true);
  return scene;
}

// The raycasts block for longer than Vitest waits for its worker, so let it report between tests.
afterEach(() => new Promise<void>(resolve => setTimeout(resolve)));

describe.each(openStationNames)('%s S-Bahn station', name => {
  const directions = serving(name).map(route => ({ route, direction: openStationDirection(route, name)! }));

  it('resolves every line in both directions, also on truncated trips', () => {
    expect(new Set(directions.map(({ route }) => route.line))).toEqual(new Set(OPEN_STATIONS[name].lines));
    expect(new Set(directions.map(({ direction }) => direction))).toEqual(new Set([1, -1]));
    for (const { route, direction } of directions) {
      // Where both directions share one feed position, it cannot tell them apart.
      const { lat, lon } = stopOf(route, name);
      if (route.line === 'S62' || directions.some(other => other.direction !== direction &&
        stopOf(other.route, name).lat === lat && stopOf(other.route, name).lon === lon)) continue;
      expect(openStationDirection({ line: route.line, stations: [stopOf(route, name)] }, name), route.id).toBe(direction);
    }
  });

  it('points along the bundled shapes and has one Live model', () => {
    const { center, headingRad } = OPEN_STATIONS[name];
    const projection = makeProjection(center);
    const forward = new THREE.Vector3(Math.sin(headingRad), 0, Math.cos(headingRad));
    for (const { route, direction } of directions) {
      // The S62 ends at Feuerbach, 66 m short of the model centre.
      if (name === 'Feuerbach' && route.line === 'S62') continue;
      const points = route.geoPoints!.map(([lat, lon]) => projection.project(lat, lon).setY(0));
      const passing = points.slice(1).map((end, i) => new THREE.Line3(points[i], end)).filter(line => line.distance() > 0)
        .map(line => ({ line, away: line.closestPointToPoint(new THREE.Vector3(), true, new THREE.Vector3()).length() }))
        .reduce((best, entry) => entry.away < best.away ? entry : best);
      expect(passing.away, route.id).toBeLessThan(14);
      expect(passing.line.delta(new THREE.Vector3()).normalize().dot(forward) * direction, route.id).toBeGreaterThan(.98);
      expect(liveOpenSBahnStations(projection, () => 0).filter(model => model.handles(route) && model.affects(0, 0, route)), route.id)
        .toHaveLength(1);
    }
  });

  it('leaves the trains room and offers a platform in both directions', async () => {
    for (const wanted of [1, -1] as const) {
      const { route } = directions.find(({ direction, route }) => direction === wanted && route.line !== 'S62')!;
      const centerM = openStationCenterM(route, name, wanted);
      const model = await readModel(name);
      conformOpenStation(model, name, {
        curve: new THREE.LineCurve3(new THREE.Vector3(), new THREE.Vector3(0, 0, route.routeLengthM)),
        route, normalAt: () => new THREE.Vector3(1, 0, 0)
      } as unknown as WorldLayerContext, centerM, wanted);
      model.updateMatrixWorld(true);
      expect(model.getObjectByName('RunningWay')!.visible).toBe(false);
      expect(model.getObjectByName('RunningWaySouth')?.visible)
        .toBe(OPEN_STATIONS[name].terminus && openStationEndsRoute(route, name));
      const station = model.getObjectByName('Station')!;
      const parts = [station, model.getObjectByName('Overhead')!];
      const spread = spreadOf(route);
      const { startM, endM } = OPEN_STATIONS[name].hall;
      for (const lane of [-2.35, 2.35]) {
        for (let along = startM + 2; along <= endM - 2; along += 5) {
          const z = centerM + wanted * along;
          const x = spread.laneOffsetAt(z, lane);
          expect(x * wanted).toBeCloseTo(openStationTrackX(name, lane * wanted < 0 ? 1 : -1, along), 4);
          for (const side of [-1.4, 0, 1.4]) {
            const hits = new THREE.Raycaster(new THREE.Vector3(x + side, .75, z), new THREE.Vector3(0, 1, 0), 0, 3.6)
              .intersectObjects(parts);
            expect(hits.map(hit => plain(hit.object)), `lane ${lane} at ${along}`).toEqual([]);
          }
        }
      }
      // Beside the first doors of a 68 m train at the boarding position.
      const { distanceM } = stopOf(route, name);
      for (const door of [-30, 0, 30]) {
        const x = spread.laneOffsetAt(distanceM, -2.35);
        const decks = [-1.95, 1.95].map(side => new THREE.Raycaster(
          new THREE.Vector3(x + side, 1.9, distanceM + door + .3), new THREE.Vector3(0, -1, 0)).intersectObject(station)[0]?.point.y ?? 0);
        expect(Math.max(...decks), `door at ${door}`).toBeCloseTo(.2 + .96, 1);
      }
    }
  }, 30_000);
});

describe('open S-Bahn stations along a route', () => {
  it('keeps the fallback platforms between the parted tracks', () => {
    for (const name of openStationNames.filter(candidate => OPEN_STATIONS[candidate].island)) {
      const route = serving(name)[0];
      const { distanceM } = stopOf(route, name);
      const catalog = new TrackSpreadProfile(islandSpreadZones(route.stations, 's-bahn', 2.35, STAMMSTRECKE_STYLE));
      expect(catalog.laneOffsetAt(distanceM, 2.35), name).toBeCloseTo(OPEN_STATIONS[name].trackOffsetM, 1);
    }
  });

  it('keeps the simple Porsche Museum in a part of its own', async () => {
    const model = await readModel('Neuwirtsh. (Porschep.)');
    const simple = new THREE.Box3().setFromObject(model.getObjectByName('MappedBuildings')!);
    expect(simple.max.y).toBeGreaterThan(20);
    expect(new THREE.Box3().setFromObject(model.getObjectByName('Surroundings')!).max.y).toBeLessThan(simple.max.y);
  });

  it('ends only the S60 at Böblingen', () => {
    const ending = serving('Böblingen').filter(route => openStationEndsRoute(route, 'Böblingen')).map(route => route.line);
    expect(new Set(ending)).toEqual(new Set(['S60']));
  });

  it('gives the S2 and the S3 their own platforms at Waiblingen', () => {
    const used = routes.filter(route => stopOf(route, 'Waiblingen'))
      .map(route => `${route.line} ${openStationAt(route, 'Waiblingen')}`);
    expect(new Set(used)).toEqual(new Set(['S2 Waiblingen', 'S3 Waiblingen S3']));
  });

  it('gives the S3 an island and the S4 side platforms at Backnang', () => {
    const zones = (line: string) => {
      const route = routes.find(candidate => candidate.line === line && stopOf(candidate, 'Backnang'))!;
      expect(openStationAt(route, 'Backnang')).toBe(line === 'S3' ? 'Backnang' : 'Backnang S4');
      return islandSpreadZones(route.stations.filter(stop => stop.name === 'Backnang'), 's-bahn', 2.35, STAMMSTRECKE_STYLE, line);
    };
    expect(zones('S3')).toHaveLength(1);
    expect(zones('S4')).toEqual([]);
  });

  it('merges both tracks into one only at the single-track stops', () => {
    for (const name of ['Burgstall (M)', 'Erdmannhausen', 'Sindelfingen', 'Maichingen'] as const) {
      for (const route of serving(name)) {
        const spread = spreadOf(route);
        const centerM = openStationCenterM(route, name, openStationDirection(route, name)!);
        for (const lane of [-2.35, 2.35]) {
          expect(spread.laneOffsetAt(centerM, lane), route.id).toBeCloseTo(0);
          // Never past the middle, where the tracks would swap sides, and apart again beyond the taper.
          for (let along = -200; along <= 200; along += 5) {
            expect(spread.laneOffsetAt(centerM + along, lane) * Math.sign(lane)).toBeGreaterThanOrEqual(-1e-9);
          }
          for (const along of [-200, 200]) expect(spread.laneOffsetAt(centerM + along, lane)).toBeCloseTo(lane);
        }
      }
    }
  });

  it('keeps the rear of a Live train on the bent track beyond the end at Schorndorf', () => {
    const { center, headingRad } = OPEN_STATIONS.Schorndorf;
    const projection = makeProjection(center);
    for (const route of serving('Schorndorf')) {
      const direction = openStationDirection(route, 'Schorndorf')!;
      const model = liveOpenSBahnStations(projection, () => 0)[openStationNames.indexOf('Schorndorf')];
      const forward = new THREE.Vector3(Math.sin(headingRad), 0, Math.cos(headingRad));
      const left = new THREE.Vector3(forward.z, 0, -forward.x);
      const travel = forward.clone().multiplyScalar(direction);
      const straight = forward.clone().multiplyScalar(-40).addScaledVector(left, openStationTrackX('Schorndorf', direction, 0));
      const bearing = THREE.MathUtils.radToDeg(Math.atan2(-travel.x, travel.z));
      const pose = { x: straight.x, z: straight.z, bearing };
      model.followTrack(pose, route);
      const position = new THREE.Vector3(pose.x, 0, pose.z);
      expect(position.dot(forward)).toBeCloseTo(-40);
      expect(position.dot(left)).toBeCloseTo(openStationTrackX('Schorndorf', direction, -40) + openStationLateralAt('Schorndorf', -40));
      const turn = THREE.MathUtils.degToRad(pose.bearing - bearing);
      expect(Math.cos(turn)).toBeGreaterThan(.99);
      expect(Math.abs(Math.sin(turn))).toBeGreaterThan(.03);
    }
  });

  it('strings no second set of wires over the models', () => {
    const route = routes.find(candidate => candidate.line === 'S1')!;
    const spans = openStationOverheadSpans(route, STAMMSTRECKE_STYLE);
    expect(spans).toHaveLength(24);
    expect(openStationOverheadSpans(route)).toEqual([]);
    expect(orientOpenSpan({ startM: -10, endM: 30 }, -1)).toEqual({ startM: -30, endM: 10 });
  });
});
