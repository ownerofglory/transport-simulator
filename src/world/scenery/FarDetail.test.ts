import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { expect, it } from 'vitest';
import * as THREE from 'three';
import { HouseCopies, houseGeometry, landmarkWithFarVersion, simplified } from './FarDetail';
import { StreetBuildings } from './StreetBuildings';
import type { SceneryKit } from './sceneryKit';
import { unpack } from './SurveyModels';

const kit = (name: string): SceneryKit => JSON.parse(gunzipSync(readFileSync(`public/data/scenery/${name}.json.gz`)).toString());
const triangles = (geometry: THREE.BufferGeometry) => geometry.getAttribute('position').count / 3;
const cameraAt = (x: number, y = 0, z = 0) => {
  const camera = new THREE.PerspectiveCamera();
  camera.position.set(x, y, z);
  camera.updateMatrixWorld();
  return camera;
};

it('keeps the outline of a model with far fewer triangles', () => {
  const houses = kit('stuttgart-kit');
  for (const [model, share] of [[houses.sillenbuch, 0.35], [houses.u12House, 0.55], [kit('stiftskirche').stiftskirche, 0.75]] as const) {
    const near = unpack(model), far = simplified(near, 0.3);
    expect(triangles(far)).toBeLessThan(triangles(near) * share);
    near.computeBoundingBox();
    far.computeBoundingBox();
    expect(far.boundingBox!.min.distanceTo(near.boundingBox!.min)).toBeLessThan(1.8);
    expect(far.boundingBox!.max.distanceTo(near.boundingBox!.max)).toBeLessThan(1.8);
  }
});

it('keeps the windows of houses visible', () => {
  const houses = kit('stuttgart-kit');
  for (const name of ['heumaden', 'sillenbuch', 'terrace', 'northModern']) {
    const { near, far } = houseGeometry(unpack(houses[name]));
    near.computeBoundingBox();
    const { min, max } = near.boundingBox!;
    const darkSpots = [near, far].map(geometry => {
      const mesh = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }));
      let dark = 0;
      for (let y = 1; y < max.y; y += 0.7) for (let x = min.x; x < max.x; x += 0.31) {
        const [hit] = new THREE.Raycaster(new THREE.Vector3(x, y, max.z + 10), new THREE.Vector3(0, 0, -1)).intersectObject(mesh);
        if (hit && geometry.getAttribute('color').getX(hit.face!.a) < 0.45) dark++;
      }
      return dark;
    });
    expect(darkSpots[0], name).toBeGreaterThan(10);
    expect(darkSpots[1] / darkSpots[0], name).toBeGreaterThan(0.65);
  }
});

it('draws only the houses near the camera in full and sorts them again as it moves', () => {
  const box = houseGeometry(unpack(kit('stuttgart-kit').rowHouse));
  const at = [0, 200, 400, 2000].map(x => new THREE.Matrix4().makeTranslation(x, 0, 0));
  const houses = new HouseCopies('Houses', box, new THREE.MeshStandardMaterial(), at);
  const [near, far] = houses.children as THREE.InstancedMesh[];
  houses.update(cameraAt(0));
  expect([near.count, far.count]).toEqual([2, 2]);
  houses.update(cameraAt(2000));
  expect([near.count, far.count]).toEqual([1, 3]);
  const moved = new THREE.Matrix4();
  near.getMatrixAt(0, moved);
  expect(moved.elements[12]).toBe(2000);
  houses.update(cameraAt(9000));
  expect([near.visible, far.count]).toEqual([false, 4]);
  expect([near.castShadow, far.castShadow]).toEqual([true, false]);
});

it('switches a turned landmark at its place in the world', () => {
  const geometry = new THREE.BoxGeometry(20, 20, 20).translate(50, 10, 0).toNonIndexed();
  geometry.setAttribute('color', new THREE.BufferAttribute(new Float32Array(geometry.getAttribute('position').count * 3), 3));
  const mesh = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial());
  mesh.position.set(1000, 5, 0);
  mesh.rotation.y = Math.PI / 2;
  const expected = new THREE.Box3().setFromObject(mesh);
  const lod = landmarkWithFarVersion(mesh);
  lod.updateMatrixWorld(true);
  const [near, far] = lod.children;
  for (const level of [near, far]) {
    const box = new THREE.Box3().setFromObject(level);
    expect(box.min.distanceTo(expected.min)).toBeLessThan(0.01);
    expect(box.max.distanceTo(expected.max)).toBeLessThan(0.01);
  }
  lod.update(cameraAt(1000, 15, -50));
  expect([near.visible, far.visible]).toEqual([true, false]);
  lod.update(cameraAt(1000, 15, -500));
  expect([near.visible, far.visible]).toEqual([false, true]);
});

it('splits façades by place and leaves their fine strips out from afar', () => {
  const street = new StreetBuildings(), target = new THREE.Group();
  for (const x of [10, 1010]) street.add([[0, 0], [14, 0], [14, 12], [0, 12], [0, 0]].map(([dx, z]) => new THREE.Vector3(x + dx, 0, z)), 0, 13, 1);
  street.mount(target);
  expect(target.children).toHaveLength(2);
  for (const lod of target.children) {
    const [near, far] = lod.children as THREE.Mesh[];
    expect(triangles(far.geometry)).toBeLessThan(triangles(near.geometry) * 0.5);
    const boxes = [near, far].map(mesh => new THREE.Box3().setFromObject(mesh));
    expect(boxes[0].max.y).toBeCloseTo(boxes[1].max.y);
    expect(boxes[0].min.y).toBeCloseTo(boxes[1].min.y);
  }
});
