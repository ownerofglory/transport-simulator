import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import * as THREE from 'three';
import { describe, expect, it, vi } from 'vitest';
import { stuttgartCity } from '../cities/stuttgart';
import { LiveFollowVehicle } from '../features/live/LiveFollowVehicle';
import { resolveLiveVehicleDefinition } from '../features/live/liveVehicleDefinition';
import { demoRoute } from '../route';
import { resolveRouteVehicleDefinition } from './VehicleDefinition';
import { vehicleVisualFactory } from './VehicleVisualFactory';
import { readSeatAnchors } from './interiorSeating';
import { seilbahnAsset, zackeAsset } from './stuttgartMountainModels';

describe.each([
  { mode: 'zacke', line: '10', routeId: 'de:vvs:21010_:', destination: 'Degerloch',
    asset: zackeAsset, body: 'railcar', leaves: 8 },
  { mode: 'seilbahn', line: '20', routeId: 'de:vvs:21020_:', destination: 'Südheimer Platz (Seilbahn)',
    asset: seilbahnAsset, body: 'funicular', leaves: 6 },
] as const)('Stuttgart $mode model', ({ mode, line, routeId, destination, asset, body, leaves }) => {
  it('uses the same model in Explore and Live Follow, with moving doors and day/night lights', async () => {
    const modeDefinition = stuttgartCity.transportModes.find(entry => entry.id === mode)!;
    const route = { ...demoRoute, controlPoints: [[0, 100, 0], [0, 0, 200]] as typeof demoRoute.controlPoints,
      transportMode: mode, line, destination };
    const definition = resolveRouteVehicleDefinition(route, stuttgartCity, modeDefinition);
    const liveDefinition = resolveLiveVehicleDefinition({ routeId, line, direction: destination, mode: 'bus' }, stuttgartCity);
    expect(asset.matches(definition)).toBe(true);
    expect(asset.matches(liveDefinition)).toBe(true);
    expect(asset.matches({ ...definition, cityId: 'other' })).toBe(false);
    expect(resolveLiveVehicleDefinition({ routeId: 'replacement-bus', line, mode: 'bus' }, stuttgartCity).vehicleKind).toBe('bus');

    const bytes = Uint8Array.from(gunzipSync(readFileSync('public' + asset.path)));
    const fetchModel = vi.fn(async () => new Response(bytes, { headers: { 'content-encoding': 'gzip' } }));
    vi.stubGlobal('WebGL2RenderingContext', class {});
    vi.stubGlobal('fetch', fetchModel);
    const visual = vehicleVisualFactory.create(definition, { route, city: stuttgartCity, modeDefinition });
    const followed = new LiveFollowVehicle(new THREE.Scene(), liveDefinition);
    const offsetPose = (offset: number) => ({ x: 10, z: 30 + offset, bearing: 0 });
    const frame = {
      x: 10, z: 30, bearing: 0, centerY: 3, offsetPose, mode: 'passenger' as const,
      nextStop: destination, doorsOpen: true, daylightFactor: .1, dt: .1,
    };
    try {
      followed.update(frame);
      await vi.waitFor(() => {
        expect(visual.root.getObjectByName(body)).toBeDefined();
        expect(followed.root.getObjectByName(body)).toBeDefined();
      });
      expect(fetchModel).toHaveBeenCalledExactlyOnceWith(asset.path);
      const car = visual.cars.at(-1)!;
      expect(readSeatAnchors(car).length).toBeGreaterThan(20);
      expect(car.userData.passengerCameraLocal).toHaveLength(3);
      expect(car.userData.cabCameraLocal).toHaveLength(3);
      for (let i = 0; i < 20; i++) followed.update({ ...frame, doorsOpen: false });
      const doors = followed.root.getObjectsByProperty('name', mode === 'zacke' ? 'Zacke sliding door pivot' : 'Seilbahn door hinge');
      expect(doors).toHaveLength(leaves);
      const closed = doors.map(door => door.position.z);
      for (let i = 0; i < 20; i++) followed.update(frame);
      if (mode === 'zacke') {
        expect(visual.root.getObjectsByProperty('name', 'Zacke next-stop display')).toHaveLength(4);
        expect(followed.cars).toHaveLength(2);
        expect(followed.cars[0].position.z).toBeCloseTo(-16.0485);
        expect(doors.every((door, i) => Math.abs(door.position.z - closed[i]) > .68)).toBe(true);
      } else {
        expect(followed.cars).toHaveLength(1);
        expect(followed.root.getObjectByName(body)!.rotation.y).toBe(Math.PI);
        expect(visual.root.getObjectByName(body)!.rotation.y).toBe(Math.PI);
        expect(doors.every(door => Math.abs(door.rotation.y) > 1.49)).toBe(true);
      }
      const beam = followed.root.getObjectByName('Exterior lamp headlight beam') as THREE.SpotLight;
      expect(beam.intensity).toBeGreaterThan(0);
      for (let i = 0; i < 20; i++) followed.update({ ...frame, doorsOpen: false, daylightFactor: .9 });
      expect(doors.every((door, i) => Math.abs(door.rotation.y) < .001 && Math.abs(door.position.z - closed[i]) < .001)).toBe(true);
      expect(beam.intensity).toBe(0);
    } finally {
      visual.dispose();
      followed.dispose();
      vi.unstubAllGlobals();
    }
  });
});
