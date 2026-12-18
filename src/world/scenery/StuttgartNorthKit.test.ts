import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { expect, it } from 'vitest';
import { unpack, type SurveyModel } from './SurveyModels';

it('ships the three northern Stuttgart building models with valid geometry', () => {
  const kit: Record<string, Omit<SurveyModel, 'placements'>> = JSON.parse(
    gunzipSync(readFileSync('public/data/scenery/stuttgart-kit.json.gz')).toString()
  );
  for (const name of ['northModern', 'northSlab', 'northTower']) {
    const model = kit[name];
    expect(model.size.every(size => size > 0)).toBe(true);
    expect(model.triangles.length % 4).toBe(0);
    for (let i = 0; i < model.triangles.length; i += 4) {
      for (let j = 0; j < 3; j++) expect(model.triangles[i + j]).toBeLessThan(model.mm.length / 3);
    }
    const geometry = unpack(model);
    geometry.computeBoundingBox();
    expect(geometry.boundingBox!.min.y).toBeCloseTo(0, 3);
    expect(geometry.boundingBox!.max.y).toBeCloseTo(model.size[1], 2);
    geometry.dispose();
  }
});
