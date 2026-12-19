import * as THREE from 'three';
import { loadGltfModel } from '../../../../engine/assets/gltfModel';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { disposeStation } from '../../StationFactory';
import { undergroundHallHalfLengthM } from '../../hallExtent';
import type { StationPlacement } from '../../types';
import {
  HAUPTBAHNHOF_HALF_LENGTH_M, HAUPTBAHNHOF_RAIL_TOP_M,
  hauptbahnhofOppositeTrack, hauptbahnhofTrackX, type HauptbahnhofTrack
} from './hauptbahnhofLayout';

const MODEL_URL = '/data/stations/hauptbahnhof-stadtbahn.glb.gz';

export async function loadHauptbahnhofModel(): Promise<THREE.Group> {
  const model = await loadGltfModel(MODEL_URL);
  model.name = 'Hauptbahnhof · Arnulf-Klett-Platz';
  model.traverse(object => {
    if (!(object instanceof THREE.Mesh)) return;
    object.receiveShadow = true;
    const materials = Array.isArray(object.material) ? object.material : [object.material];
    for (const material of materials) {
      // The offline scene's area lights are represented by a low baked fill in
      // the browser. Preserve the stronger emission on luminaires and displays.
      if (material instanceof THREE.MeshStandardMaterial && material.emissive.getHex() === 0) {
        material.emissive.copy(material.color).multiplyScalar(0.34);
      }
    }
  });
  return model;
}

export function disposeHauptbahnhofModel(model: THREE.Group): void {
  model.removeFromParent();
  disposeStation(model, new Set());
}

export function conformHauptbahnhofToRoute(
  model: THREE.Group, ctx: WorldLayerContext, placement: StationPlacement, track: HauptbahnhofTrack
): void {
  const opposite = hauptbahnhofOppositeTrack(track);
  const ownX = hauptbahnhofTrackX(track);
  const oppositeX = hauptbahnhofTrackX(opposite);
  const extraSpacing = ctx.oppositeLaneOffsetM - ctx.activeLaneOffsetM - Math.abs(oppositeX - ownX);
  // Widen the gap between each pair while retaining the authored platform
  // clearance beside each train. Scaling the whole hall would widen that gap.
  const expandedX = (x: number) => x + extraSpacing * (
    THREE.MathUtils.smoothstep(x, -8.13, -6.46) + THREE.MathUtils.smoothstep(x, 6.46, 8.13)
  );
  const originX = expandedX(ownX);
  const direction = ownX < oppositeX ? 1 : -1;
  // Explore already lays the travelled pair. Keep the second pair from the GLB
  // and align the hall to the same route spline, including grade and curvature.
  for (const number of [track, opposite]) {
    const occupied = model.getObjectByName(`Track${number}`);
    if (occupied) occupied.visible = false;
  }
  const spanScale = undergroundHallHalfLengthM(ctx.guidewayKind, placement.station.name, ctx.stationStyleId)
    / HAUPTBAHNHOF_HALF_LENGTH_M;
  const length = ctx.route.routeLengthM;
  const centerM = placement.station.distanceM;
  const samples = new Map<number, { center: THREE.Vector3; lateral: THREE.Vector3 }>();
  const sample = (z: number) => {
    const cached = samples.get(z);
    if (cached) return cached;
    const distance = centerM + z * spanScale * direction;
    const t = THREE.MathUtils.clamp(distance / length, 0, 1);
    const center = ctx.curve.getPointAt(t);
    const overrun = distance - t * length;
    if (Math.abs(overrun) > 1e-5) center.addScaledVector(ctx.curve.getTangentAt(t), overrun);
    const result = { center, lateral: ctx.normalAt(t) };
    samples.set(z, result);
    return result;
  };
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
      const x = ctx.activeLaneOffsetM + (expandedX(positions.getX(i)) - originX) * direction;
      positions.setXYZ(i,
        THREE.MathUtils.lerp(before.center.x, after.center.x, mix) + x * lateralX,
        THREE.MathUtils.lerp(before.center.y, after.center.y, mix) + positions.getY(i) + 0.2 - HAUPTBAHNHOF_RAIL_TOP_M,
        THREE.MathUtils.lerp(before.center.z, after.center.z, mix) + x * lateralZ);
      if (normals) {
        const nx = normals.getX(i) * direction;
        const nz = normals.getZ(i) * direction;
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
