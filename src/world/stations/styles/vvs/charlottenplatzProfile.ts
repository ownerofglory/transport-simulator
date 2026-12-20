import * as THREE from 'three';
import type { DemoRoute } from '../../../../route';
import { CHARLOTTENPLATZ_DEPTH_BLEND_M, CHARLOTTENPLATZ_LEVELS, charlottenplatzDirection, charlottenplatzTrack } from './charlottenplatzLayout';

export function charlottenplatzProfile(route: DemoRoute, curve: THREE.CatmullRomCurve3): THREE.CatmullRomCurve3 {
  const track = charlottenplatzTrack(route);
  if (track !== 1 && track !== 2) return curve;
  const station = (route.sceneryStations ?? route.stations).find(stop => stop.name === 'Charlottenplatz');
  if (!station) return curve;
  return new LowerPlatformCurve(curve, station.distanceM, route.routeLengthM, charlottenplatzDirection(track));
}

class LowerPlatformCurve extends THREE.CatmullRomCurve3 {
  constructor(
    private readonly base: THREE.CatmullRomCurve3,
    private readonly stationM: number,
    private readonly lengthM: number,
    private readonly direction: number
  ) {
    super(base.points, base.closed, base.curveType, base.tension);
    this.arcLengthDivisions = base.arcLengthDivisions;
  }

  override getPointAt(t: number, target?: THREE.Vector3): THREE.Vector3 {
    const point = this.base.getPointAt(t, target);
    const along = (t * this.lengthM - this.stationM) * this.direction;
    const { rails, depthOffsetM } = CHARLOTTENPLATZ_LEVELS.lower;
    const outside = Math.max(rails.startM - along, along - rails.endM);
    point.y -= depthOffsetM * (1 - THREE.MathUtils.smoothstep(outside, 0, CHARLOTTENPLATZ_DEPTH_BLEND_M));
    return point;
  }

  override getTangentAt(t: number, target = new THREE.Vector3()): THREE.Vector3 {
    const step = .35 / this.lengthM;
    const before = this.getPointAt(Math.max(0, t - step));
    return this.getPointAt(Math.min(1, t + step), target).sub(before).normalize();
  }
}
