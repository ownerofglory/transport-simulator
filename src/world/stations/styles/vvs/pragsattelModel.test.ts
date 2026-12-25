import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { describe, expect, it } from 'vitest';
import { liveCuttingStations } from '../../../../features/live/LiveCuttingStations';
import { makeProjection } from '../../../../features/live/liveProjection';
import type { GtfsRouteFeed } from '../../../../route';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { TrackSpreadProfile } from '../../../trackSpread';
import { undergroundHallHalfLengthM } from '../../hallExtent';
import { islandSpreadZones } from '../../trackLayout';
import { conformPragsattel } from './cuttingStationModels';
import {
  PRAGSATTEL_CENTER, PRAGSATTEL_HALL, PRAGSATTEL_HEADING, pragsattelDirection, pragsattelTrackX
} from './pragsattelLayout';

const { routes } = JSON.parse(readFileSync('public/data/routes-stadtbahn.json', 'utf8')) as GtfsRouteFeed;
const serving = routes.filter(route => route.stations.some(stop => stop.name === 'Pragsattel'));
const plain = (object: THREE.Object3D) => object.name.replace(/[^a-z]/gi, '');
const spreadOf = (route: (typeof routes)[number]) =>
  new TrackSpreadProfile(islandSpreadZones(route.stations, 'stadtbahn', 2.1, 'vvs-stadtbahn'));

async function readModel() {
  const bytes = Uint8Array.from(gunzipSync(readFileSync('public/data/stations/pragsattel-stadtbahn.glb.gz')));
  const { scene } = await new GLTFLoader().parseAsync(bytes.buffer, '');
  scene.updateMatrixWorld(true);
  return scene;
}

describe('Pragsattel cutting', () => {
  it('resolves every line in both directions and shares its track centres with the simulator', () => {
    expect(new Set(serving.map(pragsattelDirection))).toEqual(new Set([1, -1]));
    expect(undergroundHallHalfLengthM('stadtbahn', 'Pragsattel', 'vvs-stadtbahn')).toBe(PRAGSATTEL_HALL.endM);
    for (const route of serving) {
      const direction = pragsattelDirection(route)!;
      const stop = route.stations.find(station => station.name === 'Pragsattel')!;
      expect(pragsattelDirection({ line: route.line, stations: [stop] })).toBe(direction);
      for (const along of [-94, -70, -54, 0, 54, 70, 94]) {
        expect(pragsattelTrackX(direction, along) * direction)
          .toBeCloseTo(spreadOf(route).laneOffsetAt(stop.distanceM + direction * along, -2.1));
      }
    }
  });

  it('points along the bundled shapes and is served by one Live model', () => {
    const projection = makeProjection(PRAGSATTEL_CENTER);
    const forward = new THREE.Vector3(Math.sin(PRAGSATTEL_HEADING), 0, Math.cos(PRAGSATTEL_HEADING));
    for (const route of serving) {
      const near = route.geoPoints!.map(([lat, lon]) => projection.project(lat, lon)).filter(p => p.length() < 112);
      const travel = near[near.length - 1].clone().sub(near[0]).setY(0).normalize();
      expect(travel.dot(forward) * pragsattelDirection(route)!, route.id).toBeGreaterThan(.99);
      expect(liveCuttingStations(projection, () => 0).filter(model => model.affects(0, 0, route))).toHaveLength(1);
    }
  });

  it('exports rails on the running tracks, open sky over them and covered tunnels', async () => {
    const scene = await readModel();
    const { min, max } = new THREE.Box3().setFromObject(scene.getObjectByName('RunningWay')!);
    expect(min.z).toBeCloseTo(PRAGSATTEL_HALL.startM);
    expect(max.z).toBeCloseTo(PRAGSATTEL_HALL.endM);
    expect(max.y).toBeCloseTo(0);
    const covered = (along: number) => [1, -1].map(direction => new THREE.Raycaster(
      new THREE.Vector3(pragsattelTrackX(direction as 1 | -1, along), 4.7, along), new THREE.Vector3(0, 1, 0), 0, 1.2
    ).intersectObject(scene).some(hit => /tunnelbore/i.test(plain(hit.object))));
    for (const along of [-90, -65, 65, 90]) expect(covered(along)).toEqual([true, true]);
    for (const along of [-40, 0, 40]) expect(covered(along)).toEqual([false, false]);
  });

  it('clears the car envelope and offers platforms on both sides in both directions', async () => {
    for (const wanted of [1, -1]) {
      const route = serving.find(candidate => pragsattelDirection(candidate) === wanted)!;
      const { distanceM } = route.stations.find(stop => stop.name === 'Pragsattel')!;
      const spread = spreadOf(route);
      const model = await readModel();
      conformPragsattel(model, {
        curve: new THREE.LineCurve3(new THREE.Vector3(), new THREE.Vector3(0, 0, route.routeLengthM)),
        route, normalAt: () => new THREE.Vector3(1, 0, 0)
      } as unknown as WorldLayerContext, distanceM, wanted as 1 | -1);
      model.updateMatrixWorld(true);
      const station = model.getObjectByName('Station')!;
      for (const lane of [-2.1, 2.1]) {
        for (let along = -91; along <= 91; along += 7) {
          const z = distanceM + wanted * along;
          const x = spread.laneOffsetAt(z, lane);
          for (const side of [-1.2, 0, 1.2]) {
            const hits = new THREE.Raycaster(
              new THREE.Vector3(x + side, 1.0, z), new THREE.Vector3(0, 1, 0), 0, 3).intersectObject(station);
            expect(hits.map(hit => plain(hit.object)), `lane ${lane} at ${along}`).toEqual([]);
          }
        }
        for (const side of [-1.7, 1.7]) {
          const deck = new THREE.Raycaster(
            new THREE.Vector3(spread.laneOffsetAt(distanceM, lane) + side, 2, distanceM + 1.2), new THREE.Vector3(0, -1, 0)
          ).intersectObject(station)[0];
          expect(deck.point.y).toBeCloseTo(.2 + .9, 1);
        }
      }
    }
  }, 30_000);
});
