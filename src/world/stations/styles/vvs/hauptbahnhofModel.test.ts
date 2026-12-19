import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { describe, expect, it } from 'vitest';
import type { GtfsRouteFeed } from '../../../../route';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { LiveHauptbahnhof } from '../../../../features/live/LiveHauptbahnhof';
import { makeProjection } from '../../../../features/live/liveProjection';
import {
  HAUPTBAHNHOF_CENTER, HAUPTBAHNHOF_HEADING, hauptbahnhofTrack, hauptbahnhofTrackX,
  isHauptbahnhofStadtbahn, type HauptbahnhofTrack
} from './hauptbahnhofLayout';
import { conformHauptbahnhofToRoute, disposeHauptbahnhofModel } from './hauptbahnhofModel';

const { routes } = JSON.parse(readFileSync('public/data/routes-stadtbahn.json', 'utf8')) as GtfsRouteFeed;
const stops = routes.filter(route => route.stations.some(stop => isHauptbahnhofStadtbahn(stop.name)));

describe('Hauptbahnhof Stadtbahn platform assignments', () => {
  it('resolves both directions of every through line in the Stuttgart feed', () => {
    const groups = new Map<string, Set<HauptbahnhofTrack | undefined>>();
    for (const route of stops) {
      const tracks = groups.get(route.line) ?? new Set();
      tracks.add(hauptbahnhofTrack(route));
      groups.set(route.line, tracks);
    }
    for (const line of ['U1', 'U9']) expect(groups.get(line)).toEqual(new Set([1, 2]));
    for (const line of ['U5', 'U6', 'U7', 'U12', 'U15']) expect(groups.get(line)).toEqual(new Set([3, 4]));
    expect(groups.get('U11')).toEqual(new Set([1]));
    expect(hauptbahnhofTrack({ line: 'S1', stations: [{ name: 'Stuttgart Hauptbahnhof (tief)', distanceM: 0 }] }))
      .toBeUndefined();
  });

  it('moves Live presentation onto the assigned track inside the hall, with the original geometry outside', () => {
    const projection = makeProjection(HAUPTBAHNHOF_CENTER);
    const alignment = new LiveHauptbahnhof(projection, () => 0);
    const axis = new THREE.Vector3(Math.sin(HAUPTBAHNHOF_HEADING), 0, Math.cos(HAUPTBAHNHOF_HEADING));
    const lateral = new THREE.Vector3(axis.z, 0, -axis.x);
    for (const route of stops) {
      const original = axis.clone().multiplyScalar(125);
      const points = alignment.conform([axis.clone().multiplyScalar(23), original.clone()], route);
      expect(points[0].dot(lateral)).toBeCloseTo(hauptbahnhofTrackX(hauptbahnhofTrack(route)!));
      expect(points[0].dot(axis)).toBeCloseTo(23);
      expect(points[1].equals(original)).toBe(true);
    }
  });

  it('loads the authored rails and keeps their unused pair visible on either Explore direction', async () => {
    const bytes = Uint8Array.from(gunzipSync(readFileSync('public/data/stations/hauptbahnhof-stadtbahn.glb.gz')));
    const { scene } = await new GLTFLoader().parseAsync(bytes.buffer, '');
    const curve = new THREE.CatmullRomCurve3([
      new THREE.Vector3(0, 0, -170), new THREE.Vector3(), new THREE.Vector3(0, 0, 170)
    ]);
    const ctx = {
      curve, guidewayKind: 'stadtbahn', stationStyleId: 'vvs-stadtbahn',
      route: { routeLengthM: 340 }, activeLaneOffsetM: -2.1, oppositeLaneOffsetM: 2.1,
      normalAt: () => new THREE.Vector3(1, 0, 0)
    } as unknown as WorldLayerContext;
    const placement = {
      station: { name: 'Hauptbf (A.-Klett-Pl.)', distanceM: 170 },
      center: new THREE.Vector3(), tangent: new THREE.Vector3(0, 0, 1),
      index: 0, t: 0.5, yaw: 0, underground: true
    };
    try {
      conformHauptbahnhofToRoute(scene, ctx, placement, 4);
      expect(scene.getObjectByName('Track1')?.visible).toBe(true);
      expect(scene.getObjectByName('Track2')?.visible).toBe(true);
      expect(scene.getObjectByName('Track3')?.visible).toBe(false);
      expect(scene.getObjectByName('Track4')?.visible).toBe(false);
      const railHeads = scene.getObjectByName('Track4')!.children.find(child => child.name.includes('Polished'));
      expect(railHeads).toBeDefined();
      const selected = new THREE.Box3().setFromObject(railHeads!);
      expect((selected.min.x + selected.max.x) / 2).toBeCloseTo(-2.1, 2);
    } finally {
      disposeHauptbahnhofModel(scene);
    }
  });
});
