import * as THREE from 'three';
import type { VehicleInstance } from './types';
import type { VehicleDefinition } from './VehicleDefinition';

export type VehicleModelAsset = {
  path: string;
  matches: (definition: VehicleDefinition) => boolean;
  install: (vehicle: VehicleInstance, model: THREE.Group, definition: VehicleDefinition,
    display: THREE.MeshBasicMaterial, previousParts: THREE.Object3D[]) => boolean;
};

export { loadGltfModel as loadVehicleModel } from '../engine/assets/gltfModel';

export function disposeVehicleParts(objects: readonly THREE.Object3D[], retain: readonly THREE.Material[] = []): void {
  const geometries = new Set<THREE.BufferGeometry>();
  const materials = new Set<THREE.Material>();
  const textures = new Set<THREE.Texture>();
  const retainedTextures = new Set(retain.flatMap(material => Object.values(material).filter(value => value instanceof THREE.Texture)));
  for (const object of objects) object.traverse(child => {
    if (child instanceof THREE.InstancedMesh) child.dispose();
    if (child instanceof THREE.Light) child.dispose();
    if (!(child instanceof THREE.Mesh)) return;
    geometries.add(child.geometry);
    for (const material of Array.isArray(child.material) ? child.material : [child.material]) {
      if (retain.includes(material)) continue;
      materials.add(material);
      for (const value of Object.values(material)) {
        if (value instanceof THREE.Texture && !retainedTextures.has(value)) textures.add(value);
      }
    }
  });
  for (const resource of [...geometries, ...materials, ...textures]) resource.dispose();
}

export function collectVehicleParts(vehicle: VehicleInstance): THREE.Object3D[] {
  return [
    ...vehicle.root.children.filter(child => !vehicle.cars.some(car => car === child)),
    ...vehicle.cars.flatMap(car => car.children)
  ];
}
