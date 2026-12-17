import { FacadeKit } from './FacadeKit';
import * as THREE from 'three';
import type { CorridorTerrain } from './CorridorTerrain';
import type { CorridorSurvey } from './CorridorSurvey';
import type { StreetSurface } from './StreetSurface';

const plaster = [0xe8cda6, 0xede2c9, 0xdaa68a, 0xc3c7b9, 0xf0dfbb, 0xdec7b6];
const tiles = [0x964a34, 0x744537, 0x555051, 0xac6044];

// LoD2 records the enclosing surfaces. A repeated window bay keeps the original
// street treatment without extruding another building inside the CityGML shell.
function windowBay() {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 128;
  const ctx = canvas.getContext('2d')!;
  for (const [color, x, y, w, h] of [
    ['#ffffff', 0, 0, 128, 128], ['#a59b8d', 30, 25, 68, 80],
    ['#f7f5eb', 32, 27, 64, 76], ['#495e6d', 35, 30, 58, 70],
    ['#f4f4f4', 63, 30, 2, 70], ['#f4f4f4', 35, 51, 58, 2],
    ['#948b7d', 27, 103, 74, 4], ['#ebe7df', 0, 125, 128, 3]
  ] as const) {
    ctx.fillStyle = color;
    ctx.fillRect(x, y, w, h);
  }
  const map = new THREE.CanvasTexture(canvas);
  map.wrapS = map.wrapT = THREE.RepeatWrapping;
  map.colorSpace = THREE.SRGBColorSpace;
  map.anisotropy = 4;
  return map;
}

class Batch {
  positions: number[] = [];
  colors: number[] = [];
  uvs: number[] = [];

  vertex(p: THREE.Vector3, color: THREE.Color, u = 0, v = 0) {
    this.positions.push(p.x, p.y, p.z);
    this.colors.push(color.r, color.g, color.b);
    this.uvs.push(u, v);
  }

  mount(parent: THREE.Object3D, material: THREE.Material, name: string) {
    if (!this.positions.length) return;
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(this.positions, 3));
    geometry.setAttribute('color', new THREE.Float32BufferAttribute(this.colors, 3));
    geometry.setAttribute('uv', new THREE.Float32BufferAttribute(this.uvs, 2));
    geometry.computeVertexNormals();
    const mesh = new THREE.Mesh(geometry, material);
    mesh.castShadow = mesh.receiveShadow = true;
    mesh.name = name;
    parent.add(mesh);
  }
}

