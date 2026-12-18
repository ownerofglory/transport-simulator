import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { expect, it } from 'vitest';
import * as THREE from 'three';
import { stuttgartCity } from '../../cities/stuttgart';
import { OsmSceneStreamer, pointInsideFootprint } from '../../osm-scene';
import type { GtfsRouteFeed } from '../../route';
import { unpack, type SurveyModel } from './SurveyModels';

it('registers the central landmarks and their exported models', () => {
  const feed: GtfsRouteFeed = JSON.parse(readFileSync('public/data/routes-stadtbahn.json', 'utf8'));
  const route = feed.routes.find(r => r.line === 'U12')!;
  const models = stuttgartCity.mappedSceneryModels!(route);
  const tower = models.find(m => m.key === 'lbbwTower')!;
  const library = models.find(m => m.key === 'stuttgartLibrary')!;
  const adina = models.find(m => m.key === 'adinaHotel')!;
  expect([tower.lat, tower.lon]).toEqual([48.7854434, 9.1805877]);
  expect([adina.lat, adina.lon]).toEqual([48.7906423, 9.1799692]);
  expect(pointInsideFootprint(library.lat, library.lon, library.footprint)).toBe(true);
  expect(library.glowKey).toBe('stuttgartLibraryGlass');
  const kit: Record<string, Omit<SurveyModel, 'placements'>> = JSON.parse(gunzipSync(readFileSync('public/data/scenery/stuttgart-kit.json.gz')).toString());
  for (const key of [tower.key, adina.key, library.key, library.glowKey!]) {
    const geometry = unpack(kit[key]);
    expect(geometry.getAttribute('position').count).toBeGreaterThan(0);
    geometry.dispose();
  }
});

it('updates night illumination for already loaded panes', () => {
  const scene = new THREE.Scene();
  const streamer = new OsmSceneStreamer(scene, () => new THREE.Vector3(), async () => 0);
  const material = new THREE.MeshStandardMaterial({ emissive: 0x006dff });
  const materials: Set<THREE.MeshStandardMaterial> = Reflect.get(streamer, 'glowingMaterials');
  materials.add(material);
  streamer.setDaylightFactor(1);
  expect(material.emissiveIntensity).toBe(0);
  streamer.setDaylightFactor(0);
  expect(material.emissiveIntensity).toBeCloseTo(1.8);
  streamer.dispose();
  material.dispose();
});
