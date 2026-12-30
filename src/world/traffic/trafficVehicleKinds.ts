import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { axleCylinder, pick } from './trafficMeshUtils';
import type { WeatherKind } from '../weather';
import { roadCarGeometries } from './roadCarGeometry';
import { buildRoadVehicle, pickRoadVehicle, ROAD_CARS, ROAD_TRUCKS, roadVehicleModelsReady, type RoadVehicleMaterials, type RoadVehicleRig, type TrailerRig } from './roadVehicleModels';
import { roadTruckGeometry, TRUCK_WHEEL_RADIUS_M, truckWheelPositions } from './roadTruckGeometry';

export type TrafficKind = 'car' | 'truck' | 'cyclist';

/**
 * A built vehicle plus the handles needed to animate it. Everything here is
 * created once per spawned/pooled vehicle; the per-frame work is only writing
 * `rotation` on these existing nodes.
 */
export type TrafficRig = {
  root: THREE.Object3D;
  /** Spun about their own axle from distance travelled, so wheels never skid. */
  wheels: THREE.Object3D[];
  wheelRadiusM: number;
  /** Cyclist legs, cycled with the wheels. */
  cranks: THREE.Object3D[];
  trailer?: TrailerRig;
  /** How far the vehicle reaches behind its origin, where that matters for spacing. */
  tailM?: number;
  /** Built before the detailed models arrived; replaced instead of reused. */
  standIn?: boolean;
};

export type TrafficKindSpec = {
  id: TrafficKind;
  weight: number; // relative spawn frequency
  minSpeedMps: number;
  maxSpeedMps: number;
  /** ORS routing profile this kind is routed with (e.g. `driving-hgv` keeps trucks off weight-restricted roads). */
  profile: string;
  buildRig(): TrafficRig;
};

// Geometries and materials are module singletons, built once and shared by every
// spawned/pooled vehicle of a kind — spawning only ever creates cheap
// Group/Mesh wrappers around them, never new geometry or materials.

const glassMaterial = new THREE.MeshStandardMaterial({ color: 0x141b24, roughness: 0.12, metalness: 0.6 });
const tyreMaterial = new THREE.MeshStandardMaterial({ color: 0x14161a, roughness: 0.95 });
const rimMaterial = new THREE.MeshStandardMaterial({ color: 0xb8bcc2, roughness: 0.35, metalness: 0.8 });
const trimMaterial = new THREE.MeshStandardMaterial({ color: 0x33383f, roughness: 0.7 });
const plateMaterial = new THREE.MeshStandardMaterial({ color: 0xe5e8e7, roughness: 0.48 });
// Lamp materials are shared, so the day/night flip below recolours every vehicle
// on the road in two writes instead of walking the scene graph.
const headlampMaterial = new THREE.MeshStandardMaterial({ color: 0xf6f2e2, emissive: 0xfff0c2, emissiveIntensity: 0 });
const taillampMaterial = new THREE.MeshStandardMaterial({ color: 0x8e1c1c, emissive: 0xff2a1a, emissiveIntensity: 0 });

/** Turns every road vehicle's lamps on/off with the world's daylight factor. */
export function setTrafficLampsOn(on: boolean): void {
  headlampMaterial.emissiveIntensity = on ? 1.4 : 0;
  taillampMaterial.emissiveIntensity = on ? 0.9 : 0;
}

/** Shared finishes respond to rain without touching every pooled vehicle. */
export function setTrafficWeather(kind: WeatherKind): void {
  const wet = kind === 'rain' || kind === 'thunder';
  for (const material of carBodyMaterials) {
    material.roughness = wet ? 0.16 : 0.3;
    material.clearcoat = wet ? 1 : 0.65;
    material.clearcoatRoughness = wet ? 0.1 : 0.23;
  }
  for (const material of truckCabMaterials) material.roughness = wet ? 0.22 : 0.45;
  for (const material of truckBoxMaterials) material.roughness = wet ? 0.43 : 0.72;
  for (const material of bikeFrameMaterials) material.roughness = wet ? 0.18 : 0.35;
  glassMaterial.roughness = wet ? 0.07 : 0.12;
}