export function buildSurveyBuildings(parent: THREE.Object3D, survey: CorridorSurvey, terrain: CorridorTerrain, replaced: ReadonlySet<number>) {
  const kit = survey.data.facades && new FacadeKit(survey.data.facades, terrain);
  const shops = survey.data.shopfronts && new Set(survey.data.shopfronts);
  const batches = new Map<string, Batch>();
  survey.data.buildings.forEach(([walls, roofs], seed) => {
    if (replaced.has(seed)) return;
    const anchor = survey.point(walls[0][0]);
    const sample = terrain.sample(anchor.x, anchor.z);
    if (!sample || sample.distance >= 155) return;
    const faces = walls.map(face => face.map(v => survey.point(v)));
    let bottom = Infinity, floor = Infinity, nearest = Infinity;
    for (const face of faces) for (const p of face) {
      floor = Math.min(floor, p.y);
      const ground = terrain.sample(p.x, p.z);
      if (!ground) continue;
      bottom = Math.min(bottom, ground.height - 0.45);
      nearest = Math.min(nearest, ground.distance);
    }
    if (!Number.isFinite(bottom) || nearest < 5) return;
    const key = Math.floor(anchor.x / 160) + '/' + Math.floor(anchor.z / 160);
    if (!batches.has(key)) batches.set(key, new Batch());
    const batch = batches.get(key)!;
    const wall = new THREE.Color(plaster[(seed + Math.floor(seed / 5)) % plaster.length]);
    if (kit) {
      // Prefer a long elevation facing the tracks for the entrance and balconies.
      let front: THREE.Vector3[] | undefined, best = -Infinity;
      for (const face of faces) {
        const a = face[0], b = face[1], c = face[2];
        const normal = new THREE.Vector3().subVectors(b, a).cross(new THREE.Vector3().subVectors(c, a)).normalize();
        const mid = new THREE.Box3().setFromPoints(face).getCenter(new THREE.Vector3());
        const width = 2 * Math.max(...face.map(p => Math.hypot(p.x - mid.x, p.z - mid.z)));
        if (width < 3) continue;
        const here = terrain.sample(mid.x, mid.z)?.distance ?? 180;
        const facing = terrain.sample(mid.x + normal.x * 4, mid.z + normal.z * 4)?.distance ?? 180;
        const score = Math.min(width, 20) + (here - facing) * 4 - here * 0.3;
        if (score > best) { best = score; front = face; }
      }
      for (const face of faces) kit.wall(face, seed, floor, face === front, shops?.has(seed));
    }
    const roof = new THREE.Color(tiles[seed % tiles.length]);
    // Preserve absolute eaves and ridges. Only the foot of the wall extends
    // below the fitted road cut, including on the downhill side of the block.
    for (const face of faces) {
      const first = face[0];
      let width = 0, top = -Infinity, base = Infinity;
      for (const p of face) {
        width = Math.max(width, Math.hypot(p.x - first.x, p.z - first.z));
        top = Math.max(top, p.y);
        base = Math.min(base, p.y);
      }
      const bays = width < 1.8 || top - base < 2.7 ? 0 : Math.round(width / 3);
      for (const p of face) {
        const u = bays ? bays * Math.hypot(p.x - first.x, p.z - first.z) / width : 0;
        const v = (p.y - floor) / 3.35;
        if (p.y <= floor + 0.05) p.y = Math.min(p.y, bottom);
        batch.vertex(p, wall, u, v);
      }
    }
    const roofFaces = roofs.map(face => face.map(v => survey.point(v)));
    for (const face of roofFaces) for (const p of face) batch.vertex(p, roof);
    kit?.roof(roofFaces, seed);
  });
  kit?.mount(parent);
  const material = new THREE.MeshStandardMaterial({ map: kit ? null : windowBay(), vertexColors: true, side: THREE.DoubleSide });
  for (const batch of batches.values()) batch.mount(parent, material, 'LoD2 buildings');
}

export function buildSurveyRoads(parent: THREE.Object3D, survey: CorridorSurvey, terrain: CorridorTerrain, surface: StreetSurface) {
  addStreets(parent, survey, terrain, surface, false);
  addStreets(parent, survey, terrain, surface, true);
}

function addStreets(parent: THREE.Object3D, survey: CorridorSurvey, terrain: CorridorTerrain, surface: StreetSurface, walking: boolean) {
  const positions: number[] = [], indices: number[] = [];
  const normal = new THREE.Vector3();
  for (const [width, line] of walking ? survey.data.footways : survey.data.roads) {
    const points = line.map(([e, n]) => survey.point([e, n, 0]));
    const columns = Math.ceil(width / 1.5);
    for (let i = 0; i < points.length; i++) {
      const a = points[Math.max(0, i-1)], b = points[Math.min(points.length-1, i+1)];
      normal.set(b.z-a.z, 0, a.x-b.x).normalize();
      for (let j = 0; j <= columns; j++) {
        const p = points[i].clone().addScaledVector(normal, width * (j / columns - 0.5));
        const sample = terrain.sample(p.x, p.z);
        const height = sample?.height ?? survey.height(p.x, p.z);
        if (height === undefined) throw new Error('Road outside terrain coverage');
        const k = positions.length / 3;
        const blend = THREE.MathUtils.smoothstep(sample?.distance ?? 100, 11, 20);
        const offset = walking ? THREE.MathUtils.lerp(0.27, 0.08, blend) : THREE.MathUtils.lerp(0.30, 0.115, blend);
        positions.push(p.x, height + offset, p.z);
        if (i && j) indices.push(k-columns-2, k-columns-1, k, k, k-1, k-columns-2);
      }
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  surface.add(geometry);
  const mesh = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({ color: walking ? 0xbfb8ab : 0x55565a, side: THREE.DoubleSide }));
  mesh.receiveShadow = true;
  mesh.name = walking ? 'Mapped footways' : 'Mapped streets';
  parent.add(mesh);
}
