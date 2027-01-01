import { expect, it } from 'vitest';
import * as THREE from 'three';
import { StreetBuildings } from './StreetBuildings';

it('keeps an irregular mapped footprint and height with detailed high-rise elevations', () => {
  const footprint = [[0, 0], [24, 0], [24, 5], [30, 5], [30, 16], [0, 16], [0, 0]]
    .map(([x, z]) => new THREE.Vector3(x, 0, z));
  for (const ring of [footprint, [...footprint].reverse()]) {
    const batch = new StreetBuildings();
    batch.addFreiberg(ring, 100, 45, 0, 99);
    const target = new THREE.Group();
    batch.mount(target);
    expect(target.children).toHaveLength(1);
    const mesh = target.children[0].children[0] as THREE.Mesh;
    const geometry = mesh.geometry;
    const bounds = new THREE.Box3().setFromObject(target);
    expect(bounds.min.y).toBeCloseTo(99);
    expect(bounds.max.y).toBeCloseTo(145);
    expect(bounds.min.x).toBeGreaterThan(-0.5);
    expect(bounds.max.x).toBeLessThan(30.5);
    expect(bounds.min.z).toBeGreaterThan(-0.5);
    expect(bounds.max.z).toBeLessThan(16.5);
    expect(geometry.getAttribute('position').count).toBeGreaterThan(1000);
    geometry.dispose();
    (mesh.material as THREE.Material).dispose();
  }
});
