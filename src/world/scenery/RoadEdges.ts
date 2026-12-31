import * as THREE from 'three';

/** A road as it lies in the world, with the shape its edges and markings follow. */
export type LaidRoad = {
  points: THREE.Vector3[];
  widthM: number;
  pavementM: number;
  markings: RoadMarking[];
  /** Laid on the fitted ground of a corridor instead of at the height of its points. */
  fitted?: boolean;
};
/** `offsetM` is measured to the right of the drawing direction. Without a dash the line is solid. */
export type RoadMarking = { offsetM: number; widthM: number; dash?: { lengthM: number; gapM: number } };
/** Part of a line where nothing raised or painted belongs. A `cut` ends at another road, where kerbs are lowered. */
export type Cover = { from: number; to: number; cut: boolean };
export type Band = { a: THREE.Vector3; b: THREE.Vector3; halfM: number };
type RoadBand = Band & { road?: LaidRoad; joint: boolean };
type GroundHeight = (x: number, z: number) => number | undefined;

export const ROAD_TOP_M = 0.13;
const KERB_TOP_M = 0.25;
const LOWERED_KERB_M = 0.15;
const KERB_WIDTH_M = 0.15;
const KERB_FOOT_M = 0.05;
const BACK_FOOT_M = -0.15;
const KERB_RAMP_M = 1.2;
const MARKING_TOP_M = 0.137;
const SOLID_BEFORE_JUNCTION_M = 12;
const MIN_PIECE_M = 0.5;
// Two cuts further apart than this belong to a road running alongside rather than across.
const MAX_SKEW_M = 3;
// Slivers between two crossing roads are left out.
const MIN_ISLAND_M = 3;
const MAX_MITRE = 2;
const CELL_M = 40;
// Roads further apart in height pass over each other.
const SAME_LEVEL_M = 1.5;

/** A polyline measured in metres along its middle, whatever the sideways offset. */
export class RoadPath {
  readonly at: number[] = [0];
  private readonly sideways: { x: number; z: number }[];

  constructor(readonly points: THREE.Vector3[]) {
    const directions = points.slice(1).map((point, i) => {
      const dx = point.x - points[i].x, dz = point.z - points[i].z, length = Math.hypot(dx, dz);
      this.at.push(this.at[i] + length);
      return { x: dx / (length || 1), z: dz / (length || 1) };
    });
    this.sideways = points.map((_, i) => {
      const before = directions[Math.max(0, i - 1)], after = directions[Math.min(directions.length - 1, i)];
      let x = before.x + after.x, z = before.z + after.z;
      const length = Math.hypot(x, z);
      if (length < 1e-3) ({ x, z } = after);
      else { x /= length; z /= length; }
      const reach = Math.min(MAX_MITRE, 1 / Math.max(1e-3, x * after.x + z * after.z));
      return { x: -z * reach, z: x * reach };
    });
  }

  get lengthM(): number { return this.at.at(-1)!; }

  corner(i: number, offsetM: number): THREE.Vector3 {
    const point = this.points[i], side = this.sideways[i];
    return new THREE.Vector3(point.x + side.x * offsetM, point.y, point.z + side.z * offsetM);
  }

  point(distanceM: number, offsetM: number): THREE.Vector3 {
    let i = 1;
    while (i < this.at.length - 1 && this.at[i] < distanceM) i++;
    const share = (distanceM - this.at[i - 1]) / (this.at[i] - this.at[i - 1] || 1);
    return this.corner(i - 1, offsetM).lerp(this.corner(i, offsetM), THREE.MathUtils.clamp(share, 0, 1));
  }

  /** Distances of the bends strictly between two places. */
  between(from: number, to: number): number[] {
    return this.at.filter(d => d > from + 0.01 && d < to - 0.01);
  }
}

/** Finds where a line runs over the carriageway of another road. */
export class RoadIndex {
  private readonly cells = new Map<string, RoadBand[]>();

  constructor(roads: readonly LaidRoad[], keepOut: readonly Band[] = []) {
    for (const road of roads) {
      for (let i = 1; i < road.points.length; i++) {
        this.add({ a: road.points[i - 1], b: road.points[i], halfM: road.widthM / 2, road, joint: i < road.points.length - 1 });
      }
    }
    for (const band of keepOut) this.add({ ...band, joint: true });
  }

