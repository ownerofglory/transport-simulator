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
const routes = feed.routes.filter(route => route.line === 'U15');

const data: SurveyData = JSON.parse(gunzipSync(readFileSync('public/data/scenery/u15.json.gz')).toString());
const cases = routes.flatMap(route => [false, true].map(measured => ({ route, measured, destination: route.destination })));
it.each(cases)('fits the rendered hillside and pavement on U15 toward $destination (survey=$measured)', ({ route, measured }) => {
  const section = stuttgartCity.detailSection!(route)!;
  const survey = measured ? new CorridorSurvey(data, route) : undefined;
  const base = createRouteCurve(route);
  const curve = survey ? survey.align(base, route, section) : base;
  if (survey) {
    expect(curve).not.toBe(base);
    let grade = 0, slowest = Infinity, fastest = 0;
    for (let d = section.startM - 100; d < section.endM + 100; d++) {
      const delta = curve.getPointAt((d+1)/route.routeLengthM).sub(curve.getPointAt(d/route.routeLengthM));
      grade = Math.max(grade, Math.abs(delta.y) / Math.hypot(delta.x,delta.z));
      slowest = Math.min(slowest,delta.length());
      fastest = Math.max(fastest,delta.length());
    }
    expect(grade).toBeLessThan(0.1);
    expect(slowest).toBeGreaterThan(0.8);
    expect(fastest).toBeLessThan(1.2);
  }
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
  if (survey) {
    const streets = new THREE.Group();
    buildSurveyRoads(streets, survey, terrain, surface);
    expect(streets.children).toHaveLength(2);
    const models = new THREE.Group();
    const replaced = buildSurveyModels(models, survey, terrain, surface);
    expect(replaced.size).toBeGreaterThan(30);
    const counts = new Map<string, number>();
    for (const batch of models.children) {
      expect(batch).toBeInstanceOf(THREE.LOD);
      const mesh = batch.children[0];
      if (!(mesh instanceof THREE.InstancedMesh)) throw new Error('Expected batched scenery');
      mesh.computeBoundingSphere();
      expect(Number.isFinite(mesh.boundingSphere!.radius)).toBe(true);
      counts.set(mesh.name, (counts.get(mesh.name) ?? 0) + mesh.count);
      mesh.dispose();
      mesh.geometry.dispose();
      mesh.material.dispose();
    }
    expect(counts.get('Stuttgart · signal')).toBeGreaterThan(20);
    expect(counts.get('Stuttgart · streetTree')).toBeGreaterThan(70);
    expect(counts.get('Stuttgart · villa')).toBeGreaterThan(0);
    expect(buildSurveyModels(new THREE.Group(), new CorridorSurvey({ ...data, models: undefined }, route), terrain, surface).size).toBe(0);
    for (const mesh of streets.children) {
      if (!(mesh instanceof THREE.Mesh)) throw new Error('Expected street geometry');
      const vertices = mesh.geometry.getAttribute('position');
      let clearance = Infinity, highest = -Infinity;
      for (let i = 0; i < vertices.count; i += 13) {
        const sample = terrain.sample(vertices.getX(i), vertices.getZ(i))!;
        const gap = vertices.getY(i) - sample.height;
        clearance = Math.min(clearance, gap);
        highest = Math.max(highest, gap);
      }
      expect(clearance).toBeGreaterThan(0.07);
      expect(highest).toBeLessThan(0.31);
      mesh.geometry.dispose();
      mesh.material.dispose();
    }
  }
  const road = new THREE.PlaneGeometry(10, 10).rotateX(-Math.PI / 2).translate(0, 1, 0);
  const deck = road.clone().translate(0, 0.8, 0);
  surface.add(road);
  surface.addPlatform(deck, section.startM - 500);
  expect(surface.heightAt(-3, 1)).toBeCloseTo(1);
  surface.addPlatform(deck, section.startM);
  expect(surface.heightAt(-3, 1)).toBeCloseTo(1.8);
  const ray = new THREE.Raycaster();
  const down = new THREE.Vector3(0, -1, 0);
  let measuredSamples = 0;
  let min = Infinity, max = -Infinity;
  for (let d = section.startM; d <= section.endM; d++) {
    const t = d / route.routeLengthM;
    const center = curve.getPointAt(t), dir = curve.getTangentAt(t);
    const normal = new THREE.Vector3(dir.z, 0, -dir.x).normalize();
    for (const offset of [-12, -9.5, -3.2, 0, 3.2, 9.5, 12]) {
      const p = center.clone().addScaledVector(normal, offset);
      const delta = terrain.sample(p.x, p.z)!.height - center.y;
      min = Math.min(min, delta);
      max = Math.max(max, delta);
    }
    if (survey) {
      const hillside = center.clone().addScaledVector(normal, 60);
      const h = survey.height(hillside.x, hillside.z);
      if (h === undefined) throw new Error('DGM gap at ' + d);
      const sample = terrain.sample(hillside.x, hillside.z)!;
      if (sample.distance > 42 && Math.abs(sample.height - h) < 0.5) measuredSamples++;
    }
    if (Math.round(d - section.startM) % 40 === 0) {
      ray.set(center.clone().addScaledVector(down, -500), down);
      const hit = ray.intersectObject(ground, true)[0];
      expect(hit.point.y).toBeCloseTo(terrain.sample(center.x, center.z)!.height, 2);
    }
  }
  if (survey) expect(measuredSamples).toBeGreaterThan(2800);
  expect(min).toBeGreaterThan(-0.25);
  expect(max).toBeLessThan(0);

  // A flat extension past the endpoint used to bury the Olgaeck portal
  // and leave a gap below the climb past Stelle.
  for (const direction of [-1, 1]) {
    const endpoint = direction < 0 ? section.startM : section.endM;
    for (let offset = 0; offset <= 300; offset += 5) {
      const d = endpoint + direction * offset;
      if (route.tunnelRanges?.some(r => d >= r.startM && d <= r.endM)) break;
      const p = curve.getPointAt(d / route.routeLengthM);
      const gap = p.y - terrain.sample(p.x, p.z)!.height;
      expect(gap).toBeGreaterThan(0);
      expect(gap).toBeLessThan(0.25);
    }
  }

  const p = curve.getPointAt((section.startM + 150) / route.routeLengthM);
  const footprint = [[20,0], [42,0], [42,40], [20,40], [20,0]].map(([x,z]) => new THREE.Vector3(p.x+x, 0, p.z+z));
  const foundation = terrain.footprint(footprint)!;
  for (const corner of footprint) expect(foundation.bottom).toBeLessThan(terrain.sample(corner.x, corner.z)!.height);
});
