import * as THREE from 'three';

/** Beyond this distance a window covers only a few pixels. It also lies outside the area that casts shadows. */
export const FAR_DETAIL_M = 260;
/** Landmarks draw the eye and are few, so they stay detailed for longer. */
const FAR_LANDMARK_M = 400;
/** Detail smaller than this is merged in the far versions. */
// Coarser cells sink the panes of several houses into their walls.
const HOUSE_CELL_M = 0.3;
const LANDMARK_CELL_M = 0.5;
/** Camera movement after which houses are sorted into near and far again. */
const RESORT_M = 15;
const KEY_RANGE = 2 ** 17;

/**
 * Coarser copy of a vertex-coloured model. All vertices within a cell move to their average, which removes frames,
 * sills and bars and keeps walls, roofs and panes. Coinciding triangles become one with their mean colour.
 */
export function simplified(geometry: THREE.BufferGeometry, cellM: number): THREE.BufferGeometry {
  const position = geometry.getAttribute('position'), colour = geometry.getAttribute('color'), index = geometry.getIndex();
  const count = index ? index.count : position.count;
  const clusters = new Map<number, number>();
  const sums: number[] = [];
  const clusterOf = new Uint32Array(position.count);
  const key = (value: number) => Math.floor(value / cellM) + KEY_RANGE / 2;
  for (let i = 0; i < position.count; i++) {
    const x = position.getX(i), y = position.getY(i), z = position.getZ(i);
    const cell = (key(x) * KEY_RANGE + key(y)) * KEY_RANGE + key(z);
    let cluster = clusters.get(cell);
    if (cluster === undefined) {
      cluster = clusters.size;
      clusters.set(cell, cluster);
      sums.push(0, 0, 0, 0);
    }
    clusterOf[i] = cluster;
    const k = cluster * 4;
    sums[k] += x; sums[k + 1] += y; sums[k + 2] += z; sums[k + 3]++;
  }

  const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
  const triangles = new Map<number, { corners: [number, number, number]; area: number; r: number; g: number; b: number }>();
  for (let i = 0; i < count; i += 3) {
    const [i0, i1, i2] = index ? [index.getX(i), index.getX(i + 1), index.getX(i + 2)] : [i, i + 1, i + 2];
    const corners: [number, number, number] = [clusterOf[i0], clusterOf[i1], clusterOf[i2]];
    if (corners[0] === corners[1] || corners[1] === corners[2] || corners[0] === corners[2]) continue;
    const [low, middle, high] = [...corners].sort((p, q) => p - q);
    const id = (low * clusters.size + middle) * clusters.size + high;
    a.fromBufferAttribute(position, i0);
    b.fromBufferAttribute(position, i1).sub(a);
    c.fromBufferAttribute(position, i2).sub(a);
    const area = b.cross(c).length() + 1e-6;
    let triangle = triangles.get(id);
    if (!triangle) triangles.set(id, triangle = { corners, area: 0, r: 0, g: 0, b: 0 });
    triangle.area += area;
    triangle.r += colour.getX(i0) * area;
    triangle.g += colour.getY(i0) * area;
    triangle.b += colour.getZ(i0) * area;
  }

  const positions = new Float32Array(triangles.size * 9), colours = new Uint8Array(triangles.size * 9);
  let k = 0;
  for (const { corners, area, r, g, b: blue } of triangles.values()) for (const corner of corners) {
    for (let axis = 0; axis < 3; axis++) positions[k + axis] = sums[corner * 4 + axis] / sums[corner * 4 + 3];
    colours[k++] = Math.round(r / area * 255);
    colours[k++] = Math.round(g / area * 255);
    colours[k++] = Math.round(blue / area * 255);
  }
  const result = new THREE.BufferGeometry();
  result.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  result.setAttribute('color', new THREE.BufferAttribute(colours, 3, true));
  result.computeVertexNormals();
  return result;
}

export type HouseGeometry = { near: THREE.BufferGeometry; far: THREE.BufferGeometry };
export const houseGeometry = (near: THREE.BufferGeometry): HouseGeometry => ({ near, far: simplified(near, HOUSE_CELL_M) });

/**
 * Copies of one house model. Each copy near the camera is drawn in full and the others in the simple version.
 * Two meshes per model keep the draw calls low, which a level switch per house would not.
 */
export class HouseCopies extends THREE.LOD {
  private readonly near: THREE.InstancedMesh;
  private readonly far: THREE.InstancedMesh;
  private readonly sortedAt = new THREE.Vector3(Infinity, 0, 0);
  private readonly eye = new THREE.Vector3();

  constructor(name: string, { near, far }: HouseGeometry, material: THREE.Material, private readonly copies: readonly THREE.Matrix4[]) {
    super();
    this.name = name;
    this.near = new THREE.InstancedMesh(near, material, copies.length);
    this.far = new THREE.InstancedMesh(far, material, copies.length);
    this.near.name = name;
    this.far.name = name + ' · far';
    this.near.castShadow = this.near.receiveShadow = this.far.receiveShadow = true;
    this.add(this.near, this.far);
    // Everything in full until the first frame tells where the camera is.
    this.sort(() => true);
  }

  /** Called by the renderer for each frame in which the houses are visible. */
  override update(camera: THREE.Camera): void {
    this.worldToLocal(this.eye.setFromMatrixPosition(camera.matrixWorld));
    if (this.eye.distanceToSquared(this.sortedAt) < RESORT_M ** 2) return;
    this.sortedAt.copy(this.eye);
    const { x, y, z } = this.eye;
    this.sort(({ elements: e }) => (e[12] - x) ** 2 + (e[13] - y) ** 2 + (e[14] - z) ** 2 < FAR_DETAIL_M ** 2);
  }

  private sort(isNear: (copy: THREE.Matrix4) => boolean): void {
    this.near.count = this.far.count = 0;
    for (const copy of this.copies) {
      const mesh = isNear(copy) ? this.near : this.far;
      mesh.setMatrixAt(mesh.count++, copy);
    }
    for (const mesh of [this.near, this.far]) {
      mesh.visible = mesh.count > 0;
      mesh.instanceMatrix.needsUpdate = true;
      if (mesh.visible) mesh.computeBoundingSphere();
    }
  }
}

/** Shows `far` in place of `near` from a distance. Both stay where `near` was placed. */
export function withFarVersion(near: THREE.Mesh, farGeometry: THREE.BufferGeometry, distanceM = FAR_DETAIL_M): THREE.LOD {
  near.geometry.computeBoundingSphere();
  const { center, radius } = near.geometry.boundingSphere!;
  const lod = new THREE.LOD();
  lod.name = near.name + ' · detail levels';
  // Measured from the middle of the model, which can lie far from its origin.
  lod.position.copy(center).applyQuaternion(near.quaternion).add(near.position);
  lod.quaternion.copy(near.quaternion);
  near.position.copy(center).negate();
  near.quaternion.identity();
  const far = new THREE.Mesh(farGeometry, near.material);
  far.name = near.name + ' · far';
  far.position.copy(near.position);
  far.receiveShadow = near.receiveShadow;
  far.userData = { ...near.userData };
  lod.addLevel(near, 0);
  lod.addLevel(far, distanceM + radius, 0.05);
  return lod;
}

export const landmarkWithFarVersion = (near: THREE.Mesh) => withFarVersion(near, simplified(near.geometry, LANDMARK_CELL_M), FAR_LANDMARK_M);
