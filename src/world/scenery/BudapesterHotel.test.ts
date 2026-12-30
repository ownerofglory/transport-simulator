import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { expect, it } from 'vitest';
import { stuttgartCity } from '../../cities/stuttgart';
import { pointInsideFootprint } from '../../osm-scene';
import type { GtfsRouteFeed } from '../../route';
import { unpack, type SurveyModel } from './SurveyModels';

it('places the mapped hotel once for both U12 directions and preserves the station', () => {
  const feed: GtfsRouteFeed = JSON.parse(readFileSync('public/data/routes-stadtbahn.json', 'utf8'));
  for (const route of feed.routes.filter(r => r.line === 'U12')) {
    const [hotel] = stuttgartCity.mappedSceneryModels!(route);
    expect(hotel.key).toBe('budapesterHotel');
    expect(hotel.seenFromCuttings).toBe(true); // the station hides its plain stand-in
    expect(pointInsideFootprint(48.79070, 9.18554, hotel.footprint)).toBe(true);
    expect(pointInsideFootprint(48.79046, 9.18554, hotel.footprint)).toBe(false);
    expect(stuttgartCity.mappedSceneryModels!({ ...route, line: 'U7' }).some(m => m.key === 'budapesterHotel')).toBe(false);
  }
  const kit: Record<string, Omit<SurveyModel, 'placements'>> = JSON.parse(gunzipSync(readFileSync('public/data/scenery/stuttgart-kit.json.gz')).toString());
  const geometry = unpack(kit.budapesterHotel);
  geometry.computeBoundingBox();
  expect(geometry.boundingBox!.min.y).toBeCloseTo(-4, 3);
  expect(geometry.boundingBox!.max.y).toBeGreaterThan(24);
  geometry.dispose();
});
