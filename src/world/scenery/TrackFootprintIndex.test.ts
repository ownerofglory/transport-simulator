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
