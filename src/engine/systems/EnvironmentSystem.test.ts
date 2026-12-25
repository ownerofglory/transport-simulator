import { expect, it } from 'vitest';
import * as THREE from 'three';
import { EnvironmentSystem, type EnvironmentContext } from './EnvironmentSystem';

it('places scenery on sampled relief, not the route-extruded ground, outside a fitted corridor', async () => {
  // The base ground only extrudes the route height sideways; using it would flatten
  // every hill beside the line (e.g. the Neckar valley on the S1).
  const geometry = new THREE.PlaneGeometry(10, 10, 1, 1);
  geometry.rotateX(-Math.PI / 2);
  const ground = new THREE.Mesh(geometry);
  const context = {
    scene: new THREE.Scene(), route: { surfaceHeightsM: [0, 1] }, routeGeo: [],
    projectGeo: (lat: number, lon: number) => new THREE.Vector3(lon, 0, lat),
    guidewayKind: 'rail'
  } as unknown as EnvironmentContext;
  const environment = new EnvironmentSystem(context);
  Object.assign(environment, { ground, terrain: { sample: async () => 42 } });
  expect(await environment.terrainHeightAt(-2.5, -2.5)).toBe(42);
  Object.assign(environment, { landmarkGroup: new THREE.Group() });
  environment.setUnderground(true);
  expect(ground.visible).toBe(false);
  environment.setUnderground(true, true);
  expect(ground.visible).toBe(true);
  environment.dispose();
  geometry.dispose();
});
