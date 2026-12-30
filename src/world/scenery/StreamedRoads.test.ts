import { expect, it } from 'vitest';
import * as THREE from 'three';
import { pavementWidth, roadMarkings, roadStrip, roadWidth, smoothedSurfaceHeight, subdivideLine, withoutStraightPoints } from './StreamedRoads';

const upward = (geometry: THREE.BufferGeometry) => {
  const p = geometry.getAttribute('position'), index = geometry.index!;
  const at = (i: number) => new THREE.Vector3().fromBufferAttribute(p, index.getX(i));
  for (let i = 0; i < index.count; i += 3) {
    const normal = at(i + 1).sub(at(i)).cross(at(i + 2).sub(at(i)));
    if (normal.y < -1e-6) return false;
  }
  return true;
};

it('draws one-way carriageways and ramps narrower than two-way roads', () => {
  expect(roadWidth({ class: 'primary' })).toBe(11);
  expect(roadWidth({ class: 'primary', oneway: 1 })).toBe(7);
  expect(roadWidth({ class: 'primary', oneway: 1, ramp: 1 })).toBe(5);
  expect(roadWidth({ class: 'service', oneway: 1 })).toBe(4.2);
  expect(roadWidth({ class: 'ferry' })).toBe(0);
});

it('paints and paves roads by their kind', () => {
  expect(roadMarkings({ class: 'minor' })).toEqual([]);
  expect(roadMarkings({ class: 'primary', ramp: 1, oneway: 1 })).toEqual([]);
  expect(roadMarkings({ class: 'secondary' })).toEqual([{ offsetM: 0, widthM: 0.12, dash: { lengthM: 3, gapM: 6 } }]);
  expect(roadMarkings({ class: 'motorway', oneway: 1 })).toHaveLength(4);
  expect(pavementWidth({ class: 'minor' })).toBe(1.6);
  expect(pavementWidth({ class: 'service' })).toBe(0);
  expect(pavementWidth({ class: 'motorway', oneway: 1 })).toBe(0);
});

it('splits long lines and drops repeated points', () => {
  const line = subdivideLine([[9, 48], [9, 48], [9, 48.001]]);
  expect(line).toHaveLength(11);
  expect(line.at(-1)).toEqual([9, 48.001]);
});

it('gives a smooth height that does not depend on the road asking', async () => {
  const stepped = async (lat: number) => Math.floor(lat * 111_320 / 12);
  const a = smoothedSurfaceHeight(stepped), b = smoothedSurfaceHeight(stepped);
  await b(48.77, 9.1);
  let previous = await a(48.78, 9.18);
  for (let i = 1; i < 200; i++) {
    const height = await a(48.78 + i / 111_320, 9.18);
    expect(Math.abs(height - previous)).toBeLessThan(0.16);
    previous = height;
  }
  expect(await b(48.78, 9.18)).toBe(await a(48.78, 9.18));
  expect(await smoothedSurfaceHeight(stepped, () => 0)(48.78, 9.18)).toBe(await stepped(48.78));
});

it('keeps its width in a bend, faces up and closes its ends', () => {
  const points = [[0, 0], [20, 0], [20, 20], [0, 20.5]].map(([x, z]) => new THREE.Vector3(x, 5, z));
  const geometry = roadStrip(points, 6, 0.1);
  const p = geometry.getAttribute('position');
  expect(upward(geometry)).toBe(true);
  expect(upward(roadStrip(points.reverse(), 6, 0.1))).toBe(true);
  // The corner of a right-angled bend lies on both outer edges.
  expect(Math.abs(p.getX(2) - 20)).toBeCloseTo(3, 5);
  expect(Math.abs(p.getZ(2))).toBeCloseTo(3, 5);
  geometry.computeBoundingBox();
  expect(geometry.boundingBox!.min.x).toBeCloseTo(-3, 1);
  expect(p.getY(0)).toBeCloseTo(5.1, 5);
});

it('keeps only the points that bend a road, sideways or upwards', () => {
  const at = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
  const points = [at(0, 0, 0), at(12, 0.01, 0), at(24, 0, 0), at(36, 0.5, 0), at(48, 1, 0), at(48, 1, 12)];
  expect(withoutStraightPoints(points)).toEqual([points[0], points[2], points[4], points[5]]);
  expect(withoutStraightPoints(points.slice(0, 2))).toHaveLength(2);
});
