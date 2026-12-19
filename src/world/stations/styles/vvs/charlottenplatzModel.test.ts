import { readFileSync } from 'node:fs';
import * as THREE from 'three';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { LiveCharlottenplatz } from '../../../../features/live/LiveCharlottenplatz';
import { makeProjection } from '../../../../features/live/liveProjection';
import { createRouteCurve, type GtfsRouteFeed } from '../../../../route';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { disposeStationModel } from '../../StationModelGeometry';
import {
  CHARLOTTENPLATZ_LEVELS, charlottenplatzHallExtents, charlottenplatzTrack, charlottenplatzTrackX,
  type CharlottenplatzTrack
} from './charlottenplatzLayout';
import { conformCharlottenplatzToRoute, loadCharlottenplatzModel } from './charlottenplatzModel';
import { charlottenplatzProfile } from './charlottenplatzProfile';

const { routes } = JSON.parse(readFileSync('public/data/routes-stadtbahn.json', 'utf8')) as GtfsRouteFeed;
const stops = routes.filter(route => route.stations.some(stop => stop.name === 'Charlottenplatz'));
const routeFor = (track: CharlottenplatzTrack) => stops.find(route => charlottenplatzTrack(route) === track)!;

afterEach(() => vi.unstubAllGlobals());

describe('Charlottenplatz station model', () => {
  it('resolves both directions of the two corridors from the actual route feed', () => {
    const seen = new Map<string, Set<CharlottenplatzTrack>>();
    for (const route of stops) {
      const track = charlottenplatzTrack(route)!;
      const i = route.stations.findIndex(stop => stop.name === 'Charlottenplatz');
      const next = route.stations[i + 1]?.name;
      const expected = new Map([['Staatsgalerie', 1], ['Rathaus', 2], ['Olgaeck', 3], ['Schlossplatz', 4]]);
      expect(track).toBe(expected.get(next!));
      const legs = seen.get(route.line) ?? new Set();
      legs.add(track);
      seen.set(route.line, legs);
      expect(charlottenplatzTrack({ line: route.line, stations: [route.stations[i]] })).toBe(track);
    }
    for (const line of ['U5', 'U6', 'U7', 'U12', 'U15']) expect(seen.get(line)).toEqual(new Set([3, 4]));
    for (const line of ['U2', 'U4', 'U14']) expect(seen.get(line)).toEqual(new Set([1, 2]));
    expect(charlottenplatzTrack({ line: '42', stations: routeFor(3).stations })).toBeUndefined();
    expect(charlottenplatzHallExtents(routeFor(3), 'Charlottenplatz', 'vvs-stadtbahn')).toEqual({ startM: -42, endM: 70.5 });
    expect(charlottenplatzHallExtents(routeFor(4), 'Charlottenplatz', 'vvs-stadtbahn')).toEqual({ startM: -70.5, endM: 42 });
  });

  it('lowers only the Explore approaches to Gleise 1 and 2', () => {
    for (const track of [1, 2, 3, 4] as const) {
      const route = routeFor(track);
      const base = createRouteCurve(route);
      const curve = charlottenplatzProfile(route, base);
      const t = route.stations.find(stop => stop.name === 'Charlottenplatz')!.distanceM / route.routeLengthM;
      const before = base.getPointAt(t);
      const after = curve.getPointAt(t);
      expect(after.y - before.y).toBeCloseTo(track <= 2 ? -9.45 : 0);
      expect(after.x).toBeCloseTo(before.x);
      expect(after.z).toBeCloseTo(before.z);
      expect(curve.getPointAt(t + 245 / route.routeLengthM)).toEqual(base.getPointAt(t + 245 / route.routeLengthM));
      expect(curve.getTangentAt(t).length()).toBeCloseTo(1);
    }
  });

  it('keeps Live motion, rail alignment and height on the selected level', () => {
    const projection = makeProjection(CHARLOTTENPLATZ_LEVELS.upper.center);
    for (const level of ['upper', 'lower'] as const) {
      const settings = CHARLOTTENPLATZ_LEVELS[level];
      const origin = projection.project(settings.center.lat, settings.center.lon);
      const station = new LiveCharlottenplatz(projection, () => 270, level);
      station.update(origin, false, 1);
      expect(station.root.position.y).toBeCloseTo(270 - 4.7 - settings.depthOffsetM);
      const lateral = new THREE.Vector3(Math.cos(settings.heading), 0, -Math.sin(settings.heading));
      const tracks = level === 'upper' ? [3, 4] as const : [1, 2] as const;
      for (const track of tracks) {
        const route = routeFor(track);
        const [point] = station.conform([origin.clone()], route);
        expect(point.clone().sub(origin).dot(lateral)).toBeCloseTo(charlottenplatzTrackX(track));
        expect(station.referenceGroundAt(point.x, point.z, route)).toBeCloseTo(270 - settings.depthOffsetM);
      }
      expect(station.handles(routeFor(level === 'upper' ? 1 : 3))).toBe(false);
      const approach = origin.clone().addScaledVector(new THREE.Vector3(-lateral.z, 0, lateral.x), 145);
      const approachHeight = station.referenceGroundAt(approach.x, approach.z, routeFor(tracks[0]));
      if (level === 'lower') {
        expect(approachHeight).toBeGreaterThan(270 - settings.depthOffsetM);
        expect(approachHeight).toBeLessThan(270);
      } else {
        expect(approachHeight).toBe(270);
      }
      station.dispose();
    }
  });

  it('loads one connected asset and uses Explore rails on the active level', async () => {
    const asset = Uint8Array.from(readFileSync('public/data/stations/charlottenplatz-stadtbahn.glb.gz'));
    vi.stubGlobal('fetch', vi.fn(async () => new Response(asset)));
    for (const [level, track, active, inactive] of [
      ['upper', 3, 'UpperRunningWay', 'LowerRunningWay'],
      ['lower', 2, 'LowerRunningWay', 'UpperRunningWay']
    ] as const) {
      const model = await loadCharlottenplatzModel(level);
      try {
        const bounds = new THREE.Box3().setFromObject(model.getObjectByName(active)!);
        expect(bounds.min.y).toBeCloseTo(-.66, 1);
        expect(bounds.max.y).toBeCloseTo(0, 1);
        expect(bounds.min.z).toBeCloseTo(-45, 1);
        expect(bounds.max.z).toBeCloseTo(level === 'upper' ? 75 : 45, 1);

        const curve = new THREE.CatmullRomCurve3([
          new THREE.Vector3(0, 0, -170), new THREE.Vector3(), new THREE.Vector3(0, 0, 170)
        ]);
        const context = {
          curve, route: { routeLengthM: 340 }, activeLaneOffsetM: -2.1, oppositeLaneOffsetM: 2.1,
          railGaugeM: 2.1, normalAt: () => new THREE.Vector3(1, 0, 0)
        } as unknown as WorldLayerContext;
        conformCharlottenplatzToRoute(model, context, {
          station: { name: 'Charlottenplatz', distanceM: 170 },
          center: new THREE.Vector3(), tangent: new THREE.Vector3(0, 0, 1),
          index: 0, t: 0.5, yaw: 0, underground: true
        }, track);
        expect(model.getObjectByName(active)?.visible).toBe(false);
        expect(model.getObjectByName(inactive)?.visible).toBe(true);
        expect(model.getObjectByName('MeterRail3')?.visible).toBe(true);
      } finally {
        disposeStationModel(model);
      }
    }
  });
});
