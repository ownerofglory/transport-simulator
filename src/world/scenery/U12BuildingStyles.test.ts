import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { expect, it } from 'vitest';
import { stuttgartCity } from '../../cities/stuttgart';
import type { GtfsRouteFeed } from '../../route';
import { unpack, type SurveyModel } from './SurveyModels';

const feed: GtfsRouteFeed = JSON.parse(readFileSync('public/data/routes-stadtbahn.json', 'utf8'));
const routes = feed.routes.filter(r => r.line === 'U12');
const kit: Record<string, Omit<SurveyModel, 'placements'>> = JSON.parse(gunzipSync(readFileSync('public/data/scenery/stuttgart-kit.json.gz')).toString());

it.each(routes)('selects documented styles in both directions toward $destination', route => {
  const select = stuttgartCity.sceneryBuildingModels!;
  for (const [name, expected] of [['Sonnenberg','u12House'], ['Riedsee','u12House'],
    ['Möhringen Bf','u12Apartment'], ['Degerloch Albstraße','u12Office'], ['Lapp Kabel','u12Office']]) {
    const station = route.stations.find(s => s.name === name)!;
    expect(select(route, station.lat!, station.lon!)).toContain(expected);
  }
  expect(select(route, 48.87358, 9.27066)).toContain('u12House');
  expect(select({ ...route, line: 'U7' }, 48.74139379, 9.15420453)).toContain('u12House');
});

it('selects neighbourhood and height defaults for Stuttgart transport modes', () => {
  const select = stuttgartCity.sceneryBuildingModels!;
  for (const transportMode of ['stadtbahn', 's-bahn', 'zacke', 'bus'] as const) {
    const route = { ...routes[0], line: transportMode === 's-bahn' ? 'S1' : 'U8', transportMode };
    expect(select(route, 48.780, 9.18, 15)).toContain('dobelBrick');
    expect(select(route, 48.739, 9.11, 10)).toContain('heumaden');
    expect(select(route, 48.75, 9.21, 12)).toContain('sillenbuch');
    expect(select(route, 48.75, 9.21, 32)).toContain('northTower');
  }
  expect(select({ ...routes[0], transportMode: 'seilbahn' }, 48.78, 9.18, 15)).toBeUndefined();
});

it('ships the exported Blender meshes', () => {
  for (const key of ['u12House', 'u12Row', 'u12Office', 'u12Apartment', 'dobelNarrow', 'dobelBrick', 'dobelLimestone', 'dobelBroad', 'olgaeckRibbon', 'olgaeckGrid']) {
    expect(kit[key].triangles.length).toBeGreaterThan(0);
    const geometry = unpack(kit[key]);
    geometry.computeBoundingBox();
    expect(geometry.boundingBox!.min.y).toBeCloseTo(0, 3);
    expect(geometry.boundingBox!.max.y).toBeCloseTo(kit[key].size[1], 2);
    geometry.dispose();
  }
});

it('uses corridor styles across lines and keeps the Bopser west-side blocks', () => {
  const select = stuttgartCity.sceneryBuildingModels!;
  const route = routes[0];
  for (const line of ['U5', 'U6', 'U7', 'U12']) {
    expect(select({ ...route, line }, 48.77404, 9.18610)).toContain('olgaeckRibbon');
    expect(select({ ...route, line }, 48.7690, 9.1851)).toContain('dobelBrick');
    expect(select({ ...route, line }, 48.76795, 9.1830)).toEqual(['u12Row']);
  }
  const mixed = Array.from({ length: 60 }, (_, i) => select(route, 48.771 + i * 0.00002, 9.1862));
  expect(mixed.some(keys => keys?.includes('dobelBrick'))).toBe(true);
  expect(mixed.some(keys => keys?.includes('u12Row'))).toBe(true);
});

const corridorRoutes = feed.routes.filter(route => ['U5', 'U6', 'U7', 'U12'].includes(route.line)
  && ['Olgaeck', 'Dobelstraße', 'Bopser'].every(name => route.stations.some(station => station.name === name)));

it.each(corridorRoutes)('uses the same Olgaeck–Bopser styles for $line toward $destination', route => {
  const select = stuttgartCity.sceneryBuildingModels!;
  const reference = routes[0];
  for (const [lat, lon] of [[48.77404, 9.18610], [48.7720, 9.1862],
    [48.7690, 9.1851], [48.76795, 9.1830]]) {
    expect(select(route, lat, lon)).toEqual(select(reference, lat, lon));
    expect(select(route, lat, lon)?.length).toBeGreaterThan(0);
  }
  const section = stuttgartCity.detailSection?.(route);
  const stops = route.stations.filter(station => ['Olgaeck', 'Dobelstraße', 'Bopser'].includes(station.name));
  if (section) {
    expect(stops.every(station => station.distanceM < section.startM || station.distanceM > section.endM)).toBe(true);
  }
});

it('covers every requested line in both travel directions', () => {
  for (const line of ['U5', 'U6', 'U7', 'U12']) {
    const directions = corridorRoutes.filter(route => route.line === line).map(route => {
      return route.stations.findIndex(s => s.name === 'Olgaeck') < route.stations.findIndex(s => s.name === 'Bopser');
    });
    expect(directions).toContain(true);
    expect(directions).toContain(false);
  }
});
