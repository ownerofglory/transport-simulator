import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { describe, expect, it } from 'vitest';
import { liveZackeStations } from '../../../../features/live/LiveZackeStations';
import { makeProjection } from '../../../../features/live/liveProjection';
import type { GtfsRouteFeed } from '../../../../route';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { conformZackeStation } from './zackeStationModels';
import {
  ZACKE_STATIONS, zackeStationAt, zackeStationDirection, zackeStationLateralAt, zackeStationNames, zackeStationOverheadSpans, type ZackeStation
} from './zackeStations';

const { routes } = JSON.parse(readFileSync('public/data/routes-zacke.json', 'utf8')) as GtfsRouteFeed;
const [uphill, downhill] = [routes.find(route => route.stations[0].name === 'Marienplatz')!, routes.find(route => route.stations[0].name === 'Degerloch')!];
const both = [{ route: uphill, direction: 1 }, { route: downhill, direction: -1 }] as const;
const stopOf = (route: (typeof routes)[number], name: ZackeStation) => route.stations.find(stop => stop.name === name)!;
const plain = (object: THREE.Object3D) => object.name.replace(/[^a-z]/gi, '');

async function readModel(name: ZackeStation) {
  const bytes = Uint8Array.from(gunzipSync(readFileSync(`public/data/stations/${ZACKE_STATIONS[name].asset}-zacke.glb.gz`)));
  const { scene } = await new GLTFLoader().parseAsync(bytes.buffer, '');
  scene.updateMatrixWorld(true);
  return scene;
}

it('covers every stop of the line', () => {
  expect(uphill.stations.map(stop => stop.name)).toEqual(zackeStationNames);
  expect(zackeStationAt({ line: 'U6', stations: [] }, 'Degerloch')).toBeUndefined();
});

// The buffers behind the stopped train.
const CLEAR_M: Partial<Record<ZackeStation, [number, number]>> = { Marienplatz: [-17.5, 38], Degerloch: [-36, 27] };

describe.each(zackeStationNames)('%s Zacke stop', name => {
  const { hall } = ZACKE_STATIONS[name];

  it('resolves both directions, also on truncated trips', () => {
    for (const { route, direction } of both) {
      expect(zackeStationDirection(route, name)).toBe(direction);
      const index = route.stations.indexOf(stopOf(route, name));
      const pair = route.stations.slice(index ? index - 1 : 0, index ? index + 1 : 2);
      expect(zackeStationDirection({ line: '10', stations: pair }, name)).toBe(direction);
    }
  });

  it('follows the bundled shapes and has one Live model', () => {
    const { center, headingRad } = ZACKE_STATIONS[name];
    const projection = makeProjection(center);
    const forward = new THREE.Vector3(Math.sin(headingRad), 0, Math.cos(headingRad));
    const left = new THREE.Vector3(forward.z, 0, -forward.x);
    for (const { route } of both) {
      const points = route.geoPoints!.map(([lat, lon]) => projection.project(lat, lon).setY(0));
      const lines = points.slice(1).map((end, i) => new THREE.Line3(points[i], end));
      // Beyond the ends of the line the shape has no points.
      for (let along = name === 'Marienplatz' ? 0 : hall.startM; along <= (name === 'Degerloch' ? 0 : hall.endM); along += 10) {
        const track = forward.clone().multiplyScalar(along).addScaledVector(left, zackeStationLateralAt(name, along));
        const away = Math.min(...lines.map(line => line.closestPointToPoint(track, true, new THREE.Vector3()).distanceTo(track)));
        expect(away, `${route.id} at ${along}`).toBeLessThan(4);
      }
      expect(liveZackeStations(projection, () => 0).filter(model => model.handles(route))).toHaveLength(zackeStationNames.length);
    }
  });

  it('leaves the railcar room and offers a low platform in both directions', async () => {
    for (const { route, direction } of both) {
      const { distanceM } = stopOf(route, name);
      const model = await readModel(name);
      conformZackeStation(model, {
        curve: new THREE.LineCurve3(new THREE.Vector3(), new THREE.Vector3(0, 0, route.routeLengthM)),
        route, normalAt: () => new THREE.Vector3(1, 0, 0)
      } as unknown as WorldLayerContext, distanceM, direction);
      model.updateMatrixWorld(true);
      expect(model.getObjectByName('RunningWay')!.visible).toBe(false);
      const station = model.getObjectByName('Station')!;
      const parts = [station, model.getObjectByName('Overhead')!];
      const [from, to] = CLEAR_M[name] ?? [hall.startM + 1, hall.endM - 1];
      for (let along = from; along <= to; along += 3) {
        for (const side of [-1.2, 0, 1.2]) {
          const hits = new THREE.Raycaster(new THREE.Vector3(side, .6, distanceM + direction * along), new THREE.Vector3(0, 1, 0), 0, 3.6)
            .intersectObjects(parts);
          expect(hits.map(hit => plain(hit.object)), `at ${along}`).toEqual([]);
        }
      }
      const decks = [-1.6, 1.6].map(side => new THREE.Raycaster(
        new THREE.Vector3(side, 1.5, distanceM + .3), new THREE.Vector3(0, -1, 0)).intersectObject(station)[0]?.point.y ?? 0);
      expect(Math.max(...decks)).toBeCloseTo(.2 + .2, 1);
    }
  }, 30_000);
});

it('strings no second set of wires over the models', () => {
  for (const { route } of both) {
    const spans = zackeStationOverheadSpans(route).sort((a, b) => a.startM - b.startM);
    expect(spans).toHaveLength(8);
    for (const [i, span] of spans.slice(1).entries()) expect(span.startM).toBeGreaterThan(spans[i].endM);
  }
});
