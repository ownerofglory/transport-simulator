import type { DemoRoute } from '../../../../route';
import { HAUPTBAHNHOF_STYLE, isHauptbahnhofStadtbahn } from './hauptbahnhofLayout';

export const SCHLOSSPLATZ_CENTER = { lat: 48.77897752, lon: 9.179002025 };
export const SCHLOSSPLATZ_HEADING = Math.atan2(0.20, -0.98);
export const SCHLOSSPLATZ_RAIL_TOP_M = 0.177;
// Coordinates run toward Charlottenplatz. The 80 m high deck is centered
// at the stop and the lower platform extends from its south end.
export const SCHLOSSPLATZ_HALL = { startM: -42, endM: 82 };
export const SCHLOSSPLATZ_RAILS = { startM: -45, endM: 83 };
export const SCHLOSSPLATZ_CURVE = 0.00245;
export const SCHLOSSPLATZ_TRACK_X = { 1: -2.1, 2: 2.1 };
export const SCHLOSSPLATZ_HERITAGE_STOP_M = 60;

type StationRoute = Pick<DemoRoute, 'line' | 'stations' | 'transportMode'>;
const tracks = new WeakMap<StationRoute, 1 | 2 | undefined>();

export function schlossplatzTrack(route: StationRoute): 1 | 2 | undefined {
  if (!tracks.has(route)) tracks.set(route, resolveTrack(route));
  return tracks.get(route);
}

function resolveTrack(route: StationRoute): 1 | 2 | undefined {
  if (route.transportMode === 'oldtimer' && route.line === '23') {
    return route.stations[0]?.name === 'Straßenbahnmuseum' ? 1 : 2;
  }
  if (!/^U\d+$/i.test(route.line)) return undefined;
  const index = route.stations.findIndex(stop => stop.name === 'Schlossplatz');
  if (index < 0) return undefined;
  const previous = route.stations[index - 1]?.name ?? '';
  const next = route.stations[index + 1]?.name ?? '';
  if (next === 'Charlottenplatz' || isHauptbahnhofStadtbahn(previous)) return 1;
  if (isHauptbahnhofStadtbahn(next) || previous === 'Charlottenplatz') return 2;
  const { lat, lon } = route.stations[index];
  if (lat !== undefined && lon !== undefined &&
      Math.hypot((lat - SCHLOSSPLATZ_CENTER.lat) * 111_320, (lon - SCHLOSSPLATZ_CENTER.lon) * 73_367) < 12) {
    return lon < SCHLOSSPLATZ_CENTER.lon ? 1 : 2;
  }
  return undefined;
}

export function schlossplatzHallExtents(route: StationRoute, station: string, style?: string) {
  if (station !== 'Schlossplatz' || style !== HAUPTBAHNHOF_STYLE) return undefined;
  const track = schlossplatzTrack(route);
  if (!track) return undefined;
  return track === 1 ? SCHLOSSPLATZ_HALL : { startM: -SCHLOSSPLATZ_HALL.endM, endM: -SCHLOSSPLATZ_HALL.startM };
}
