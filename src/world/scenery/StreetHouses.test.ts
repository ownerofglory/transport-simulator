import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { expect, it } from 'vitest';
import * as THREE from 'three';
import { stuttgartCity } from '../../cities/stuttgart';
import { pointInsideFootprint } from '../../osm-scene';
import { streetHouseCredit } from '../../cities/streetHouseCredit';
import type { GtfsRouteFeed } from '../../route';
import { interiorPoint, mountStreetHouses, readStreetHouses } from './StreetHouses';

const feed = (mode: string): GtfsRouteFeed => JSON.parse(readFileSync(`public/data/routes-${mode}.json`, 'utf8'));
const areas = stuttgartCity.streetHouseAreas!(feed('stadtbahn').routes[0]);
const read = (file: string) => readStreetHouses(JSON.parse(gunzipSync(readFileSync('public' + file)).toString()));
const lonScale = 111_320 * Math.cos(48.78 * Math.PI / 180);
const project = (lat: number, lon: number) => new THREE.Vector3((9.19 - lon) * lonScale, 0, (lat - 48.78) * 111_320);

it('lists every street for the trains but not for buses', () => {
  expect(areas).toHaveLength(30);
  expect(stuttgartCity.streetHouseAreas!(feed('bus').routes[0])).toEqual([]);
});

it.each(areas)('keeps every house of $file inside its bounds and on its outline', area => {
  const street = read(area.file);
  expect(street.houses.length).toBeGreaterThan(15);
  for (const house of street.houses) {
    for (const [lat, lon] of house.footprint) {
      expect(lat >= area.south && lat <= area.north && lon >= area.west && lon <= area.east, String(house.id)).toBe(true);
    }
    const [lon, lat] = interiorPoint(house.footprint.map(([a, b]) => [b, a]));
    expect(pointInsideFootprint(lat, lon, house.footprint), String(house.id)).toBe(true);
    // No foundation corner may miss the outline: it would keep its marker depth or hang in the air.
    const ring = new Set(Array.from({ length: house.ring.length / 2 }, (_, i) => house.ring[i * 2] + '/' + house.ring[i * 2 + 1]));
    for (let i = 0; i < house.shell.mm.length; i += 3) {
      if (house.shell.mm[i + 1] === -20_000) expect(ring.has(house.shell.mm[i] + '/' + house.shell.mm[i + 2]), String(house.id)).toBe(true);
    }
  }
});

it('stands the houses at the height of their street front and shares one mesh per part', async () => {
  const street = read(areas[0].file);
  const slope = async (lat: number) => (lat - 48.7711) * 5000;
  const [house] = street.houses;
  const group = await mountStreetHouses(street, [house], project, slope);
  const walls = group.getObjectByName('Street houses · walls and roofs') as THREE.Mesh;
  walls.geometry.computeBoundingBox();
  const heights = house.footprint.map(([lat]) => (lat - 48.7711) * 5000);
  const front = house.front.reduce((sum, i) => sum + heights[i], 0) / house.front.length;
  expect(walls.geometry.boundingBox!.min.y).toBeCloseTo(Math.min(front - 0.3, ...heights.map(h => h - 0.6)), 1);
  expect(walls.geometry.boundingBox!.max.y).toBeGreaterThan(front + 6);

  const all = await mountStreetHouses(street, street.houses, project, async () => 0);
  const lods = all.children.filter(child => child instanceof THREE.LOD);
  expect(lods.length).toBeLessThan(25);
  let far = 0;
  for (const lod of lods) {
    const names = lod.levels[0].object.children.map(child => child.name);
    expect(new Set(names).size).toBe(names.length);
    lod.levels[1].object.traverse(child => { if (child instanceof THREE.Mesh) far += child.geometry.getAttribute('position').count / 3; });
  }
  expect(far).toBeLessThan(70_000);
});

it('credits the state survey only on lines that pass its houses', () => {
  const find = (line: string) => feed('stadtbahn').routes.find(route => route.line === line)!;
  const credit = (line: string) => streetHouseCredit(stuttgartCity, find(line));
  expect(credit('U8')).toContain('LGL, www.lgl-bw.de, dl-de/by-2-0');
  expect(credit('U13')).toContain('Bad Cannstatt');
  expect(credit('U4')).toContain('Stuttgart-West');
  expect(credit('U9')).toContain('Stuttgart-Ost');
  expect(credit('U9')).toContain('Wangen, Hedelfingen');
  expect(credit('U15')).toContain('Stammheim');
  expect(credit('U12')).toContain('Nordbahnhofstraße');
  expect(streetHouseCredit(stuttgartCity, { ...find('U15'), geoPoints: [[48.9, 9.3], [48.91, 9.31]] })).toBeUndefined();
});

it.each(areas)('keeps the distant view of $file light', async area => {
  const street = read(area.file);
  const group = await mountStreetHouses(street, street.houses, project, async () => 0);
  let far = 0;
  for (const lod of group.children) {
    if (lod instanceof THREE.LOD) lod.levels[1].object.traverse(child => {
      if (child instanceof THREE.Mesh) far += child.geometry.getAttribute('position').count / 3;
    });
  }
  expect(far).toBeLessThan(90_000);
});

it('finds a point inside an L-shaped outline', () => {
  const ring = [[0, 0], [10, 0], [10, 1], [1, 1], [1, 10], [0, 10]];
  const [lon, lat] = interiorPoint(ring);
  expect(pointInsideFootprint(lat, lon, ring.map(([x, y]) => [y, x] as [number, number]))).toBe(true);
});
