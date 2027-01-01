import * as THREE from 'three';
import { withFarVersion } from './FarDetail';

const CELL_M = 200;
/** Strips narrower than this, such as sills and bars, are left out from afar, except for long ones like cornices. */
const FAR_MIN_M = 0.6;
const FAR_LONG_M = 6;

class Batch {
  private readonly positions: number[] = [];
  private readonly colors: number[] = [];

  vertex(x: number, y: number, z: number, color: THREE.Color) {
    this.positions.push(x, y, z);
    this.colors.push(color.r, color.g, color.b);
  }

  geometry() {
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(this.positions, 3));
    geometry.setAttribute('color', new THREE.Float32BufferAttribute(this.colors, 3));
    geometry.computeVertexNormals();
    return geometry;
  }
}
type Cell = { near: Batch; far: Batch };
const plaster = [0xe8d6b8, 0xe9e0ca, 0xd5a58b, 0xc3c7b9, 0xf0dfbb, 0xd6c4ac];
const tiles = [0x904d39, 0x624945, 0x505054, 0x995742];

// Coloured triangle batches for each part of a streamed tile, including the window
// reveals, stone courses and roof planes. Coordinates are in the projected XZ plane.
export class StreetBuildings {
  private readonly cells = new Map<string, Cell>();
  /** Where the building in progress goes. */
  private cell!: Cell;

  private begin({ x, z }: THREE.Vector3) {
    const key = Math.floor(x / CELL_M) + '/' + Math.floor(z / CELL_M);
    if (!this.cells.has(key)) this.cells.set(key, { near: new Batch(), far: new Batch() });
    this.cell = this.cells.get(key)!;
  }

  addOffice(ring: THREE.Vector3[], base: number, height: number, bottom: number) {
    if (ring.length < 4) return;
    this.begin(ring[0]);
    if (ring.reduce((sum, p, i) => sum + p.x * ring[(i + 1) % ring.length].z - p.z * ring[(i + 1) % ring.length].x, 0) < 0) ring = [...ring].reverse();
    const top = base + height;
    const outline = ring.slice(0, -1).map(p => new THREE.Vector2(p.x, p.z));
    const color = new THREE.Color(0x899ca1);
    for (const face of THREE.ShapeUtils.triangulateShape(outline, [])) for (const index of face) {
      this.vertex(ring[index].x, top, ring[index].z, color);
    }
    for (let i = 1; i < ring.length; i++) {
      const a = ring[i - 1], b = ring[i], width = a.distanceTo(b);
      if (width < 0.1) continue;
      const dx = (b.x - a.x) / width, dz = (b.z - a.z) / width;
      const panel = (x: number, y: number, w: number, h: number, shade: number, offset = 0) => {
        const ax = a.x + dx * x + dz * offset, az = a.z + dz * x - dx * offset;
        const bx = ax + dx * w, bz = az + dz * w;
        this.quad([ax,y,az, bx,y,bz, bx,y+h,bz, ax,y+h,az], shade);
      };
      panel(0, bottom, width, top - bottom, 0x587a85);
      const bays = Math.max(1, Math.ceil(width / 2.4));
      for (let col = 0; col <= bays; col++) panel(Math.max(0, col * width / bays - 0.04), bottom, 0.08, top - bottom, 0xd4dedb, 0.025);
      const floors = Math.max(1, Math.round(height / 3.4));
      for (let floor = 0; floor <= floors; floor++) panel(0, Math.min(top - 0.1, base + floor * height / floors), width, 0.1, 0xd4dedb, 0.03);
    }
  }

  addShopfront(ring: THREE.Vector3[], base: number, track: THREE.Vector3) {
    if (ring.reduce((sum, p, i) => sum + p.x * ring[(i + 1) % ring.length].z - p.z * ring[(i + 1) % ring.length].x, 0) < 0) ring = [...ring].reverse();
    let edge = -1, distance = Infinity;
    for (let i = 1; i < ring.length; i++) {
      const a = ring[i - 1], b = ring[i];
      if (a.distanceTo(b) < 3) continue;
      const d = Math.hypot((a.x + b.x) / 2 - track.x, (a.z + b.z) / 2 - track.z);
      if (d < distance) { distance = d; edge = i; }
    }
    if (edge < 0) return;
    this.begin(ring[0]);
    const a = ring[edge - 1], b = ring[edge], width = a.distanceTo(b);
    const dx = (b.x - a.x) / width, dz = (b.z - a.z) / width;
    const left = Math.max(0.35, (width - 7) / 2), right = Math.min(width - 0.35, left + 7);
    const panel = (y: number, h: number, offset: number, shade: number) => {
      const ax = a.x + dx * left + dz * offset, az = a.z + dz * left - dx * offset;
      const bx = a.x + dx * right + dz * offset, bz = a.z + dz * right - dx * offset;
      this.quad([ax,y,az, bx,y,bz, bx,y+h,bz, ax,y+h,az], shade);
    };
    panel(base + 0.18, 2.35, 0.2, 0x354e59);
    panel(base + 2.53, 0.38, 0.23, 0xe7d9bb);
  }

