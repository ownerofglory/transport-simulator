import * as THREE from 'three';
import type { DemoRoute } from '../../route';

const CELL = 80;
const CLEARANCE = 7;
// From the middle of the route to the outer edge of a track beside an island platform.
const PATH_CLEARANCE = 6;
// From the middle of a track to the edge of its ballast.
const BALLAST_HALF_WIDTH = 2.55;
const LANE_OFFSET = 1.65;
// Half of a 2.65 m wide train and a little air.
const TRAIN_HALF_WIDTH = 1.5;
type Segment = { a: THREE.Vector3; b: THREE.Vector3; laneOffset: number };
const key = (x: number, z: number) => x + '/' + z;

function distanceSq(p: THREE.Vector3, a: THREE.Vector3, b: THREE.Vector3) {
  const dx = b.x - a.x, dz = b.z - a.z;
  const t = THREE.MathUtils.clamp(((p.x - a.x) * dx + (p.z - a.z) * dz) / (dx * dx + dz * dz || 1), 0, 1);
  return (p.x - a.x - t * dx) ** 2 + (p.z - a.z - t * dz) ** 2;
}
function inside(p: THREE.Vector3, ring: THREE.Vector3[]) {
  let result = false;
  for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
    const a = ring[i], b = ring[j];
    if ((a.z > p.z) !== (b.z > p.z) && p.x < (b.x - a.x) * (p.z - a.z) / (b.z - a.z) + a.x) result = !result;
  }
  return result;
}
function crosses(a: THREE.Vector3, b: THREE.Vector3, c: THREE.Vector3, d: THREE.Vector3) {
  const cross = (p: THREE.Vector3, q: THREE.Vector3, r: THREE.Vector3) => (q.x - p.x) * (r.z - p.z) - (q.z - p.z) * (r.x - p.x);
  return cross(a,b,c) * cross(a,b,d) < 0 && cross(c,d,a) * cross(c,d,b) < 0;
}

export class TrackFootprintIndex {
  private readonly cells = new Map<string, Segment[]>();
  constructor(curve: THREE.Curve<THREE.Vector3>, route: Pick<DemoRoute, 'routeLengthM' | 'tunnelRanges'>,
    laneOffsetAt: (t: number) => number = () => LANE_OFFSET) {
    const count = Math.ceil(route.routeLengthM / 8);
    let a = curve.getPointAt(0);
    for (let i = 1; i <= count; i++) {
      const d = route.routeLengthM * (i - 0.5) / count;
      const b = curve.getPointAt(i / count);
      if (!route.tunnelRanges?.some(t => d >= t.startM && d <= t.endM)) {
        const segment = { a, b, laneOffset: Math.abs(laneOffsetAt((i - 0.5) / count)) };
        for (let x = Math.floor((Math.min(a.x, b.x) - CLEARANCE) / CELL); x <= Math.floor((Math.max(a.x, b.x) + CLEARANCE) / CELL); x++) {
          for (let z = Math.floor((Math.min(a.z, b.z) - CLEARANCE) / CELL); z <= Math.floor((Math.max(a.z, b.z) + CLEARANCE) / CELL); z++) {
            const k = key(x, z);
            if (!this.cells.has(k)) this.cells.set(k, []);
            this.cells.get(k)!.push(segment);
          }
        }
      }
      a = b;
    }
  }

  /** Height of the nearest track in the open, up to one cell away. */
  trackHeightNear(point: THREE.Vector3, reachM: number): number | undefined {
    const nearest = this.nearest(point, reachM);
    return nearest && nearest.a.y + nearest.t * (nearest.b.y - nearest.a.y);
  }

  /** Whether a path from `start` to `end` lies on or right beside the tracks, rather than crossing them. */
  runsAlong(start: THREE.Vector3, end: THREE.Vector3): boolean {
    const length = Math.hypot(end.x - start.x, end.z - start.z);
    return length > 0 && [start, end].every(point => {
      const nearest = this.nearest(point, PATH_CLEARANCE);
      if (!nearest) return false;
      const dx = nearest.b.x - nearest.a.x, dz = nearest.b.z - nearest.a.z;
      return Math.abs(dx * (end.x - start.x) + dz * (end.z - start.z)) > 0.8 * length * Math.hypot(dx, dz);
    });
  }

