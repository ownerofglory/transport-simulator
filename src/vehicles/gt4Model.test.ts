import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import * as THREE from 'three';
import { expect, it, vi } from 'vitest';
import { stuttgartCity } from '../cities/stuttgart';
import { resolveLiveVehicleDefinition } from '../features/live/liveVehicleDefinition';
import { LiveFollowVehicle } from '../features/live/LiveFollowVehicle';
import type { DemoRoute, RouteFeedManifest } from '../route';
import { gt4Asset } from './gt4Model';
import { readSeatAnchors } from './interiorSeating';
import { resolveRouteVehicleDefinition } from './VehicleDefinition';
import { vehicleVisualFactory } from './VehicleVisualFactory';

const manifest = JSON.parse(readFileSync('public/data/route-manifest.json', 'utf8')) as RouteFeedManifest;
const descriptor = manifest.modes.find(mode => mode.mode === 'oldtimer')!;
const { routes } = JSON.parse(readFileSync('public' + descriptor.file, 'utf8')) as { routes: DemoRoute[] };

it('publishes the line 21 loop and both directions of line 23 with ordered stops', () => {
  expect(descriptor.lines).toEqual(['21', '23']);
  expect(routes.map(route => route.line)).toEqual(['21', '23', '23']);
  for (const route of routes) {
    expect(route.transportMode).toBe('oldtimer');
    expect(route.stations[0].distanceM).toBe(0);
    expect(route.stations.at(-1)?.distanceM).toBeCloseTo(route.routeLengthM, 1);
    expect(route.stations.every((stop, i) => i === 0 || route.stations[i - 1].distanceM < stop.distanceM)).toBe(true);
  }
  expect(routes[0].stations[0].name).toBe(routes[0].stations.at(-1)?.name);
});

it('installs the articulated GT4 for both Explore and Live Follow, including bus-coded heritage runs', async () => {
  const route = routes[1];
  const mode = stuttgartCity.transportModes.find(entry => entry.id === 'oldtimer')!;
  const definition = resolveRouteVehicleDefinition(route, stuttgartCity, mode);
  const liveDefinition = resolveLiveVehicleDefinition({
    routeId: route.routeId, line: route.line, direction: route.destination, mode: 'bus'
  }, stuttgartCity);
  expect(liveDefinition).toEqual(definition);
  expect(resolveLiveVehicleDefinition({ routeId: 'other', line: route.line, mode: 'bus' }, stuttgartCity)
    .vehicleKind).toBe('bus');

  const bytes = Uint8Array.from(gunzipSync(readFileSync('public' + gt4Asset.path)));
  vi.stubGlobal('WebGL2RenderingContext', class {});
  vi.stubGlobal('fetch', vi.fn(async () => new Response(bytes, { headers: { 'content-encoding': 'gzip' } })));
  const explore = vehicleVisualFactory.create(definition, { route, city: stuttgartCity, modeDefinition: mode });
  const live = new LiveFollowVehicle(new THREE.Scene(), liveDefinition);
  try {
    await vi.waitFor(() => {
      expect(explore.root.getObjectByName('GT4 rollsign')).toBeDefined();
      expect(live.root.getObjectByName('GT4 rollsign')).toBeDefined();
    });
    for (const visual of [explore, live]) {
      expect(visual.cars.map(car => car.userData.centerOffsetM)).toEqual([-5, 5]);
      expect(readSeatAnchors(visual.cars[1]).length).toBeGreaterThan(10);
      expect(visual.cars[1].userData.cabCameraLocal).toHaveLength(3);
      expect(visual.cars[1].userData.passengerCameraLocal).toHaveLength(3);
    }
    const doors: THREE.Object3D[] = [];
    live.root.traverse(object => { if (Number.isFinite(object.userData.swingRadians)) doors.push(object); });
    expect(doors).toHaveLength(8);
    const frame = {
      x: 0, z: 0, bearing: 0, centerY: 3, offsetPose: (offset: number) => ({ x: 0, z: offset, bearing: 0 }),
      mode: 'passenger' as const, nextStop: route.destination, doorsOpen: true, daylightFactor: .1, dt: .1
    };
    for (let i = 0; i < 20; i++) live.update(frame);
    expect(doors.every(door => Math.abs(door.rotation.y) > 1.3)).toBe(true);
    for (let i = 0; i < 20; i++) live.update({ ...frame, doorsOpen: false });
    expect(doors.every(door => Math.abs(door.rotation.y) < .001)).toBe(true);
  } finally {
    explore.dispose();
    live.dispose();
    vi.unstubAllGlobals();
  }
});
