import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { afterEach, expect, it, vi } from 'vitest';
import * as THREE from 'three';
import { stuttgartCity } from '../../cities/stuttgart';
import { createStuttgartLandmarks } from '../../landmarks';
import { OsmSceneStreamer, pointInsideFootprint, ringInsideFootprint } from '../../osm-scene';
import type { GtfsRouteFeed } from '../../route';
import type { SceneryKit } from './sceneryKit';
import { unpack } from './SurveyModels';

const file = (name: string) => readFileSync(`public/data/scenery/${name}.json.gz`);
const kit = (name: string): SceneryKit => JSON.parse(gunzipSync(file(name)).toString());
const towerSite = [{ lat: 48.7557623, lon: 9.1901682 }];

afterEach(() => vi.unstubAllGlobals());

it('places the three Milaneo blocks from their own file and keeps their neighbours', () => {
  const feed: GtfsRouteFeed = JSON.parse(readFileSync('public/data/routes-stadtbahn.json', 'utf8'));
  const blocks = stuttgartCity.mappedSceneryModels!(feed.routes.find(r => r.line === 'U12')!).filter(m => m.key.startsWith('milaneo'));
  expect(blocks.map(b => b.key)).toEqual(['milaneoEast', 'milaneoCentre', 'milaneoWest']);
  const models = kit('milaneo');
  for (const block of blocks) {
    expect(block.file).toBe('/data/scenery/milaneo.json.gz');
    expect(pointInsideFootprint(block.lat, block.lon, block.footprint)).toBe(true);
    expect(pointInsideFootprint(48.79016645, 9.183106, block.footprint)).toBe(false); // library
    expect(pointInsideFootprint(48.7907400, 9.1855, block.footprint)).toBe(false); // hotel
    const geometry = unpack(models[block.key]);
    geometry.computeBoundingBox();
    expect(geometry.boundingBox!.min.y).toBeLessThan(-0.25); // foundations end 1 m below the falling ground
    expect(geometry.boundingBox!.min.y).toBeGreaterThan(-5);
    expect(geometry.boundingBox!.max.y).toBeGreaterThan(25);
    // The app's x axis points west and its z axis north. A turned block would leave the mapped outline.
    const positions = geometry.getAttribute('position'), lonScale = 111_320 * Math.cos(block.lat * Math.PI / 180);
    let outside = 0;
    for (let i = 0; i < positions.count; i++) {
      const lat = block.lat + positions.getZ(i) * 0.98 / 111_320, lon = block.lon - positions.getX(i) * 0.98 / lonScale;
      if (!pointInsideFootprint(lat, lon, block.footprint)) outside++;
    }
    expect(outside / positions.count).toBeLessThan(0.02);
    geometry.dispose();
  }
});

it('places the arenas, museums, gas holder, power station, palaces, Wilhelma, airport, Liederhalle, churches and SI-Centrum on their mapped outlines', () => {
  const feed: GtfsRouteFeed = JSON.parse(readFileSync('public/data/routes-stadtbahn.json', 'utf8'));
  const models = stuttgartCity.mappedSceneryModels!(feed.routes.find(r => r.line === 'U3')!)
    .filter(m => m.key.startsWith('si') || m.file?.endsWith('/wilhelma.json.gz') || ['mhpArena', 'mercedesMuseum', 'gaisburgGasometer',
      'muensterPowerStation', 'porscheMuseum', 'schlossRosenstein', 'schleyerhalle', 'kursaal', 'airportTerminals',
      'liederhalle', 'hegelsaal', 'lutherkirche', 'gaisburgerKirche',
      'stGeorg', 'schwabenlandhalle', 'matthaeuskirche', 'mineralbadCannstatt', 'museumLoewentor', 'fontanaHotel',
      'dreifaltigkeitRot', 'zueblinHaus', 'julia', 'romeo',
      'strassenbahnmuseum', 'lutherkircheFellbach', 'svVersicherung',
      'bergerKirche', 'stadtpalais', 'mineralbadLeuze',
      'floraFauna', 'steigkirche', 'mineralbadBerg',
      'merzAkademie', 'wagenhallen', 'auferstehungskircheRot'].includes(m.key));
  expect(models).toHaveLength(49);
  for (const model of models) {
    expect(model.seenFromCuttings).toBe(true);
    expect(pointInsideFootprint(model.lat, model.lon, model.footprint)).toBe(true);
    const geometry = unpack(kit(model.file!.match(/scenery\/(.*)\.json/)![1])[model.key]);
    geometry.computeBoundingBox();
    // Foundations end just below the ground: deeper ones would show, as the base ground hides nothing.
    // The museum lies in a hollow that the app fills to 3.5 m, the height of the U12 beside it.
    const ground = model.key === 'museumLoewentor' ? 3.5 : 0;
    expect(geometry.boundingBox!.min.y, model.key).toBeLessThan(ground - 0.25);
    if (model.key.startsWith('si')) expect(geometry.boundingBox!.min.y, model.key).toBeGreaterThan(-7);
    const positions = geometry.getAttribute('position'), lonScale = 111_320 * Math.cos(model.lat * Math.PI / 180);
    let outside = 0;
    for (let i = 0; i < positions.count; i++) {
      const lat = model.lat + positions.getZ(i) * 0.97 / 111_320, lon = model.lon - positions.getX(i) * 0.97 / lonScale;
      if (!pointInsideFootprint(lat, lon, model.footprint)) outside++;
    }
    expect(outside / positions.count, model.key).toBeLessThan(0.08);
    geometry.dispose();
  }
});