  /**
   * Moves a road beside the tracks sideways until its edge clears the ballast. The app draws both tracks
   * around the route line, a few metres from their mapped place. Roads across the tracks stay, and so do
   * two-way roads on the route line, which share the street with them.
   */
  roadBeside(points: THREE.Vector3[], halfWidthM: number, oneWay = false): THREE.Vector3[] {
    const none = { x: 0, z: 0 };
    const shifts = points.map((point, i) => {
      const from = points[Math.max(0, i - 1)], to = points[Math.min(points.length - 1, i + 1)];
      const nearest = this.nearest(point, CELL);
      if (!nearest) return none;
      const clear = nearest.laneOffset + BALLAST_HALF_WIDTH + halfWidthM;
      const awayX = point.x - nearest.a.x - nearest.t * (nearest.b.x - nearest.a.x);
      const awayZ = point.z - nearest.a.z - nearest.t * (nearest.b.z - nearest.a.z);
      const distance = Math.hypot(awayX, awayZ);
      if (distance >= clear) return none;
      const dx = nearest.b.x - nearest.a.x, dz = nearest.b.z - nearest.a.z;
      const roadX = to.x - from.x, roadZ = to.z - from.z, length = Math.hypot(roadX, roadZ) || 1;
      if (Math.abs(dx * roadX + dz * roadZ) < 0.9 * Math.hypot(dx, dz) * length) return none;
      if (oneWay && distance < 4) {
        // Tracks between two carriageways lie to the left of either one.
        const right = { x: -roadZ / length, z: roadX / length };
        const shift = clear - (awayX * right.x + awayZ * right.z);
        return { x: right.x * shift, z: right.z * shift };
      }
      const shift = (clear - distance) * (oneWay ? 1 : THREE.MathUtils.smoothstep(distance, 2, 4)) / (distance || 1);
      return { x: awayX * shift, z: awayZ * shift };
    });
    if (shifts.every(shift => !shift.x && !shift.z)) return points;
    return points.map((point, i) => {
      // Averaged over the neighbours, so the road swings out instead of jumping.
      const near = shifts.slice(Math.max(0, i - 2), i + 3);
      const x = near.reduce((sum, s) => sum + s.x, 0) / near.length, z = near.reduce((sum, s) => sum + s.z, 0) / near.length;
      return new THREE.Vector3(point.x + x, point.y, point.z + z);
    });
  }

  private nearest(point: THREE.Vector3, reachM: number): (Segment & { t: number }) | undefined {
    const cellX = Math.floor(point.x / CELL), cellZ = Math.floor(point.z / CELL);
    let best = Math.min(reachM, CELL) ** 2;
    let result: (Segment & { t: number }) | undefined;
    for (let x = cellX - 1; x <= cellX + 1; x++) {
      for (let z = cellZ - 1; z <= cellZ + 1; z++) {
        for (const segment of this.cells.get(key(x, z)) ?? []) {
          const { a, b } = segment;
          const dx = b.x - a.x, dz = b.z - a.z;
          const t = THREE.MathUtils.clamp(((point.x - a.x) * dx + (point.z - a.z) * dz) / (dx * dx + dz * dz || 1), 0, 1);
          const distance = (point.x - a.x - t * dx) ** 2 + (point.z - a.z - t * dz) ** 2;
          if (distance >= best) continue;
          best = distance;
          result = { ...segment, t };
        }
      }
    }
    return result;
  }

  /** Whether a train on either track would run into the outline. */
  blocksTrains(ring: THREE.Vector3[]): boolean {
    return this.overlaps(ring, segment => segment.laneOffset + TRAIN_HALF_WIDTH);
  }

  overlaps(ring: THREE.Vector3[], clearance: (segment: Segment) => number = () => CLEARANCE) {
    if (ring.length < 3) return false;
    const bounds = new THREE.Box3().setFromPoints(ring);
    const candidates = new Set<Segment>();
    for (let x = Math.floor(bounds.min.x / CELL); x <= Math.floor(bounds.max.x / CELL); x++) {
      for (let z = Math.floor(bounds.min.z / CELL); z <= Math.floor(bounds.max.z / CELL); z++) {
        for (const segment of this.cells.get(key(x, z)) ?? []) candidates.add(segment);
      }
    }
    for (const segment of candidates) {
      const { a, b } = segment, clearM = clearance(segment);
      if (inside(a, ring) || inside(b, ring)) return true;
      for (let i = 0; i < ring.length; i++) {
        const c = ring[i], d = ring[(i + 1) % ring.length];
        if (crosses(a,b,c,d) || Math.min(distanceSq(a,c,d), distanceSq(b,c,d), distanceSq(c,a,b), distanceSq(d,a,b)) < clearM ** 2) return true;
      }
    }
    return false;
  }
}
