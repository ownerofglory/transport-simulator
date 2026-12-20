import type { DemoRoute } from '../../../../route';

export type HauptbahnhofTrack = 1 | 2 | 3 | 4;
export type HauptbahnhofRoute = Pick<DemoRoute, 'line' | 'stations' | 'transportMode'>;

export const HAUPTBAHNHOF_STYLE = 'vvs-stadtbahn';
export const HAUPTBAHNHOF_HALF_LENGTH_M = 56;
export const HAUPTBAHNHOF_RAIL_TOP_M = 0.187;

// The four stop positions in the bundled VVS feed, ordered by Gleis. The model
// axes and cross-section use the same order, from the Gleis 1 wall to Gleis 4.
const stops = [
  { lat: 48.78324094, lon: 9.18120805, x: -9.08 },
  { lat: 48.78321401, lon: 9.18118074, x: -5.51 },
  { lat: 48.78311526, lon: 9.18107152, x: 5.51 },
  { lat: 48.78307936, lon: 9.18103057, x: 9.08 }
] as const;

export const HAUPTBAHNHOF_CENTER = { lat: 48.78316, lon: 9.18112 };
// Toward the Kriegsbergstraße end. The alignment between the two track pairs
// comes from the common heading of the GTFS shapes over the platform length.
export const HAUPTBAHNHOF_HEADING = Math.atan2(0.835, 0.550);

export function isHauptbahnhofStadtbahn(name: string): boolean {
  return /^Haupt(?:bahnhof|bf)\s*\([^)]*Klett[^)]*\)(?:\s+Gleis\s+[1-4])?$/i.test(name.trim());
}

export function hauptbahnhofTrackX(track: HauptbahnhofTrack): number {
  return stops[track - 1].x;
}

export function hauptbahnhofOppositeTrack(track: HauptbahnhofTrack): HauptbahnhofTrack {
  return track === 1 ? 2 : track === 2 ? 1 : track === 3 ? 4 : 3;
}

const routeTracks = new WeakMap<HauptbahnhofRoute, HauptbahnhofTrack | undefined>();

export function hauptbahnhofTrack(route: HauptbahnhofRoute): HauptbahnhofTrack | undefined {
  if (!routeTracks.has(route)) routeTracks.set(route, resolveTrack(route));
  return routeTracks.get(route);
}

function resolveTrack(route: HauptbahnhofRoute): HauptbahnhofTrack | undefined {
  if (route.transportMode === 'oldtimer') {
    if (route.line === '21') return 2;
    if (route.line === '23') return route.stations[0]?.name === 'Straßenbahnmuseum' ? 4 : 3;
  }
  if (!/^U\d+$/i.test(route.line)) return undefined;
  const index = route.stations.findIndex(station => isHauptbahnhofStadtbahn(station.name));
  if (index < 0) return undefined;
  const station = route.stations[index];
  if (station.lat !== undefined && station.lon !== undefined) {
    const lat = station.lat;
    const lon = station.lon;
    const distances = stops.map(stop => Math.hypot((stop.lat - lat) * 111_320, (stop.lon - lon) * 73_367));
    const closest = Math.min(...distances);
    if (closest < 15) return (distances.indexOf(closest) + 1) as HauptbahnhofTrack;
  }
  // Some route legs omit stop coordinates. The adjacent stops still identify
  // which branch the train arrives from or departs toward.
  const next = route.stations[index + 1]?.name;
  const previous = route.stations[index - 1]?.name;
  if (next === 'Börsenplatz' || previous === 'Staatsgalerie') return 1;
  if (next === 'Staatsgalerie' || previous === 'Börsenplatz') return 2;
  if (next === 'Stadtbibliothek' || next === 'Budapester Platz' || previous === 'Schlossplatz') return 3;
  if (next === 'Schlossplatz' || previous === 'Stadtbibliothek' || previous === 'Budapester Platz') return 4;
  return undefined;
}
