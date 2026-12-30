import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { afterAll, beforeAll, expect, it } from 'vitest';
import { buildKitPerson, dress, installPeopleKit, randomLook } from './peopleKit';
import {
  animatePedestrian, buildPedestrian, disposePedestrian, poseSeated, poseStanding, poseStandingHold,
  seatedRootDropM, setPedestrianUmbrella, type PedestrianRig
} from './pedestrianMesh';

beforeAll(async () => {
  const bytes = gunzipSync(readFileSync('public/data/vehicles/people-kit.glb.gz'));
  const { scene } = await new GLTFLoader().parseAsync(Uint8Array.from(bytes).buffer, '');
  installPeopleKit(scene);
});
afterAll(() => installPeopleKit(null));

const meshOf = (rig: PedestrianRig, level = 0) => rig.kit!.lod.levels[level].object as THREE.SkinnedMesh;

/** World bounds of the drawn, skinned surface; `keep` picks vertices by their strongest joint. */
function drawn(rig: PedestrianRig, keep: (bone: string) => boolean = () => true, level = 0): THREE.Box3 {
  rig.root.updateMatrixWorld(true);
  const mesh = meshOf(rig, level);
  const used = new Set(mesh.geometry.index!.array);
  const joints = mesh.geometry.getAttribute('skinIndex');
  const box = new THREE.Box3();
  const point = new THREE.Vector3();
  for (const vertex of used) {
    if (!keep(mesh.skeleton.bones[joints.getX(vertex)].name)) continue;
    box.expandByPoint(mesh.getVertexPosition(vertex, point).applyMatrix4(mesh.matrixWorld));
  }
  return box;
}
const isFoot = (bone: string) => bone.startsWith('foot');

it('finds a part for everything a random adult can wear', () => {
  const worn = new Set<string>();
  for (let n = 0; n < 250; n++) {
    const look = randomLook(n % 2 ? 'f' : 'm');
    dress(look);
    for (const part of look.parts) worn.add(part);
  }
  expect(worn.size).toBeGreaterThan(48);
});

it('stands an adult on the ground, facing forward, with a light far version', () => {
  for (let n = 0; n < 12; n++) {
    const rig = buildPedestrian();
    const box = drawn(rig);
    expect(box.min.y).toBeCloseTo(0, 1);
    expect(box.max.y / rig.scale).toBeGreaterThan(1.58);
    expect(box.max.y / rig.scale).toBeLessThan(1.95);
    const toes = drawn(rig, isFoot);
    expect(toes.max.z).toBeGreaterThan(-toes.min.z);
    const [near, far] = [0, 1].map(level => meshOf(rig, level).geometry.index!.count / 3);
    expect(near).toBeLessThan(15000);
    expect(far).toBeLessThan(near * 0.16);
    expect(drawn(rig, undefined, 1).max.y).toBeCloseTo(box.max.y, 1);
    // One mesh is drawn per person, whatever they wear.
    expect(rig.kit!.lod.levels.length).toBe(2);
  }
});

it('hangs the modelled arms down beside the body', () => {
  // Someone reading a phone holds one hand up.
  const rig = Array.from({ length: 40 }, () => buildPedestrian()).find(candidate => candidate.idleVariant !== 2)!;
  const hands = drawn(rig, bone => bone.startsWith('hand'));
  expect(hands.max.y).toBeLessThan(1.05);
  expect(hands.max.x).toBeLessThan(0.36);
});

it('keeps the lower foot on the ground through the whole stride', () => {
  for (const sex of ['m', 'f'] as const) {
    const rig = buildPedestrian();
    const look = randomLook(sex);
    look.parts = look.parts.filter(part => part !== 'walking-stick');
    const root = new THREE.Group();
    const kit = buildKitPerson(root, false, dress(look));
    const walker: PedestrianRig = { ...rig, ...kit, root, kit, scale: 1, umbrella: null };
    for (let step = 0; step < 12; step++) {
      animatePedestrian(walker, step * 0.14);
      const sole = drawn(walker, isFoot).min.y;
      expect(sole).toBeGreaterThan(-0.045);
      expect(sole).toBeLessThan(0.045);
    }
  }
});

it('seats riders with their feet on the floor and their hands out of the ground', () => {
  for (const dropM of [0.31, 0.42, 0.48]) {
    for (let n = 0; n < 6; n++) {
      const rig = buildPedestrian({ rider: true });
      expect(rig.kit!.look.parts).not.toContain('backpack');
      rig.root.position.y = dropM - seatedRootDropM(rig);
      poseSeated(rig, dropM);
      const sole = drawn(rig, isFoot).min.y;
      expect(sole).toBeGreaterThan(-0.05);
      expect(sole).toBeLessThan(0.07);
      expect(drawn(rig, bone => bone.startsWith('hand')).min.y).toBeGreaterThan(dropM - 0.05);
    }
  }
});

it('raises one hand to the rail and brings the other to an umbrella', () => {
  const rig = buildPedestrian({ rider: true });
  poseStandingHold(rig);
  expect(drawn(rig, bone => bone.startsWith('hand')).max.y).toBeGreaterThan(1.6);
  const carrier = Array.from({ length: 60 }, () => buildPedestrian()).find(candidate => candidate.umbrella)!;
  setPedestrianUmbrella(carrier, true);
  carrier.root.updateMatrixWorld(true);
  const hand = carrier.hands[0].getWorldPosition(new THREE.Vector3());
  const shaft = carrier.umbrella!.getWorldPosition(new THREE.Vector3());
  expect(Math.hypot(hand.x - shaft.x, hand.z - shaft.z)).toBeLessThan(0.05);
  setPedestrianUmbrella(carrier, false);
  poseStanding(carrier);
  carrier.root.updateMatrixWorld(true);
  expect(carrier.hands[0].getWorldPosition(new THREE.Vector3()).y).toBeLessThan(1.05);
});

it('reuses a limited wardrobe and frees each person on their own', () => {
  const crowd = Array.from({ length: 120 }, () => buildPedestrian());
  expect(new Set(crowd.map(rig => meshOf(rig).geometry)).size).toBeLessThanOrEqual(48);
  expect(new Set(crowd.map(rig => meshOf(rig).material)).size).toBe(1);
  const parent = new THREE.Group().add(crowd[0].root);
  disposePedestrian(crowd[0]);
  expect(parent.children).toHaveLength(0);
});

it('dresses a look quickly enough to do between frames', () => {
  dress(randomLook());
  const start = performance.now();
  for (let n = 0; n < 20; n++) dress(randomLook());
  const each = (performance.now() - start) / 20;
  console.info(`look built in ${each.toFixed(1)} ms`);
  expect(each).toBeLessThan(40);
});
