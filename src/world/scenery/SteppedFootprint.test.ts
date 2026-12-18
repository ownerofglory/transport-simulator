import { expect, it } from 'vitest';
import * as THREE from 'three';
import { steppedFootprintOrientation } from './SteppedFootprint';

it('matches only footprints with the stepped wing in a compatible orientation', () => {
  const points = (values: number[][]) => values.map(([x, z]) => new THREE.Vector3(x, 0, z));
  const center = new THREE.Vector3(), axis = new THREE.Vector3(1, 0, 0);
  const l = points([[-16,-3], [4,-3], [4,-9], [16,-9], [16,9], [-16,9]]);
  const rotated = l.map(p => p.clone().negate());
  const rectangle = points([[-16,-9], [16,-9], [16,9], [-16,9]]);
  expect(steppedFootprintOrientation(l, center, axis, 32, 18)).toBe(0);
  expect(steppedFootprintOrientation(rotated, center, axis, 32, 18)).toBe(Math.PI);
  expect(steppedFootprintOrientation(rectangle, center, axis, 32, 18)).toBeUndefined();
});
