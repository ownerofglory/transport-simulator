import type { DemoRoute } from '../../../../route';
import { HAUPTBAHNHOF_STYLE } from './hauptbahnhofLayout';

export type CharlottenplatzTrack = 1 | 2 | 3 | 4;
export type CharlottenplatzLevel = 'upper' | 'lower';

const stationName = 'Charlottenplatz';
const upperLines = new Set(['U5', 'U6', 'U7', 'U12', 'U15']);
const lowerLines = new Set(['U2', 'U4', 'U11', 'U14']);

export const CHARLOTTENPLATZ_DEPTH_BLEND_M = 190;
// Low bay spans 36.62–65.5 m in the export, whose upper frame starts at -5 m.
export const CHARLOTTENPLATZ_HERITAGE_STOP_M = 56;

export const CHARLOTTENPLATZ_LEVELS = {
  upper: {
    center: { lat: 48.77603104, lon: 9.18279428 },
    heading: Math.atan2(-0.54, -0.84),
    originM: -5,
    hall: { startM: -42, endM: 70.5 },
    rails: { startM: -45, endM: 75 },
    depthOffsetM: 0
  },
  lower: {
    center: { lat: 48.7767677, lon: 9.18324595 },
    heading: Math.atan2(-0.47, 0.88),
    originM: 11,
    hall: { startM: -42, endM: 42 },
    rails: { startM: -45, endM: 45 },
    depthOffsetM: 9.45
  }
} as const;

// Transform from the lower rail frame to the combined Blender export.
export const CHARLOTTENPLATZ_LOWER_YAW = 111 * Math.PI / 180;
export const CHARLOTTENPLATZ_LOWER_Z = 23.3;
export const CHARLOTTENPLATZ_TRACK_HALF_SPACING_M = 1.89;

type StationRoute = Pick<DemoRoute, 'line' | 'stations' | 'transportMode'>;
const tracks = new WeakMap<StationRoute, CharlottenplatzTrack | undefined>();

export function charlottenplatzTrack(route: StationRoute): CharlottenplatzTrack | undefined {
  if (!tracks.has(route)) tracks.set(route, resolveTrack(route));
  return tracks.get(route);
}

function resolveTrack(route: StationRoute): CharlottenplatzTrack | undefined {
  if (route.transportMode === 'oldtimer') {
    if (route.line === '21') return 2;
    if (route.line === '23') return route.stations[0]?.name === 'Straßenbahnmuseum' ? 3 : 4;
  }
  const index = route.stations.findIndex(stop => stop.name === stationName);
  if (index < 0) return undefined;
  const previous = route.stations[index - 1]?.name;
  const next = route.stations[index + 1]?.name;
  const line = route.line.trim().toUpperCase();
  if (upperLines.has(line)) {
    if (next === 'Olgaeck' || previous === 'Schlossplatz') return 3;
    if (next === 'Schlossplatz' || previous === 'Olgaeck') return 4;
  } else if (lowerLines.has(line)) {
    if (next === 'Staatsgalerie' || previous === 'Rathaus') return 1;
    if (next === 'Rathaus' || previous === 'Staatsgalerie') return 2;
  }
  // The GTFS platform coordinates also distinguish single-stop journey legs.
  const { lat, lon } = route.stations[index];
  if (lat === undefined || lon === undefined) return undefined;
  const lower = lowerLines.has(line);
  if (!lower && !upperLines.has(line)) return undefined;
  const { center, heading } = CHARLOTTENPLATZ_LEVELS[lower ? 'lower' : 'upper'];
  const x = (center.lon - lon) * 73_367;
  const z = (lat - center.lat) * 111_320;
  if (Math.hypot(x, z) > 8) return undefined;
  const forward = x * Math.cos(heading) - z * Math.sin(heading) < 0;
  return lower ? (forward ? 1 : 2) : (forward ? 3 : 4);
}

export function charlottenplatzLevel(track: CharlottenplatzTrack): CharlottenplatzLevel {
  return track <= 2 ? 'lower' : 'upper';
}

export function charlottenplatzDirection(track: CharlottenplatzTrack): 1 | -1 {
  return track === 1 || track === 3 ? 1 : -1;
}

export function charlottenplatzTrackX(track: CharlottenplatzTrack): number {
  return -charlottenplatzDirection(track) * CHARLOTTENPLATZ_TRACK_HALF_SPACING_M;
}

export function charlottenplatzUpperLateralAt(along: number): number {
  const y = along + CHARLOTTENPLATZ_LEVELS.upper.originM;
  return .002 * Math.max(0, -y - 29) ** 2 - .0038 * Math.max(0, y - 30) ** 2;
}

export function charlottenplatzHallExtents(route: StationRoute, station: string, style?: string) {
  if (station !== stationName || style !== HAUPTBAHNHOF_STYLE) return undefined;
  const track = charlottenplatzTrack(route);
  if (!track) return undefined;
  const { hall } = CHARLOTTENPLATZ_LEVELS[charlottenplatzLevel(track)];
  return charlottenplatzDirection(track) === 1 ? hall : { startM: -hall.endM, endM: -hall.startM };
}
