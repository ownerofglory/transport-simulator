import { existsSync, readFileSync, statSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { afterEach, expect, it, vi } from 'vitest';
import * as THREE from 'three';
import { HauptbahnhofScenery } from './HauptbahnhofScenery';
import { HAUPTBAHNHOF_SITE, fromSite, insideSite, siteGroundM, siteRail, streetHeightForRoute, toSite } from './hauptbahnhofSite';
import { loadStationModel } from '../stations/StationModelGeometry';

vi.mock('../stations/StationModelGeometry', async original => ({ ...await original<object>(), loadStationModel: vi.fn() }));

const { center } = HAUPTBAHNHOF_SITE;
const projectGeo = (lat: number, lon: number) => new THREE.Vector3(
  -(lon - center.lon) * 111_320 * Math.cos(center.lat * Math.PI / 180), 0, (lat - center.lat) * 111_320);
const settle = () => new Promise(resolve => setTimeout(resolve, 0));
const newModel = () => {
  const model = new THREE.Group();
  model.add(new THREE.Mesh(new THREE.BoxGeometry(), new THREE.MeshStandardMaterial()));
  return model;
};
const scenery = (options = {}) => new HauptbahnhofScenery({ projectGeo, groundHeight: async () => 10, loadWithinM: 1000, unloadBeyondM: 1500, ...options });

afterEach(() => { vi.mocked(loadStationModel).mockReset(); vi.restoreAllMocks(); });

it('converts between the map and the station frame', () => {
  const point = { x: 60, y: 420 };
  const back = toSite(fromSite(point));
  expect(back.x).toBeCloseTo(60, 1);
  expect(back.y).toBeCloseTo(420, 1);
  // Tracks leave towards the north-east.
  expect(fromSite({ x: 0, y: 500 }).lat).toBeGreaterThan(center.lat);
  expect(fromSite({ x: 0, y: 500 }).lon).toBeGreaterThan(center.lon);
  expect(insideSite({ x: 0, y: 0 })).toBe(true);
  expect(insideSite({ x: 0, y: -60 })).toBe(false);
});

it('keeps the outline on the border of the cut areas', () => {
  for (const [x, y] of HAUPTBAHNHOF_SITE.outline) {
    const around = [[-1, -1], [1, -1], [-1, 1], [1, 1]].map(([dx, dy]) => insideSite({ x: x + dx, y: y + dy }));
    expect(new Set(around).size).toBe(2);
  }
});

it('holds rails level at the buffers and blends to the terrain beyond the platforms', () => {
  expect(siteRail({ x: 0, y: 165 })).toEqual({ heightM: HAUPTBAHNHOF_SITE.railTopM, weight: 1 });
  expect(siteRail({ x: 0, y: 700 })!.weight).toBeCloseTo(0.5, 1);
  expect(siteRail({ x: 0, y: 800 })).toBeUndefined();
  expect(siteRail({ x: 120, y: 300 })).toBeUndefined();
  expect(siteGroundM({ x: 0, y: -46 })).toBeCloseTo(0);
});

it('meets the street of a passing route and leaves out contradicting ones', () => {
  const route = { routeLengthM: 200 };
  const street = [{ x: -90, y: -55 }, { x: 80, y: -55 }].map(fromSite);
  expect(streetHeightForRoute(route, street, () => 4, 6)).toBeCloseTo(4);
  expect(streetHeightForRoute(route, street, () => 40, 6)).toBeUndefined();
  // In a tunnel the route says nothing about the street.
  expect(streetHeightForRoute({ ...route, tunnelRanges: [{ startM: 0, endM: 200 }] }, street, () => 40, 6)).toBe(6);
  expect(streetHeightForRoute(route, [{ x: 0, y: 250 }, { x: 0, y: 400 }].map(fromSite), () => 6, 6)).toBeUndefined();
});

it('loads near the station, cuts only map scenery and frees the model far away', async () => {
  vi.mocked(loadStationModel).mockImplementation(async () => newModel());
  const terminus = scenery();
  terminus.update(5000, 0);
  expect(loadStationModel).not.toHaveBeenCalled();
  terminus.update(100, 0);
  terminus.update(90, 0);
  await settle();
  expect(loadStationModel).toHaveBeenCalledTimes(1);
  expect(terminus.ready).toBe(true);
  expect(terminus.root.position.y).toBe(10);
  const platform = fromSite({ x: 0, y: 160 });
  const { x, z } = projectGeo(platform.lat, platform.lon);
  expect(terminus.trackGround(x, z, 3)).toBeCloseTo(10 + HAUPTBAHNHOF_SITE.railTopM - 0.3);

  const tile = newModel(), placed = newModel();
  placed.children[0].userData.placedModel = true;
  tile.add(placed);
  terminus.cutOut(tile);
  const material = (mesh: THREE.Object3D) => (mesh as THREE.Mesh).material as THREE.Material;
  expect(material(tile.children[0]).userData.terminusCut).toBe(true);
  expect(material(placed.children[0]).userData.terminusCut).toBeUndefined();

  terminus.update(1400, 0);
  expect(terminus.ready).toBe(true);
  terminus.update(1600, 0);
  expect(terminus.ready).toBe(false);
  expect(terminus.root.children).toHaveLength(0);
  expect(terminus.trackGround(x, z, 3)).toBe(3);
  terminus.dispose();
});

it('fades the fill light at night but keeps lamps lit', async () => {
  const model = newModel(), lamp = newModel();
  const material = (group: THREE.Group) => (group.children[0] as THREE.Mesh).material as THREE.MeshStandardMaterial;
  material(model).userData.fillLight = true;
  model.add(lamp);
  vi.mocked(loadStationModel).mockResolvedValueOnce(model);
  const terminus = scenery();
  terminus.setDaylightFactor(0.25);
  terminus.update(0, 0);
  await settle();
  expect(material(model).emissiveIntensity).toBe(0.25);
  terminus.setDaylightFactor(0);
  expect(material(model).emissiveIntensity).toBe(0);
  expect(material(lamp).emissiveIntensity).toBe(1);
  terminus.dispose();
});

it('drops a model that arrives after disposal, and keeps the map when it fails', async () => {
  const model = newModel();
  let arrive = (_: THREE.Group) => {};
  const arrival = new Promise<THREE.Group>(resolve => { arrive = resolve; });
  const freed = vi.spyOn((model.children[0] as THREE.Mesh).geometry, 'dispose');
  vi.mocked(loadStationModel).mockReturnValueOnce(arrival);
  const terminus = scenery();
  terminus.update(0, 0);
  await vi.waitFor(() => expect(loadStationModel).toHaveBeenCalled());
  terminus.dispose();
  arrive(model);
  await settle();
  expect(terminus.root.children).toHaveLength(0);
  expect(freed).toHaveBeenCalled();

  vi.spyOn(console, 'warn').mockImplementation(() => {});
  vi.mocked(loadStationModel).mockRejectedValueOnce(new Error('offline'));
  const failing = scenery();
  failing.update(0, 0);
  await settle();
  expect(failing.ready).toBe(false);
});

it('ships a compact model with building, platforms and passage', () => {
  const file = 'public/data/stations/hauptbahnhof-terminus.glb.gz';
  expect(existsSync(file)).toBe(true);
  expect(statSync(file).size).toBeLessThan(6e6);
  const glb = gunzipSync(readFileSync(file));
  const json = JSON.parse(glb.subarray(20, 20 + glb.readUInt32LE(12)).toString());
  const names = json.nodes.map((node: { name: string }) => node.name);
  expect(names).toEqual(expect.arrayContaining(['Muschelkalk ashlar', 'Platform asphalt', 'Track ballast']));
  // glTF x points left, z along the tracks.
  const z = json.accessors.filter((a: { type: string; min?: number[] }) => a.type === 'VEC3' && a.min);
  expect(Math.max(...z.map((a: { max: number[] }) => a.max[2]))).toBeGreaterThan(590);
});