const carBodyMaterials = [0xb4b8bd, 0x1c1f26, 0x8b1e1e, 0x27436b, 0xe8e2d0, 0x4a4f57, 0x2f5d4a, 0xc9a227, 0xeceeee].map(
  (color) => new THREE.MeshPhysicalMaterial({ color, roughness: 0.3, metalness: 0.25, clearcoat: 0.65, clearcoatRoughness: 0.23 })
);

function alloyWheel(radius: number, width: number): THREE.BufferGeometry {
  const parts: THREE.BufferGeometry[] = [axleCylinder(radius * 0.19, width + 0.025, 12)];
  for (const side of [-1, 1]) {
    parts.push(new THREE.TorusGeometry(radius * 0.58, 0.018, 6, 20).rotateY(Math.PI / 2).translate(side * (width / 2 + 0.012), 0, 0));
    for (let i = 0; i < 5; i++) {
      parts.push(new THREE.BoxGeometry(0.025, radius * 0.49, 0.034)
        .translate(0, radius * 0.32, 0).rotateX(i * Math.PI * 2 / 5).translate(side * (width / 2 + 0.012), 0, 0));
    }
  }
  const result = mergeGeometries(parts, false)!;
  parts.forEach(part => part.dispose());
  return result;
}

const CAR_VARIANTS = roadCarGeometries.map(geometry => ({
  ...geometry,
  tyreGeometry: axleCylinder(geometry.wheelRadiusM, geometry.wheelWidthM, 20),
  rimGeometry: alloyWheel(geometry.wheelRadiusM, geometry.wheelWidthM),
}));

function makeWheel(tyre: THREE.BufferGeometry, rim: THREE.BufferGeometry): THREE.Group {
  const wheel = new THREE.Group();
  wheel.add(new THREE.Mesh(tyre, tyreMaterial), new THREE.Mesh(rim, rimMaterial));
  return wheel;
}

const vanWhite = carBodyMaterials[carBodyMaterials.length - 1];

function modelRig(id: string, paint: THREE.Material): TrafficRig {
  const materials: RoadVehicleMaterials = {
    paint, cargo: pick(truckBoxMaterials), glass: glassMaterial, headlamps: headlampMaterial, taillamps: taillampMaterial
  };
  const rig: RoadVehicleRig = buildRoadVehicle(id, materials);
  return { ...rig, cranks: [] };
}

function buildCar(): TrafficRig {
  if (roadVehicleModelsReady()) {
    const id = pickRoadVehicle(ROAD_CARS);
    // Delivery vans on German roads are overwhelmingly white.
    return modelRig(id, id === 'delivery-van' && Math.random() < 0.7 ? vanWhite : pick(carBodyMaterials));
  }
  const variant = pick(CAR_VARIANTS);
  const root = new THREE.Group();
  root.name = `Traffic car (${variant.name})`;

  for (const [geometry, material, name] of [
    [variant.paint, pick(carBodyMaterials), 'Painted body, fenders and mirrors'],
    [variant.glass, glassMaterial, 'Curved windscreen and side glazing'],
    [variant.trim, trimMaterial, 'Grilles, seams and wheel well trim'],
    [variant.metal, rimMaterial, 'Grille slats, mirror faces and handles'],
    [variant.plate, plateMaterial, 'Blank registration plates'],
    [variant.headlamps, headlampMaterial, 'Headlamp lenses'],
    [variant.taillamps, taillampMaterial, 'Tail lamp lenses'],
  ] as const) {
    const mesh = new THREE.Mesh(geometry, material);
    mesh.name = name;
    mesh.castShadow = geometry === variant.paint || geometry === variant.glass;
    root.add(mesh);
  }

  const wheels: THREE.Object3D[] = [];
  for (const [x, z] of variant.wheelPositions) {
    const wheel = makeWheel(variant.tyreGeometry, variant.rimGeometry);
    wheel.position.set(x, variant.wheelRadiusM, z);
    root.add(wheel);
    wheels.push(wheel);
  }
  return { root, wheels, wheelRadiusM: variant.wheelRadiusM, cranks: [], standIn: true };
}