  add(ring: THREE.Vector3[], base: number, height: number, seed: number, bottom = base - 0.4, suburban = false) {
    this.begin(ring[0]);
    // Positive XZ winding puts the right-hand edge normal outside.
    if (ring.reduce((sum, p, i) => sum + p.x * ring[(i+1) % ring.length].z - p.z * ring[(i+1) % ring.length].x, 0) < 0) ring.reverse();
    const wall = plaster[seed % plaster.length];
    const roof = tiles[seed % tiles.length];
    const floors = Math.max(1, Math.round(height / 3.25));
    const storey = height / floors;
    const top = base + height;
    const center = new THREE.Box3().setFromPoints(ring).getCenter(new THREE.Vector3());
    const pitched = ring.length === 5 && height < 20;
    if (!pitched) {
      const outline = ring.slice(0, -1).map(p => new THREE.Vector2(p.x, p.z));
      for (const face of THREE.ShapeUtils.triangulateShape(outline, [])) {
        const color = new THREE.Color(roof);
        for (const index of face) {
          this.vertex(ring[index].x, top, ring[index].z, color);
        }
      }
    }
    for (let i = 1; i < ring.length; i++) {
      const a = ring[i - 1], b = ring[i];
      const width = a.distanceTo(b);
      if (width < 0.01) continue;
      const dx = (b.x - a.x) / width, dz = (b.z - a.z) / width;
      const panel = (x: number, y: number, w: number, h: number, offset: number, color: number) => {
        const ax = a.x + dx * x + dz * offset, az = a.z + dz * x - dx * offset;
        const bx = ax + dx * w, bz = az + dz * w;
        this.quad([ax,y,az, bx,y,bz, bx,y+h,bz, ax,y+h,az], color);
      };
      panel(0, bottom, width, top - bottom, 0, wall);
      panel(0, bottom, width, base - bottom + 0.52, 0.025, 0x897e70);
      panel(0, top - 0.29, width, 0.29, 0.04, 0x695c53);
      if (pitched) {
        const rise = Math.min(3, height * 0.24);
        const u = b.clone().lerp(center, 0.68), v = a.clone().lerp(center, 0.68);
        this.quad([a.x,top,a.z, b.x,top,b.z, u.x,top+rise,u.z, v.x,top+rise,v.z], roof);
        this.quad([v.x,top+rise,v.z, u.x,top+rise,u.z, center.x,top+rise,center.z, v.x,top+rise,v.z], roof);
      }
      const bays = Math.floor(width / 2.8);
      for (let floor = 0; floor < floors; floor++) {
        const y = base + floor * storey;
        if (floor) panel(0, y, width, 0.095, 0.03, 0xc0ad96);
        for (let col = 0; col < bays; col++) {
          const x = width * (col + 0.5) / bays;
          const door = floor === 0 && col === Math.floor(bays / 2);
          const balcony = suburban && floor > 0 && col % 3 === seed % 3 && width >= 8;
          const sill = y + (door ? 0 : balcony ? 0.12 : storey * 0.25);
          const h = storey * (door ? 0.76 : balcony ? 0.70 : 0.52);
          const w = door ? 1.65 : 1.38;
          const glass = [0x344653, 0x596a70, 0x394550, 0x748189, 0x41586b][(seed + col * 3 + floor) % 5];
          panel(x-w/2-0.09, sill-0.09, w+0.18, h+0.18, 0.055, door ? 0x604231 : 0xf7efdf);
          panel(x-w/2, sill, w, h, 0.08, door ? 0x42322b : glass);
          panel(x-0.035, sill, 0.07, h, 0.105, 0xe1dacc);
          panel(x-w/2, sill+h*0.68, w, 0.06, 0.115, 0xe1dacc);
          panel(x-w/2-0.15, sill-0.16, w+0.3, 0.12, 0.13, 0x948b7d);
          if (balcony) {
            panel(x-w/2-0.2, y + 0.12, w+0.4, 0.12, 0.65, 0xb9b4a9);
            panel(x-w/2-0.2, y + 0.9, w+0.4, 0.07, 0.65, 0x514f4c);
            for (let bar = 0; bar <= 6; bar++) panel(x-w/2-0.2 + (w+0.4)*bar/6, y+0.2, 0.035, 0.7, 0.65, 0x514f4c);
          }
        }
      }
    }
  }

