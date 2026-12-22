import { MathUtils } from 'three';
import type { DemoRoute } from '../../../../route';
import { islandSpreadHalfLengthM, islandTaperM, islandTrackSpreadM } from '../../trackLayout';
import type { Direction, StationSpan } from './cuttingStations';
import { HAUPTBAHNHOF_STYLE } from './hauptbahnhofLayout';

type StationRoute = Pick<DemoRoute, 'line' | 'stations'>;

// Station frame points toward Europaplatz. The southbound track is on the left in this frame.
export const ENBW_CITY_CENTER = { lat: 48.71173608, lon: 9.16747077 };
export const ENBW_CITY_HEADING = Math.atan2(.42, .907);
// The south end is the open ramp beyond the portal under the Zettachring crossing.
export const ENBW_CITY_HALL: StationSpan = { startM: -104, endM: 80 };
export const ENBW_CITY_DAYLIGHT: StationSpan = { startM: -104, endM: 44 };

export function enbwCityDirection(route: StationRoute): Direction | undefined {
  if (!/^U6$/i.test(route.line.trim())) return undefined;
  const index = route.stations.findIndex(stop => stop.name === 'EnBW City');
  if (index < 0) return undefined;
  const previous = route.stations[index - 1]?.name;
  const next = route.stations[index + 1]?.name;
  if (next === 'Europaplatz' || previous === 'Schelmenwasen') return 1;
  if (previous === 'Europaplatz' || next === 'Schelmenwasen') return -1;

  // Truncated service legs can still identify the direction by the boarding position.
  const { lat, lon } = route.stations[index];
  if (lat === undefined || lon === undefined) return undefined;
  const x = (ENBW_CITY_CENTER.lon - lon) * 73_367;
  const z = (lat - ENBW_CITY_CENTER.lat) * 111_320;
  if (Math.hypot(x, z) > 10) return undefined;
  return x * Math.cos(ENBW_CITY_HEADING) - z * Math.sin(ENBW_CITY_HEADING) < 0 ? 1 : -1;
}

export function enbwCityTrackX(direction: Direction, along: number): number {
  const base = 2.1;
  const full = islandSpreadHalfLengthM(80);
  const taper = MathUtils.smoothstep(Math.abs(along), full, full + islandTaperM('stadtbahn'));
  return -direction * (base + islandTrackSpreadM(9, base) * (1 - taper));
}

/** Route distances covered by the authored cutting, or undefined when this route does not serve it. */
export function enbwCityRouteSpan(route: StationRoute, style?: string): StationSpan | undefined {
  if (style !== HAUPTBAHNHOF_STYLE) return undefined;
  const direction = enbwCityDirection(route);
  const stop = route.stations.find(station => station.name === 'EnBW City');
  if (!direction || !stop) return undefined;
  const ends = [ENBW_CITY_HALL.startM, ENBW_CITY_HALL.endM].map(along => stop.distanceM + direction * along);
  return { startM: Math.min(...ends), endM: Math.max(...ends) };
}
