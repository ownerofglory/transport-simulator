import * as THREE from 'three';
import { loadGltfModel } from '../../engine/assets/gltfModel';
import { shortestAngleDelta } from './trafficPath';

export type RoadVehicleMaterials = Record<'paint' | 'glass' | 'headlamps' | 'taillamps' | 'cargo', THREE.Material>;

/** A semitrailer hung off the tractor's fifth wheel. Distances run along the vehicle, forward positive. */
export type TrailerRig = { pivot: THREE.Object3D; kingpinM: number; axleM: number };

export type RoadVehicleRig = {
  root: THREE.Group;
  wheels: THREE.Object3D[];
  wheelRadiusM: number;
  trailer?: TrailerRig;
  /** How far the vehicle reaches behind its origin. */
  tailM: number;
};

export const ROAD_CARS: { id: string; weight: number }[] = [
  { id: 'compact-hatchback', weight: 3 }, { id: 'family-crossover', weight: 3 },
  { id: 'supermini', weight: 2 }, { id: 'mid-size-estate', weight: 2 },
  { id: 'executive-saloon', weight: 1.5 }, { id: 'sport-saloon', weight: 1.5 },
  { id: 'passenger-van', weight: 1 }, { id: 'delivery-van', weight: 1.3 },
];
export const ROAD_TRUCKS: { id: string; weight: number }[] = [
  { id: 'city-box-truck', weight: 3 }, { id: 'construction-tipper', weight: 1 },
  { id: 'long-haul-tractor-a', weight: 1 }, { id: 'long-haul-tractor-b', weight: 1 },
];

const TRAILER_ID = 'curtain-side-semitrailer';
const TRACTOR_KINGPIN_M = -2.22;
const TRAILER_AXLE_M = -7.86; // middle of the three axles, from the kingpin
const FAR_LOD_M = 48;

const fittingsMaterial = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.42, metalness: 0.25 });
let library: THREE.Object3D | null = null;
let loading: Promise<void> | null = null;

/** Fetches the shared vehicle models once; traffic uses the procedural shapes until they arrive. */
export function loadRoadVehicleModels(): Promise<void> {
  loading ??= loadGltfModel('/data/vehicles/road-traffic.glb.gz', { keepBytes: false })
    .then(installRoadVehicleModels)
    .catch((error: unknown) => {
      loading = null;
      console.warn('Road vehicle models unavailable, keeping procedural traffic', error);
    });
  return loading;
}

export function installRoadVehicleModels(scene: THREE.Object3D | null): void {
  library = scene;
}

export function roadVehicleModelsReady(): boolean {
  return library !== null;
}

export function pickRoadVehicle(entries: { id: string; weight: number }[]): string {
  let r = Math.random() * entries.reduce((sum, entry) => sum + entry.weight, 0);
  return (entries.find(entry => (r -= entry.weight) < 0) ?? entries[0]).id;
}

/** Assembles light wrappers around the shared geometry of one vehicle, semitrailer included. */
export function buildRoadVehicle(id: string, materials: RoadVehicleMaterials): RoadVehicleRig {
  const vehicle = assemble(id, materials);
  const root = new THREE.Group();
  root.name = `Traffic vehicle (${id})`;
  root.add(vehicle.lod);
  const rig: RoadVehicleRig = { root, wheels: vehicle.wheels, wheelRadiusM: vehicle.wheelRadiusM, tailM: vehicle.tailM };
  if (id.startsWith('long-haul-tractor')) {
    const trailer = assemble(TRAILER_ID, materials);
    const pivot = new THREE.Group();
    pivot.name = 'Semitrailer';
    pivot.position.z = TRACTOR_KINGPIN_M;
    pivot.add(trailer.lod);
    root.add(pivot);
    rig.wheels.push(...trailer.wheels);
    rig.trailer = { pivot, kingpinM: TRACTOR_KINGPIN_M, axleM: TRAILER_AXLE_M };
    rig.tailM = trailer.tailM - TRACTOR_KINGPIN_M;
  }
  return rig;
}

/** Yaws the trailer so its axles stay over the road the tractor has already driven. */
export function steerTrailer(trailer: TrailerRig, root: THREE.Object3D, headingRad: number, axleX: number, axleZ: number): void {
  const kingpinX = root.position.x + Math.sin(headingRad) * trailer.kingpinM;
  const kingpinZ = root.position.z + Math.cos(headingRad) * trailer.kingpinM;
  const angle = shortestAngleDelta(headingRad, Math.atan2(kingpinX - axleX, kingpinZ - axleZ));
  trailer.pivot.rotation.y = THREE.MathUtils.clamp(angle, -1.25, 1.25);
}

function assemble(id: string, materials: RoadVehicleMaterials) {
  const source = library?.getObjectByName(id);
  if (!source) throw new Error(`Road vehicle model missing: ${id}`);
  const near = new THREE.Group();
  const far = new THREE.Group();
  const wheels: THREE.Object3D[] = [];
  let wheelRadiusM = 0.35;
  let tailM = 0;
  for (const child of source.children) {
    if (!(child instanceof THREE.Mesh)) continue;
    const part = child.name.slice(id.length + 1);
    if (part.startsWith('axle')) {
      // The right-hand wheels are turned around, so the roll sits on its own pivot.
      const pivot = new THREE.Group();
      pivot.position.copy(child.position);
      const wheel = new THREE.Mesh(child.geometry, fittingsMaterial);
      wheel.quaternion.copy(child.quaternion);
      pivot.add(wheel);
      near.add(pivot);
      wheels.push(pivot);
      wheelRadiusM = child.position.y;
      continue;
    }
    const [level, group] = part.split('-');
    const mesh = new THREE.Mesh(child.geometry, materials[group as keyof RoadVehicleMaterials] ?? fittingsMaterial);
    mesh.name = part;
    if (level === 'near') {
      mesh.castShadow = group === 'paint' || group === 'cargo' || group === 'glass';
      child.geometry.boundingBox ?? child.geometry.computeBoundingBox();
      tailM = Math.max(tailM, -child.geometry.boundingBox!.min.z);
    }
    (level === 'near' ? near : far).add(mesh);
  }
  const lod = new THREE.LOD();
  lod.addLevel(near, 0);
  lod.addLevel(far, FAR_LOD_M, 0.1);
  return { lod, wheels, wheelRadiusM, tailM };
}
