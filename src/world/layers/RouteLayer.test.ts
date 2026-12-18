import { expect, it } from 'vitest';
import * as THREE from 'three';
import type { DemoRoute } from '../../route';
import { RouteLayer } from './RouteLayer';

it('uses a finer ground grid for ordinary routes', () => {
  const curve = new THREE.CatmullRomCurve3([new THREE.Vector3(0, 0, 0), new THREE.Vector3(2000, 0, 0)]);
  const route = { surfaceHeightsM: [0, 0], routeLengthM: 2000 } as DemoRoute;
  const layer = new RouteLayer({
    route, curve,
    surfaceHeightAt: () => 0,
    routeGeoPoints: () => [{ lat: 48, lon: 9 }, { lat: 48, lon: 9.02 }],
    routeBounds: () => ({ min: new THREE.Vector3(0, 0, -500), max: new THREE.Vector3(2000, 0, 500), center: new THREE.Vector3(1000, 0, 0), size: new THREE.Vector3(2000, 0, 1000) })
  });
  const ground = layer.build();
  const geometry = ground.geometry as THREE.PlaneGeometry;
  expect(geometry.parameters.width / geometry.parameters.widthSegments).toBeLessThanOrEqual(70);
  expect(geometry.parameters.height / geometry.parameters.heightSegments).toBeLessThanOrEqual(70);
  geometry.dispose();
  (ground.material as THREE.Material).dispose();
});
