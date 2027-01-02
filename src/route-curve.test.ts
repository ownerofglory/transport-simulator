import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import type { DemoRoute } from './route';
import { createRouteCurve } from './route-curve';

const routes = (JSON.parse(readFileSync('public/data/routes-bus.json', 'utf8')) as { routes: DemoRoute[] }).routes;
const rides = [['42', 'Erwin-Schoettle-Platz'], ['42', 'Schlossplatz'], ['384', 'Backnang ZOB']]
  .map(([line, end]) => routes.find(route => route.line === line && route.stations.at(-1)!.name === end)!);
const EARTH_M_PER_DEG_LAT = 111_320;

describe('Bus route shapes', () => {
  it('keeps a corner in place where the next point is far away', () => {
    const corner = { controlPoints: [[0, 0, 0], [0, 0, 300], [300, 0, 300]], shapeDetail: 'full' } as unknown as DemoRoute;
    const nearest = (route: DemoRoute) => Math.min(...createRouteCurve(route, { mirrorX: false }).getSpacedPoints(600)
      .map(point => Math.hypot(point.x, point.z - 300)));
    expect(nearest(corner)).toBeLessThan(4);
    expect(nearest({ ...corner, shapeDetail: undefined })).toBeGreaterThan(20);
  });

  it('gives every route the ground heights that the relief is built from', () => {
    for (const route of routes) expect(route.surfaceHeightsM?.length, route.id).toBe(route.controlPoints.length);
  });

  it('puts the stops of a city line and a village line beside their real poles, in order', () => {
    for (const route of rides) {
      const curve = createRouteCurve(route);
      const [lat0, lon0] = route.geoPoints![0];
      const lonScale = Math.cos(lat0 * Math.PI / 180) * EARTH_M_PER_DEG_LAT;
      let last = -1;
      for (const { name, distanceM, lat, lon } of route.stations) {
        const point = curve.getPointAt(distanceM / route.routeLengthM);
        const away = Math.hypot(point.x + (lon! - lon0) * lonScale, point.z - (lat! - lat0) * EARTH_M_PER_DEG_LAT);
        expect(away, `${route.line} ${name}`).toBeLessThan(20);
        expect(distanceM).toBeGreaterThan(last);
        last = distanceM;
      }
    }
  });
});
