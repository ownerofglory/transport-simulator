import { expect, it } from 'vitest';
import * as THREE from 'three';
import { EnvironmentSystem, type EnvironmentContext } from './EnvironmentSystem';

it('places scenery on the rendered ground triangles', async () => {
  const geometry = new THREE.PlaneGeometry(10, 10, 1, 1);
  geometry.rotateX(-Math.PI / 2);
  const p = geometry.getAttribute('position');
  p.setY(0, 0); p.setY(1, 2); p.setY(2, 4); p.setY(3, 10);
  const ground = new THREE.Mesh(geometry);
  const context = {
    scene: new THREE.Scene(), route: { surfaceHeightsM: [0, 1] }, routeGeo: [],
    projectGeo: (lat: number, lon: number) => new THREE.Vector3(lon, 0, lat),
    guidewayKind: 'rail'
  } as unknown as EnvironmentContext;
  const environment = new EnvironmentSystem(context);
  Object.assign(environment, { ground });
  expect(await environment.terrainHeightAt(-2.5, -2.5)).toBeCloseTo(1.5);
  expect(await environment.terrainHeightAt(2.5, 2.5)).toBeCloseTo(6.5);
  environment.dispose();
  geometry.dispose();
});