  // Architectural treatment inspired by the residential towers around Freiberg.
  // The mapped perimeter and height remain the shell for every elevation.
  addFreiberg(ring: THREE.Vector3[], base: number, height: number, seed: number, bottom = base - 0.4) {
    if (ring.length < 4 || height < 20) return;
    this.begin(ring[0]);
    if (ring.reduce((sum, p, i) => sum + p.x * ring[(i + 1) % ring.length].z - p.z * ring[(i + 1) % ring.length].x, 0) < 0) ring = [...ring].reverse();
    const top = base + height;
    const floors = Math.max(1, Math.round(height / 3.05));
    const storey = height / floors;
    const colors = [0x9bbbc5, 0xaac7b7, 0xd4c887, 0xd1d2cc];
    const outline = ring.slice(0, -1).map(p => new THREE.Vector2(p.x, p.z));
    const roof = new THREE.Color(0x858b88);
    for (const face of THREE.ShapeUtils.triangulateShape(outline, [])) for (const index of face) {
      this.vertex(ring[index].x, top, ring[index].z, roof);
    }
    for (let i = 1; i < ring.length; i++) {
      const a = ring[i - 1], b = ring[i], width = a.distanceTo(b);
      if (width < 0.3) continue;
      const dx = (b.x - a.x) / width, dz = (b.z - a.z) / width;
      const panel = (x: number, y: number, w: number, h: number, offset: number, color: number) => {
        const ax = a.x + dx * x + dz * offset, az = a.z + dz * x - dx * offset;
        const bx = ax + dx * w, bz = az + dz * w;
        this.quad([ax,y,az, bx,y,bz, bx,y+h,bz, ax,y+h,az], color);
      };
      panel(0, bottom, width, top - bottom, 0, 0xd8d9d5);
      panel(0, bottom, width, base - bottom + 0.45, 0.03, 0x929895);
      const bays = Math.floor(width / 3.0);
      if (!bays) continue;
      const pitch = width / bays;
      for (let col = 0; col < bays; col++) {
        const x = (col + 0.5) * pitch;
        const balcony = width >= 8 && col % 3 !== 0;
        const tint = colors[(Math.floor(col / 3) + seed) % colors.length];
        if (width >= 12 && col % 3 === 0) panel(x - pitch * 0.14, base, pitch * 0.28, height, 0.055, tint);
        for (let floor = 0; floor < floors; floor++) {
          const y = base + floor * storey;
          if (balcony && floor > 0) {
            panel(x - pitch * 0.43, y + 0.13, pitch * 0.86, storey * 0.7, 0.07, 0x555f60);
            panel(x - pitch * 0.45, y + 0.18, pitch * 0.9, 0.85, 0.42, tint);
            panel(x - pitch * 0.45, y + 1.03, pitch * 0.9, 0.09, 0.43, 0xf0f0eb);
            for (const edge of [-1, 1]) {
              const t = x + edge * pitch * 0.45;
              const px = a.x + dx * t, pz = a.z + dz * t;
              this.quad([px,y+0.18,pz, px+dz*0.42,y+0.18,pz-dx*0.42,
                px+dz*0.42,y+1.03,pz-dx*0.42, px,y+1.03,pz], tint);
            }
          } else {
            const w = Math.min(1.25, pitch * 0.6), h = Math.min(1.55, storey * 0.55);
            panel(x - w / 2 - 0.07, y + storey * 0.3 - 0.07, w + 0.14, h + 0.14, 0.055, 0xf1f1ec);
            panel(x - w / 2, y + storey * 0.3, w, h, 0.075, 0x5d747b);
            panel(x - 0.025, y + storey * 0.3, 0.05, h, 0.09, 0xe9ebe7);
          }
        }
      }
    }
  }

  mount(target: THREE.Group, name = 'Street façades and roofs') {
    if (!this.cells.size) return;
    const material = new THREE.MeshStandardMaterial({ vertexColors: true, side: THREE.DoubleSide });
    for (const { near, far } of this.cells.values()) {
      const close = new THREE.Mesh(near.geometry(), material);
      close.name = name;
      close.castShadow = close.receiveShadow = true;
      target.add(withFarVersion(close, far.geometry()));
    }
  }

  private vertex(x: number, y: number, z: number, color: THREE.Color) {
    this.cell.near.vertex(x, y, z, color);
    this.cell.far.vertex(x, y, z, color);
  }

  private quad(vertices: number[], hex: number) {
    const color = new THREE.Color(hex);
    const side = (a: number, b: number) => Math.hypot(vertices[a] - vertices[b], vertices[a + 1] - vertices[b + 1], vertices[a + 2] - vertices[b + 2]);
    const width = Math.max(side(0, 3), side(6, 9)), height = Math.max(side(3, 6), side(9, 0));
    const seenFromAfar = Math.min(width, height) >= FAR_MIN_M || Math.max(width, height) >= FAR_LONG_M;
    for (const i of [0, 3, 6, 0, 6, 9]) {
      this.cell.near.vertex(vertices[i], vertices[i + 1], vertices[i + 2], color);
      if (seenFromAfar) this.cell.far.vertex(vertices[i], vertices[i + 1], vertices[i + 2], color);
    }
  }
}
