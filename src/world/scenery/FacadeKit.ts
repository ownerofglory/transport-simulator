import * as THREE from 'three';
import type { SurveyData } from './CorridorSurvey';
import type { CorridorTerrain } from './CorridorTerrain';
import { unpack } from './SurveyModels';

type Kit = NonNullable<SurveyData['facades']>;
type Part = 'Shutters' | 'Window' | 'Roller' | 'Juliet' | 'Entrance' | 'Shop' | 'Gable' | 'Balcony' | 'Chimney' | 'Dormer'
  | 'Gutter' | 'Downpipe' | 'Plinth' | 'Band';
type Cell = Map<Part, THREE.Matrix4[]>;
const up = new THREE.Vector3(0, 1, 0);

// Project the same Blender parts into an atlas for distant walls. All distant
// windows in a cell share a draw call, without a second set of artist assets.
function atlas(kit: Kit, parts: string[]) {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 1024;
  const ctx = canvas.getContext('2d')!;
  const color = new THREE.Color();
  parts.forEach((name, tile) => {
    const { triangles, mm, size } = kit[name];
    const x = tile % 4 * 256 + 128, y = Math.floor(tile / 4) * 256 + 248;
    const faces = [];
    for (let i = 0; i < triangles.length; i += 4) {
      const corners = triangles.slice(i, i + 3).map(index => index * 3);
      faces.push({ corners, depth: corners.reduce((sum, j) => sum + mm[j+2], 0), rgb: triangles[i+3] });
    }
    for (const { corners, rgb } of faces.sort((a, b) => a.depth - b.depth)) {
      ctx.fillStyle = ctx.strokeStyle = color.setRGB(rgb >> 16, (rgb >> 8) & 255, rgb & 255)
        .multiplyScalar(1 / 255).getStyle();
      ctx.beginPath();
      for (const j of corners) ctx.lineTo(x + mm[j] * 0.24 / size[0], y - mm[j+1] * 0.24 / size[1]);
      ctx.closePath();
      ctx.fill();
      ctx.stroke();
    }
  });
  const map = new THREE.CanvasTexture(canvas);
  map.colorSpace = THREE.SRGBColorSpace;
  map.anisotropy = 4;
  return map;
}

export class FacadeKit {
  private cells = new Map<string, Cell>();
  constructor(private kit: Kit, private terrain: CorridorTerrain) {}

  private add(part: Part, p: THREE.Vector3, yaw: number, width: number, height: number, inset = 0.015) {
    const [w, h, depth] = this.kit[part].size;
    const scale = new THREE.Vector3(width / w, height / h, THREE.MathUtils.clamp(width / w, 0.72, 1));
    const offset = depth * scale.z / 2 - inset;
    p.x += Math.sin(yaw) * offset;
    p.z += Math.cos(yaw) * offset;
    const key = Math.floor(p.x / 110) + '/' + Math.floor(p.z / 110);
    if (!this.cells.has(key)) this.cells.set(key, new Map());
    const cell = this.cells.get(key)!;
    if (!cell.has(part)) cell.set(part, []);
    cell.get(part)!.push(new THREE.Matrix4().compose(p, new THREE.Quaternion().setFromAxisAngle(up, yaw), scale));
  }

