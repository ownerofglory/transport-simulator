import type { DetailSection } from './detailSection';
import type * as THREE from 'three';
import type { CorridorTerrain } from './CorridorTerrain';

type Face = { x: number; z: number; y: number; ax: number; az: number; ay: number; bx: number; bz: number; by: number; det: number };

const CELL_M = 12;
const key = (x: number, z: number) => x * 1_000_000 + z;

// Street strips and platform decks are already in world space. Index the top
// triangles once so walkers can follow a grade without a raycast each frame.
export class StreetSurface {
  private readonly cells = new Map<number, Face[]>();

  constructor(private readonly ground: CorridorTerrain, private readonly section: DetailSection) {}

  addPlatform(geometry: THREE.BufferGeometry, distanceM: number) {
    if (distanceM >= this.section.startM && distanceM <= this.section.endM) this.add(geometry);
  }

  add(geometry: THREE.BufferGeometry) {
    const position = geometry.getAttribute('position');
    const indices = geometry.index;
    if (!indices) return;
    for (let i = 0; i < indices.count; i += 3) {
      const o = indices.getX(i), a = indices.getX(i + 1), b = indices.getX(i + 2);
      const x = position.getX(o), y = position.getY(o), z = position.getZ(o);
      const ax = position.getX(a) - x, az = position.getZ(a) - z;
      const bx = position.getX(b) - x, bz = position.getZ(b) - z;
      const det = ax * bz - az * bx;
      if (Math.abs(det) < 1e-8) continue;
      const face = { x, y, z, ax, az, bx, bz, det, ay: position.getY(a) - y, by: position.getY(b) - y };
      const left = Math.floor((x + Math.min(0, ax, bx)) / CELL_M);
      const top = Math.floor((z + Math.min(0, az, bz)) / CELL_M);
      for (let col = left; col <= (x + Math.max(0, ax, bx)) / CELL_M; col++) {
        for (let row = top; row <= (z + Math.max(0, az, bz)) / CELL_M; row++) {
          const id = key(col, row);
          if (!this.cells.has(id)) this.cells.set(id, []);
          this.cells.get(id)!.push(face);
        }
      }
    }
  }

  deckHeight(x: number, z: number): number | undefined {
    const faces = this.cells.get(key(Math.floor(x / CELL_M), Math.floor(z / CELL_M)));
    let height = -Infinity;
    if (faces) for (const f of faces) {
      const u = ((x - f.x) * f.bz - (z - f.z) * f.bx) / f.det;
      const v = ((z - f.z) * f.ax - (x - f.x) * f.az) / f.det;
      if (u >= 0 && v >= 0 && u + v <= 1) height = Math.max(height, f.y + u * f.ay + v * f.by);
    }
    return height > -Infinity ? height : undefined;
  }

  heightAt = (x: number, z: number): number | undefined => {
    const height = this.deckHeight(x, z);
    if (height !== undefined) return height;
    const sample = this.ground.sample(x, z);
    return sample && sample.distance < 135 ? sample.height + 0.11 : undefined;
  };
}