// ---------------------------------------------------------------------------
// Truck

const truckCabMaterials = [0xc8d1d8, 0x385676, 0xba7c39, 0x923138, 0x3e665c].map(
  (color) => new THREE.MeshStandardMaterial({ color, roughness: 0.45, metalness: 0.3 })
);
const truckBoxMaterials = [0x46525e, 0x82858a, 0xc8cdd2].map(
  (color) => new THREE.MeshStandardMaterial({ color, roughness: 0.72 })
);

const truckAccentMaterial = new THREE.MeshStandardMaterial({ color: 0x4e8ca9, metalness: .34, roughness: .42 });

function buildTruck(): TrafficRig {
  if (roadVehicleModelsReady()) return modelRig(pickRoadVehicle(ROAD_TRUCKS), pick(truckCabMaterials));
  const root = new THREE.Group();
  root.name = 'Traffic truck (aerodynamic cab-over)';
  const model = roadTruckGeometry;
  for (const [geometry, material, name] of [
    [model.cab, pick(truckCabMaterials), 'Sculpted cab and roof fairing'],
    [model.cargo, pick(truckBoxMaterials), 'Framed cargo body'],
    [model.glass, glassMaterial, 'Raked cab glass'],
    [model.trim, trimMaterial, 'Grille, chassis and cargo door panels'],
    [model.metal, rimMaterial, 'Grille slats, steps and cargo hardware'],
    [model.accent, truckAccentMaterial, 'Cab and cargo accent strip'],
    [model.plates, plateMaterial, 'Blank registration plates'],
    [model.headlamps, headlampMaterial, 'Truck headlamp lenses'],
    [model.taillamps, taillampMaterial, 'Truck tail lamp lenses'],
  ] as const) {
    const mesh = new THREE.Mesh(geometry, material);
    mesh.name = name;
    mesh.castShadow = geometry === model.cab || geometry === model.cargo;
    root.add(mesh);
  }

  const wheels = truckWheelPositions.map(([x, z]) => {
    const wheel = makeWheel(model.tyre, model.rim);
    wheel.position.set(x, TRUCK_WHEEL_RADIUS_M, z);
    root.add(wheel);
    return wheel;
  });
  return { root, wheels, wheelRadiusM: TRUCK_WHEEL_RADIUS_M, cranks: [], standIn: true };
}

// ---------------------------------------------------------------------------
// Cyclist

const CYCLIST_LEG_REST_RAD = 0.24; // legs hang down and a little forward, toward the pedals
const BIKE_WHEEL_RADIUS_M = 0.34;
const BIKE_WHEEL_BASE_M = 0.53; // wheel centres fore/aft of the model origin
const bikeWheelGeometry = new THREE.TorusGeometry(BIKE_WHEEL_RADIUS_M, 0.028, 6, 16);
bikeWheelGeometry.rotateY(Math.PI / 2); // torus lies in its own XY plane; face it along the bike
const bikeSpokeGeometry = (() => {
  const parts: THREE.BufferGeometry[] = [];
  for (let index = 0; index < 12; index++) {
    parts.push(new THREE.BoxGeometry(0.006, BIKE_WHEEL_RADIUS_M * 0.85, 0.006)
      .translate(0, BIKE_WHEEL_RADIUS_M * 0.46, 0)
      .rotateX(index * Math.PI / 6));
  }
  const result = mergeGeometries(parts, false)!;
  parts.forEach(part => part.dispose());
  return result;
})();
const bikeHubGeometry = axleCylinder(0.035, 0.08, 6);
const bikeHelmetGeometry = new THREE.SphereGeometry(0.127, 12, 8, 0, Math.PI * 2, 0, Math.PI * 0.57);
const bikeBarGeometry = axleCylinder(0.022, 0.42, 6);
// Unit-height tubes, stretched with scale.y to span two points.
const bikeTubeGeometry = new THREE.CylinderGeometry(0.026, 0.026, 1, 6);
const riderArmGeometry = new THREE.CylinderGeometry(0.048, 0.048, 1, 6);
const riderTorsoGeometry = new THREE.CapsuleGeometry(0.16, 0.34, 3, 8);
const riderHeadGeometry = new THREE.SphereGeometry(0.115, 10, 8);
const riderLegGeometry = new THREE.CapsuleGeometry(0.065, 0.36, 3, 6);
const bikeFrameMaterials = [0xc23b3b, 0x2f6b3a, 0x2c2c2c, 0xd4a72c, 0x2a5b8c].map(
  (color) => new THREE.MeshStandardMaterial({ color, roughness: 0.35, metalness: 0.5 })
);
const riderMaterials = [0x3a4a5c, 0xb5432f, 0x2f6b3a, 0x4a4f57, 0xd4a72c].map(
  (color) => new THREE.MeshStandardMaterial({ color, roughness: 0.7 })
);
const skinMaterials = [0xd8ad85, 0xb07a4f, 0x8a5a34, 0xf0c9a4, 0x6b4423].map(
  (color) => new THREE.MeshStandardMaterial({ color, roughness: 0.8 })
);

