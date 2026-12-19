import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { describe, expect, it } from 'vitest';
import { LiveKillesberg } from '../../../../features/live/LiveKillesberg';
import { makeProjection } from '../../../../features/live/liveProjection';
import type { GtfsRouteFeed } from '../../../../route';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { TrackSpreadProfile } from '../../../trackSpread';
import { disposeStationModel } from '../../StationModelGeometry';
import { islandSpreadZones } from '../../trackLayout';
import {
  KILLESBERG_CENTER, KILLESBERG_HEADING, killesbergDirection, killesbergHallExtents, killesbergTrackX
} from './killesbergLayout';
import { conformKillesbergToRoute } from './killesbergModel';

const { routes } = JSON.parse(readFileSync('public/data/routes-stadtbahn.json', 'utf8')) as GtfsRouteFeed;
const stops = routes.filter(route => route.stations.some(stop => stop.name === 'Killesberg'));

describe('Killesberg station', () => {
  it('resolves both U5 directions and matches the authored taper to the Explore island profile', () => {
    expect(new Set(stops.map(killesbergDirection))).toEqual(new Set([1, -1]));
    for (const route of stops) {
      const direction = route.stations[0].name === 'Killesberg' ? 1 : -1;
      expect(killesbergDirection(route)).toBe(direction);
      const station = route.stations.find(stop => stop.name === 'Killesberg')!;
      const spread = new TrackSpreadProfile(islandSpreadZones(route.stations, 'stadtbahn', 2.1, 'vvs-stadtbahn'));
      for (const along of [0, 60, 64, 75, 94, 103]) {
        expect(killesbergTrackX(direction, along) * direction)
          .toBeCloseTo(spread.laneOffsetAt(station.distanceM + along * direction, -2.1));
      }
      expect(killesbergHallExtents(route, 'Killesberg', 'vvs-stadtbahn')).toEqual(direction === 1
        ? { startM: -69, endM: 104 } : { startM: -104, endM: 69 });
    }
  });

  it('spreads Live trains to the island rails and narrows them at the tunnel mouth', () => {
    const station = new LiveKillesberg(makeProjection(KILLESBERG_CENTER), () => 0);
    const forward = new THREE.Vector3(Math.sin(KILLESBERG_HEADING), 0, Math.cos(KILLESBERG_HEADING));
    const lateral = new THREE.Vector3(forward.z, 0, -forward.x);
    for (const route of stops) {
      const direction = killesbergDirection(route)!;
      const points = [0, 76, 97, 185].map(along => forward.clone().multiplyScalar(along));
      station.conform(points, route);
      for (const [i, along] of [0, 76, 97].entries()) {
        expect(points[i].dot(lateral)).toBeCloseTo(killesbergTrackX(direction, along));
      }
      expect(points[3].dot(lateral)).toBeCloseTo(0);
    }
    station.dispose();
  });

  it('keeps the authored buffer track past the Explore endpoint', async () => {
    const bytes = Uint8Array.from(gunzipSync(readFileSync('public/data/stations/killesberg-stadtbahn.glb.gz')));
    const { scene } = await new GLTFLoader().parseAsync(bytes.buffer, '');
    const curve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(), new THREE.Vector3(0, 0, 120), new THREE.Vector3(0, 0, 240)
    ]);
    const ctx = {
      curve, route: { routeLengthM: 240 }, normalAt: () => new THREE.Vector3(1, 0, 0)
    } as unknown as WorldLayerContext;
    try {
      conformKillesbergToRoute(scene, ctx, {
        station: { name: 'Killesberg', distanceM: 0 },
        center: new THREE.Vector3(), tangent: new THREE.Vector3(0, 0, 1),
        index: 0, t: 0, yaw: 0, underground: true
      }, 1);
      expect(scene.getObjectByName('ApproachRunningWay')?.visible).toBe(false);
      const terminal = scene.getObjectByName('TerminalRunningWay')!;
      expect(terminal.visible).toBe(true);
      expect(new THREE.Box3().setFromObject(terminal).min.z).toBeLessThan(-64);
    } finally { disposeStationModel(scene); }
  });
});
