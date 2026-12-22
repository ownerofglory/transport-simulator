import type { DemoRoute } from '../../../../route';
import { TrackSpreadProfile } from '../../../trackSpread';
import { islandSpreadZones } from '../../trackLayout';
import type { Direction, StationSpan } from './cuttingStations';
import { HAUPTBAHNHOF_STYLE } from './hauptbahnhofLayout';

type StationRoute = Pick<DemoRoute, 'line' | 'stations'>;

const TRACK_OFFSET_M = 2.1;

// Station frame points toward Stresemannstraße, from the midpoint of the two boarding positions.
export const PRAGSATTEL_CENTER = { lat: 48.809472825, lon: 9.183276985 };
export const PRAGSATTEL_HEADING = Math.atan2(.738, .675);
/** Open cutting between two pairs of single-track tunnels. */
export const PRAGSATTEL_HALL: StationSpan = { startM: -94, endM: 94 };
export const PRAGSATTEL_DAYLIGHT: StationSpan = { startM: -54, endM: 54 };

const NORTHWEST = ['Maybachstraße', 'Sieglestraße'];
const SOUTHEAST = ['Löwentorbrücke', 'Löwentor'];

/** 1 toward Feuerbach and Zuffenhausen, -1 toward the city and Bad Cannstatt. */
export function pragsattelDirection(route: StationRoute): Direction | undefined {
  if (!/^U\d+$/i.test(route.line.trim())) return undefined;
  const index = route.stations.findIndex(stop => stop.name === 'Pragsattel');
  if (index < 0) return undefined;
  const previous = route.stations[index - 1]?.name ?? '';
  const next = route.stations[index + 1]?.name ?? '';
  if (NORTHWEST.includes(next) || SOUTHEAST.includes(previous)) return 1;
  if (SOUTHEAST.includes(next) || NORTHWEST.includes(previous)) return -1;

  // Truncated service legs can still identify the direction by the boarding position.
  const { lat, lon } = route.stations[index];
  if (lat === undefined || lon === undefined) return undefined;
  const x = (PRAGSATTEL_CENTER.lon - lon) * 73_367;
  const z = (lat - PRAGSATTEL_CENTER.lat) * 111_320;
  if (Math.hypot(x, z) > 12) return undefined;
  return x * Math.cos(PRAGSATTEL_HEADING) - z * Math.sin(PRAGSATTEL_HEADING) < 0 ? 1 : -1;
}

let profile: TrackSpreadProfile | undefined;

/** Track centre in the station frame, from the same spread the simulator applies to its rails. */
export function pragsattelTrackX(direction: Direction, along: number): number {
  profile ??= new TrackSpreadProfile(
    islandSpreadZones([{ name: 'Pragsattel', distanceM: 0 }], 'stadtbahn', TRACK_OFFSET_M, HAUPTBAHNHOF_STYLE));
  return profile.laneOffsetAt(along, -direction * TRACK_OFFSET_M);
}
