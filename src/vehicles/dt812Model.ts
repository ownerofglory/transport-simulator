import * as THREE from 'three';
import { addCabinLight, addExteriorLightThrow, makeExteriorLightRig, makeSetExteriorLightsOn } from './parts';
import { makeLabelTexture } from '../labels';
import { makeSsbSurfaceTexture } from './surfaceTextures';
import type { VehicleDefinition } from './VehicleDefinition';
import type { VehicleInstance } from './types';
import { registerInteriorFloor, registerSeatAnchors, type InteriorSeatAnchor } from './interiorSeating';

const ASSET = '/data/vehicles/dt812.glb.gz';
// Match the existing vehicle positions and braking/platform clearances.
const LENGTH_SCALE = 19.9 / 19.532;
let download: Promise<ArrayBuffer> | undefined;

export function usesDt812Asset(definition: VehicleDefinition): boolean {
  return definition.cityId === 'stuttgart' && definition.vehicleKind === 'stadtbahn' &&
    (!definition.vehicleDesignId || definition.vehicleDesignId === 'stuttgart-dt8-tango');
}

export async function loadDt812Asset(): Promise<THREE.Group> {
  download ??= (async () => {
    const response = await fetch(ASSET);
    if (!response.ok || !response.body) throw new Error('DT8.12 vehicle asset unavailable');
    const decoded = response.headers.get('content-encoding') === 'gzip'
      ? response.body : response.body.pipeThrough(new DecompressionStream('gzip'));
    return new Response(decoded).arrayBuffer();
  })().catch((error: unknown) => {
    download = undefined;
    throw error;
  });
  const [{ GLTFLoader }, bytes] = await Promise.all([import('three/addons/loaders/GLTFLoader.js'), download]);
  const { scene } = await new GLTFLoader().parseAsync(bytes, '');
  return scene;
}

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

function applySeatFabric(material: THREE.MeshStandardMaterial, texture: THREE.Texture): void {
  if (material.map) return;
  material.map = texture;
  material.color.set(0xffffff);
  material.needsUpdate = true;
}

function projectFabricUvs(geometry: THREE.BufferGeometry): void {
  if (geometry.hasAttribute('uv')) return;
  const position = geometry.getAttribute('position');
  const normal = geometry.getAttribute('normal');
  const uv = new Float32Array(position.count * 2);
  for (let i = 0; i < position.count; i++) {
    uv[2 * i] = position.getX(i) * 4;
    uv[2 * i + 1] = (Math.abs(normal.getY(i)) > Math.abs(normal.getZ(i))
      ? position.getZ(i) : position.getY(i)) * 4;
  }
  geometry.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
}

export function collectVehicleParts(vehicle: VehicleInstance): THREE.Object3D[] {
  return [
    ...vehicle.root.children.filter(child => !vehicle.cars.some(car => car === child)),
    ...vehicle.cars.flatMap(car => car.children)
  ];
}

