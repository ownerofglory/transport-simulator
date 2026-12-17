import * as THREE from 'three';
import type { CorridorSurvey } from './CorridorSurvey';
import type { CorridorTerrain } from './CorridorTerrain';
import type { StreetSurface } from './StreetSurface';

type Placement = [eastCm: number, northCm: number, yaw: number, sx: number, sy: number, sz: number, building?: number];
export type SurveyModel = {
  mm: number[];
  triangles: number[];
  size: [number, number, number];
  placements: Placement[];
};

export function unpack(model: Omit<SurveyModel, 'placements'>) {
  const size = model.triangles.length / 4 * 9;
  const positions = new Float32Array(size);
  const colors = new Uint8Array(size);
  let k = 0;
  for (let i = 0; i < model.triangles.length; i += 4) {
    const rgb = model.triangles[i + 3];
    for (let j = 0; j < 3; j++) {
      const index = model.triangles[i + j] * 3;
      for (let axis = 0; axis < 3; axis++) {
        positions[k] = model.mm[index + axis] / 1000;
        colors[k++] = rgb >> (16 - 8 * axis);
      }
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geometry.setAttribute('color', new THREE.BufferAttribute(colors, 3, true));
  geometry.computeVertexNormals();
  return geometry;
}

const up = new THREE.Vector3(0, 1, 0);

// One shared geometry per Blender collection. Split instances spatially so a
// single visible tree doesn't submit every street in the corridor for shadows.
function mount(parent: THREE.Object3D, name: string, geometry: THREE.BufferGeometry, material: THREE.Material,
  transforms: THREE.Matrix4[]) {
  const cells = new Map<string, THREE.Matrix4[]>();
  for (const matrix of transforms) {
    const key = Math.floor(matrix.elements[12] / 350) + '/' + Math.floor(matrix.elements[14] / 350);
    if (!cells.has(key)) cells.set(key, []);
    cells.get(key)!.push(matrix);
  }
  for (const matrices of cells.values()) {
    const mesh = new THREE.InstancedMesh(geometry, material, matrices.length);
    mesh.name = 'Stuttgart · ' + name;
    matrices.forEach((matrix, i) => mesh.setMatrixAt(i, matrix));
    mesh.castShadow = mesh.receiveShadow = true;
    mesh.computeBoundingSphere();
    const lod = new THREE.LOD();
    lod.position.copy(mesh.boundingSphere!.center);
    mesh.position.copy(lod.position).negate();
    lod.addLevel(mesh, 0);
    // The local fog is opaque by 780 m. Include the entire batch radius.
    lod.addLevel(new THREE.Group(), 800 + mesh.boundingSphere!.radius);
    parent.add(lod);
  }
}

export function buildSurveyModels(parent: THREE.Object3D, survey: CorridorSurvey, terrain: CorridorTerrain, surface: StreetSurface) {
  const replaced = new Set<number>();
  const foundations: THREE.Matrix4[] = [];
  if (!survey.data.models) return replaced;
  const material = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.84, side: THREE.DoubleSide });
  for (const [name, model] of Object.entries(survey.data.models)) {
    const transforms: THREE.Matrix4[] = [];
    for (const [e, n, yaw, sx, sy, sz, building] of model.placements) {
      const p = survey.point([e, n, 0]);
      const ground = terrain.sample(p.x, p.z);
      if (!ground) continue;
      const rotation = new THREE.Quaternion().setFromAxisAngle(up, yaw);
      if (building !== undefined) {
        const [walls, roofs] = survey.data.buildings[building];
        let bottom = ground.height, ridge = -Infinity;
        for (const face of walls) for (const v of face) {
          const corner = survey.point(v);
          bottom = Math.min(bottom, terrain.sample(corner.x, corner.z)?.height ?? bottom);
        }
        for (const face of roofs) for (const v of face) ridge = Math.max(ridge, survey.point(v).y);
        p.y = ridge - sy * model.size[1];
        // Keep the original ridge level. Fall back to the surveyed shell on steep cuts.
        if (Math.abs(p.y - ground.height) > 3.5 || p.y - bottom > 2.2) continue;
        const depth = p.y - bottom + 0.65;
        if (depth > 0) {
          foundations.push(new THREE.Matrix4().compose(
            new THREE.Vector3(p.x, p.y - depth / 2 + 0.01, p.z), rotation,
            new THREE.Vector3(model.size[0] * sx * 0.92, depth, model.size[2] * sz * 0.87)));
        }
        replaced.add(building);
      } else {
        const deck = surface.deckHeight(p.x, p.z);
        if (ground.distance < 4.9 || (deck !== undefined && deck - ground.height > 0.5)) continue;
        p.y = (deck ?? ground.height) - 0.04;
      }
      transforms.push(new THREE.Matrix4().compose(p, rotation, new THREE.Vector3(sx, sy, sz)));
    }
    if (transforms.length) mount(parent, name, unpack(model), material, transforms);
  }
  if (foundations.length) mount(parent, 'foundations', new THREE.BoxGeometry(),
    new THREE.MeshStandardMaterial({ color: 0x918479 }), foundations);
  return replaced;
}