  covers(path: RoadPath, offsetM: number, own: LaidRoad, counts: (other: LaidRoad) => boolean = () => true): Cover[] {
    const covers: Cover[] = [];
    for (let i = 1; i < path.points.length; i++) {
      const p = path.corner(i - 1, offsetM), q = path.corner(i, offsetM);
      const seen = new Set<RoadBand>();
      this.eachCell(p, q, 0, key => {
        for (const band of this.cells.get(key) ?? []) {
          if (seen.has(band) || band.road === own || (band.road && !counts(band.road))) continue;
          seen.add(band);
          if (Math.abs((p.y + q.y - band.a.y - band.b.y) / 2) > SAME_LEVEL_M) continue;
          for (const range of [acrossBand(p, q, band), band.joint ? acrossDisc(p, q, band.b, band.halfM) : undefined]) {
            if (!range) continue;
            const start = path.at[i - 1], length = path.at[i] - start;
            covers.push({ from: start + range[0] * length, to: start + range[1] * length, cut: true });
          }
        }
      });
    }
    return covers;
  }

  private add(band: RoadBand): void {
    this.eachCell(band.a, band.b, band.halfM, key => {
      const cell = this.cells.get(key);
      if (cell) cell.push(band);
      else this.cells.set(key, [band]);
    });
  }

  private eachCell(a: THREE.Vector3, b: THREE.Vector3, marginM: number, visit: (key: string) => void): void {
    for (let x = Math.floor((Math.min(a.x, b.x) - marginM) / CELL_M); x <= Math.floor((Math.max(a.x, b.x) + marginM) / CELL_M); x++) {
      for (let z = Math.floor((Math.min(a.z, b.z) - marginM) / CELL_M); z <= Math.floor((Math.max(a.z, b.z) + marginM) / CELL_M); z++) visit(`${x}/${z}`);
    }
  }
}

function acrossBand(p: THREE.Vector3, q: THREE.Vector3, { a, b, halfM }: Band): [number, number] | undefined {
  const dx = b.x - a.x, dz = b.z - a.z, length = Math.hypot(dx, dz);
  if (!length) return undefined;
  const along = (v: THREE.Vector3) => ((v.x - a.x) * dx + (v.z - a.z) * dz) / length;
  const across = (v: THREE.Vector3) => ((v.x - a.x) * dz - (v.z - a.z) * dx) / length;
  // Edges that only touch, as between two pieces of one street, do not count.
  const half = halfM - 0.03;
  let from = 0, to = 1;
  for (const [start, end, low, high] of [[along(p), along(q), 0.03, length - 0.03], [across(p), across(q), -half, half]]) {
    const change = end - start;
    if (Math.abs(change) < 1e-6) {
      if (start <= low || start >= high) return undefined;
      continue;
    }
    const t0 = (low - start) / change, t1 = (high - start) / change;
    from = Math.max(from, Math.min(t0, t1));
    to = Math.min(to, Math.max(t0, t1));
  }
  return to > from ? [from, to] : undefined;
}

function acrossDisc(p: THREE.Vector3, q: THREE.Vector3, centre: THREE.Vector3, radiusM: number): [number, number] | undefined {
  const dx = q.x - p.x, dz = q.z - p.z, fx = p.x - centre.x, fz = p.z - centre.z;
  const a = dx * dx + dz * dz, b = fx * dx + fz * dz, c = fx * fx + fz * fz - (radiusM - 0.03) ** 2;
  const root = b * b - a * c;
  if (!a || root <= 0) return undefined;
  const from = Math.max(0, (-b - Math.sqrt(root)) / a), to = Math.min(1, (-b + Math.sqrt(root)) / a);
  return to > from ? [from, to] : undefined;
}

type Free = { from: number; to: number; cutStart: boolean; cutEnd: boolean };

/** What is left of a line of `lengthM` once the covered parts are taken out. */
export function freeParts(covers: readonly Cover[], lengthM: number): Free[] {
  const free: Free[] = [];
  let from = 0, cutStart = false;
  for (const cover of [...covers].sort((a, b) => a.from - b.from)) {
    if (cover.from - from > MIN_PIECE_M) free.push({ from, to: cover.from, cutStart, cutEnd: cover.cut });
    if (cover.to > from) { from = cover.to; cutStart = cover.cut; }
  }
  if (lengthM - from > MIN_PIECE_M) free.push({ from, to: lengthM, cutStart, cutEnd: false });
  return free;
}

/** Collects flat faces; each quad is turned so that it faces its normal. */
class Faces {
  private readonly positions: number[] = [];
  private readonly normals: number[] = [];
  private readonly indices: number[] = [];

