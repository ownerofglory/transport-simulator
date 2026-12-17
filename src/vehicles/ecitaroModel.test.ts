import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { describe, expect, it, vi } from 'vitest';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { LiveFollowVehicle } from '../features/live/LiveFollowVehicle';
import { buildTransitVehicle } from './buildTransitVehicle';
import { ecitaroAsset } from './ecitaroModel';
import { readInteriorFloorY, readSeatAnchors } from './interiorSeating';
import { collectVehicleParts, disposeVehicleParts } from './vehicleModelAsset';
import type { VehicleDefinition } from './VehicleDefinition';
import { VehicleVisualController } from './VehicleVisualController';

const definition: VehicleDefinition = {
  cityId: 'stuttgart', modeId: 'bus', vehicleKind: 'bus', interiorCameraProfile: 'bus',
  line: '43', destination: 'Pragsattel', lineAccentColor: '#ffd800',
};

function readModel() {
  return Uint8Array.from(gunzipSync(readFileSync('public' + ecitaroAsset.path)));
}

describe('Blender eCitaro G', () => {
  it('only loads for the default Stuttgart articulated bus assignment', () => {
    expect(ecitaroAsset.matches(definition)).toBe(true);
    expect(ecitaroAsset.matches({ ...definition, line: 'X1' })).toBe(true);
    expect(ecitaroAsset.matches({ ...definition, line: '99' })).toBe(false);
    expect(ecitaroAsset.matches({ ...definition, cityId: 'other' })).toBe(false);
    expect(ecitaroAsset.matches({ ...definition, vehicleDesignId: 'generic-bus' })).toBe(false);
  });

  it('drives the six exported hinge leaves, articulation, lights and interior display', async () => {
    const { scene } = await new GLTFLoader().parseAsync(readModel().buffer, '');
    const display = new THREE.MeshBasicMaterial();
    const vehicle = buildTransitVehicle({ definition, makeInteriorDisplayMaterial: () => display });
    const visual = new VehicleVisualController(vehicle, null, definition);
    const previousParts = collectVehicleParts(vehicle);
    vehicle.cars[0].position.x = 2;
    const boardedPassenger = new THREE.Group();
    vehicle.cars[0].add(boardedPassenger);

    expect(ecitaroAsset.install(vehicle, scene, definition, display, previousParts)).toBe(true);
    const [front, rear] = vehicle.cars;
    expect(front.getObjectByName('car1')).toBeDefined();
    expect(rear.getObjectByName('car0')).toBeDefined();
    expect(front.position.x).toBe(2);
    expect(boardedPassenger.parent).toBe(front);
    expect(readInteriorFloorY(front)).toBe(.365);
    expect(readSeatAnchors(front).length + readSeatAnchors(rear).length).toBeGreaterThan(30);
    expect(vehicle.doors).toHaveLength(6);
    expect(vehicle.root.getObjectsByProperty('material', display)).toHaveLength(4);
    expect(vehicle.cabDisplays).toHaveLength(2);

    const closedPositions = vehicle.doors.map(door => door.group.position.clone());
    for (let i = 0; i < 20; i++) visual.updateDoors(true, .1);
    expect(vehicle.doors.every(door => Math.abs(door.group.rotation.y) > 1.26)).toBe(true);
    expect(vehicle.doors.every((door, i) => door.group.position.equals(closedPositions[i]))).toBe(true);
    for (let i = 0; i < 20; i++) visual.updateDoors(false, .1);
    expect(vehicle.doors.every(door => Math.abs(door.group.rotation.y) < .001)).toBe(true);

    const joint = vehicle.root.getObjectByName('gangway0')!;
    const start = joint.position.x;
    front.position.x += 1;
    visual.updateConnections();
    expect(joint.position.x).toBeCloseTo(start + .5);
    const beam = vehicle.root.getObjectByName('Exterior lamp headlight beam') as THREE.SpotLight;
    const cabin = vehicle.root.getObjectByName('Cabin light') as THREE.PointLight;
    visual.updateExteriorLights(.1);
    expect(beam.intensity).toBeGreaterThan(0);
    expect(cabin.intensity).toBeGreaterThan(0);
    visual.updateExteriorLights(.9);
    expect([beam.intensity, cabin.intensity]).toEqual([0, 0]);

    visual.dispose();
    disposeVehicleParts(previousParts, [display]);
    display.dispose();
  });

  it('loads the same eCitaro when following a Stuttgart bus run', async () => {
    vi.stubGlobal('WebGL2RenderingContext', class {});
    vi.stubGlobal('fetch', vi.fn(async () => new Response(readModel(), {
      headers: { 'content-encoding': 'gzip' },
    })));
    const followed = new LiveFollowVehicle(new THREE.Scene(), definition);
    try {
      await vi.waitFor(() => expect(followed.root.getObjectByName('car1')).toBeDefined());
      for (let frame = 0; frame < 20; frame++) {
        followed.update({
          x: 5, z: 10, bearing: 0, centerY: 0,
          offsetPose: offset => ({ x: 5, z: 10 + offset, bearing: 0 }),
          mode: 'passenger', nextStop: 'Marienplatz', doorsOpen: true,
          daylightFactor: .1, dt: .1,
        });
      }
      expect(Math.abs(followed.root.getObjectByName('door')!.rotation.y)).toBeGreaterThan(1.26);
      expect(followed.root.getObjectsByProperty('name', 'eCitaro next-stop display')).toHaveLength(4);
    } finally {
      followed.dispose();
      vi.unstubAllGlobals();
    }
  });
});
