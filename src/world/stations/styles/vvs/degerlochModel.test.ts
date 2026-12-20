import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { describe, expect, it } from 'vitest';
import { LiveDegerloch } from '../../../../features/live/LiveDegerloch';
import { makeProjection } from '../../../../features/live/liveProjection';
import type { GtfsRouteFeed } from '../../../../route';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { TrackSpreadProfile } from '../../../trackSpread';
import { disposeStationModel } from '../../StationModelGeometry';
import { islandSpreadZones } from '../../trackLayout';
import { DEGERLOCH_CENTER, DEGERLOCH_HEADING, degerlochHallExtents, degerlochTrack, degerlochTrackX } from './degerlochLayout';
import { conformDegerlochToRoute } from './degerlochModel';

const { routes } = JSON.parse(readFileSync('public/data/routes-stadtbahn.json', 'utf8')) as GtfsRouteFeed;
const stops = routes.filter(route => route.stations.some(stop => stop.name === 'Degerloch'));

describe('Degerloch station', () => {
  it('resolves both tracks for all serving lines and matches the Explore island taper', () => {
    expect(new Set(stops.map(route => route.line))).toEqual(new Set(['U5', 'U6', 'U8', 'U12']));
    for (const route of stops) {
      const index = route.stations.findIndex(stop => stop.name === 'Degerloch');
      const station = route.stations[index];
      const track = route.stations[index + 1]?.name === 'Degerloch Albstraße' ? 1 : 2;
      expect(degerlochTrack(route)).toBe(track);
      expect(degerlochTrack({ line: route.line, stations: [station] })).toBe(track);
      expect(degerlochTrack({ line: '10', stations: [station] })).toBeUndefined();
      expect(degerlochHallExtents(route, 'Degerloch', 'vvs-stadtbahn')).toEqual({ startM: -102, endM: 102 });
      const direction = track === 1 ? 1 : -1;
      const spread = new TrackSpreadProfile(islandSpreadZones(route.stations, 'stadtbahn', 2.1, 'vvs-stadtbahn'));
      for (const along of [-97, -79, 0, 60, 74, 97]) {
        expect(degerlochTrackX(track, along) * direction)
          .toBeCloseTo(spread.laneOffsetAt(station.distanceM + along * direction, -2.1));
      }
    }
  });

  it('moves Live trains to the modeled island rails and preserves the distant approach', () => {
    const station = new LiveDegerloch(makeProjection(DEGERLOCH_CENTER), () => 270);
    const forward = new THREE.Vector3(Math.sin(DEGERLOCH_HEADING), 0, Math.cos(DEGERLOCH_HEADING));
    const lateral = new THREE.Vector3(forward.z, 0, -forward.x);
    for (const route of stops) {
      const track = degerlochTrack(route)!;
      const alongs = [-96, -77, 0, 76, 97, 180];
      const points = alongs.map(along => forward.clone().multiplyScalar(along));
      station.conform(points, route);
      for (const [i, along] of alongs.entries()) {
        expect(points[i].dot(lateral)).toBeCloseTo(along === 180 ? 0 : degerlochTrackX(track, along));
      }
    }
    station.dispose();
  });

  it('loads the exported corridor and defers the active rails to Explore', async () => {
    const bytes = Uint8Array.from(gunzipSync(readFileSync('public/data/stations/degerloch-stadtbahn.glb.gz')));
    const { scene } = await new GLTFLoader().parseAsync(bytes.buffer, '');
    const runningWay = scene.getObjectByName('RunningWay')!;
    const bounds = new THREE.Box3().setFromObject(runningWay);
    expect(bounds.min.z).toBeCloseTo(-99);
    expect(bounds.max.z).toBeCloseTo(99);
    expect(bounds.max.y).toBeCloseTo(0);
    const ctx = {
      curve: new THREE.CatmullRomCurve3([new THREE.Vector3(0, 0, -130), new THREE.Vector3(), new THREE.Vector3(0, 0, 130)]),
      route: { routeLengthM: 260 }, normalAt: () => new THREE.Vector3(1, 0, 0)
    } as unknown as WorldLayerContext;
    try {
      conformDegerlochToRoute(scene, ctx, {
        station: { name: 'Degerloch', distanceM: 130 },
        center: new THREE.Vector3(), tangent: new THREE.Vector3(0, 0, 1),
        index: 0, t: 0.5, yaw: 0, underground: true
      }, 2);
      expect(runningWay.visible).toBe(false);
      expect(scene.getObjectByName('Station')?.children.length).toBeGreaterThan(20);
    } finally { disposeStationModel(scene); }
  });
});
