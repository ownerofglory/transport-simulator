import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';

function cloth(color: number): THREE.MeshStandardMaterial {
  return new THREE.MeshStandardMaterial({ color, roughness: 0.81 });
}

function panel(width: number, height: number, x: number, y: number, z: number, angle = 0): THREE.BufferGeometry {
  return new THREE.BoxGeometry(width, height, 0.009).rotateZ(angle).translate(x, y, z);
}

function garment(profile: [number, number][], parts: THREE.BufferGeometry[] = []): THREE.BufferGeometry {
  const torso = new THREE.LatheGeometry(
    profile.map(([radius, y]) => new THREE.Vector2(radius, y)), 20
  ).scale(1, 1, 0.72);
  if (!parts.length) return torso;
  const geometry = mergeGeometries([torso, ...parts])!;
  torso.dispose();
  for (const part of parts) part.dispose();
  return geometry;
}

function details(...parts: THREE.BufferGeometry[]): THREE.BufferGeometry {
  const geometry = mergeGeometries(parts)!;
  for (const part of parts) part.dispose();
  return geometry;
}

function zipper(from: number, to: number): THREE.TubeGeometry {
  const points = [new THREE.Vector3(0, from, 0.114), new THREE.Vector3(0, 1.12, 0.118),
    new THREE.Vector3(0, 1.25, 0.135), new THREE.Vector3(0, to, 0.084)];
  return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(points), 12, 0.005, 4, false);
}

const zipJacket = garment([
  [0, .92], [.146, .92], [.165, .95], [.165, 1.10], [.182, 1.24],
  [.195, 1.29], [.177, 1.325], [.078, 1.37], [0, 1.37],
]);
const knit = garment([
  [0, .928], [.138, .928], [.150, .968], [.144, 1.08], [.163, 1.23],
  [.180, 1.285], [.170, 1.325], [.075, 1.374], [0, 1.374],
]);
const tee = garment([
  [0, .936], [.139, .936], [.15, .965], [.145, 1.10], [.163, 1.23],
  [.180, 1.285], [.166, 1.322], [.075, 1.365], [0, 1.365],
]);
const hoodie = garment([
  [0, .91], [.150, .91], [.173, .948], [.171, 1.11], [.183, 1.25],
  [.194, 1.29], [.171, 1.33], [.079, 1.374], [0, 1.374],
], [
  new THREE.SphereGeometry(.119, 14, 9).scale(.98, .93, .73).rotateX(-.36).translate(0, 1.336, -.105),
  new THREE.SphereGeometry(.09, 14, 8).scale(1.37, .49, .24).translate(0, 1.026, .112),
]);
const contrast = cloth(0x28313a);
const warmWhite = cloth(0xe4ded0);
const brass = cloth(0xb39c76);

type Outfit = {
  name: string;
  body: THREE.BufferGeometry;
  colors: THREE.MeshStandardMaterial[];
  shortSleeves: boolean;
  details: THREE.BufferGeometry;
  detailMaterial: THREE.MeshStandardMaterial;
  shoes: THREE.MeshStandardMaterial;
};

export const trousers = [0x232833, 0x343a43, 0x274465, 0x495f73, 0x746858, 0x444937, 0x2d2726].map(cloth);
const darkShoes = cloth(0x202126);
const sneakers = cloth(0xc8c6bc);
const boots = cloth(0x3f302a);

export const outfits: Outfit[] = [
  {
    name: 'Hoodie', body: hoodie, colors: [0x82858b, 0x576b63, 0x865960, 0x405773].map(cloth),
    shortSleeves: false, shoes: sneakers, detailMaterial: warmWhite,
    details: details(panel(.007, .112, -.047, 1.275, .125, -.18), panel(.007, .091, .043, 1.285, .129, .12)),
  },
  {
    name: 'Utility jacket', body: zipJacket, colors: [0x526047, 0x796c59, 0x5d6e83].map(cloth),
    shortSleeves: false, shoes: boots, detailMaterial: contrast,
    details: details(zipper(.952, 1.364), panel(.068, .013, -.084, 1.212, .117), panel(.068, .013, .084, 1.212, .117)),
  },
  {
    name: 'Track jacket', body: zipJacket, colors: [0x314368, 0x883b42, 0x263e39].map(cloth),
    shortSleeves: false, shoes: sneakers, detailMaterial: warmWhite,
    details: details(zipper(.953, 1.363), panel(.09, .021, -.097, 1.255, .123, -.27), panel(.09, .021, .097, 1.255, .123, .27)),
  },
  {
    name: 'Knit sweater', body: knit, colors: [0x9a6c45, 0x5f3d54, 0x757b53, 0xa59c90].map(cloth),
    shortSleeves: false, shoes: boots, detailMaterial: brass,
    details: details(new THREE.TorusGeometry(.062, .008, 5, 16).rotateX(Math.PI / 2).scale(1, 1, .77).translate(0, 1.37, 0)),
  },
  {
    name: 'Pocket tee', body: tee, colors: [0xa68231, 0x507477, 0xc3b7aa, 0x5d465a].map(cloth),
    shortSleeves: true, shoes: darkShoes, detailMaterial: contrast,
    details: details(panel(.046, .044, -.074, 1.226, .108, -.06)),
  },
  {
    name: 'Striped tee', body: tee, colors: [0x394765, 0x754a39, 0x3c534d].map(cloth),
    shortSleeves: true, shoes: sneakers, detailMaterial: warmWhite,
    details: details(...[[1.14, .153], [1.175, .158], [1.21, .163]].map(([y, radius]) =>
      new THREE.CylinderGeometry(radius + .001, radius - .001, .012, 20, 1, true)
        .scale(1, 1, .72).translate(0, y, 0))),
  },
];
