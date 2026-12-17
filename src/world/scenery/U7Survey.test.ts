import { gunzipSync } from 'node:zlib';
import { CorridorSurvey, type SurveyData } from './CorridorSurvey';
import { readFileSync } from 'node:fs';
import { expect, it } from 'vitest';
import * as THREE from 'three';
import { createRouteCurve, type GtfsRouteFeed } from '../../route';
import { buildSurveyModels } from './SurveyModels';
import { buildSurveyRoads } from './SurveyMeshes';
import { StreetSurface } from './StreetSurface';
import { RouteLayer } from '../layers/RouteLayer';
import { stuttgartCity } from '../../cities/stuttgart';

const feed: GtfsRouteFeed = JSON.parse(readFileSync('public/data/routes-stadtbahn.json', 'utf8'));
const routes = feed.routes.filter(route => route.line === 'U7');
const data: SurveyData = JSON.parse(gunzipSync(readFileSync('public/data/scenery/u7.json.gz')).toString());

it.each(routes)('places the U7 kit and preserves the tunnel toward $destination', route => {
  const section = stuttgartCity.detailSection!(route)!;
  expect(stuttgartCity.corridorAsset!(route).url).toBe('/data/scenery/u7.json.gz');
  const survey = new CorridorSurvey(data, route);
  const base = createRouteCurve(route);
  const curve = survey.align(base, route, section);
  expect(curve).not.toBe(base);
  const box = new THREE.Box3().setFromPoints(curve.getSpacedPoints(120)).expandByScalar(320);
  const layer = new RouteLayer({
    curve, route,
    routeBounds: () => ({
      min: box.min, max: box.max, center: box.getCenter(new THREE.Vector3()), size: box.getSize(new THREE.Vector3())
    }),
    routeGeoPoints: () => route.geoPoints!.map(([lat, lon]) => ({ lat, lon })),
    surfaceHeightAt: t => curve.getPointAt(t).y
  }, section, survey);
  const ground = layer.build();
  const terrain = layer.terrain!;
  const surface = new StreetSurface(terrain, section);
  buildSurveyRoads(ground, survey, terrain, surface);
  const replaced = buildSurveyModels(ground, survey, terrain, surface);
  const names = ['heumaden', 'silberwald', 'sillenbuch', 'terrace', 'rowHouse'];
  for (const name of names) {
    const placed = data.models![name].placements.filter(p => replaced.has(p[6]!));
    expect(placed.length).toBe(data.models![name].placements.length);
    expect(placed.length).toBeGreaterThan(0);
  }
  let grade = 0;
  for (let d = section.startM; d <= section.endM; d++) {
    const p = curve.getPointAt(d / route.routeLengthM);
    const q = curve.getPointAt((d + 1) / route.routeLengthM);
    grade = Math.max(grade, Math.abs(q.y - p.y));
    if (survey.height(p.x, p.z) === undefined) throw Error('Survey gap at ' + d);
  }
  expect(survey.tunnels).toHaveLength(1);
  expect(grade).toBeLessThan(0.1);
  for (const station of route.stations) {
    if (station.distanceM < section.startM || station.distanceM > section.endM) continue;
    const p = curve.getPointAt(station.distanceM / route.routeLengthM);
    const gap = terrain.sample(p.x, p.z)!.height - p.y;
    if (station.name === 'Sillenbuch') expect(gap).toBeGreaterThan(6);
    else expect(Math.abs(gap)).toBeLessThan(0.25);
  }
});