  quad(a: THREE.Vector3, b: THREE.Vector3, c: THREE.Vector3, d: THREE.Vector3, normal: THREE.Vector3): void {
    const first = this.positions.length / 3;
    for (const v of [a, b, c, d]) {
      this.positions.push(v.x, v.y, v.z);
      this.normals.push(normal.x, normal.y, normal.z);
    }
    const ux = d.x - a.x, uy = d.y - a.y, uz = d.z - a.z, vx = c.x - b.x, vy = c.y - b.y, vz = c.z - b.z;
    const facing = (uy * vz - uz * vy) * normal.x + (uz * vx - ux * vz) * normal.y + (ux * vy - uy * vx) * normal.z;
    // a-b and c-d are the short ends, so the diagonals are a-d and b-c.
    if (facing > 0) this.indices.push(first, first + 1, first + 2, first + 1, first + 3, first + 2);
    else this.indices.push(first, first + 2, first + 1, first + 1, first + 2, first + 3);
  }

  geometry(): THREE.BufferGeometry | undefined {
    if (!this.indices.length) return undefined;
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(this.positions, 3));
    geometry.setAttribute('normal', new THREE.Float32BufferAttribute(this.normals, 3));
    geometry.setIndex(this.indices);
    return geometry;
  }
}

const UP = new THREE.Vector3(0, 1, 0);

/** Raised pavements, their kerbs and painted lines of the roads of one tile. */
export class RoadEdges {
  private readonly pavement = new Faces();
  private readonly kerb = new Faces();
  private readonly paint = new Faces();

  constructor(private readonly index: RoadIndex, private readonly ground: GroundHeight = () => undefined) {}

  /** Paves the outside of a corner between two streets, which their own pavements leave open. */
  addCorners(roads: readonly LaidRoad[]): void {
    type End = { road: LaidRoad; point: THREE.Vector3; x: number; z: number };
    const ends = new Map<string, End[]>();
    for (const road of roads) {
      for (const [point, next] of [[road.points[0], road.points[1]], [road.points.at(-1)!, road.points.at(-2)!]]) {
        const length = Math.hypot(next.x - point.x, next.z - point.z) || 1;
        const key = `${point.x.toFixed(1)}/${point.z.toFixed(1)}`;
        const end = { road, point, x: (next.x - point.x) / length, z: (next.z - point.z) / length };
        if (ends.has(key)) ends.get(key)!.push(end);
        else ends.set(key, [end]);
      }
    }
    for (const pair of ends.values()) {
      if (pair.length !== 2 || pair.some(end => !end.road.pavementM)) continue;
      const [a, b] = pair;
      const turn = a.x * b.z - a.z * b.x;
      // Straight on needs no corner, and a hairpin has none.
      if (Math.abs(turn) < 0.1) continue;
      const corners = pair.map((end, i) => {
        // The outside of the bend lies on opposite sides of the two streets as seen from the corner.
        const side = Math.sign(turn) * (i ? -1 : 1), half = end.road.widthM / 2;
        const at = (offsetM: number) => raise(this.grounded(end.road, new THREE.Vector3(
          end.point.x + end.z * side * offsetM, end.point.y, end.point.z - end.x * side * offsetM)), KERB_TOP_M);
        return { edge: at(half), back: at(half + end.road.pavementM) };
      });
      this.pavement.quad(corners[0].edge, corners[0].back, corners[1].edge, corners[1].back, UP);
    }
  }

  /** `hidden` are parts drawn by something else, such as the neighbouring tile. */
  add(road: LaidRoad, hidden: readonly Cover[] = []): void {
    const path = new RoadPath(road.points);
    if (road.pavementM > 0) for (const side of [-1, 1]) this.addPavement(road, path, side, hidden);
    for (const marking of road.markings) this.addMarking(road, path, marking, hidden);
  }

  geometries(): { pavement?: THREE.BufferGeometry; kerb?: THREE.BufferGeometry; paint?: THREE.BufferGeometry } {
    return { pavement: this.pavement.geometry(), kerb: this.kerb.geometry(), paint: this.paint.geometry() };
  }

