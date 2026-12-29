import * as THREE from 'three';
import type { DemoRoute } from '../../route';
import { disposeStationModel } from '../../world/stations/StationModelGeometry';
import type { LatLon, Projection } from './liveProjection';

type StationRoute = Pick<DemoRoute, 'line' | 'stations' | 'sceneryStations' | 'transportMode'>;
type Span = { startM: number; endM: number };
type Options = {
  center: LatLon;
  heading: number;
  railTopM: number;
  depthOffsetM?: number;
  daylightHalfLengthM?: number;
  daylightSpan?: Span;
  replacesSurface?: boolean;
  /** Stands on the terrain and stays in view with the city around it. */
  surface?: boolean;
  routeBlendM?: number;
  depthBlendM?: number;
  hall: Span;
  rails?: Span;
  lateralAt?: (along: number) => number;
  terminalExtensionM?: number;
  /** `direction` is 1 for travel along the heading. Only a route that passes twice needs it. */
  trackX(route: StationRoute, along: number, direction?: 1 | -1): number | undefined;
  load(): Promise<THREE.Group>;
};

const ROUTE_BLEND_M = 56;
const FOLLOW_RAIL_DEPTH_M = 4.7;
const APPROACH_WIDTH_M = 40;
const FOLLOW_SURFACE_RAIL_M = 0.3;
const SURFACE_LOAD_M = 1200;
// The visible terrain is sunk below its sampled height, so foundations reach further down.
const FOUNDATION_TOP_M = -0.4;
const FOUNDATION_DEPTH_M = 1.5;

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
  private draped: { positions: THREE.BufferAttribute; heights: Float32Array }[] = [];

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

  get surface(): boolean { return this.options.surface === true; }

  get ready(): boolean { return !!this.model; }

  handles(route: StationRoute): boolean {
    return this.options.trackX(route, 0) !== undefined;
  }

  /** `active` is whether the scene shows the level this station lies on. */
  update(focus: THREE.Vector3, active: boolean, terrainRevision: number): void {
    // Focus height varies with the terrain, which matters over the wider surface radius.
    const near = Math.hypot(focus.x - this.center.x, focus.z - this.center.z) < (this.surface ? SURFACE_LOAD_M : 300);
    // Surface rails stay cut once the model is ready, so it must not vanish again with distance.
    this.root.visible = active && (near || this.surface);
    if (terrainRevision !== this.terrainRevision) {
      this.terrainRevision = terrainRevision;
      this.referenceHeight = this.terrainHeight(this.center.x, this.center.z);
      if (this.surface) this.drape();
      else this.root.position.y = this.referenceHeight - FOLLOW_RAIL_DEPTH_M - this.options.railTopM - (this.options.depthOffsetM ?? 0);
    }
    if (!near || !active || this.requested) return;
    this.requested = true;
    void this.options.load().then(model => {
      if (this.disposed) {
        disposeStationModel(model);
        return;
      }
      this.model = model;
      this.root.add(model);
      if (this.surface) this.prepareDrape(model);
    }).catch(error => console.warn('Live station model unavailable. Using the tunnel fallback.', error));
  }

  /**
   * Match the last metres of the GTFS shape to its physical rail center. The
   * blend ends outside the hall, with the original timetable/matching intact.
   */
  conform(points: THREE.Vector3[], route: StationRoute): THREE.Vector3[] {
    if (!this.handles(route)) return points;
    // Moving a point sideways leaves its position along the station unchanged.
    const alongs = points.map(point => this.along(point.x, point.z));
    for (const [i, point] of points.entries()) {
      const along = alongs[i];
      const weight = this.weight(along);
      const forward = alongs[Math.min(i + 1, points.length - 1)] - alongs[Math.max(i - 1, 0)];
      const trackX = this.options.trackX(route, along, forward ? forward < 0 ? -1 : 1 : undefined);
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
    return !this.surface && Math.abs(this.lateral(x, z)) < APPROACH_WIDTH_M &&
      this.weight(this.along(x, z), this.options.depthBlendM) > 0 && this.handles(route);
  }

  terminalExtensionAt(x: number, z: number, route: StationRoute): number {
    const extension = this.options.terminalExtensionM ?? 0;
    return extension && this.ready && Math.abs(this.along(x, z)) < 8 && this.affects(x, z, route) ? extension : 0;
  }

  /** Moves a pose beyond the end of a route onto the modelled track, which may bend there. */
  followTrack(pose: { x: number; z: number; bearing: number }, route: StationRoute): void {
    const along = this.along(pose.x, pose.z);
    const centre = (at: number) => (this.options.trackX(route, at) ?? 0) + (this.options.lateralAt?.(at) ?? 0);
    const correction = centre(along) - this.lateral(pose.x, pose.z);
    pose.x += this.forwardZ * correction;
    pose.z -= this.forwardX * correction;
    const slope = (centre(along + 1) - centre(along - 1)) / 2;
    const x = this.forwardX + this.forwardZ * slope;
    const z = this.forwardZ - this.forwardX * slope;
    const bearing = pose.bearing * Math.PI / 180;
    const sign = Math.sign(z * Math.cos(bearing) - x * Math.sin(bearing));
    pose.bearing = (Math.atan2(-x * sign, z * sign) * 180 / Math.PI + 360) % 360;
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

  private prepareDrape(model: THREE.Group): void {
    model.traverse(object => {
      if (!(object instanceof THREE.Mesh)) return;
      const positions = object.geometry.getAttribute('position') as THREE.BufferAttribute;
      const heights = Float32Array.from({ length: positions.count }, (_, i) => {
        const y = positions.getY(i);
        return y < FOUNDATION_TOP_M ? y - FOUNDATION_DEPTH_M : y;
      });
      this.draped.push({ positions, heights });
      // Its height follows the terrain, so bounds from the flat model would cull it wrongly.
      object.frustumCulled = false;
    });
    this.drape();
  }

  /** Lays the level model over the terrain that vehicles and rails follow along the track. */
  private drape(): void {
    const ground = new Map<number, number>();
    const groundAt = (along: number) => {
      let height = ground.get(along);
      if (height === undefined) {
        const x = this.options.lateralAt?.(along) ?? 0;
        height = this.terrainHeight(
          this.center.x + this.forwardX * along + this.forwardZ * x,
          this.center.z + this.forwardZ * along - this.forwardX * x);
        ground.set(along, height);
      }
      return height;
    };
    for (const { positions, heights } of this.draped) {
      for (let i = 0; i < heights.length; i++) {
        const along = positions.getZ(i), lower = Math.floor(along);
        positions.setY(i, heights[i] + FOLLOW_SURFACE_RAIL_M + THREE.MathUtils.lerp(groundAt(lower), groundAt(lower + 1), along - lower));
      }
      positions.needsUpdate = true;
    }
  }

  private along(x: number, z: number): number {
    return (x - this.center.x) * this.forwardX + (z - this.center.z) * this.forwardZ;
  }

  private lateral(x: number, z: number): number {
    return (x - this.center.x) * this.forwardZ - (z - this.center.z) * this.forwardX;
  }

  private weight(along: number, blendM = this.options.routeBlendM ?? ROUTE_BLEND_M): number {
    const { startM, endM } = this.options.rails ?? this.options.hall;
    return 1 - THREE.MathUtils.smoothstep(Math.max(startM - along, along - endM), 0, blendM);
  }
}
