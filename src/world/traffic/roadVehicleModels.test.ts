import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { afterAll, beforeAll, expect, it } from 'vitest';
import { buildRoadVehicle, installRoadVehicleModels, ROAD_CARS, ROAD_TRUCKS, steerTrailer } from './roadVehicleModels';
import { animateTrafficRig, setTrafficLampsOn, TRAFFIC_KINDS } from './trafficVehicleKinds';

const plain = new THREE.MeshStandardMaterial();
const materials = { paint: plain, glass: plain, headlamps: plain, taillamps: plain, cargo: plain };
const triangles = (root: THREE.Object3D) => {
  let count = 0;
  root.traverse(child => { if (child instanceof THREE.Mesh) count += child.geometry.index!.count / 3; });
  return count;
};

beforeAll(async () => {
  const bytes = gunzipSync(readFileSync('public/data/vehicles/road-traffic.glb.gz'));
  const { scene } = await new GLTFLoader().parseAsync(Uint8Array.from(bytes).buffer, '');
  installRoadVehicleModels(scene);
});
afterAll(() => installRoadVehicleModels(null));

it.each([...ROAD_CARS, ...ROAD_TRUCKS].map(entry => entry.id))('%s stands on its wheels, faces forward and has a light far version', id => {
  const rig = buildRoadVehicle(id, materials);
  const lod = rig.root.children[0] as THREE.LOD;
  const [near, far] = lod.levels.map(level => level.object);
  const body = new THREE.Box3().setFromObject(near);
  expect(body.min.y).toBeCloseTo(0, 1);
  expect(body.max.x + body.min.x).toBeCloseTo(0, 1);
  const lamps = (name: string) => new THREE.Box3().setFromObject(near.getObjectByName(name)!).getCenter(new THREE.Vector3()).z;
  expect(lamps('near-headlamps')).toBeGreaterThan(1.5);
  expect(lamps('near-taillamps')).toBeLessThan(-1.4);
  expect(rig.wheels.length).toBeGreaterThanOrEqual(4);
  expect(triangles(far)).toBeLessThan(triangles(near) * .35);
  const farBody = new THREE.Box3().setFromObject(far);
  expect(farBody.max.z - farBody.min.z).toBeCloseTo(body.max.z - body.min.z, 0);
  animateTrafficRig({ ...rig, cranks: [] }, rig.wheelRadiusM * 2);
  // Both sides roll the same way although the right-hand wheels are turned around.
  const top = rig.wheels.map(wheel => new THREE.Vector3(0, 1, 0).applyEuler(wheel.rotation).z);
  expect(top.every(z => Math.sign(z) === Math.sign(top[0]))).toBe(true);
});

it('bends a semitrailer towards the road behind the tractor', () => {
  const rig = buildRoadVehicle('long-haul-tractor-a', materials);
  const { trailer, root } = rig;
  expect(rig.wheels).toHaveLength(10);
  expect(rig.tailM).toBeGreaterThan(13);
  steerTrailer(trailer!, root, 0, 0, trailer!.kingpinM + trailer!.axleM);
  expect(trailer!.pivot.rotation.y).toBeCloseTo(0);
  root.rotation.y = Math.PI / 2;
  root.position.set(5, 0, 5);
  steerTrailer(trailer!, root, root.rotation.y, 0, -2);
  root.updateMatrixWorld(true);
  const kingpin = trailer!.pivot.getWorldPosition(new THREE.Vector3());
  const axle = trailer!.pivot.localToWorld(new THREE.Vector3(0, 0, trailer!.axleM));
  const wanted = new THREE.Vector3(0, 0, -2).sub(kingpin).normalize();
  expect(axle.sub(kingpin).normalize().dot(wanted)).toBeCloseTo(1, 4);
});

it('spawns the models with shared geometry and working lamps', () => {
  for (const id of ['car', 'truck'] as const) {
    const rig = TRAFFIC_KINDS.find(kind => kind.id === id)!.buildRig();
    expect(rig.standIn).toBeUndefined();
    const lamps = rig.root.getObjectByName('near-headlamps') as THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial>;
    setTrafficLampsOn(true);
    expect(lamps.material.emissiveIntensity).toBeGreaterThan(0);
    setTrafficLampsOn(false);
    rig.root.traverse(child => expect(child.name).not.toMatch(/badge|logo/i));
  }
});