// Bike geometry, in the (z, y) side plane. Everything else is hung off these.
const BOTTOM_BRACKET: [number, number] = [0, 0.29];
const SEAT_TOP: [number, number] = [-0.16, 0.78];
const BAR_TOP: [number, number] = [0.42, 0.82];
const HIP: [number, number] = [-0.13, 0.82];
const SHOULDER: [number, number] = [0.14, 1.12];

/**
 * A unit-height tube stretched and tilted to span two points of the bike's side
 * plane, optionally offset sideways (for the paired arms).
 */
function spanTube(
  geometry: THREE.BufferGeometry,
  material: THREE.Material,
  from: [number, number],
  to: [number, number],
  x = 0
): THREE.Mesh {
  const tube = new THREE.Mesh(geometry, material);
  const dz = to[0] - from[0];
  const dy = to[1] - from[1];
  tube.scale.y = Math.hypot(dz, dy);
  tube.position.set(x, (from[1] + to[1]) / 2, (from[0] + to[0]) / 2);
  // The tube's own axis is +Y; tip it in the ZY plane to point from→to.
  tube.rotation.x = Math.atan2(dz, dy);
  return tube;
}

function buildCyclist(): TrafficRig {
  const root = new THREE.Group();
  root.name = 'Traffic cyclist';
  const frameMaterial = pick(bikeFrameMaterials);
  const riderMaterial = pick(riderMaterials);
  const skinMaterial = pick(skinMaterials);

  const rearHub: [number, number] = [-BIKE_WHEEL_BASE_M, BIKE_WHEEL_RADIUS_M];
  const frontHub: [number, number] = [BIKE_WHEEL_BASE_M, BIKE_WHEEL_RADIUS_M];
  root.add(
    spanTube(bikeTubeGeometry, frameMaterial, BOTTOM_BRACKET, SEAT_TOP),
    spanTube(bikeTubeGeometry, frameMaterial, BOTTOM_BRACKET, BAR_TOP),
    spanTube(bikeTubeGeometry, frameMaterial, SEAT_TOP, BAR_TOP),
    spanTube(bikeTubeGeometry, frameMaterial, BOTTOM_BRACKET, rearHub),
    spanTube(bikeTubeGeometry, frameMaterial, SEAT_TOP, rearHub),
    spanTube(bikeTubeGeometry, frameMaterial, BAR_TOP, frontHub)
  );
  const handlebar = new THREE.Mesh(bikeBarGeometry, trimMaterial);
  handlebar.position.set(0, BAR_TOP[1], BAR_TOP[0]);
  root.add(handlebar);

  // Torso spans hip→shoulder, so the rider leans onto the bars by construction
  // rather than by a guessed rotation.
  const torso = new THREE.Mesh(riderTorsoGeometry, riderMaterial);
  torso.castShadow = true;
  torso.position.set(0, (HIP[1] + SHOULDER[1]) / 2, (HIP[0] + SHOULDER[0]) / 2);
  torso.rotation.x = Math.atan2(SHOULDER[0] - HIP[0], SHOULDER[1] - HIP[1]);
  const head = new THREE.Mesh(riderHeadGeometry, skinMaterial);
  head.position.set(0, SHOULDER[1] + 0.11, SHOULDER[0] + 0.09);
  root.add(torso, head);
  const helmet = new THREE.Mesh(bikeHelmetGeometry, frameMaterial);
  helmet.position.set(0, head.position.y + 0.015, head.position.z);
  helmet.castShadow = true;
  root.add(helmet);
  for (const x of [0.13, -0.13]) {
    root.add(spanTube(riderArmGeometry, riderMaterial, SHOULDER, [BAR_TOP[0] - 0.02, BAR_TOP[1] + 0.03], x));
  }

  // Legs pivot at the hip and swing; a real pedal circle would need IK, and at
  // street distance the swing alone reads as pedalling.
  const cranks: THREE.Object3D[] = [];
  for (const x of [0.085, -0.085]) {
    const crank = new THREE.Group();
    crank.position.set(x, HIP[1], HIP[0]);
    const leg = new THREE.Mesh(riderLegGeometry, riderMaterial);
    leg.position.y = -0.25;
    crank.add(leg);
    // Rest pose points the legs down and slightly forward, toward the pedals.
    crank.rotation.x = CYCLIST_LEG_REST_RAD;
    root.add(crank);
    cranks.push(crank);
  }

  const wheels: THREE.Object3D[] = [];
  for (const z of [BIKE_WHEEL_BASE_M, -BIKE_WHEEL_BASE_M]) {
    const wheel = new THREE.Group();
    wheel.add(new THREE.Mesh(bikeWheelGeometry, tyreMaterial), new THREE.Mesh(bikeSpokeGeometry, rimMaterial), new THREE.Mesh(bikeHubGeometry, rimMaterial));
    wheel.position.set(0, BIKE_WHEEL_RADIUS_M, z);
    root.add(wheel);
    wheels.push(wheel);
  }
  return { root, wheels, wheelRadiusM: BIKE_WHEEL_RADIUS_M, cranks };
}

