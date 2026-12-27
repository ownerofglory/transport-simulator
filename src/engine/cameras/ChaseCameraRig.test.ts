import * as THREE from 'three';
import { describe, expect, it } from 'vitest';
import type { CameraRigContext } from './CameraRig';
import { ChaseCameraRig } from './ChaseCameraRig';

const context = (routeDistanceM: number, daylight: boolean) => ({
  position: new THREE.Vector3(0, 0, routeDistanceM), tangent: new THREE.Vector3(0, 0, 1),
  underground: true, daylight, trainHalfLengthM: 34, routeDistanceM, activeLaneOffsetM: 0,
  routePointAtDistance: (distanceM: number) => new THREE.Vector3(0, 0, Math.max(0, distanceM))
}) as unknown as CameraRigContext;
const cameraZ = (routeDistanceM: number, daylight: boolean) => new ChaseCameraRig().pose(context(routeDistanceM, daylight)).position.z;

describe('ChaseCameraRig below the surface scenery', () => {
  it('stays behind the train where an open terminus begins the route', () => {
    expect(cameraZ(0, true)).toBeCloseTo(-50);
    expect(cameraZ(20, true)).toBeCloseTo(-30);
  });

  it('follows the route elsewhere and never leaves a bore', () => {
    expect(cameraZ(200, true)).toBeCloseTo(150);
    expect(cameraZ(0, false)).toBeCloseTo(0);
  });
});
