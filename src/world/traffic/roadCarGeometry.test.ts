import * as THREE from 'three';
import { describe, expect, it, vi } from 'vitest';
import { roadCarGeometries } from './roadCarGeometry';
import { animateTrafficRig, setTrafficLampsOn, setTrafficWeather, TRAFFIC_KINDS } from './trafficVehicleKinds';

describe('road traffic cars', () => {
  it('uses shared badge-free shells with wheel clearance, lamps and different silhouettes', () => {
    const car = TRAFFIC_KINDS.find(kind => kind.id === 'car')!;
    const random = vi.spyOn(Math, 'random');
    try {
      expect(roadCarGeometries.length).toBeGreaterThanOrEqual(3);
      roadCarGeometries.forEach((variant, i) => {
        random.mockReturnValue((i + .5) / roadCarGeometries.length);
        const first = car.buildRig(), second = car.buildRig();
        expect(first.root.name).toContain(variant.name);
        expect(first.wheels).toHaveLength(4);
        const body = first.root.getObjectByName('Painted body, fenders and mirrors') as THREE.Mesh;
        const secondBody = second.root.getObjectByName(body.name) as THREE.Mesh;
        expect(body.geometry).toBe(variant.paint);
        expect(body.material).toBe(secondBody.material);
        body.geometry.computeBoundingBox();
        expect(body.geometry.boundingBox!.min.y).toBeGreaterThan(.1);
        expect(body.geometry.boundingBox!.max.y).toBeLessThan(1.7);
        expect(first.root.children.some(child => /badge|logo/i.test(child.name))).toBe(false);
        for (const wheel of first.wheels) {
          expect(wheel.position.y).toBeCloseTo(first.wheelRadiusM);
          const probe = new THREE.Raycaster(new THREE.Vector3(Math.sign(wheel.position.x) * 2, wheel.position.y + .03, wheel.position.z),
            new THREE.Vector3(-Math.sign(wheel.position.x),0,0),0,1.3);
          expect(probe.intersectObject(body)).toHaveLength(0);
        }
        animateTrafficRig(first, first.wheelRadiusM * Math.PI);
        expect(first.wheels.every(wheel => wheel.rotation.x === Math.PI)).toBe(true);
      });
    } finally {
      random.mockRestore();
    }
  });

  it('keeps paint colors, rain response and day-night lighting on pooled cars', () => {
    const kind = TRAFFIC_KINDS.find(kind => kind.id === 'car')!;
    const random = vi.spyOn(Math, 'random');
    try {
      const first = kind.buildRig();
      const mesh = (name: string) => first.root.getObjectByName(name) as THREE.Mesh<THREE.BufferGeometry, THREE.MeshPhysicalMaterial>;
      random.mockReturnValue(.0);
      const dark = kind.buildRig().root.getObjectByName('Painted body, fenders and mirrors') as THREE.Mesh;
      random.mockReturnValue(.5);
      const light = kind.buildRig().root.getObjectByName('Painted body, fenders and mirrors') as THREE.Mesh;
      expect(dark.material).not.toBe(light.material);
      setTrafficWeather('rain');
      expect(mesh('Painted body, fenders and mirrors').material.roughness).toBe(.16);
      setTrafficLampsOn(true);
      expect(mesh('Headlamp lenses').material.emissiveIntensity).toBeGreaterThan(0);
      expect(mesh('Tail lamp lenses').material.emissiveIntensity).toBeGreaterThan(0);
      setTrafficLampsOn(false);
      expect(mesh('Headlamp lenses').material.emissiveIntensity).toBe(0);
    } finally {
      setTrafficLampsOn(false);
      setTrafficWeather('clear');
      random.mockRestore();
    }
  });
});
