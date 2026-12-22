import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { beforeAll, describe, expect, it } from 'vitest';
import { liveCuttingStations } from '../../../../features/live/LiveCuttingStations';
import { makeProjection } from '../../../../features/live/liveProjection';
import type { GtfsRouteFeed } from '../../../../route';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { overheadSpans } from '../../../scenery/OverheadLines';
import { TrackSpreadProfile } from '../../../trackSpread';
import { islandSpreadZones } from '../../trackLayout';
import { conformEnbwCity } from './cuttingStationModels';
import {
  ENBW_CITY_CENTER, ENBW_CITY_HALL, ENBW_CITY_HEADING, enbwCityDirection, enbwCityRouteSpan, enbwCityTrackX
} from './enbwCityLayout';

const { routes } = JSON.parse(readFileSync('public/data/routes-stadtbahn.json', 'utf8')) as GtfsRouteFeed;
const stops = routes.filter(route => route.stations.some(stop => stop.name === 'EnBW City'));
const plain = (object: THREE.Object3D) => object.name.replace(/[^a-z]/gi, '');

describe('EnBW City cutting', () => {
  let bytes: Uint8Array<ArrayBuffer>;
  beforeAll(() => {
    bytes = Uint8Array.from(gunzipSync(readFileSync('public/data/stations/enbw-city-stadtbahn.glb.gz')));
  });
  const readModel = async () => {
    // Node has no image decoder. Geometry and material names are enough here.
    const loader = new GLTFLoader().register(() => ({
      name: 'no-textures', loadTexture: async () => new THREE.Texture()
    }));
    const { scene } = await loader.parseAsync(bytes.buffer, '');
    scene.updateMatrixWorld(true);
    return scene;
  };

  it('uses the same track centers in Explore and Live Follow for both directions', () => {
    expect(stops.map(enbwCityDirection).sort()).toEqual([-1, 1]);
    for (const route of stops) {
      const station = route.stations.find(stop => stop.name === 'EnBW City')!;
      const direction = enbwCityDirection(route)!;
      expect(direction).toBe(route.destination === 'Gerlingen' ? 1 : -1);
      expect(enbwCityDirection({ line: route.line, stations: [station] })).toBe(direction);
      const spread = new TrackSpreadProfile(islandSpreadZones(route.stations, 'stadtbahn', 2.1, 'vvs-stadtbahn'));
      for (const along of [-104, -59, -44, 0, 44, 59, 80]) {
        expect(enbwCityTrackX(direction, along) * direction)
          .toBeCloseTo(spread.laneOffsetAt(station.distanceM + direction * along, -2.1));
      }
    }
  });

  it('points along the bundled route shape and is served by one Live model', () => {
    const projection = makeProjection(ENBW_CITY_CENTER);
    const forward = new THREE.Vector3(Math.sin(ENBW_CITY_HEADING), 0, Math.cos(ENBW_CITY_HEADING));
    for (const route of stops) {
      const direction = enbwCityDirection(route)!;
      const span = enbwCityRouteSpan(route, 'vvs-stadtbahn')!;
      const near = route.geoPoints!.map(([lat, lon]) => projection.project(lat, lon)).filter(p => p.length() < 100);
      const travel = near[near.length - 1].clone().sub(near[0]).setY(0).normalize();
      expect(travel.dot(forward) * direction).toBeGreaterThan(.99);
      expect(span.endM - span.startM).toBeCloseTo(184);
      expect(liveCuttingStations(projection, () => 0).filter(station => station.affects(0, 0, route))).toHaveLength(1);
    }
  });

  it('keeps the outdoor catenary masts out of the cutting', () => {
    const route = stops[0];
    const span = enbwCityRouteSpan(route, 'vvs-stadtbahn')!;
    expect(enbwCityRouteSpan(route, 'kvv-stadtbahn')).toBeUndefined();
    const length = route.routeLengthM;
    for (const [start, end] of overheadSpans(length, t => t * length >= span.startM && t * length <= span.endM)) {
      expect(end <= span.startM || start >= span.endM).toBe(true);
    }
  });

  it('exports rails on the running tracks, an open slot, covered tracks and the open south ramp', async () => {
    const scene = await readModel();
    const { min, max } = new THREE.Box3().setFromObject(scene.getObjectByName('RunningWay')!);
    expect(min.z).toBeCloseTo(ENBW_CITY_HALL.startM);
    expect(max.z).toBeCloseTo(ENBW_CITY_HALL.endM);
    expect(max.y).toBeCloseTo(0);
    const heads: THREE.Mesh[] = [];
    scene.getObjectByName('RunningWay')!.traverse(object => {
      if (object instanceof THREE.Mesh && plain(object).includes('Polishedrailheads')) heads.push(object);
    });
    const positions = heads[0].geometry.getAttribute('position');
    for (const along of [-90, 0, 78]) {
      let outer = 0;
      for (let i = 0; i < positions.count; i++) {
        if (Math.abs(positions.getZ(i) - along) < 2) outer = Math.max(outer, positions.getX(i));
      }
      expect(Math.abs(outer - (enbwCityTrackX(-1, along) + .7175 + .034))).toBeLessThan(.05);
    }
    const covered = (x: number, z: number) => new THREE.Raycaster(
      new THREE.Vector3(x, 4.6, z), new THREE.Vector3(0, 1, 0), 0, 12
    ).intersectObject(scene).some(hit => /concrete/i.test(hit.object.name));
    expect(covered(0, -25)).toBe(false);
    for (const side of [-5.8, 5.8]) expect(covered(side, -25)).toBe(true);
    for (const side of [-2.1, 2.1]) {
      expect(covered(side, 78)).toBe(true);
      expect(covered(side, -90)).toBe(false);
    }
  });

  it('closes the corners between its square tunnel and the arched bore', async () => {
    const scene = await readModel();
    const beyond = (x: number, y: number) => new THREE.Raycaster(
      new THREE.Vector3(x, y, 77.5), new THREE.Vector3(0, 0, 1), 0, 2
    ).intersectObject(scene).length > 0;
    for (const side of [-1, 1]) {
      expect(beyond(side * 3.9, 4.5)).toBe(true);
      for (const height of [.5, 2, 3.8]) expect(beyond(side * 3.4, height)).toBe(false);
    }
  });

  it('clears the car envelope and keeps the lift at the Heigelinstraße end in both directions', async () => {
    for (const route of stops) {
      const station = route.stations.find(stop => stop.name === 'EnBW City')!;
      const direction = enbwCityDirection(route)!;
      const { routeLengthM } = route;
      const spread = new TrackSpreadProfile(islandSpreadZones(route.stations, 'stadtbahn', 2.1, 'vvs-stadtbahn'));
      const model = await readModel();
      conformEnbwCity(model, {
        curve: new THREE.LineCurve3(new THREE.Vector3(), new THREE.Vector3(0, 0, routeLengthM)),
        route, normalAt: () => new THREE.Vector3(1, 0, 0)
      } as unknown as WorldLayerContext, station.distanceM, direction);
      model.updateMatrixWorld(true);
      const stationMeshes = model.getObjectByName('Station')!;
      for (const lane of [-2.1, 2.1]) {
        for (let along = -100; along <= 76; along += 8) {
          const z = station.distanceM + direction * along;
          const x = spread.laneOffsetAt(z, lane);
          for (const side of [-1.2, 1.2]) {
            const hits = new THREE.Raycaster(
              new THREE.Vector3(x + side, .75, z), new THREE.Vector3(0, 1, 0), 0, 3.2
            ).intersectObject(stationMeshes);
            expect(hits.map(hit => plain(hit.object)), `lane ${lane} at ${along}`).toEqual([]);
          }
        }
      }
      const liftRoof = new THREE.Raycaster(
        new THREE.Vector3(0, 20, station.distanceM + direction * 21.25), new THREE.Vector3(0, -1, 0)
      ).intersectObject(stationMeshes)[0];
      expect(liftRoof.point.y).toBeGreaterThan(11);
    }
  });
});
