import * as THREE from 'three';
import type { DemoRoute } from '../../route';
import { disposeStationModel } from '../../world/stations/StationModelGeometry';
import type { LatLon, Projection } from './liveProjection';

type StationRoute = Pick<DemoRoute, 'line' | 'stations' | 'transportMode'>;
type Span = { startM: number; endM: number };
type Options = {
  center: LatLon;
  heading: number;
  railTopM: number;
  depthOffsetM?: number;
  daylightHalfLengthM?: number;
  daylightSpan?: Span;
  replacesSurface?: boolean;
  depthBlendM?: number;
  hall: Span;
  rails?: Span;
  lateralAt?: (along: number) => number;
  terminalExtensionM?: number;
  trackX(route: StationRoute, along: number): number | undefined;
  load(): Promise<THREE.Group>;
};

const ROUTE_BLEND_M = 56;
const FOLLOW_RAIL_DEPTH_M = 4.7;
const APPROACH_WIDTH_M = 40;

/** One lazy, georeferenced underground model and its matching Live track alignment. */
export class LiveStationModel {
  readonly root = new THREE.Group();
  private readonly center: THREE.Vector3;
  private readonly forwardX: number;
  private readonly forwardZ: number;
  private model?: THREE.Group;
  private requested = false;
  private disposed = false;
  private referenceHeight = 0;
  private terrainRevision = -1;

  constructor(
    projection: Projection,
    private readonly terrainHeight: (x: number, z: number) => number,
    private readonly options: Options
  ) {
    this.center = projection.project(options.center.lat, options.center.lon);
    this.forwardX = Math.sin(options.heading);
    this.forwardZ = Math.cos(options.heading);
    this.root.position.copy(this.center);
    this.root.rotation.y = options.heading;
    this.root.visible = false;
  }

  get replacesSurface(): boolean { return this.options.replacesSurface === true; }

  get ready(): boolean { return !!this.model; }

  handles(route: StationRoute): boolean {
    return this.options.trackX(route, 0) !== undefined;
  }

  update(focus: THREE.Vector3, underground: boolean, terrainRevision: number): void {
    const near = focus.distanceToSquared(this.center) < 300 ** 2;
    this.root.visible = underground && near;
    if (terrainRevision !== this.terrainRevision) {
      this.terrainRevision = terrainRevision;
      this.referenceHeight = this.terrainHeight(this.center.x, this.center.z);
      this.root.position.y = this.referenceHeight - FOLLOW_RAIL_DEPTH_M - this.options.railTopM - (this.options.depthOffsetM ?? 0);
    }
    if (!near || !underground || this.requested) return;
    this.requested = true;
    void this.options.load().then(model => {
      if (this.disposed) {
        disposeStationModel(model);
        return;
      }
      this.model = model;
      this.root.add(model);
    }).catch(error => console.warn('Live station model unavailable. Using the tunnel fallback.', error));
  }

  /**
   * Match the last metres of the GTFS shape to its physical rail center. The
   * blend ends outside the hall, with the original timetable/matching intact.
   */
  conform(points: THREE.Vector3[], route: StationRoute): THREE.Vector3[] {
    if (!this.handles(route)) return points;
    for (const point of points) {
      const along = this.along(point.x, point.z);
      const weight = this.weight(along);
      const trackX = this.options.trackX(route, along);
      if (weight === 0 || trackX === undefined) continue;
      const x = this.lateral(point.x, point.z);
      if (Math.abs(x) > APPROACH_WIDTH_M) continue;
      const correction = (trackX + (this.options.lateralAt?.(along) ?? 0) - x) * weight;
      point.x += this.forwardZ * correction;
      point.z -= this.forwardX * correction;
    }
    return points;
  }

  containsCutting(x: number, z: number, route: StationRoute): boolean {
    if (!this.replacesSurface || Math.abs(this.lateral(x, z)) >= APPROACH_WIDTH_M) return false;
    const along = this.along(x, z);
    return along >= this.options.hall.startM && along <= this.options.hall.endM && this.handles(route);
  }

