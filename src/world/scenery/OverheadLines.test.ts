import { expect, it } from 'vitest';
import * as THREE from 'three';
import { buildOverheadLines, overheadSpans } from './OverheadLines';
import type { WorldLayerContext } from '../layers/WorldLayerContext';

it('omits tunnel spans and the existing detailed section', () => {
  const spans = overheadSpans(600, t => t >= .25 && t <= .35, { startM: 300, endM: 390 });
  expect(spans.length).toBeGreaterThan(0);
  for (const [start, end] of spans) {
    expect(end - start).toBeLessThanOrEqual(27);
    expect(start < 150 && end < 150 || start > 210).toBe(true);
    expect(end < 247 || start > 443).toBe(true);
  }
});

it('batches finite line geometry and respects rail lane offsets', () => {
  const curve = new THREE.LineCurve3(new THREE.Vector3(), new THREE.Vector3(0, 0, 600));
  const ctx = { route: { routeLengthM: 600, stations: [] }, curve, activeLaneOffsetM: -2, oppositeLaneOffsetM: 2,
    stationIsUnderground: (t: number) => t > .4 && t < .6,
    normalAt: () => new THREE.Vector3(1,0,0), laneOffsetAtT: (_: number, x: number) => x } as unknown as WorldLayerContext;
  const root = new THREE.Group();
  buildOverheadLines(ctx, root);
  expect(root.children.length).toBeGreaterThan(0);
  for (const lod of root.children) {
    const mesh = lod.children[0] as THREE.InstancedMesh;
    expect(mesh.count).toBeGreaterThan(0);
    expect(Number.isFinite(mesh.boundingSphere!.radius)).toBe(true);
  }
});

it('builds one centred conductor for the single-track Zacke', () => {
  const curve = new THREE.LineCurve3(new THREE.Vector3(), new THREE.Vector3(0, 0, 54));
  const context = { route: { routeLengthM: 54, stations: [] }, curve, guidewayKind: 'zacke',
    activeLaneOffsetM: 0, oppositeLaneOffsetM: 0, stationIsUnderground: () => false,
    normalAt: () => new THREE.Vector3(1, 0, 0), laneOffsetAtT: (_: number, x: number) => x } as unknown as WorldLayerContext;
  const root = new THREE.Group();
  buildOverheadLines(context, root);
  let wires = 0;
  const position = new THREE.Vector3(), scale = new THREE.Vector3(), rotation = new THREE.Quaternion(), matrix = new THREE.Matrix4();
  for (const lod of root.children) {
    const mesh = lod.children[0] as THREE.InstancedMesh;
    for (let i = 0; i < mesh.count; i++) {
      mesh.getMatrixAt(i, matrix);
      matrix.decompose(position, rotation, scale);
      if (Math.abs(position.y - 5.65) < 0.001 && Math.abs(scale.x - 0.045) < 0.001) {
        expect(position.x).toBeCloseTo(0);
        wires++;
      }
    }
  }
  expect(wires).toBe(12);
});

it('uses wider S-Bahn support spacing and keeps the two conductors on their lanes', () => {
  const spans = overheadSpans(90, () => false, undefined, 45);
  expect(spans).toEqual([[0, 45], [45, 90]]);
  const curve = new THREE.LineCurve3(new THREE.Vector3(), new THREE.Vector3(0, 0, 90));
  const context = { route: { routeLengthM: 90, stations: [] }, curve, guidewayKind: 's-bahn',
    activeLaneOffsetM: -2.35, oppositeLaneOffsetM: 2.35, stationIsUnderground: () => false,
    normalAt: () => new THREE.Vector3(1, 0, 0), laneOffsetAtT: (_: number, x: number) => x } as unknown as WorldLayerContext;
  const root = new THREE.Group();
  buildOverheadLines(context, root);
  const positions = new Set<number>();
  const position = new THREE.Vector3(), scale = new THREE.Vector3(), rotation = new THREE.Quaternion(), matrix = new THREE.Matrix4();
  for (const lod of root.children) {
    const mesh = lod.children[0] as THREE.InstancedMesh;
    for (let i = 0; i < mesh.count; i++) {
      mesh.getMatrixAt(i, matrix);
      matrix.decompose(position, rotation, scale);
      if (Math.abs(position.y - 5.65) < 0.001 && Math.abs(scale.x - 0.045) < 0.001) positions.add(Math.round(position.x * 100) / 100);
    }
  }
  expect([...positions].sort()).toEqual([-2.35, 2.35]);
});
