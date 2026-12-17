import type { CorridorSurvey } from './CorridorSurvey';
import * as THREE from 'three';
import type { DemoRoute } from '../../route';
import { APPROACH_M, type DetailSection } from './detailSection';

const STEP_M = 4;
const RADIUS_M = 180;
const CELL_M = 64;

type Segment = { d: number; a: THREE.Vector3; b: THREE.Vector3; dx: number; dz: number; inverseLengthSq: number };
type Tile = { heights: Float32Array; distances: Float32Array };

// PlaneGeometry divides each grid square along the top-right to bottom-left diagonal.
// Sampling that same triangle keeps foundations and roads on the visible surface.
function triangle(values: ArrayLike<number>, index: number, stride: number, u: number, v: number) {
  const b = values[index + 1], c = values[index + stride];
  return u + v <= 1
    ? values[index] * (1 - u - v) + b * u + c * v
    : values[index + stride + 1] * (u + v - 1) + b * (1 - v) + c * (1 - u);
}

export class CorridorTerrain {
  private readonly tiles = new Map<number, Tile>();
  private readonly backdrop = new Map<number, number[]>();
  private readonly columns: number;
  private readonly rows: number;
  private readonly x0: number;
  private readonly z0: number;
  private readonly width: number;
  private readonly depth: number;
  private readonly nx: number;
  private readonly nz: number;

  constructor(ground: THREE.Mesh, plane: THREE.PlaneGeometry, curve: THREE.Curve<THREE.Vector3>,
    route: DemoRoute, section: DetailSection, readonly survey?: CorridorSurvey) {
    const { width, height, widthSegments, heightSegments } = plane.parameters;
    const pos = plane.getAttribute('position');
    this.columns = widthSegments;
    this.rows = heightSegments;
    this.x0 = pos.getX(0);
    this.z0 = pos.getZ(0);
    this.width = width / widthSegments;
    this.depth = height / heightSegments;
    this.nx = Math.ceil(this.width / STEP_M);
    this.nz = Math.ceil(this.depth / STEP_M);

    // Construction-only spatial index. Candidate lists cover the full blending radius.
    const buckets = new Map<string, Segment[]>();
    // Follow the grade into the adjoining terrain cells, stopping at tunnel mouths.
    const { routeLengthM } = route;
    const apron = RADIUS_M + Math.max(this.width, this.depth);
    let start = Math.max(0, section.startM - apron);
    let end = Math.min(routeLengthM, section.endM + apron);
    for (const tunnel of route.tunnelRanges ?? []) {
      if (tunnel.endM <= section.startM) start = Math.max(start, tunnel.endM);
      if (tunnel.startM >= section.endM) end = Math.min(end, tunnel.startM);
    }
    const surfacePoint = (d: number) => {
      const point = curve.getPointAt(d / routeLengthM);
      if (survey?.tunnels.some(t => d > t.startM && d < t.endM)) {
        point.y = Math.max(point.y, survey.height(point.x, point.z) ?? point.y);
      }
      return point;
    };
    let a = surfacePoint(start);
    for (let d = start; d < end; d += STEP_M) {
      const b = surfacePoint(Math.min(end, d + STEP_M));
      const dx = b.x - a.x, dz = b.z - a.z;
      const segment = { d, a, b, dx, dz, inverseLengthSq: 1 / (dx * dx + dz * dz || 1) };
      for (let x = Math.floor((a.x - RADIUS_M - STEP_M) / CELL_M); x <= (a.x + RADIUS_M + STEP_M) / CELL_M; x++) {
        for (let z = Math.floor((a.z - RADIUS_M - STEP_M) / CELL_M); z <= (a.z + RADIUS_M + STEP_M) / CELL_M; z++) {
          const key = x + '/' + z;
          if (!buckets.has(key)) buckets.set(key, []);
          buckets.get(key)!.push(segment);
        }
      }
      a = b;
    }

    const remaining: number[] = [];
    const indices = plane.index!.array;
    const material = new THREE.MeshStandardMaterial({ color: 0x59794d, roughness: 1 });
    for (let row = 0; row < this.rows; row++) {
      for (let col = 0; col < this.columns; col++) {
        const key = row * this.columns + col;
        const origin = row * (this.columns + 1) + col;
        const x0 = pos.getX(origin), z0 = pos.getZ(origin);
        const x1 = pos.getX(origin + 1), z1 = pos.getZ(origin + this.columns + 1);
        const keep = () => remaining.push(...indices.subarray(key * 6, key * 6 + 6));
        let nearby = false;
        for (let x = Math.floor(x0 / CELL_M); x <= x1 / CELL_M && !nearby; x++) {
          for (let z = Math.floor(z0 / CELL_M); z <= z1 / CELL_M; z++) {
            if (buckets.has(x + '/' + z)) { nearby = true; break; }
          }
        }
        if (!nearby) { keep(); continue; }

        const corners = [pos.getY(origin), pos.getY(origin + 1), pos.getY(origin + this.columns + 1), pos.getY(origin + this.columns + 2)];
        const tile = new THREE.PlaneGeometry(x1 - x0, z1 - z0, this.nx, this.nz);
        const vertices = tile.getAttribute('position');
        const heights = new Float32Array(vertices.count), distances = new Float32Array(vertices.count);
        let refined = false;
        for (let i = 0; i < vertices.count; i++) {
          const u = (i % (this.nx + 1)) / this.nx, v = Math.floor(i / (this.nx + 1)) / this.nz;
          const x = THREE.MathUtils.lerp(x0, x1, u), z = THREE.MathUtils.lerp(z0, z1, v);
          const candidates = buckets.get(Math.floor(x / CELL_M) + '/' + Math.floor(z / CELL_M));
          const coarse = triangle(corners, 0, 2, u, v);
          let nearest = RADIUS_M ** 2, track = coarse, sum = 0, weights = 0, beyond = 0;
          if (candidates) for (const s of candidates) {
            const t = THREE.MathUtils.clamp(((x - s.a.x) * s.dx + (z - s.a.z) * s.dz) * s.inverseLengthSq, 0, 1);
            const sq = (x - s.a.x - t * s.dx) ** 2 + (z - s.a.z - t * s.dz) ** 2;
            if (sq >= RADIUS_M ** 2) continue;
            const y = THREE.MathUtils.lerp(s.a.y, s.b.y, t);
            if (sq < nearest) {
              nearest = sq;
              track = y;
              beyond = Math.max(0, section.startM - s.d - APPROACH_M, s.d - section.endM - APPROACH_M);
            }
            // Blend adjacent arms of hairpins instead of forming a vertical ridge halfway between them.
            const weight = ((1 - sq / RADIUS_M ** 2) / (sq + 4)) ** 2;
            sum += weight * y;
            weights += weight;
          }
          const distance = Math.sqrt(nearest);
          distances[i] = Math.min(RADIUS_M, Math.hypot(distance, beyond));
          const hillside = weights ? sum / weights : track;
          const surface = THREE.MathUtils.lerp(track, hillside, THREE.MathUtils.smoothstep(distance, 13, 45));
          heights[i] = THREE.MathUtils.lerp(surface - 0.14, coarse, THREE.MathUtils.smoothstep(distance, 105, RADIUS_M));
          const measured = survey?.height(x, z);
          if (measured !== undefined) {
            const blend = THREE.MathUtils.smoothstep(distance, 16, 36)
              * (1 - THREE.MathUtils.smoothstep(distances[i], 125, 165));
            heights[i] = THREE.MathUtils.lerp(heights[i], measured, blend);
          }
          vertices.setXYZ(i, x, heights[i], z);
          if (distance < RADIUS_M) refined = true;
        }
        if (!refined) { tile.dispose(); keep(); continue; }
        this.tiles.set(key, { heights, distances });
        tile.computeVertexNormals();
        const mesh = new THREE.Mesh(tile, material);
        mesh.receiveShadow = true;
        mesh.renderOrder = -99;
        mesh.name = 'Fitted street terrain';
        ground.add(mesh);
      }
    }
    plane.setIndex(remaining);

    // Distant housing should meet the existing low-resolution hillside too.
    // Reuse its original triangles without tessellating the whole route.
    const reachX = Math.ceil(560 / this.width), reachZ = Math.ceil(560 / this.depth);
    for (const key of this.tiles.keys()) {
      const row = Math.floor(key / this.columns), col = key % this.columns;
      for (let r = Math.max(0, row - reachZ); r <= Math.min(row + reachZ, this.rows - 1); r++) {
        for (let c = Math.max(0, col - reachX); c <= Math.min(col + reachX, this.columns - 1); c++) {
          const index = r * this.columns + c;
          if (this.tiles.has(index) || this.backdrop.has(index)) continue;
          const i = r * (this.columns + 1) + c;
          this.backdrop.set(index, [pos.getY(i), pos.getY(i + 1), pos.getY(i + this.columns + 1), pos.getY(i + this.columns + 2)]);
        }
      }
    }
  }

