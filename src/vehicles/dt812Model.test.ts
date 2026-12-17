import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { describe, expect, it } from 'vitest';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { buildTransitVehicle } from './buildTransitVehicle';
import { collectVehicleParts, disposeVehicleParts, installDt812Asset, usesDt812Asset } from './dt812Model';
import type { VehicleDefinition } from './VehicleDefinition';
import { VehicleVisualController } from './VehicleVisualController';
import { readInteriorFloorY, readSeatAnchors } from './interiorSeating';

const definition: VehicleDefinition = {
  cityId: 'stuttgart', modeId: 'stadtbahn', vehicleKind: 'stadtbahn',
  interiorCameraProfile: 'rail', line: 'U7', destination: 'Mönchfeld', lineAccentColor: '#ffd800'
};

describe('Blender DT8.12 vehicle', () => {
  it('only selects the Stuttgart Stadtbahn design', () => {
    expect(usesDt812Asset(definition)).toBe(true);
    expect(usesDt812Asset({ ...definition, cityId: 'karlsruhe' })).toBe(false);
    expect(usesDt812Asset({ ...definition, vehicleDesignId: 'another-design' })).toBe(false);
  });

  it.each([['U7', 4], ['U8', 2]] as const)('drives the exported %s doors and lights without resetting placement', async (line, count) => {
    const bytes = gunzipSync(readFileSync('public/data/vehicles/dt812.glb.gz'));
    const { scene } = await new GLTFLoader().parseAsync(Uint8Array.from(bytes).buffer, '');
    const config = { ...definition, line };
    const screen = new THREE.MeshBasicMaterial();
    const vehicle = buildTransitVehicle({ definition: config, makeInteriorDisplayMaterial: () => screen });
    const visual = new VehicleVisualController(vehicle, null, config);
    const first = vehicle.cars[0];
    first.position.x = 2;
    const previousParts = collectVehicleParts(vehicle);
    const boardingPassenger = new THREE.Group();
    first.add(boardingPassenger);
    expect(installDt812Asset(vehicle, scene, config, screen, previousParts)).toBe(true);
    expect(boardingPassenger.parent).toBe(first);
    expect(readInteriorFloorY(first)).toBe(1);
    expect(readSeatAnchors(first)).toHaveLength(44);
    expect(vehicle.cars).toHaveLength(count);
    expect(vehicle.cars[0]).toBe(first);
    expect(first.position.x).toBe(2);
    expect(vehicle.doors).toHaveLength(8 * count);
    expect(vehicle.root.getObjectsByProperty('material', screen)).toHaveLength(4 * count);
    const leaves = vehicle.doors.map(leaf => leaf.group);
    for (let frame = 0; frame < 20; frame++) visual.updateDoors(true, 0.1);
    expect(leaves.every(leaf => Math.abs(leaf.position.z) > 0.69 && Math.abs(leaf.position.x) > .06)).toBe(true);
    for (let frame = 0; frame < 20; frame++) visual.updateDoors(false, 0.1);
    expect(leaves.every(leaf => Math.abs(leaf.position.z) < 0.001 && Math.abs(leaf.position.x) < .001)).toBe(true);

    const beam = vehicle.root.getObjectByName('Exterior lamp headlight beam') as THREE.SpotLight;
    const cabin = vehicle.root.getObjectByName('Cabin light') as THREE.PointLight;
    visual.updateExteriorLights(0.1);
    expect(beam.intensity).toBeGreaterThan(0);
    expect(cabin.intensity).toBeGreaterThan(0);
    visual.updateExteriorLights(0.9);
    expect([beam.intensity, cabin.intensity]).toEqual([0, 0]);

    expect(vehicle.root.children.filter(child => child.name === 'gangway')).toHaveLength(count / 2);
    const joint = vehicle.root.getObjectByName('gangway')!;
    const start = joint.position.x;
    vehicle.cars[0].position.x += 1;
    visual.updateConnections();
    expect(joint.position.x).toBeCloseTo(start + .5);
    visual.dispose();
    disposeVehicleParts([...previousParts, vehicle.root]);
  });
});
