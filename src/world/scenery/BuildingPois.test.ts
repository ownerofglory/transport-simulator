import { expect, it } from 'vitest';
import * as THREE from 'three';
import { BuildingPoiIndex } from './BuildingPois';
import { StreetBuildings } from './StreetBuildings';

it('matches offices and shops inside a footprint, excluding courtyards and unrelated amenities', () => {
  const index = new BuildingPoiIndex();
  index.add(9.1803, 48.7803, 'office', 'company');
  index.add(9.1804, 48.7803, 'shop', 'bakery');
  index.add(9.1805, 48.7805, 'office', 'company');
  index.add(9.1806, 48.7803, 'bench', 'bench');
  index.add(9.185, 48.7803, 'shop', 'supermarket');
  const points = index.within([[[9.18,48.78],[9.181,48.78],[9.181,48.781],[9.18,48.781],[9.18,48.78]],
    [[9.18045,48.78045],[9.18055,48.78045],[9.18055,48.78055],[9.18045,48.78055],[9.18045,48.78045]]]);
  expect(points.map(point => point.kind).sort()).toEqual(['office', 'shop']);
});

it('builds a footprint-shaped office and a storefront without extending below the foundation', () => {
  const ring = [[0, 0], [12, 0], [12, 8], [0, 8], [0, 0]].map(([x, z]) => new THREE.Vector3(x, 0, z));
  const office = new StreetBuildings();
  office.addOffice(ring, 2, 18, 1);
  office.addShopfront(ring, 2, new THREE.Vector3(6, 0, -10));
  const group = new THREE.Group();
  office.mount(group);
  const mesh = group.children[0].children[0] as THREE.Mesh;
  mesh.geometry.computeBoundingBox();
  expect(mesh.geometry.boundingBox!.min.y).toBeCloseTo(1);
  expect(mesh.geometry.boundingBox!.max.y).toBeCloseTo(20);
  expect(mesh.geometry.getAttribute('position').count).toBeGreaterThan(50);
  mesh.geometry.dispose();
  (mesh.material as THREE.Material).dispose();
});
