import * as THREE from 'three';
import {
  HAUPTBAHNHOF_CENTER, HAUPTBAHNHOF_HALF_LENGTH_M, HAUPTBAHNHOF_HEADING, HAUPTBAHNHOF_RAIL_TOP_M,
  hauptbahnhofTrack, hauptbahnhofTrackX, type HauptbahnhofRoute
} from '../../world/stations/styles/vvs/hauptbahnhofLayout';
import { disposeHauptbahnhofModel, loadHauptbahnhofModel } from '../../world/stations/styles/vvs/hauptbahnhofModel';
import type { Projection } from './liveProjection';

const TAPER_END_M = 112;
const BORE_CUT_M = HAUPTBAHNHOF_HALF_LENGTH_M - 2;
const FOLLOW_RAIL_DEPTH_M = 4.7;
const FORWARD_X = Math.sin(HAUPTBAHNHOF_HEADING);
const FORWARD_Z = Math.cos(HAUPTBAHNHOF_HEADING);

export class LiveHauptbahnhof {
  readonly root = new THREE.Group();
  private readonly center: THREE.Vector3;
  private model?: THREE.Group;
  private requested = false;
  private disposed = false;
  private referenceHeight = 0;
  private terrainRevision = -1;

  constructor(projection: Projection, private readonly terrainHeight: (x: number, z: number) => number) {
    this.center = projection.project(HAUPTBAHNHOF_CENTER.lat, HAUPTBAHNHOF_CENTER.lon);
    this.root.position.copy(this.center);
    this.root.rotation.y = HAUPTBAHNHOF_HEADING;
  }

  get ready(): boolean { return !!this.model; }

  update(focus: THREE.Vector3, underground: boolean, terrainRevision: number): void {
    const near = focus.distanceToSquared(this.center) < 300 ** 2;
    this.root.visible = underground && near;
    if (terrainRevision !== this.terrainRevision) {
      this.terrainRevision = terrainRevision;
      this.referenceHeight = this.terrainHeight(this.center.x, this.center.z);
      this.root.position.y = this.referenceHeight - FOLLOW_RAIL_DEPTH_M - HAUPTBAHNHOF_RAIL_TOP_M;
    }
    if (!near || !underground || this.requested) return;
    this.requested = true;
    void loadHauptbahnhofModel().then(model => {
      if (this.disposed) {
        disposeHauptbahnhofModel(model);
        return;
      }
      this.model = model;
      this.root.add(model);
    }).catch(error => console.warn('Live Hauptbahnhof model unavailable. Using the tunnel fallback.', error));
  }

  /**
   * Match the last metres of the GTFS shape to its physical rail center. The
   * blend ends outside the hall, with the original timetable/matching intact.
   */
  conform(points: THREE.Vector3[], route: HauptbahnhofRoute): THREE.Vector3[] {
    const track = hauptbahnhofTrack(route);
    if (!track) return points;
    const trackX = hauptbahnhofTrackX(track);
    for (const point of points) {
      const along = this.along(point.x, point.z);
      if (Math.abs(along) >= TAPER_END_M) continue;
      const x = (point.x - this.center.x) * FORWARD_Z - (point.z - this.center.z) * FORWARD_X;
      if (Math.abs(x) > 40) continue;
      const correction = (trackX - x) * this.weight(along);
      point.x += FORWARD_Z * correction;
      point.z -= FORWARD_X * correction;
    }
    return points;
  }

  referenceGroundAt(x: number, z: number, route: HauptbahnhofRoute | null): number {
    const ground = this.terrainHeight(x, z);
    if (!route || Math.abs(this.along(x, z)) >= TAPER_END_M || !hauptbahnhofTrack(route)) return ground;
    return THREE.MathUtils.lerp(ground, this.referenceHeight, this.weight(this.along(x, z)));
  }

  cut(points: THREE.Vector3[], route: HauptbahnhofRoute, halfLengthM = BORE_CUT_M): THREE.Vector3[][] {
    if (!this.ready || !hauptbahnhofTrack(route)) return [points];
    // Clip at the hall faces, interpolating the exact boundary even when a
    // sparse route segment would otherwise extend through the entire station.
    const result: THREE.Vector3[][] = [];
    let run: THREE.Vector3[] = [];
    for (let i = 1; i < points.length; i++) {
      const a = points[i - 1];
      const b = points[i];
      const from = this.along(a.x, a.z);
      const to = this.along(b.x, b.z);
      const cuts = [0, ...[-halfLengthM, halfLengthM].map(crossing => (crossing - from) / (to - from))
        .filter(t => t > 0 && t < 1).sort((a, b) => a - b), 1];
      for (let j = 1; j < cuts.length; j++) {
        const t0 = cuts[j - 1];
        const t1 = cuts[j];
        const midpoint = THREE.MathUtils.lerp(from, to, (t0 + t1) / 2);
        if (Math.abs(midpoint) < halfLengthM) {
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
    if (this.model) disposeHauptbahnhofModel(this.model);
    this.root.removeFromParent();
  }

  private along(x: number, z: number): number {
    return (x - this.center.x) * FORWARD_X + (z - this.center.z) * FORWARD_Z;
  }

  private weight(along: number): number {
    return 1 - THREE.MathUtils.smoothstep(Math.abs(along), HAUPTBAHNHOF_HALF_LENGTH_M, TAPER_END_M);
  }
}