  footprint(ring: THREE.Vector3[]) {
    let low = Infinity, high = -Infinity, distance = Infinity;
    for (let i = 1; i < ring.length; i++) {
      const a = ring[i - 1], b = ring[i];
      const steps = Math.max(1, Math.ceil(a.distanceTo(b) / STEP_M));
      for (let j = 0; j < steps; j++) {
        const sample = this.sample(a.x + (b.x - a.x) * j / steps, a.z + (b.z - a.z) * j / steps);
        if (!sample) continue;
        low = Math.min(low, sample.height);
        high = Math.max(high, sample.height);
        distance = Math.min(distance, sample.distance);
      }
    }
    if (!Number.isFinite(low)) return;
    return { base: (low + high) / 2, bottom: low - 0.4, distance };
  }

  sample(x: number, z: number) {
    const u = (x - this.x0) / this.width, v = (z - this.z0) / this.depth;
    if (u < 0 || v < 0 || u >= this.columns || v >= this.rows) return;
    const col = Math.floor(u), row = Math.floor(v);
    const tile = this.tiles.get(row * this.columns + col);
    if (!tile) {
      const corners = this.backdrop.get(row * this.columns + col);
      if (!corners) return;
      return { distance: RADIUS_M, height: triangle(corners, 0, 2, u - col, v - row) };
    }
    const fx = (u - col) * this.nx, fz = (v - row) * this.nz;
    const ix = Math.floor(fx), iz = Math.floor(fz);
    const i = iz * (this.nx + 1) + ix;
    const distance = triangle(tile.distances, i, this.nx + 1, fx - ix, fz - iz);
    return { distance, height: triangle(tile.heights, i, this.nx + 1, fx - ix, fz - iz) };
  }
}
