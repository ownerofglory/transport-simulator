import { MathUtils } from 'three';
import type { DemoRoute } from '../../../../route';
import { HAUPTBAHNHOF_STYLE } from './hauptbahnhofLayout';
import { islandSpreadHalfLengthM, islandTaperM, islandTrackSpreadM } from '../../trackLayout';

type StationRoute = Pick<DemoRoute, 'line' | 'stations'>;
export type WaldauDirection = 1 | -1;

// Station frame points toward Ruhbank. The south track is on the left in this frame.
export const WALDAU_CENTER = { lat: 48.75156159, lon: 9.18905593 };
export const WALDAU_HEADING = Math.atan2(-.874, .486);
export const WALDAU_HALL = { startM: -80, endM: 80 };
export const WALDAU_PORTAL_M = 44;

export function waldauDirection(route: StationRoute): WaldauDirection | undefined {
  if (!/^U(?:7|8)$/i.test(route.line.trim())) return undefined;
  const index = route.stations.findIndex(stop => stop.name === 'Waldau');
  if (index < 0) return undefined;
  const previous = route.stations[index - 1]?.name;
  const next = route.stations[index + 1]?.name;
  if (next?.startsWith('Ruhbank') || previous === 'Bopser' || previous === 'Weinsteige') return 1;
  if (previous?.startsWith('Ruhbank') || next === 'Bopser' || next === 'Weinsteige') return -1;

  // Truncated service legs can still identify the direction by the boarding position.
  const { lat, lon } = route.stations[index];
  if (lat === undefined || lon === undefined) return undefined;
  const x = (WALDAU_CENTER.lon - lon) * 73_367;
  const z = (lat - WALDAU_CENTER.lat) * 111_320;
  if (Math.hypot(x, z) > 10) return undefined;
  return x * Math.cos(WALDAU_HEADING) - z * Math.sin(WALDAU_HEADING) < 0 ? 1 : -1;
}

export function waldauTrackX(direction: WaldauDirection, along: number): number {
  const base = 2.1;
  const full = islandSpreadHalfLengthM(80);
  const spread = islandTrackSpreadM(8, base);
  return -direction * (base + spread * (1 - MathUtils.smoothstep(Math.abs(along), full, full + islandTaperM('stadtbahn'))));
}

export function waldauHallExtents(route: StationRoute, station: string, style?: string) {
  return station === 'Waldau' && style === HAUPTBAHNHOF_STYLE && waldauDirection(route) ? WALDAU_HALL : undefined;
}
