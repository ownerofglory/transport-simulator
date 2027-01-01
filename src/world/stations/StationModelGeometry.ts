import * as THREE from 'three';
import { loadGltfModel } from '../../engine/assets/gltfModel';
import type { WorldLayerContext } from '../layers/WorldLayerContext';
import { disposeStation } from './StationFactory';

// The share of the color that glass keeps in the station models that are already plainly transparent.
const GLASS_OPACITY = 0.3;

/** One refracting pane in view makes the renderer draw the whole scene a second time. */
function usePlainGlass(material: THREE.Material): void {
  if (!(material instanceof THREE.MeshPhysicalMaterial) || material.transmission === 0) return;
  material.transmission = 0;
  material.transparent = true;
  material.opacity = GLASS_OPACITY;
  material.depthWrite = false;
}

export async function loadStationModel(url: string, name: string): Promise<THREE.Group> {
  const model = await loadGltfModel(url, { keepBytes: false });
  model.name = name;
  model.traverse(object => {
    if (!(object instanceof THREE.Mesh)) return;
    object.receiveShadow = true;
    const materials = Array.isArray(object.material) ? object.material : [object.material];
    for (const material of materials) {
      usePlainGlass(material);
      // The offline scene's area lights are represented by a low baked fill in
      // the browser. Preserve the stronger emission on luminaires and displays.
      if (material instanceof THREE.MeshStandardMaterial && material.emissive.getHex() === 0) {
        material.emissive.copy(material.color).multiplyScalar(0.34);
        material.emissiveMap = material.map;
        material.userData.fillLight = true;
      }
    }
  });
  return model;
}

export function disposeStationModel(model: THREE.Group): void {
  model.removeFromParent();
  model.traverse(object => {
    if (!(object instanceof THREE.Mesh)) return;
    for (const material of Array.isArray(object.material) ? object.material : [object.material]) {
      if (material instanceof THREE.MeshStandardMaterial) material.map?.dispose();
    }
  });
  disposeStation(model, new Set());
}

export function alignStationModelToRoute(
  model: THREE.Group, ctx: WorldLayerContext, centerM: number, spanScale: number,
  orientation: number, offsetX: (x: number, along: number) => number, railTopM: number
): void {
  const length = ctx.route.routeLengthM;
  const samples = new Map<number, { center: THREE.Vector3; lateral: THREE.Vector3 }>();
  const sample = (z: number) => {
    const cached = samples.get(z);
    if (cached) return cached;
    const distance = centerM + z * spanScale * orientation;
    const t = THREE.MathUtils.clamp(distance / length, 0, 1);
    const center = ctx.curve.getPointAt(t);
    const overrun = distance - t * length;
    if (Math.abs(overrun) > 1e-5) center.addScaledVector(ctx.curve.getTangentAt(t), overrun);
    const result = { center, lateral: ctx.normalAt(t) };
    samples.set(z, result);
    return result;
  };
  warpStationModel(model, sample, orientation, offsetX, 0.2 - railTopM);
}

export function curveStationModel(model: THREE.Group, lateralAt: (along: number) => number): void {
  const lateral = new THREE.Vector3(1, 0, 0);
  const samples = new Map<number, { center: THREE.Vector3; lateral: THREE.Vector3 }>();
  warpStationModel(model, z => {
    const cached = samples.get(z);
    if (cached) return cached;
    const frame = { center: new THREE.Vector3(lateralAt(z), 0, z), lateral };
    samples.set(z, frame);
    return frame;
  }, 1, x => x, 0);
}

/** Deforms the exported track-relative mesh, preserving small sign and trim offsets. */
export function warpStationModel(
  model: THREE.Group,
  sample: (z: number) => { center: THREE.Vector3; lateral: THREE.Vector3 },
  orientation: number, offsetX: (x: number, along: number) => number, heightOffsetM: number,
): void {
  model.updateMatrixWorld(true);
  model.traverse(object => {
    if (!(object instanceof THREE.Mesh)) return;
    const geometry = object.geometry;
    geometry.applyMatrix4(object.matrixWorld);
    const positions = geometry.getAttribute('position');
    const normals = geometry.getAttribute('normal');
    for (let i = 0; i < positions.count; i++) {
      const z = positions.getZ(i) * 4;
      const lower = Math.floor(z);
      const mix = z - lower;
      const before = sample(lower / 4);
      const after = sample((lower + 1) / 4);
      const lateralX = THREE.MathUtils.lerp(before.lateral.x, after.lateral.x, mix);
      const lateralZ = THREE.MathUtils.lerp(before.lateral.z, after.lateral.z, mix);
      const x = offsetX(positions.getX(i), z / 4);
      positions.setXYZ(i,
        THREE.MathUtils.lerp(before.center.x, after.center.x, mix) + x * lateralX,
        THREE.MathUtils.lerp(before.center.y, after.center.y, mix) + positions.getY(i) + heightOffsetM,
        THREE.MathUtils.lerp(before.center.z, after.center.z, mix) + x * lateralZ);
      if (normals) {
        const nx = normals.getX(i) * orientation;
        const nz = normals.getZ(i) * orientation;
        normals.setXYZ(i, nx * lateralX - nz * lateralZ, normals.getY(i), nx * lateralZ + nz * lateralX);
      }
    }
    positions.needsUpdate = true;
    if (normals) normals.needsUpdate = true;
    geometry.computeBoundingBox();
    geometry.computeBoundingSphere();
    object.position.set(0, 0, 0);
    object.quaternion.identity();
    object.scale.setScalar(1);
  });
}