  private addPavement(road: LaidRoad, path: RoadPath, side: number, hidden: readonly Cover[]): void {
    const inner = side * road.widthM / 2, stone = inner + side * KERB_WIDTH_M, outer = inner + side * road.pavementM;
    const free = (offsetM: number) => freeParts([...hidden, ...this.index.covers(path, offsetM, road)], path.lengthM);
    const outerParts = free(outer);
    for (const near of free(inner)) {
      for (const far of outerParts) {
        // The pavement ends along the edge of the road that crosses it, which may be at an angle.
        const [from, farFrom] = matchEnds(near.from, far.from, Math.max);
        const [to, farTo] = matchEnds(near.to, far.to, Math.min);
        const cutStart = near.cutStart || far.cutStart, cutEnd = near.cutEnd || far.cutEnd;
        const lengthM = Math.min(to, farTo) - Math.max(from, farFrom);
        if (lengthM < (cutStart && cutEnd ? MIN_ISLAND_M : MIN_PIECE_M)) continue;
        const rampM = Math.min(KERB_RAMP_M, lengthM / 3);
        const sections = [{ near: from, far: farFrom, top: cutStart ? LOWERED_KERB_M : KERB_TOP_M }];
        if (cutStart) sections.push({ near: from + rampM, far: farFrom + rampM, top: KERB_TOP_M });
        const last = cutEnd ? rampM : 0;
        for (const d of path.between(Math.max(sections.at(-1)!.near, sections.at(-1)!.far), Math.min(to, farTo) - last)) {
          sections.push({ near: d, far: d, top: KERB_TOP_M });
        }
        if (cutEnd) sections.push({ near: to - rampM, far: farTo - rampM, top: KERB_TOP_M });
        sections.push({ near: to, far: farTo, top: cutEnd ? LOWERED_KERB_M : KERB_TOP_M });

        const stoneShare = KERB_WIDTH_M / road.pavementM;
        const corners = sections.map(section => {
          const at = (d: number, offsetM: number) => this.grounded(road, path.point(d, offsetM));
          const edge = at(section.near, inner), joint = at(THREE.MathUtils.lerp(section.near, section.far, stoneShare), stone), back = at(section.far, outer);
          return { foot: raise(edge, KERB_FOOT_M), edge: raise(edge, section.top), joint: raise(joint, section.top), back: raise(back, section.top), backFoot: raise(back, BACK_FOOT_M) };
        });
        for (let i = 1; i < corners.length; i++) {
          const a = corners[i - 1], b = corners[i];
          const outward = new THREE.Vector3(a.back.x - a.edge.x, 0, a.back.z - a.edge.z).normalize();
          this.kerb.quad(a.foot, a.edge, b.foot, b.edge, outward.clone().negate());
          this.kerb.quad(a.edge, a.joint, b.edge, b.joint, UP);
          this.pavement.quad(a.joint, a.back, b.joint, b.back, UP);
          this.pavement.quad(a.back, a.backFoot, b.back, b.backFoot, outward);
        }
      }
    }
  }

  private addMarking(road: LaidRoad, path: RoadPath, { offsetM, widthM, dash }: RoadMarking, hidden: readonly Cover[]): void {
    // Lines pass the mouths of small side streets and stop at roads of their own kind.
    const covers = this.index.covers(path, offsetM, road, other => other.markings.length > 0 || other.widthM > road.widthM);
    for (const part of freeParts([...hidden, ...covers], path.lengthM)) {
      if (!dash) { this.addLine(road, path, part.from, part.to, offsetM, widthM); continue; }
      const from = part.cutStart ? Math.min(part.to, part.from + SOLID_BEFORE_JUNCTION_M) : part.from;
      const to = part.cutEnd ? Math.max(from, part.to - SOLID_BEFORE_JUNCTION_M) : part.to;
      if (from > part.from) this.addLine(road, path, part.from, from, offsetM, widthM);
      if (to < part.to) this.addLine(road, path, to, part.to, offsetM, widthM);
      const periodM = dash.lengthM + dash.gapM;
      for (let d = Math.floor(from / periodM) * periodM + dash.gapM / 2; d < to; d += periodM) {
        const start = Math.max(from, d), end = Math.min(to, d + dash.lengthM);
        if (end - start > MIN_PIECE_M) this.addLine(road, path, start, end, offsetM, widthM);
      }
    }
  }

  private addLine(road: LaidRoad, path: RoadPath, from: number, to: number, offsetM: number, widthM: number): void {
    const ends = [from, ...path.between(from, to), to].map(d => [-1, 1].map(side =>
      raise(this.grounded(road, path.point(d, offsetM + side * widthM / 2)), MARKING_TOP_M)));
    for (let i = 1; i < ends.length; i++) this.paint.quad(ends[i - 1][0], ends[i - 1][1], ends[i][0], ends[i][1], UP);
  }

  private grounded(road: LaidRoad, point: THREE.Vector3): THREE.Vector3 {
    if (road.fitted) point.y = this.ground(point.x, point.z) ?? point.y;
    return point;
  }
}

function matchEnds(near: number, far: number, stricter: (a: number, b: number) => number): [number, number] {
  if (Math.abs(near - far) <= MAX_SKEW_M) return [near, far];
  const both = stricter(near, far);
  return [both, both];
}

function raise(point: THREE.Vector3, heightM: number): THREE.Vector3 {
  return new THREE.Vector3(point.x, point.y + heightM, point.z);
}