  admitsDaylight(x: number, z: number, route: StationRoute): boolean {
    if (!this.ready || !this.affects(x, z, route)) return false;
    const along = this.along(x, z);
    const { daylightHalfLengthM, daylightSpan } = this.options;
    if (daylightSpan) return along >= daylightSpan.startM && along <= daylightSpan.endM;
    return daylightHalfLengthM !== undefined && Math.abs(along) < daylightHalfLengthM;
  }

  affects(x: number, z: number, route: StationRoute): boolean {
    return Math.abs(this.lateral(x, z)) < APPROACH_WIDTH_M &&
      this.weight(this.along(x, z), this.options.depthBlendM) > 0 && this.handles(route);
  }

  terminalExtensionAt(x: number, z: number, route: StationRoute): number {
    const extension = this.options.terminalExtensionM ?? 0;
    return extension && this.ready && Math.abs(this.along(x, z)) < 8 && this.affects(x, z, route) ? extension : 0;
  }

  referenceGroundAt(x: number, z: number, route: StationRoute | null): number {
    const ground = this.terrainHeight(x, z);
    if (!route || !this.affects(x, z, route)) return ground;
    const along = this.along(x, z);
    return THREE.MathUtils.lerp(ground, this.referenceHeight, this.weight(along)) -
      (this.options.depthOffsetM ?? 0) * this.weight(along, this.options.depthBlendM);
  }

  cut(points: THREE.Vector3[], route: StationRoute, layer: 'bore' | 'rails'): THREE.Vector3[][] {
    if (!this.ready || !this.handles(route)) return [points];
    const hall = this.options.hall;
    const { startM, endM } = layer === 'rails' ? this.options.rails ?? hall
      : { startM: hall.startM + 2, endM: hall.endM - 2 };
    // Interpolate at the hall faces even on sparsely sampled approaches.
    const result: THREE.Vector3[][] = [];
    let run: THREE.Vector3[] = [];
    for (let i = 1; i < points.length; i++) {
      const a = points[i - 1];
      const b = points[i];
      const from = this.along(a.x, a.z);
      const to = this.along(b.x, b.z);
      const aX = this.lateral(a.x, a.z);
      const bX = this.lateral(b.x, b.z);
      if ((from <= startM && to <= startM) || (from >= endM && to >= endM) ||
        (aX >= APPROACH_WIDTH_M && bX >= APPROACH_WIDTH_M) || (aX <= -APPROACH_WIDTH_M && bX <= -APPROACH_WIDTH_M)) {
        if (!run.length) run.push(a);
        run.push(b);
        continue;
      }
      const cuts = [0, ...[startM, endM].map(crossing => (crossing - from) / (to - from))
        .filter(t => t > 0 && t < 1).sort((a, b) => a - b), 1];
      for (let j = 1; j < cuts.length; j++) {
        const t0 = cuts[j - 1];
        const t1 = cuts[j];
        const midpoint = THREE.MathUtils.lerp(from, to, (t0 + t1) / 2);
        if (midpoint >= startM && midpoint <= endM) {
          if (run.length > 1) result.push(run);
          run = [];
        } else {
          if (!run.length) run.push(t0 === 0 ? a : a.clone().lerp(b, t0));
          run.push(t1 === 1 ? b : a.clone().lerp(b, t1));
        }
      }
    }
    if (run.length > 1) result.push(run);
    return result;
  }

  dispose(): void {
    this.disposed = true;
    if (this.model) disposeStationModel(this.model);
    this.root.removeFromParent();
  }

  private along(x: number, z: number): number {
    return (x - this.center.x) * this.forwardX + (z - this.center.z) * this.forwardZ;
  }

  private lateral(x: number, z: number): number {
    return (x - this.center.x) * this.forwardZ - (z - this.center.z) * this.forwardX;
  }

  private weight(along: number, blendM = ROUTE_BLEND_M): number {
    const { startM, endM } = this.options.rails ?? this.options.hall;
    return 1 - THREE.MathUtils.smoothstep(Math.max(startM - along, along - endM), 0, blendM);
  }
}
