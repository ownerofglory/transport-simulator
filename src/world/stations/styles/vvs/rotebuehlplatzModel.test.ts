import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { describe, expect, it } from 'vitest';
import { LiveRotebuehlplatz } from '../../../../features/live/LiveRotebuehlplatz';
import { makeProjection } from '../../../../features/live/liveProjection';
import type { GtfsRouteFeed } from '../../../../route';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { disposeStationModel } from '../../StationModelGeometry';
import {
  ROTEBUEHLPLATZ_CENTER, ROTEBUEHLPLATZ_HEADING, rotebuehlplatzLateralAt, rotebuehlplatzTrack, rotebuehlplatzTrackX
} from './rotebuehlplatzLayout';
import { conformRotebuehlplatzToRoute } from './rotebuehlplatzModel';

const { routes } = JSON.parse(readFileSync('public/data/routes-stadtbahn.json', 'utf8')) as GtfsRouteFeed;
const stops = routes.filter(route => route.stations.some(stop => stop.name === 'Rotebühlplatz'));

describe('Rotebühlplatz station model', () => {
  it('resolves both platforms, including the U1 branch and the U11 event service', () => {
    expect(new Set(stops.map(route => route.line))).toEqual(new Set(['U1', 'U2', 'U4', 'U11']));
    for (const route of stops) {
      const index = route.stations.findIndex(stop => stop.name === 'Rotebühlplatz');
      const track = route.stations[index + 1]?.name.startsWith('Berliner Platz') ? 1 : 2;
      expect(rotebuehlplatzTrack(route)).toBe(track);
      expect(rotebuehlplatzTrack({ line: route.line, stations: [route.stations[index]] })).toBe(track);
    }
    expect(rotebuehlplatzTrack({ line: '43', stations: stops[0].stations })).toBeUndefined();
  });

  it('fits a matched Live run to its curved track and leaves distant geometry intact', () => {
    const station = new LiveRotebuehlplatz(makeProjection(ROTEBUEHLPLATZ_CENTER), () => 270);
    const forward = new THREE.Vector3(Math.sin(ROTEBUEHLPLATZ_HEADING), 0, Math.cos(ROTEBUEHLPLATZ_HEADING));
    const lateral = new THREE.Vector3(forward.z, 0, -forward.x);
    for (const route of stops) {
      const far = forward.clone().multiplyScalar(180);
      const points = [forward.clone().multiplyScalar(42), far.clone()];
      station.conform(points, route);
      expect(points[0].dot(lateral)).toBeCloseTo(rotebuehlplatzTrackX(rotebuehlplatzTrack(route)!) + rotebuehlplatzLateralAt(42));
      expect(points[1].equals(far)).toBe(true);
    }
    station.dispose();
  });

  it('exports the hall and continuous rail bounds and reuses the Explore rails', async () => {
    const bytes = Uint8Array.from(gunzipSync(readFileSync('public/data/stations/rotebuehlplatz-stadtbahn.glb.gz')));
    const { scene } = await new GLTFLoader().parseAsync(bytes.buffer, '');
    const authoredTracks = scene.getObjectByName('RunningWay')!;
    const bounds = new THREE.Box3().setFromObject(authoredTracks);
    expect(bounds.min.z).toBeCloseTo(-69);
    expect(bounds.max.z).toBeCloseTo(69);
    expect(bounds.max.y).toBeCloseTo(0);
    const curve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(0, 0, -150), new THREE.Vector3(), new THREE.Vector3(0, 0, 150)
    ]);
    const ctx = {
      curve, route: { routeLengthM: 300 }, activeLaneOffsetM: -2.1, oppositeLaneOffsetM: 2.1,
      normalAt: () => new THREE.Vector3(1, 0, 0)
    } as unknown as WorldLayerContext;
    try {
      conformRotebuehlplatzToRoute(scene, ctx, {
        station: { name: 'Rotebühlplatz', distanceM: 150 },
        center: new THREE.Vector3(), tangent: new THREE.Vector3(0, 0, 1),
        index: 0, t: 0.5, yaw: 0, underground: true
      }, 1);
      expect(authoredTracks.visible).toBe(false);
      expect(scene.getObjectByName('Station')?.children.length).toBeGreaterThan(15);
    } finally {
      disposeStationModel(scene);
    }
  });
});
