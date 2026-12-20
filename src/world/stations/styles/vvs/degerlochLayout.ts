import { MathUtils } from 'three';
import type { DemoRoute } from '../../../../route';
import { HAUPTBAHNHOF_STYLE } from './hauptbahnhofLayout';
import { islandSpreadHalfLengthM, islandTaperM, islandTrackSpreadM } from '../../trackLayout';

export const DEGERLOCH_CENTER = { lat: 48.748769835, lon: 9.1685869 };
export const DEGERLOCH_HEADING = Math.atan2(.85, -.526);
export const DEGERLOCH_HALL = { startM: -102, endM: 102 };
export const DEGERLOCH_RAILS = { startM: -99, endM: 99 };

type StationRoute = Pick<DemoRoute, 'line' | 'stations'>;
export type DegerlochTrack = 1 | 2;
const tracks = new WeakMap<StationRoute, DegerlochTrack | undefined>();
const lines = new Set(['U5', 'U6', 'U8', 'U12']);

export function degerlochTrack(route: StationRoute): DegerlochTrack | undefined {
  if (!tracks.has(route)) tracks.set(route, resolveTrack(route));
  return tracks.get(route);
}

function resolveTrack(route: StationRoute): DegerlochTrack | undefined {
  if (!lines.has(route.line.trim().toUpperCase())) return undefined;
  const index = route.stations.findIndex(stop => stop.name === 'Degerloch');
  if (index < 0) return undefined;
  const previous = route.stations[index - 1]?.name;
  const next = route.stations[index + 1]?.name;
  if (next === 'Degerloch Albstraße' || previous === 'Weinsteige') return 1;
  if (next === 'Weinsteige' || previous === 'Degerloch Albstraße') return 2;
  const { lat, lon } = route.stations[index];
  if (lat === undefined || lon === undefined) return undefined;
  const x = (DEGERLOCH_CENTER.lon - lon) * 73_367;
  const z = (lat - DEGERLOCH_CENTER.lat) * 111_320;
  if (Math.hypot(x, z) > 8) return undefined;
  return x * Math.cos(DEGERLOCH_HEADING) - z * Math.sin(DEGERLOCH_HEADING) < 0 ? 1 : 2;
}

export function degerlochTrackX(track: DegerlochTrack, along: number): number {
  const base = 2.1;
  const full = islandSpreadHalfLengthM(120);
  const spread = islandTrackSpreadM(8, base);
  const offset = base + spread * (1 - MathUtils.smoothstep(Math.abs(along), full, full + islandTaperM('stadtbahn')));
  return track === 1 ? -offset : offset;
}

export function degerlochHallExtents(route: StationRoute, station: string, style?: string) {
  return station === 'Degerloch' && style === HAUPTBAHNHOF_STYLE && degerlochTrack(route) ? DEGERLOCH_HALL : undefined;
}
