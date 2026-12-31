import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { expect, it } from 'vitest';
import * as THREE from 'three';
import { stuttgartCity } from '../../cities/stuttgart';
import { pointInsideFootprint } from '../../osm-scene';
import { createRouteCurve, type GtfsRouteFeed } from '../../route';
import type { WorldLayerContext } from '../layers/WorldLayerContext';
import decks from './bridge-decks.json';
import { bridgeDeckSpans } from './bridgeDecks';
import { buildOverheadLines } from './OverheadLines';
import { unpack } from './SurveyModels';

const feed: GtfsRouteFeed = JSON.parse(readFileSync('public/data/routes-stadtbahn.json', 'utf8'));
const u6 = feed.routes.filter(route => route.line === 'U6');
const model = stuttgartCity.mappedSceneryModels!(u6[0]).find(m => m.key === 'a8Arch')!;

it('shows the A8 arch on the U6 only', () => {
  expect(model).toBeDefined();
  const other = stuttgartCity.mappedSceneryModels!(feed.routes.find(route => route.line === 'U12')!);
  expect(other.map(m => m.key)).not.toContain('a8Arch');
  expect(bridgeDeckSpans(feed.routes.find(route => route.line === 'U12')!)).toEqual([]);
});

it('runs the U6 in both directions along the middle of the deck, just above it', () => {
  const geometry = unpack(JSON.parse(gunzipSync(readFileSync('public/data/scenery/stadtbahnbruecke-a8.json.gz')).toString()).a8Arch);
  const deckMesh = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }));
  const [{ axis }] = decks;
  const ground = axis[10][3];
  expect(u6).toHaveLength(2);
  for (const route of u6) {
    const [span, ...more] = bridgeDeckSpans(route);
    expect(more).toEqual([]);
    expect(span.endM - span.startM).toBeGreaterThan(135);
    expect(span.endM - span.startM).toBeLessThan(150);
    const curve = createRouteCurve(route), [lat0, lon0] = route.geoPoints![0], lonScale = 111_320 * Math.cos(lat0 * Math.PI / 180);
    // The same placement as OsmSceneStreamer: the model stands on the motorway below the track.
    deckMesh.position.set(-(model.lon - lon0) * lonScale, ground - route.elevationDatumM!, (model.lat - lat0) * 111_320);
    deckMesh.updateMatrixWorld();
    for (let d = span.startM + 10; d < span.endM - 10; d += 5) {
      const t = d / route.routeLengthM, p = curve.getPointAt(t), tangent = curve.getTangentAt(t);
      const side = new THREE.Vector3(tangent.z, 0, -tangent.x).normalize();
      for (const lateral of [-3.8, -2.1, 0, 2.1, 3.8]) {
        const from = p.clone().addScaledVector(side, lateral).add(new THREE.Vector3(0, 3, 0));
        const hit = new THREE.Raycaster(from, new THREE.Vector3(0, -1, 0), 0, 6).intersectObject(deckMesh)[0];
        expect(hit, `${route.id} ${d.toFixed()} ${lateral}`).toBeDefined();
        expect(hit.distance).toBeGreaterThan(3);
        expect(hit.distance).toBeLessThan(3.15);
      }
      // Trains must pass between the arches, which stand beside the deck.
      for (const direction of [-1, 1]) {
        const from = p.clone().add(new THREE.Vector3(0, 2.5, 0));
        const hit = new THREE.Raycaster(from, side.clone().multiplyScalar(direction), 0, 3.8).intersectObject(deckMesh);
        expect(hit).toEqual([]);
      }
    }
    // Ramps no steeper than the line can be, with no step at either end of the bridge.
    for (let d = span.startM - 250; d < span.endM + 250; d += 5) {
      const a = curve.getPointAt(d / route.routeLengthM), b = curve.getPointAt((d + 5) / route.routeLengthM);
      expect(Math.abs(b.y - a.y) / 5, `${route.id} ${d.toFixed()}`).toBeLessThan(0.045);
    }
  }
});

it('covers the model with its outline', () => {
  const geometry = unpack(JSON.parse(gunzipSync(readFileSync('public/data/scenery/stadtbahnbruecke-a8.json.gz')).toString()).a8Arch);
  const p = geometry.getAttribute('position'), lonScale = 111_320 * Math.cos(model.lat * Math.PI / 180);
  let outside = 0;
  for (let i = 0; i < p.count; i++) {
    if (!pointInsideFootprint(model.lat + p.getZ(i) / 111_320, model.lon - p.getX(i) / lonScale, model.footprint)) outside++;
  }
  expect(outside / p.count).toBeLessThan(0.02);
});

it('stands the overhead line masts on the deck, not beside it', () => {
  const [route] = u6, curve = createRouteCurve(route), [span] = bridgeDeckSpans(route);
  const normalAt = (t: number) => { const v = curve.getTangentAt(t); return new THREE.Vector3(v.z, 0, -v.x).normalize(); };
  const ctx = { route, curve, guidewayKind: 'stadtbahn', activeLaneOffsetM: -2.1, oppositeLaneOffsetM: 2.1,
    // Only the bridge and its ramps, to keep the test quick.
    stationIsUnderground: (t: number) => Math.abs(t * route.routeLengthM - (span.startM + span.endM) / 2) > 150,
    normalAt, laneOffsetAtT: (_: number, x: number) => x } as unknown as WorldLayerContext;
  const root = new THREE.Group();
  buildOverheadLines(ctx, root);
  const matrix = new THREE.Matrix4(), at = new THREE.Vector3(), turn = new THREE.Quaternion(), size = new THREE.Vector3();
  let onDeck = 0, beside = 0;
  root.traverse(object => {
    if (!(object instanceof THREE.InstancedMesh)) return;
    for (let i = 0; i < object.count; i++) {
      object.getMatrixAt(i, matrix);
      matrix.decompose(at, turn, size);
      const upright = Math.abs(new THREE.Vector3(0, 0, 1).applyQuaternion(turn).y) > 0.99;
      if (!upright || size.z < 7) continue;
      let nearest = Infinity, nearestD = 0;
      for (let d = span.startM - 30; d <= span.endM + 30; d += 0.5) {
        const q = curve.getPointAt(d / route.routeLengthM), away = Math.hypot(q.x - at.x, q.z - at.z);
        if (away < nearest) [nearest, nearestD] = [away, d];
      }
      if (nearestD > span.startM && nearestD < span.endM) nearest < 1 ? onDeck++ : beside++;
    }
  });
  expect(onDeck).toBeGreaterThan(3);
  expect(beside).toBe(0);
});