/**
 * Rolls a rig's wheels (and a cyclist's legs) for the distance it has travelled.
 * Driven by distance rather than time so wheels always match ground speed.
 */
export function animateTrafficRig(rig: TrafficRig, distanceM: number): void {
  const spin = distanceM / rig.wheelRadiusM;
  for (const wheel of rig.wheels) wheel.rotation.x = spin;
  // Legs swing about their seated rest pose, half a cycle apart, at the crank's
  // own rate — a bike's gearing turns the pedals far slower than the wheel.
  const pedal = spin * 0.32;
  for (let i = 0; i < rig.cranks.length; i++) {
    rig.cranks[i].rotation.x = CYCLIST_LEG_REST_RAD + Math.sin(pedal + i * Math.PI) * 0.42;
  }
}

export const TRAFFIC_KINDS: TrafficKindSpec[] = [
  { id: 'car', weight: 0.68, minSpeedMps: 8, maxSpeedMps: 13, profile: 'driving-car', buildRig: buildCar },
  { id: 'truck', weight: 0.14, minSpeedMps: 6, maxSpeedMps: 10, profile: 'driving-hgv', buildRig: buildTruck },
  { id: 'cyclist', weight: 0.18, minSpeedMps: 3.5, maxSpeedMps: 5.5, profile: 'cycling-regular', buildRig: buildCyclist }
];

export function pickWeightedKind(): TrafficKindSpec {
  const total = TRAFFIC_KINDS.reduce((sum, k) => sum + k.weight, 0);
  let r = Math.random() * total;
  for (const kind of TRAFFIC_KINDS) {
    if (r < kind.weight) return kind;
    r -= kind.weight;
  }
  return TRAFFIC_KINDS[0];
}
