import { MathUtils } from 'three';
import type { DemoRoute } from '../../../../route';
import { HAUPTBAHNHOF_STYLE } from './hauptbahnhofLayout';

export const KILLESBERG_CENTER = { lat: 48.79940742, lon: 9.17134285 };
export const KILLESBERG_HEADING = Math.atan2(-1, .011);
export const KILLESBERG_HALL = { startM: -69, endM: 104 };
export const KILLESBERG_RAILS = { startM: -64, endM: 100 };

type StationRoute = Pick<DemoRoute, 'line' | 'stations'>;
export type KillesbergDirection = 1 | -1;
const directions = new WeakMap<StationRoute, KillesbergDirection | undefined>();

export function killesbergDirection(route: StationRoute): KillesbergDirection | undefined {
  if (!directions.has(route)) {
    const index = route.stations.findIndex(stop => stop.name === 'Killesberg');
    directions.set(route, route.line.trim().toUpperCase() !== 'U5' || index < 0 || route.stations.length < 2
      ? undefined : index === 0 ? 1 : -1);
  }
  return directions.get(route);
}

export function killesbergTrackX(direction: KillesbergDirection, along: number): number {
  return -direction * MathUtils.lerp(6.05, 2.1, MathUtils.smoothstep(along, 64, 94));
}

export function killesbergHallExtents(route: StationRoute, station: string, style?: string) {
  if (station !== 'Killesberg' || style !== HAUPTBAHNHOF_STYLE) return undefined;
  const direction = killesbergDirection(route);
  if (!direction) return undefined;
  return direction === 1 ? KILLESBERG_HALL : { startM: -KILLESBERG_HALL.endM, endM: -KILLESBERG_HALL.startM };
}