it('shows the detailed buildings on the S-Bahn too, but not on buses', () => {
  const load = (mode: string): GtfsRouteFeed => JSON.parse(readFileSync(`public/data/routes-${mode}.json`, 'utf8'));
  const keys = stuttgartCity.mappedSceneryModels!(load('s-bahn').routes.find(r => r.line === 'S6')!).map(m => m.key);
  expect(keys).toEqual(expect.arrayContaining(['porscheMuseum', 'porscheSculpture', 'milaneoCentre', 'lbbwTower']));
  expect(keys).not.toContain('budapesterHotel');
  expect(stuttgartCity.mappedSceneryModels!(load('bus').routes[0])).toEqual([]);
});

it('swaps the simple tower for the 217 m model', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => new Response(new Uint8Array(file('fernsehturm')))));
  const { skyline: group } = createStuttgartLandmarks(towerSite, () => new THREE.Vector3(), async () => 0);
  await vi.waitFor(() => expect(group.getObjectByName('Fernsehturm Stuttgart model')).toBeDefined());
  expect(group.getObjectByName('Fernsehturm Stuttgart')!.children).toHaveLength(1);
  const height = new THREE.Box3().setFromObject(group).max.y;
  expect(height).toBeGreaterThan(216);
  expect(height).toBeLessThan(219);
});

it('swaps the simple city-centre landmarks for models that match their map outlines', async () => {
  vi.stubGlobal('fetch', vi.fn(async (url: string) => new Response(new Uint8Array(readFileSync('public' + url)))));
  const { group, zones } = createStuttgartLandmarks([{ lat: 48.7775, lon: 9.18 }], () => new THREE.Vector3(), async () => 0);
  for (const [name, top] of [['Neues Schloss', 33], ['Altes Schloss', 33], ['Stiftskirche', 63]] as const) {
    await vi.waitFor(() => expect(group.getObjectByName(name + ' model')).toBeDefined());
    const model = group.getObjectByName(name + ' model') as THREE.Mesh, zone = zones[['Neues Schloss', 'Altes Schloss', 'Stiftskirche'].indexOf(name)];
    expect(group.getObjectByName(name)!.children).toHaveLength(1);
    expect(group.getObjectByName(name)!.rotation.y).toBe(0);
    group.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(model);
    expect(box.max.y).toBeGreaterThan(top - 2);
    expect(box.max.y).toBeLessThan(top + 2);
    expect(box.min.y).toBeLessThan(-0.5); // foundations end just below the ground
    expect(box.min.y).toBeGreaterThan(-6);
    const positions = model.geometry.getAttribute('position'), lonScale = 111_320 * Math.cos(zone.lat * Math.PI / 180);
    let outside = 0;
    for (let i = 0; i < positions.count; i++) {
      if (!pointInsideFootprint(zone.lat + positions.getZ(i) / 111_320, zone.lon - positions.getX(i) / lonScale, zone.footprint!)) outside++;
    }
    expect(outside / positions.count, name).toBeLessThan(0.05);
  }
});

