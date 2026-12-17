import type { SurveyModel } from './SurveyModels';
import * as THREE from 'three';
import type { DemoRoute } from '../../route';
import type { DetailSection } from './detailSection';

export type Coord = [number, number, number];
export type SurveyData = {
  models?: Record<string, SurveyModel>;
  stations?: Record<string, Omit<SurveyModel, 'placements'>>;
  facades?: Record<string, Omit<SurveyModel, 'placements'>>;
  shopfronts?: number[];
  tunnels?: [startSample: number, endSample: number][];
  origin: [number, number];
  rail: Coord[];
  terrain: [number, number, number[]][];
  buildings: [Coord[][], Coord[][]][];
  roads: [number, [number, number][]][];
  footways: [number, [number, number][]][];
};

const scale = (lat: number) => 111320 * Math.cos(lat * Math.PI / 180);

// Source positions are centimetres east/north of the package origin, with absolute NHN heights.
export class CorridorSurvey {
  tunnels: NonNullable<DemoRoute['tunnelRanges']> = [];
  private readonly blocks = new Map<number, number[]>();
  private readonly x0: number;
  private readonly z0: number;
  private readonly ratio: number;
  private readonly datum: number;

  constructor(readonly data: SurveyData, route: DemoRoute) {
    const [lat, lon] = route.geoPoints![0];
    const [north, east] = data.origin;
    this.x0 = (lon - east) * scale(lat);
    this.z0 = (north - lat) * 111320;
    this.ratio = scale(lat) / scale(north);
    this.datum = route.elevationDatumM!;
    for (const [x, z, values] of data.terrain) this.blocks.set(x * 10000 + z, values);
  }

  point([e, n, h]: Coord) {
    return new THREE.Vector3(this.x0 - e * this.ratio / 100, h / 100 - this.datum, this.z0 + n / 100);
  }

  height(x: number, z: number) {
    const e = (this.x0 - x) / this.ratio, n = z - this.z0;
    const left = Math.floor(e / 100) * 100, bottom = Math.floor(n / 100) * 100;
    const values = this.blocks.get(left * 10000 + bottom);
    if (!values) return;
    const u = (e - left) / 2, v = (n - bottom) / 2;
    const i = Math.floor(u) + 51 * Math.floor(v);
    const row = (j: number) => THREE.MathUtils.lerp(values[j], values[j + 1], u % 1);
    return THREE.MathUtils.lerp(row(i), row(i + 51), v % 1) / 100 - this.datum;
  }

  align(base: THREE.CatmullRomCurve3, route: DemoRoute, section: DetailSection) {
    const rail = this.data.rail.map(p => this.point(p));
    const [lat, lon] = route.geoPoints![0];
    const anchors = route.stations.filter(s => s.distanceM >= section.startM && s.distanceM <= section.endM).map(s => {
      const x = (lon - s.lon!) * scale(lat), z = (s.lat! - lat) * 111320;
      let error = Infinity, index = 0;
      rail.forEach((p, i) => {
        const sq = (p.x - x) ** 2 + (p.z - z) ** 2;
        if (sq < error) { error = sq; index = i; }
      });
      return { distance: s.distanceM, index, error };
    });
    if (anchors.length < 2 || !route.routeLengthM) return base;
    const sign = Math.sign(anchors.at(-1)!.index - anchors[0].index);
    if (anchors.some(a => a.index < 22 || a.index >= rail.length - 22)) return base;
    if (!sign || anchors.some((a, i) => a.error > 225 || (i && (a.index - anchors[i-1].index) * sign <= 0))) return base;

    // Preserve simulation chainage and both directions' staggered stop positions.
    const path = new THREE.CatmullRomCurve3(rail);
    const temp = new THREE.Vector3();
    const length = route.routeLengthM;
    // Surface elevation data cannot measure the track inside a covered section.
    const first = anchors[0].index, last = anchors.at(-1)!.index;
    if (this.data.tunnels?.some(pair => pair.some(i => !Number.isInteger(i)
      || i < Math.min(first, last) || i > Math.max(first, last)))) return base;
    const distanceAt = (index: number) => {
      const i = anchors.findIndex((a, i) => i > 0 && (a.index - index) * sign >= 0);
      const b = anchors[i], a = anchors[i-1];
      return THREE.MathUtils.mapLinear(index, a.index, b.index, a.distance, b.distance);
    };
    this.tunnels = (this.data.tunnels ?? []).map(pair => {
      const [a, b] = pair.map(distanceAt);
      return { startM: Math.min(a, b), endM: Math.max(a, b) };
    });
    const steps = Math.ceil(length / 2);
    const points = [];
    const joins = [anchors[0], anchors.at(-1)!].map((anchor, index) => {
      const neighbor = index ? anchors.at(-2)! : anchors[1];
      const slope = (neighbor.index - anchor.index) / (neighbor.distance - anchor.distance);
      const extension = index ? 43 : -43;
      const t = (anchor.distance + extension) / length;
      return path.getPoint((anchor.index + slope * extension) / (rail.length - 1)).sub(base.getPointAt(t));
    });
    let i = 1;
    for (let k = 0; k <= steps; k++) {
      const d = length * k / steps;
      while (i < anchors.length - 1 && d > anchors[i].distance) i++;
      const a = anchors[i-1], b = anchors[i];
      const index = THREE.MathUtils.mapLinear(d, a.distance, b.distance, a.index, b.index);
      const p = base.getPointAt(k / steps);
      const outside = Math.max(section.startM - d, d - section.endM);
      if (outside <= 43) {
        path.getPoint(THREE.MathUtils.clamp(index / (rail.length - 1), 0, 1), temp);
        p.copy(temp);
        const tunnel = this.tunnels.find(t => d > t.startM && d < t.endM);
        if (tunnel) {
          const inside = Math.min(d - tunnel.startM, tunnel.endM - d);
          const ramp = Math.min(300, (tunnel.endM - tunnel.startM) / 2);
          // Approximate 10 m of cover with a gradual transition at each portal.
          p.y -= Math.min(10, ramp / 30) * THREE.MathUtils.smoothstep(inside, 0, ramp);
        }
      } else if (outside < 275) {
        // Fade the endpoint displacement into the neighbouring route without a steep ramp.
        p.addScaledVector(joins[d < section.startM ? 0 : 1], 1 - THREE.MathUtils.smoothstep(outside, 43, 275));
      }
      points.push(p);
    }
    return new ChainageCurve(points);
  }
}

// Samples already represent equal *simulation* distances. A second arc-length
// normalization would move every platform and tunnel portal along the line.
class ChainageCurve extends THREE.CatmullRomCurve3 {
  override getPointAt(u: number, target?: THREE.Vector3) { return this.getPoint(u, target); }
  override getTangentAt(u: number, target?: THREE.Vector3) { return this.getTangent(u, target); }
}