  wall(face: THREE.Vector3[], seed: number, floor: number, frontage: boolean, retail = seed % 5 === 1) {
    const normal = new THREE.Vector3();
    const cross = new THREE.Vector3(), edge = new THREE.Vector3();
    for (let i = 0; i < face.length; i += 3) {
      normal.add(cross.subVectors(face[i+1], face[i]).cross(edge.subVectors(face[i+2], face[i])));
    }
    normal.y = 0;
    if (normal.lengthSq() < 1) return;
    normal.normalize();
    const yaw = Math.atan2(normal.x, normal.z);
    const across = new THREE.Vector3(normal.z, 0, -normal.x);
    const u = face.map(p => across.dot(p));
    const left = Math.min(...u), width = Math.max(...u) - left;
    if (width < 1.65) return;
    const origin = face[0].clone().addScaledVector(across, left - u[0]);
    const at = (x: number, y: number) => origin.clone().addScaledVector(across, x).setY(y);
    // Intersect a vertical line with the triangulated wall. Check both ends of
    // every opening so frames cannot poke through stepped eaves or gables.
    const bounds = (x: number) => {
      let low = Infinity, high = -Infinity;
      for (let i = 0; i < face.length; i++) {
        const j = i % 3 === 2 ? i - 2 : i + 1;
        if (u[i] === u[j]) continue;
        const t = (left + x - u[i]) / (u[j] - u[i]);
        if (t < 0 || t > 1) continue;
        const y = THREE.MathUtils.lerp(face[i].y, face[j].y, t);
        low = Math.min(low, y);
        high = Math.max(high, y);
      }
      return { low, high };
    };
    const style = (seed * 7 + Math.floor(seed / 3)) % 6;
    const bays = Math.max(1, Math.round(width / (style === 0 || style === 3 ? 3.65 : 3.05)));
    const pitch = width / bays;
    const shop = frontage && width > 8 && retail;
    const mid = Math.floor(bays / 2);
    const start = bounds(0.08), end = bounds(width - 0.08);
    const eaves = Math.min(start.high, end.high);
    if (!Number.isFinite(eaves)) return;
    const rows = Math.max(1, Math.round((eaves - floor) / 3.18));
    const storey = THREE.MathUtils.clamp((eaves - floor) / rows, 2.85, 3.55);
    const groundLevel = (x: number) => {
      const p = at(x, floor);
      return this.terrain.sample(p.x, p.z)?.height ?? floor;
    };
    const baseLine = Math.max(start.low, end.low);
    const levelEdge = Math.abs(start.high - end.high) < 0.18 && Math.abs(bounds(width/2).high - eaves) < 0.18;
    if (levelEdge && eaves - baseLine > 2.4) {
      this.add('Gutter', at(width/2, eaves - 0.14), yaw, width, 0.15);
      if (width > 5 && eaves - groundLevel(0.18) > 2) {
        const bottom = Math.max(groundLevel(0.18), baseLine - 0.25);
        this.add('Downpipe', at(0.18, bottom), yaw, 0.115, eaves - bottom - 0.12, -0.02);
      }
    }
    if (baseLine <= floor + 0.25 && eaves - floor > 2.6) {
      const bottom = Math.min(floor, groundLevel(0), groundLevel(width)) - 0.15;
      this.add('Plinth', at(width/2, bottom), yaw, width, floor + 0.53 - bottom, 0.055);
      if ((shop || style === 1 || style === 5) && rows > 1) {
        this.add('Band', at(width/2, floor + storey - 0.05), yaw, width, 0.13);
      }
    }
    for (let col = 0; col < bays; col++) {
      const x = pitch * (col + 0.5);
      const a = bounds(x - pitch * 0.41), b = bounds(x + pitch * 0.41);
      const low = Math.max(a.low, b.low), high = Math.min(a.high, b.high);
      const p = at(x, floor);
      const terrain = this.terrain.sample(p.x, p.z);
      const ground = low <= floor + 0.05 ? terrain?.height ?? low : Math.max(low, terrain?.height ?? low);
      if (!Number.isFinite(ground) || !Number.isFinite(high) || high - ground < 1.9) continue;
      const clear = (terrain?.distance ?? 0) > 8;
      const door = frontage && col === mid && pitch > 2.1;
      const level = Math.max(-1, Math.round((ground - floor) / storey));
      for (let row = level; row < Math.min(rows, 20); row++) {
        const base = floor + row * storey;
        if (base + 1.8 > high) break;
        if (row === level && clear && (door || shop) && high > ground + 2.7 && Math.abs(ground - base) < 0.55) {
          const part = door ? 'Entrance' : 'Shop';
          this.add(part, at(x, ground - 0.08), yaw, door ? Math.min(2.4, pitch * 0.86) : pitch * 0.97,
            Math.min(3.05, base + storey - ground - 0.06, high - ground - 0.08), 0.12);
          continue;
        }
        const balcony = clear && frontage && row > level && pitch > 2.95 && (style === 0 || style === 3)
          && (col === 0 || col === bays-1 || col % 4 === 2);
        const part = balcony ? 'Balcony' : style === 2 && pitch > 2.7 ? 'Shutters'
          : style === 4 && row > 0 ? 'Juliet' : (seed + col * 3 + row * 7) % 5 === 0 ? 'Roller' : 'Window';
        const sill = base + (balcony ? 0.10 : part === 'Juliet' ? 0.38 : 0.77);
        const h = Math.min(storey * (balcony ? 0.83 : part === 'Juliet' ? 0.72 : 0.58), high - sill - 0.18);
        if (sill < ground + 0.03 || h < 1.35) continue;
        const w = Math.min(pitch * 0.82, this.kit[part].size[0] * (style === 1 ? 1.16 : 1));
        this.add(part, at(x, sill), yaw, w, h, balcony ? 0.04 : 0.012);
      }
    }
    if (eaves > floor + 2 && bounds(width/2).high > eaves + 1.8 && width > 4) {
      this.add('Gable', at(width/2, eaves + 0.27), yaw, 0.92, 0.92);
    }
  }

