import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { describe, expect, it, vi } from 'vitest';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { buildTransitVehicle } from './buildTransitVehicle';
import { br430Asset } from './br430Model';
import { collectVehicleParts, disposeVehicleParts } from './vehicleModelAsset';
import type { VehicleDefinition } from './VehicleDefinition';
import { VehicleVisualController } from './VehicleVisualController';
import { readSeatAnchors } from './interiorSeating';
import { LiveFollowVehicle } from '../features/live/LiveFollowVehicle';

const definition: VehicleDefinition = {
  cityId: 'stuttgart', modeId: 's-bahn', vehicleKind: 's-bahn',
  interiorCameraProfile: 's-bahn', line: 'S2', destination: 'Schorndorf', lineAccentColor: '#73a13c',
};

describe('Blender BR 430 asset', () => {
  it('only replaces the Stuttgart S-Bahn design', () => {
    expect(br430Asset.matches(definition)).toBe(true);
    expect(br430Asset.matches({ ...definition, cityId: 'mexico-city' })).toBe(false);
    expect(br430Asset.matches({ ...definition, vehicleDesignId: 'another-design' })).toBe(false);
  });

  it('installs the exported articulated units with interactive doors, displays, and lamps', async () => {
    const bytes = gunzipSync(readFileSync('public' + br430Asset.path));
    const { scene } = await new GLTFLoader().parseAsync(Uint8Array.from(bytes).buffer, '');
    const display = new THREE.MeshBasicMaterial();
    const vehicle = buildTransitVehicle({ definition, makeInteriorDisplayMaterial: () => display });
    const visual = new VehicleVisualController(vehicle, null, definition);
    const originalParts = collectVehicleParts(vehicle);
    vehicle.cars[0].position.x = 2;
    const boardingPassenger = new THREE.Group();
    vehicle.cars[0].add(boardingPassenger);
    expect(br430Asset.install(vehicle, scene, definition, display, originalParts)).toBe(true);
    expect(boardingPassenger.parent).toBe(vehicle.cars[0]);
    expect(vehicle.cars[0].position.x).toBe(2);
    [-25.085, -7.98, 7.98, 25.085].forEach((center, i) => {
      expect(vehicle.cars[i].userData.centerOffsetM).toBeCloseTo(center, 5);
    });
    expect(vehicle.cars.every(car => readSeatAnchors(car).length > 20)).toBe(true);
    expect(vehicle.doors).toHaveLength(48);
    expect(vehicle.root.getObjectsByProperty('material', display)).toHaveLength(24);
    expect(vehicle.cabDisplays).toHaveLength(2);

    for (let frame = 0; frame < 20; frame++) visual.updateDoors(true, 0.1);
    expect(vehicle.doors.every(({ group }) => Math.abs(group.position.z) > .71 && Math.abs(group.position.x) > .14)).toBe(true);
    for (let frame = 0; frame < 20; frame++) visual.updateDoors(false, 0.1);
    expect(vehicle.doors.every(({ group }) => group.position.length() < .001)).toBe(true);

    const cabin = vehicle.root.getObjectByName('Cabin light') as THREE.PointLight;
    const beam = vehicle.root.getObjectByName('Exterior lamp headlight beam') as THREE.SpotLight;
    visual.updateExteriorLights(.1);
    expect(cabin.intensity).toBeGreaterThan(0);
    expect(beam.intensity).toBeGreaterThan(0);
    visual.updateExteriorLights(.9);
    expect([cabin.intensity, beam.intensity]).toEqual([0, 0]);
    visual.setPresentation('cab', false);
    expect(vehicle.glassMaterial?.opacity).toBeLessThanOrEqual(.1);
    expect(vehicle.cabDisplays.every(mesh => !mesh.visible)).toBe(true);

    const joint = vehicle.root.getObjectByName('gangway0')!;
    const start = joint.position.x;
    vehicle.cars[0].position.x += 1;
    visual.updateConnections();
    expect(joint.position.x).toBeCloseTo(start + .5);
    expect(vehicle.root.getObjectByName('bogie1')?.position.toArray()).toEqual(joint.position.toArray());

    visual.dispose();
    disposeVehicleParts(originalParts, [display]);
    display.dispose();
  });

  it('updates the shared Blender model when following an S-Bahn run', async () => {
    const bytes = gunzipSync(readFileSync('public' + br430Asset.path));
    vi.stubGlobal('WebGL2RenderingContext', class {});
    vi.stubGlobal('fetch', vi.fn(async () => new Response(Uint8Array.from(bytes), {
      headers: { 'content-encoding': 'gzip' },
    })));
    const followed = new LiveFollowVehicle(new THREE.Scene(), definition);
    try {
      await vi.waitFor(() => expect(followed.root.getObjectByName('car0')).toBeDefined());
      const door = followed.cars[0].getObjectByName('door')!;
      for (let frame = 0; frame < 20; frame++) {
        followed.update({
          x: 5, z: 10, bearing: 0, centerY: 0,
          offsetPose: offset => ({ x: 5, z: 10 + offset, bearing: 0 }),
          mode: 'passenger', nextStop: 'Nürnberger Straße', doorsOpen: true,
          daylightFactor: .1, dt: .1,
        });
      }
      expect(Math.abs(door.parent!.position.z)).toBeGreaterThan(.71);
      expect(followed.root.getObjectsByProperty('name', 'BR 430 next-stop display')).toHaveLength(24);
      expect((followed.root.getObjectByName('Cabin light') as THREE.PointLight).intensity).toBeGreaterThan(0);
    } finally {
      followed.dispose();
      vi.unstubAllGlobals();
    }
  });

});
