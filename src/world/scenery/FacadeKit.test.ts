import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import * as THREE from 'three';
import { afterEach, expect, it, vi } from 'vitest';
import type { SurveyData } from './CorridorSurvey';
import { FacadeKit } from './FacadeKit';
import { CorridorTerrain } from './CorridorTerrain';

const data: SurveyData = JSON.parse(gunzipSync(readFileSync('public/data/scenery/u15.json.gz')).toString());

afterEach(() => vi.restoreAllMocks());

it('projects Blender modules outward, fits the storeys and keeps the distant representation aligned', () => {
  const context: Partial<CanvasRenderingContext2D> = { beginPath() {}, lineTo() {}, closePath() {}, fill() {}, stroke() {} };
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(context as CanvasRenderingContext2D);
  const terrain = Object.create(CorridorTerrain.prototype);
  terrain.sample = () => ({ height: 0, distance: 18 });
  const kit = new FacadeKit(data.facades!, terrain);
  const root = new THREE.Group();
  for (let i = 0; i < 12; i++) {
    const a = new THREE.Vector3(0, 0, -i*8), b = a.clone().setX(14);
    const c = b.clone().setY(10), d = a.clone().setY(10);
    kit.wall([a,b,c,a,c,d], i, 0, true);
  }
  kit.mount(root);
  const parts = new Set<string>();
  for (const cell of root.children) {
    expect(cell).toBeInstanceOf(THREE.LOD);
    const [near, far] = cell.children;
    expect(near.position.equals(far.position)).toBe(true);
    for (const mesh of near.children) {
      if (!(mesh instanceof THREE.InstancedMesh)) throw new Error('Unbatched detail');
      parts.add(mesh.name);
      const m = new THREE.Matrix4();
      for (let i = 0; i < mesh.count; i++) {
        mesh.getMatrixAt(i, m);
        expect(m.elements[10]).toBeGreaterThan(0);
        const box = new THREE.Box3().setFromBufferAttribute(mesh.geometry.getAttribute('position')).applyMatrix4(m);
        expect(box.max.y).toBeLessThanOrEqual(10.01);
        expect(box.min.x).toBeGreaterThan(-0.01);
        expect(box.max.x).toBeLessThan(14.01);
      }
    }
  }
  for (const part of ['Balcony', 'Juliet', 'Entrance', 'Shop', 'Roller', 'Shutters', 'Window', 'Gutter', 'Downpipe', 'Plinth', 'Band']) {
    expect(parts.has('Blender · ' + part), part).toBe(true);
  }
});

it('preserves upward-facing CityGML roof triangles in the imported package', () => {
  let up = 0, down = 0;
  for (const [, roofs] of data.buildings) for (const face of roofs) {
    const [a, b, c] = face;
    const cross = (b[0]-a[0])*(c[1]-a[1]) - (b[1]-a[1])*(c[0]-a[0]);
    if (cross > 0) up++;
    if (cross < 0) down++;
  }
  expect(up).toBeGreaterThan(1000);
  expect(down / up).toBeLessThan(0.02);
});