  roof(faces: THREE.Vector3[][], seed: number) {
    let area = 0, site: THREE.Vector3 | undefined, yaw = 0, slope = 0;
    const ab = new THREE.Vector3(), ac = new THREE.Vector3();
    for (const face of faces) for (let i = 0; i < face.length; i += 3) {
      const a = face[i], b = face[i+1], c = face[i+2];
      const n = ab.subVectors(b, a).cross(ac.subVectors(c, a));
      if (n.y <= area) continue;
      area = n.y;
      slope = Math.hypot(n.x, n.z) / n.y;
      yaw = Math.atan2(n.x, n.z);
      site = a.clone().add(b).add(c).multiplyScalar(1/3);
    }
    if (!site || area < 29 || slope < 0.2 || slope > 1.25) return;
    if (seed % 3 && area > 48 && slope > 0.42) {
      this.add('Dormer', site.addScaledVector(up, -0.46), yaw, 1.9, 2, 0.7);
    } else {
      this.add('Chimney', site.addScaledVector(up, -0.69), yaw, 0.83, 2.18, 0.415);
    }
  }

  mount(parent: THREE.Object3D) {
    const parts = Object.keys(this.kit);
    const farMaterial = new THREE.MeshStandardMaterial({ map: atlas(this.kit, parts), alphaTest: 0.38 });
    const closeMaterial = new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide });
    const meshes = new Map<Part, THREE.BufferGeometry>();
    for (const cell of this.cells.values()) {
      const near = new THREE.Group();
      const positions: number[] = [], uv: number[] = [];
      const p = new THREE.Vector3();
      for (const [part, matrices] of cell) {
        const item = this.kit[part];
        if (!meshes.has(part)) meshes.set(part, unpack(item));
        const mesh = new THREE.InstancedMesh(meshes.get(part)!, closeMaterial, matrices.length);
        mesh.name = 'Blender · ' + part;
        mesh.castShadow = mesh.receiveShadow = true;
        near.add(mesh);
        const tile = parts.indexOf(part);
        matrices.forEach((m, i) => {
          mesh.setMatrixAt(i, m);
          for (const corner of [0, 1, 3, 0, 3, 2]) {
            const x = corner & 1, y = corner >> 1;
            p.set((x - 0.5) * item.size[0], y * item.size[1], item.size[2] * 0.28).applyMatrix4(m);
            positions.push(p.x, p.y, p.z);
            uv.push((tile % 4 * 256 + 8 + x * 240)/1024, 1 - (Math.floor(tile/4) * 256 + 248 - y * 240)/1024);
          }
        });
      }
      const geometry = new THREE.BufferGeometry();
      geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
      geometry.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2));
      geometry.computeVertexNormals();
      geometry.computeBoundingSphere();
      const far = new THREE.Mesh(geometry, farMaterial);
      const lod = new THREE.LOD();
      lod.name = 'Stuttgart façade details';
      lod.position.copy(geometry.boundingSphere!.center);
      near.position.copy(lod.position).negate();
      far.position.copy(near.position);
      lod.addLevel(near, 0);
      lod.addLevel(far, 95 + geometry.boundingSphere!.radius, 0.12);
      lod.addLevel(new THREE.Group(), 800 + geometry.boundingSphere!.radius);
      parent.add(lod);
    }
  }
}
