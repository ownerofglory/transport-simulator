import { expect, it } from 'vitest';
import * as THREE from 'three';
import { freeParts, RoadEdges, RoadIndex, RoadPath, type LaidRoad } from './RoadEdges';

const dash = { lengthM: 3, gapM: 6 };
const road = (points: number[][], widthM = 8, extra: Partial<LaidRoad> = {}): LaidRoad => ({
  points: points.map(([x, z, y = 0]) => new THREE.Vector3(x, y, z)), widthM, pavementM: 1.6,
  markings: widthM >= 7 ? [{ offsetM: 0, widthM: 0.12, dash }] : [], ...extra
});
const build = (roads: LaidRoad[], keepOut = [] as ConstructorParameters<typeof RoadIndex>[1]) => {
  const edges = new RoadEdges(new RoadIndex(roads, keepOut));
  for (const item of roads) edges.add(item);
  return edges.geometries();
};
/** Middles of the faces that look upwards. */
const tops = (geometry?: THREE.BufferGeometry) => {
  const found: THREE.Vector3[] = [];
  if (!geometry) return found;
  const p = geometry.getAttribute('position'), n = geometry.getAttribute('normal'), index = geometry.index!;
  for (let i = 0; i < index.count; i += 3) {
    const [a, b, c] = [0, 1, 2].map(k => new THREE.Vector3().fromBufferAttribute(p, index.getX(i + k)));
    const face = b.clone().sub(a).cross(c.clone().sub(a)), normal = new THREE.Vector3().fromBufferAttribute(n, index.getX(i));
    expect(face.dot(normal)).toBeGreaterThanOrEqual(-1e-6);
    if (normal.y > 0.5) found.push(a.add(b).add(c).divideScalar(3));
  }
  return found;
};

it('leaves the mouth of a side street open and keeps the kerb opposite', () => {
  const main = road([[-50, 0], [0, 0], [50, 0]]), side = road([[0, 0], [0, 50]], 6);
  const kerbs = tops(build([main, side]).kerb);
  expect(kerbs.length).toBeGreaterThan(0);
  expect(kerbs.some(p => Math.abs(p.x) < 2.9 && p.z > 0 && p.z < 6)).toBe(false);
  expect(kerbs.some(p => p.z > 4.2 && Math.abs(p.x) < 2.9)).toBe(false);
  expect(new RoadIndex([main, side]).covers(new RoadPath(main.points), -4, main)).toEqual([]);
  // The side street's kerbs stop at the edge of the main road.
  expect(kerbs.every(p => Math.abs(p.z) > 3.9)).toBe(true);
});

it('does not break kerbs where one street is mapped in two pieces', () => {
  const first = road([[-50, 0], [0, 0]]), second = road([[0, 0], [50, 0]]), index = new RoadIndex([first, second]);
  for (const offset of [-4, 0, 4, 5.6]) expect(index.covers(new RoadPath(first.points), offset, first)).toEqual([]);
});

it('ignores roads that pass over or under', () => {
  const main = road([[-50, 0], [50, 0]]), bridge = road([[0, -50, 6], [0, 50, 6]]);
  expect(new RoadIndex([main, bridge]).covers(new RoadPath(main.points), 4, main)).toEqual([]);
});

it('keeps kerbs and paint off the tracks', () => {
  const main = road([[-50, 0], [50, 0]]);
  const track = { a: new THREE.Vector3(10, 0, -50), b: new THREE.Vector3(10, 0, 50), halfM: 4.2 };
  const { kerb, paint } = build([main], [track]);
  for (const p of [...tops(kerb), ...tops(paint)]) expect(Math.abs(p.x - 10)).toBeGreaterThan(4);
});

it('paints past small side streets but not across main roads', () => {
  const main = road([[-50, 0], [50, 0]]);
  const near = (roads: LaidRoad[]) => tops(build(roads).paint).filter(p => Math.abs(p.z) < 1 && Math.abs(p.x) < 4).length;
  expect(near([main, road([[0, 0], [0, 50]], 6)])).toBeGreaterThan(0);
  expect(near([main, road([[0, -50], [0, 50]], 9)])).toBe(0);
});

it('takes covered parts out of a line', () => {
  expect(freeParts([{ from: 10, to: 20, cut: true }, { from: 15, to: 30, cut: false }, { from: 99.8, to: 100, cut: true }], 100)).toEqual([
    { from: 0, to: 10, cutStart: false, cutEnd: true }, { from: 30, to: 99.8, cutStart: false, cutEnd: true }
  ]);
  expect(freeParts([], 5)).toEqual([{ from: 0, to: 5, cutStart: false, cutEnd: false }]);
});

it('closes the outside of a corner between two streets', () => {
  const roads = [road([[-50, 0], [0, 0]]), road([[0, 0], [0, 50]])];
  const edges = new RoadEdges(new RoadIndex(roads));
  edges.addCorners(roads);
  const corner = tops(edges.geometries().pavement);
  expect(corner).toHaveLength(2);
  // The inside of this bend is towards -x and +z.
  for (const p of corner) expect(p.x > 0 && p.z < 0).toBe(true);
});
