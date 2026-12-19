import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { describe, expect, it, vi } from 'vitest';
import { LiveSchlossplatz } from '../../../../features/live/LiveSchlossplatz';
import { LiveStationModel } from '../../../../features/live/LiveStationModel';
import { makeProjection } from '../../../../features/live/liveProjection';
import type { GtfsRouteFeed } from '../../../../route';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { disposeStationModel } from '../../StationModelGeometry';
import { conformSchlossplatzToRoute } from './schlossplatzModel';
import {
  SCHLOSSPLATZ_CENTER, SCHLOSSPLATZ_CURVE, SCHLOSSPLATZ_HEADING, SCHLOSSPLATZ_TRACK_X,
  schlossplatzHallExtents, schlossplatzTrack
} from './schlossplatzLayout';

const { routes } = JSON.parse(readFileSync('public/data/routes-stadtbahn.json', 'utf8')) as GtfsRouteFeed;
const stops = routes.filter(route => route.stations.some(stop => stop.name === 'Schlossplatz'));

describe('Schlossplatz station model', () => {
  it('uses the correct track and preserves the low-platform end in both directions', () => {
    const groups = new Map<string, Set<1 | 2 | undefined>>();
    for (const route of stops) {
      const track = schlossplatzTrack(route);
      const group = groups.get(route.line) ?? new Set();
      group.add(track);
      groups.set(route.line, group);
      expect(schlossplatzHallExtents(route, 'Schlossplatz', 'vvs-stadtbahn')).toEqual(
        track === 1 ? { startM: -42, endM: 82 } : { startM: -82, endM: 42 });
    }
    expect([...groups.keys()].sort()).toEqual(['U12', 'U15', 'U5', 'U6', 'U7']);
    for (const group of groups.values()) expect(group).toEqual(new Set([1, 2]));
    expect(schlossplatzTrack({ line: '42', stations: [{ name: 'Schlossplatz', distanceM: 0 }] })).toBeUndefined();
  });

  it('aligns the view of a Live run with the matching curved rail and leaves the distant path intact', () => {
    const projection = makeProjection(SCHLOSSPLATZ_CENTER);
    const station = new LiveSchlossplatz(projection, () => 0);
    const forward = new THREE.Vector3(Math.sin(SCHLOSSPLATZ_HEADING), 0, Math.cos(SCHLOSSPLATZ_HEADING));
    const lateral = new THREE.Vector3(forward.z, 0, -forward.x);
    for (const route of stops) {
      const far = forward.clone().multiplyScalar(180);
      const pts = station.conform([forward.clone().multiplyScalar(25), far.clone()], route);
      const track = schlossplatzTrack(route)!;
      expect(pts[0].dot(lateral)).toBeCloseTo(SCHLOSSPLATZ_TRACK_X[track] + SCHLOSSPLATZ_CURVE * 25 ** 2);
      expect(pts[0].dot(forward)).toBeCloseTo(25);
      expect(pts[1].equals(far)).toBe(true);
    }
  });

  it('keeps the existing tunnel until the asset loads and clips both asymmetric ends afterward', async () => {
    const station = new LiveStationModel(makeProjection(SCHLOSSPLATZ_CENTER), () => 0, {
      center: SCHLOSSPLATZ_CENTER, heading: 0, railTopM: 0.177,
      hall: { startM: -42, endM: 82 }, rails: { startM: -45, endM: 83 },
      trackX: () => 0, load: async () => new THREE.Group()
    });
    try {
      const points = [new THREE.Vector3(0, 0, -150), new THREE.Vector3(0, 0, 150)];
      expect(station.cut(points, stops[0], 'bore')).toEqual([points]);
      station.update(new THREE.Vector3(), true, 1);
      await vi.waitFor(() => expect(station.ready).toBe(true));
      const zRanges = (layer: 'bore' | 'rails') => station.cut(points, stops[0], layer)
        .map(span => span.map(vertex => Math.round(vertex.z)));
      expect(zRanges('bore')).toEqual([[-150, -40], [80, 150]]);
      expect(zRanges('rails')).toEqual([[-150, -45], [83, 150]]);
    } finally { station.dispose(); }
  });

  it('loads the historic details and uses the existing Explore standard rails plus a meter rail', async () => {
    const bytes = Uint8Array.from(gunzipSync(readFileSync('public/data/stations/schlossplatz-stadtbahn.glb.gz')));
    const { scene } = await new GLTFLoader().parseAsync(bytes.buffer, '');
    const runningWay = new THREE.Box3().setFromObject(scene.getObjectByName('RunningWay')!);
    expect(runningWay.min.z).toBeCloseTo(-45, 1);
    expect(runningWay.max.z).toBeCloseTo(83, 1);
    const curve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(0, 0, -170), new THREE.Vector3(), new THREE.Vector3(0, 0, 170)
    ]);
    const ctx = {
      curve, route: { routeLengthM: 340 }, activeLaneOffsetM: -2.1, oppositeLaneOffsetM: 2.1,
      normalAt: () => new THREE.Vector3(1, 0, 0)
    } as unknown as WorldLayerContext;
    try {
      conformSchlossplatzToRoute(scene, ctx, {
        station: { name: 'Schlossplatz', distanceM: 170 },
        center: new THREE.Vector3(), tangent: new THREE.Vector3(0, 0, 1),
        index: 0, t: 0.5, yaw: 0, underground: true
      }, 2);
      expect(scene.getObjectByName('RunningWay')?.visible).toBe(false);
      expect(scene.getObjectByName('ExploreMeterRails')?.visible).toBe(true);
      const historic = scene.getObjectByName('HistoricPlatforms')!;
      expect(historic.children.length).toBeGreaterThan(3);
      const bounds = new THREE.Box3().setFromObject(historic);
      expect(bounds.max.z).toBeLessThan(-33);
      expect(bounds.min.z).toBeLessThan(-77);
    } finally { disposeStationModel(scene); }
  });
});