it('swaps the simple church, chapel and Weissenhof estate for their models and keeps the neighbours', async () => {
  vi.stubGlobal('fetch', vi.fn(async (url: string) => new Response(new Uint8Array(readFileSync('public' + url)))));
  const sites = [['Johanneskirche am Feuersee', 48.7733299, 9.1645932, 45, 40],
    ['Grabkapelle auf dem Württemberg', 48.7820408, 9.2687406, 21.6, 36], ['Weißenhofsiedlung', 48.8005532, 9.1772977, 13.7, 160]] as const;
  for (const [name, lat, lon, top, reach] of sites) {
    const { group, zones } = createStuttgartLandmarks([{ lat, lon }], () => new THREE.Vector3(), async () => 0);
    await vi.waitFor(() => expect(group.getObjectByName(name + ' model')).toBeDefined());
    const model = group.getObjectByName(name + ' model') as THREE.Mesh;
    expect(group.getObjectByName(name)!.children).toHaveLength(1);
    expect(group.getObjectByName(name)!.rotation.y).toBe(0);
    group.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(model);
    expect(Math.abs(box.max.y - top), name).toBeLessThan(0.5);
    expect(Math.max(-box.min.x, box.max.x, -box.min.z, box.max.z), name).toBeLessThan(reach);
    if (name !== 'Weißenhofsiedlung') continue;
    const outlines = zones.filter(z => z.lat === lat).map(z => z.footprint!);
    expect(outlines).toHaveLength(11);
    const hidden = (north: number, east: number) => outlines.some(o =>
      pointInsideFootprint(lat + north / 111_320, lon + east / (111_320 * Math.cos(lat * Math.PI / 180)), o));
    expect(hidden(-75, 30)).toBe(true); // Le Corbusier's double house
    expect(hidden(-24, 20)).toBe(false); // the later house at Rathenaustraße 7
    const positions = model.geometry.getAttribute('position');
    let outside = 0; // balcony railings, steps and canopies reach up to 2 m beyond the mapped walls
    for (let i = 0; i < positions.count; i++) if (!hidden(positions.getZ(i), -positions.getX(i))) outside++;
    expect(outside / positions.count).toBeLessThan(0.15);
  }
});

it('keeps the simple tower when the model is missing', async () => {
  vi.stubGlobal('fetch', vi.fn(async () => new Response(null, { status: 404 })));
  const warn = vi.spyOn(console, 'warn').mockImplementation(() => undefined);
  const { skyline: group } = createStuttgartLandmarks(towerSite, () => new THREE.Vector3(), async () => 0);
  await vi.waitFor(() => expect(warn).toHaveBeenCalled());
  expect(group.getObjectByName('Fernsehturm Stuttgart')!.children.length).toBeGreaterThan(1);
  warn.mockRestore();
});

it('keeps Milaneo in view from an open cutting and hides it in a tunnel', async () => {
  vi.stubGlobal('fetch', vi.fn(async (url: string) => url.endsWith('milaneo.json.gz')
    ? new Response(new Uint8Array(file('milaneo'))) : new Response(null, { status: 404 })));
  const warn = vi.spyOn(console, 'warn').mockImplementation(() => undefined);
  const feed: GtfsRouteFeed = JSON.parse(readFileSync('public/data/routes-stadtbahn.json', 'utf8'));
  const blocks = stuttgartCity.mappedSceneryModels!(feed.routes.find(r => r.line === 'U12')!).filter(m => m.seenFromCuttings);
  const scene = new THREE.Scene();
  const streamer = new OsmSceneStreamer(scene, () => new THREE.Vector3(), async () => 0, [], undefined, false,
    undefined, undefined, undefined, undefined, blocks);
  streamer.update(blocks[1]);
  await vi.waitFor(() => expect(scene.getObjectByName('Stuttgart · milaneoWest')).toBeDefined());
  const seen = () => {
    let visible = true;
    for (let o = scene.getObjectByName('Stuttgart · milaneoCentre')!.parent; o; o = o.parent) visible &&= o.visible;
    return visible;
  };
  expect(seen()).toBe(true);
  streamer.setUnderground(true, true);
  expect(seen()).toBe(true);
  expect(streamer.group.visible).toBe(false);
  streamer.setUnderground(true);
  expect(seen()).toBe(false);
  streamer.dispose();
  expect(scene.children).toHaveLength(0);
  warn.mockRestore();
});

it('recognises a pool that lies completely on the site of a mapped model', () => {
  const site = [[48, 9], [48, 9.01], [48.01, 9.01], [48.01, 9]] as const;
  expect(ringInsideFootprint([[9.002, 48.002], [9.008, 48.002], [9.005, 48.008]], site)).toBe(true);
  expect(ringInsideFootprint([[9.002, 48.002], [9.018, 48.002], [9.005, 48.008]], site)).toBe(false);
  expect(ringInsideFootprint([], site)).toBe(false);
});
