import { expect, it } from 'vitest';
import * as THREE from 'three';
import { TrackFootprintIndex } from './TrackFootprintIndex';

it('detects long footprint edges crossing the rendered track while retaining tunnel buildings', () => {
  const curve = new THREE.LineCurve3(new THREE.Vector3(0,0,0), new THREE.Vector3(200,0,0));
  const index = new TrackFootprintIndex(curve, { routeLengthM: 200, tunnelRanges: [{ startM: 120, endM: 180 }] });
  const rectangle = (x: number, z: number, w: number, d: number) => [[x,z],[x+w,z],[x+w,z+d],[x,z+d]].map(([a,b]) => new THREE.Vector3(a,0,b));
  expect(index.overlaps(rectangle(20,-25,40,50))).toBe(true);
  expect(index.overlaps(rectangle(20,15,40,10))).toBe(false);
  expect(index.overlaps(rectangle(135,-5,20,10))).toBe(false);
});

it('blocks trains only with outlines that reach into their way', () => {
  const curve = new THREE.LineCurve3(new THREE.Vector3(0, 0, 0), new THREE.Vector3(200, 0, 0));
  const house = (z: number) => [[20, z], [60, z], [60, z + 10], [20, z + 10]].map(([x, y]) => new THREE.Vector3(x, 0, y));
  const index = new TrackFootprintIndex(curve, { routeLengthM: 200 });
  expect(index.blocksTrains(house(3))).toBe(true);
  expect(index.blocksTrains(house(3.3))).toBe(false);
  expect(new TrackFootprintIndex(curve, { routeLengthM: 200 }, () => 4).blocksTrains(house(3.3))).toBe(true);
});

it('reads the height of the drawn track in the open only', () => {
  const curve = new THREE.LineCurve3(new THREE.Vector3(0,0,0), new THREE.Vector3(200,10,0));
  const index = new TrackFootprintIndex(curve, { routeLengthM: 200, tunnelRanges: [{ startM: 120, endM: 200 }] });
  expect(index.trackHeightNear(new THREE.Vector3(100,0,30), 40)).toBeCloseTo(5, 1);
  expect(index.trackHeightNear(new THREE.Vector3(100,0,30), 20)).toBeUndefined();
  expect(index.trackHeightNear(new THREE.Vector3(180,0,0), 20)).toBeUndefined();
});

it('tells paths along the tracks from paths across or away from them', () => {
  const curve = new THREE.LineCurve3(new THREE.Vector3(0,0,0), new THREE.Vector3(200,0,0));
  const index = new TrackFootprintIndex(curve, { routeLengthM: 200, tunnelRanges: [] });
  const along = (ax: number, az: number, bx: number, bz: number) => index.runsAlong(new THREE.Vector3(ax,0,az), new THREE.Vector3(bx,0,bz));
  expect(along(20,3,60,4)).toBe(true);
  expect(along(60,-4,20,-3)).toBe(true);
  expect(along(40,-5,42,5)).toBe(false);
  expect(along(20,3,60,20)).toBe(false);
  expect(along(20,9,60,9)).toBe(false);
});

it('moves a road beside the tracks clear of the ballast and leaves crossing roads alone', () => {
  const curve = new THREE.LineCurve3(new THREE.Vector3(0, 0, 0), new THREE.Vector3(400, 0, 0));
  const index = new TrackFootprintIndex(curve, { routeLengthM: 400 });
  const road = (z: number) => Array.from({ length: 20 }, (_, i) => new THREE.Vector3(80 + i * 12, 0, z));
  for (const point of index.roadBeside(road(6), 5)) expect(point.z).toBeCloseTo(9.2, 5);
  for (const point of index.roadBeside(road(-6), 5)) expect(point.z).toBeCloseTo(-9.2, 5);
  const apart = road(12), shared = road(1);
  expect(index.roadBeside(apart, 5)).toBe(apart);
  expect(index.roadBeside(shared, 5)).toBe(shared);
  const crossing = [-20, -8, 4, 16].map(z => new THREE.Vector3(200, 0, z));
  expect(index.roadBeside(crossing, 5)).toBe(crossing);
  // Travelling along +x, the right-hand side is +z, whichever side of the drawn tracks the road is mapped on.
  for (const point of index.roadBeside(road(-1), 5, true)) expect(point.z).toBeCloseTo(9.2, 5);
  const spread = new TrackFootprintIndex(curve, { routeLengthM: 400 }, () => -5);
  for (const point of spread.roadBeside(road(6), 5)) expect(point.z).toBeCloseTo(12.55, 5);
});
