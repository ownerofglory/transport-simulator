import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { describe, expect, it } from 'vitest';
import { LiveStationModel } from '../../../../features/live/LiveStationModel';
import { makeProjection } from '../../../../features/live/liveProjection';
import type { GtfsRouteFeed } from '../../../../route';
import { TrackSpreadProfile } from '../../../trackSpread';
import { disposeStationModel } from '../../StationModelGeometry';
import { islandSpreadZones } from '../../trackLayout';
import { WALDAU_CENTER, WALDAU_HALL, WALDAU_HEADING, WALDAU_PORTAL_M, waldauDirection, waldauTrackX } from './waldauLayout';
import { vvsStationHallExtents } from './vvsStationHallExtents';

const { routes } = JSON.parse(readFileSync('public/data/routes-stadtbahn.json', 'utf8')) as GtfsRouteFeed;
const stops = routes.filter(route => route.stations.some(stop => stop.name === 'Waldau'));

describe('Waldau cutting', () => {
  it('uses the same physical track centers in Explore and Live Follow for both directions', () => {
    expect(stops).toHaveLength(4);
    for (const route of stops) {
      const index = route.stations.findIndex(stop => stop.name === 'Waldau');
      const station = route.stations[index];
      const direction = route.stations[index + 1].name.startsWith('Ruhbank') ? 1 : -1;
      expect(waldauDirection(route)).toBe(direction);
      expect(waldauDirection({ line: route.line, stations: [station] })).toBe(direction);
      expect(vvsStationHallExtents(route, 'Waldau', 'kvv-stadtbahn')).toBeUndefined();
      expect(vvsStationHallExtents(route, 'Waldau', 'vvs-stadtbahn')).toEqual(WALDAU_HALL);
      const spread = new TrackSpreadProfile(islandSpreadZones(route.stations, 'stadtbahn', 2.1, 'vvs-stadtbahn'));
      for (const along of [-80, -59, -44, 0, 44, 59, 80]) {
        expect(waldauTrackX(direction, along) * direction)
          .toBeCloseTo(spread.laneOffsetAt(station.distanceM + direction * along, -2.1));
      }
    }
  });

  it('admits daylight in Live Follow only once the station loads and only between the portals', async () => {
    const route = stops[0];
    const model = new LiveStationModel(makeProjection(WALDAU_CENTER), () => 270, {
      center: WALDAU_CENTER,
      heading: WALDAU_HEADING,
      railTopM: 0,
      hall: WALDAU_HALL,
      trackX: () => -5.3,
      daylightHalfLengthM: WALDAU_PORTAL_M,
      load: async () => new THREE.Group()
    });
    try {
      expect(model.admitsDaylight(0, 0, route)).toBe(false);
      model.update(new THREE.Vector3(), true, 0);
      await Promise.resolve();
      expect(model.admitsDaylight(0, 0, route)).toBe(true);
      for (const distance of [-45, 45]) {
        expect(model.admitsDaylight(distance * Math.sin(WALDAU_HEADING), distance * Math.cos(WALDAU_HEADING), route))
          .toBe(false);
      }
    } finally { model.dispose(); }
  });

  it('exports the open southern track, the northern slab and both enclosed approaches', async () => {
    const bytes = Uint8Array.from(gunzipSync(readFileSync('public/data/stations/waldau-stadtbahn.glb.gz')));
    const { scene } = await new GLTFLoader().parseAsync(bytes.buffer, '');
    try {
      scene.updateMatrixWorld(true);
      const rails = scene.getObjectByName('RunningWay')!;
      const { min, max } = new THREE.Box3().setFromObject(rails);
      expect(min.z).toBeCloseTo(WALDAU_HALL.startM);
      expect(max.z).toBeCloseTo(WALDAU_HALL.endM);
      expect(max.y).toBeCloseTo(0);
      const roofAbove = (x: number, z: number) => new THREE.Raycaster(
        new THREE.Vector3(x, 2.4, z), new THREE.Vector3(0, 1, 0), 0, 12
      ).intersectObject(scene).map(hit => hit.distance);
      expect(roofAbove(5.3, 35).some(distance => distance < 3)).toBe(true);
      expect(roofAbove(-5.3, 35)).toHaveLength(0);
      expect(roofAbove(-5.3, 0).some(distance => distance > 3)).toBe(true);
      expect(roofAbove(-3.9, -57).some(distance => distance < 3)).toBe(true);
      expect(roofAbove(-3.9, 57).some(distance => distance < 3)).toBe(true);
    } finally { disposeStationModel(scene); }
  });
});
