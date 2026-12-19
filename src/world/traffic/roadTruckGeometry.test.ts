import * as THREE from 'three';
import { expect, it } from 'vitest';
import { animateTrafficRig, setTrafficLampsOn, setTrafficWeather, TRAFFIC_KINDS } from './trafficVehicleKinds';

it('keeps the truck within its street footprint with shared meshes, rolling axles and traffic lights', () => {
  const truck = TRAFFIC_KINDS.find(kind => kind.id === 'truck')!;
  const rig = truck.buildRig();
  const next = truck.buildRig();
  const bounds = new THREE.Box3().setFromObject(rig.root);
  expect(truck.profile).toBe('driving-hgv');
  expect(bounds.min.y).toBeCloseTo(0);
  expect(bounds.max.z - bounds.min.z).toBeLessThan(8);
  expect(rig.wheels).toHaveLength(6);
  animateTrafficRig(rig, rig.wheelRadiusM * Math.PI);
  expect(rig.wheels.map(wheel => wheel.rotation.x)).toEqual(Array(6).fill(Math.PI));
  const mesh = (name: string) =>
    rig.root.getObjectByName(name) as THREE.Mesh<THREE.BufferGeometry, THREE.MeshStandardMaterial>;
  const cab = mesh('Sculpted cab and roof fairing');
  const cargo = mesh('Framed cargo body');
  expect(cab.geometry).toBe((next.root.getObjectByName(cab.name) as THREE.Mesh).geometry);
  expect(cargo.geometry).toBe((next.root.getObjectByName(cargo.name) as THREE.Mesh).geometry);
  try {
    setTrafficWeather('rain');
    expect(cab.material.roughness).toBe(.22);
    expect(cargo.material.roughness).toBe(.43);
    for (const on of [true, false]) {
      setTrafficLampsOn(on);
      expect(mesh('Truck headlamp lenses').material.emissiveIntensity > 0).toBe(on);
      expect(mesh('Truck tail lamp lenses').material.emissiveIntensity > 0).toBe(on);
    }
  } finally {
    setTrafficLampsOn(false);
    setTrafficWeather('clear');
  }
});