export function installDt812Asset(
  vehicle: VehicleInstance,
  asset: THREE.Group,
  definition: VehicleDefinition,
  display: THREE.MeshBasicMaterial,
  previousParts = collectVehicleParts(vehicle),
): boolean {
  const source = ['car0', 'car1', 'gangway'].map(name => asset.getObjectByName(name));
  if (source.some(part => !part) || ![2, 4].includes(vehicle.cars.length) ||
      source.slice(0, 2).some(car => car!.children.filter(child => child.name.startsWith('door')).length !== 8)) return false;
  const [first, second, joint] = source as THREE.Object3D[];
  const rig = makeExteriorLightRig();
  const paint = vehicle.exteriorPaintMaterials ?? [];
  const glass = vehicle.glassMaterial;
  const layout = vehicle.cars.map((_, i) => (i % 2 ? second : first).clone(true));
  const connections: THREE.Object3D[] = [];
  const doors: VehicleInstance['doors'] = [];
  const signs: THREE.Mesh[] = [];
  const release = new Set<THREE.Material>();
  const cabinDiffusers = new Set<THREE.MeshStandardMaterial>();
  const fabricTexture = makeSsbSurfaceTexture('fabric');
  const screenGeometry = new THREE.PlaneGeometry(0.52, 0.225);
  const routeSign = new THREE.MeshBasicMaterial({
    map: makeLabelTexture(`${definition.line} ${definition.destination}`, { width: 768, height: 128, bg: '#10151a', fg: '#ffbd40' }),
    toneMapped: false,
  });
  const lampMaterials = [-1, 1].map(direction => new THREE.MeshStandardMaterial({
    color: direction > 0 ? 0xf6ebdc : 0x7d1715,
    emissive: direction > 0 ? 0xffe6b4 : 0xc42219,
    roughness: 0.3,
  }));
  rig.headLampMaterials.push(lampMaterials[1]);
  rig.tailLampMaterials.push(lampMaterials[0]);
  for (const [i, car] of layout.entries()) {
    const direction = i % 2 ? 1 : -1;
    car.scale.z = LENGTH_SCALE;
    for (const child of [...car.children]) {
      if (child.name.startsWith('door')) {
        const slideDirection = child.userData.slideDirection;
        if (slideDirection === -1 || slideDirection === 1) {
          const group = new THREE.Group();
          child.removeFromParent();
          group.add(child);
          car.add(group);
          const side = new THREE.Box3().setFromObject(child).min.x > 0 ? 1 : -1;
          doors.push({ group, closedZ: 0, direction: slideDirection, slideOutM: side * 0.065 });
        }
      }
      if (child.name.startsWith('screen')) {
        const screen = new THREE.Mesh(screenGeometry, display);
        screen.position.copy(child.position);
        if (child.userData.facing < 0) screen.rotation.y = Math.PI;
        car.add(screen);
      }
    }
    const sign = new THREE.Mesh(new THREE.PlaneGeometry(1.48, 0.235), routeSign);
    sign.position.set(0, 3.005, direction * 8.59);
    sign.rotation.set(-0.41, direction < 0 ? Math.PI : 0, 0, 'YXZ');
    car.add(sign);
    signs.push(sign);
    addCabinLight(rig, car, 2.86, 0);
    car.traverse(o => {
      if (!(o instanceof THREE.Mesh) || !(o.material instanceof THREE.MeshStandardMaterial)) return;
      const material = o.material;
      if (o.name.startsWith('lamp') && (i === 0 || i === layout.length - 1)) {
        o.material = lampMaterials[direction > 0 ? 1 : 0];
      } else if (material.transparent && glass) {
        o.material = glass;
      } else if (material.name.startsWith('SSB · yellow paint') && paint[0]) {
        o.material = paint[0];
      } else if (material.name.startsWith('SSB · door paint') && paint[1]) {
        o.material = paint[1];
      }
      if (material !== o.material) release.add(material);
      if (material.name.startsWith('Warm-white light')) cabinDiffusers.add(material);
      if (material.name.startsWith('Blue patterned moquette')) {
        projectFabricUvs(o.geometry);
        applySeatFabric(material, fabricTexture);
      }
      o.castShadow = !o.material.transparent;
      o.receiveShadow = !o.material.transparent;
    });
  }

  // Passengers can have boarded while the asset downloaded. Only remove the
  // original visual parts captured before loading began.
  for (const child of previousParts) child.removeFromParent();
  for (const [i, car] of vehicle.cars.entries()) {
    car.add(layout[i]);
    car.userData.centerOffsetM ??= car.position.z;
    car.userData.interiorSeating = undefined;
    registerInteriorFloor(car, 1);
    const anchors = layout[i].userData.seatAnchors as InteriorSeatAnchor[] | undefined;
    registerSeatAnchors(car, (anchors ?? []).map(anchor => ({ ...anchor, z: anchor.z * LENGTH_SCALE })));
    const direction = i % 2 ? 1 : -1;
    car.userData.passengerCameraLocal = [0.025, 2.34, direction * 3.0];
    car.userData.passengerLookAtLocal = [0, 2.24, -direction * 20.0];
    car.userData.cabCameraLocal = [direction * 0.29, 2.24, direction * 7.44];
    if (i % 2 === 0) {
      const connection = joint.clone(true);
      connection.scale.z = LENGTH_SCALE;
      vehicle.root.add(connection);
      connections.push(connection);
    }
  }
  // Match each bellows to the adjacent cars. The couplers between units remain separate.
  const a = new THREE.Vector3(), b = new THREE.Vector3();
  vehicle.updateConnections = () => {
    for (let i = 0; i < connections.length; i++) {
      const connection = connections[i];
      const left = vehicle.cars[2 * i], right = vehicle.cars[2 * i + 1];
      a.set(0, 0, 9.95).applyQuaternion(left.quaternion).add(left.position);
      b.set(0, 0, -9.95).applyQuaternion(right.quaternion).add(right.position);
      connection.position.copy(a).lerp(b, 0.5);
      connection.quaternion.copy(left.quaternion).slerp(right.quaternion, 0.5);
    }
  };
  vehicle.updateConnections();
  vehicle.doors.splice(0, vehicle.doors.length, ...doors);
  vehicle.cabDisplays.splice(0, vehicle.cabDisplays.length, ...signs);
  vehicle.cabShells.length = 0;
  vehicle.passengerShells.length = 0;
  vehicle.windowBands.length = 0;
  for (const material of release) {
    // The white lens material also appears in some fixed trim.
    if (!layout.some(car => car.getObjectsByProperty('material', material).length)) material.dispose();
  }
  addExteriorLightThrow(vehicle.root, rig, vehicle.trainHalfLengthM, 1.18);
  const setLamps = makeSetExteriorLightsOn(rig);
  vehicle.setExteriorLightsOn = (on) => {
    setLamps?.(on);
    for (const diffuser of cabinDiffusers) diffuser.emissiveIntensity = on ? 2.3 : 0.65;
  };
  return true;
}
