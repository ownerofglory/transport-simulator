import { describe, expect, it } from 'vitest';
import * as THREE from 'three';
import { stuttgartCity } from '../../cities/stuttgart';
import { routePackages } from '../../route';
import { detailWeight } from './detailSection';
import { StreetBuildings } from './StreetBuildings';

describe('Stuttgart street section', () => {
  const section = stuttgartCity.detailSection!;
  const route = (names: string[]) => ({
    ...routePackages[0],
    line: 'U15',
    routeLengthM: 4000,
    stations: names.map((name, i) => ({ name, distanceM: 500 + i * 410 }))
  });
  const stops = ['Olgaeck', 'Eugensplatz', 'Heidehofstraße', 'Stafflenbergstraße', 'Bubenbad', 'Payerstraße', 'Geroksruhe', 'Stelle'];

  it('includes every intermediate stop in either direction and fades the camera outside the section', () => {
    const range = section(route(stops));
    expect(range).toEqual({ startM: 500, endM: 3370 });
    expect(section(route([...stops].reverse()))).toEqual(range);
    expect([420, 460, 500, 3370, 3410, 3450].map(d => detailWeight(range, d))).toEqual([0, 0.5, 1, 1, 0.5, 0]);
  });

  it('leaves other services and partial routes alone', () => {
    expect(section({ ...route(stops), line: 'U12' })).toBeUndefined();
    expect(section(route(stops.slice(1)))).toBeUndefined();
    expect(section(route(stops.slice(0, -1)))).toBeUndefined();
    expect(detailWeight(undefined, 500)).toBe(0);
  });

  it('batches both windings with foundations below the slope and roofs above the eaves', () => {
    const ring = [[0,0], [12,0], [12,10], [0,10], [0,0]].map(([x,z]) => new THREE.Vector3(x,0,z));
    const batch = new StreetBuildings();
    batch.add([...ring], 10, 12, 0);
    batch.add([...ring].reverse(), 10, 12, 1);
    const target = new THREE.Group();
    batch.mount(target);
    expect(target.children).toHaveLength(1);
    const bounds = new THREE.Box3().setFromObject(target);
    expect(bounds.min.y).toBeLessThan(10);
    expect(bounds.max.y).toBeGreaterThan(22);
    expect(bounds.min.x).toBeLessThan(0);
    expect(bounds.max.z).toBeGreaterThan(10);
  });
});
