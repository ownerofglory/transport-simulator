import type { DemoRoute } from '../../../../route';
import { TrackSpreadProfile } from '../../../trackSpread';
import { islandSpreadZones } from '../../trackLayout';
import layouts from './configs/surface-stations.json';
import type { Direction, StationSpan } from './cuttingStations';
import { HAUPTBAHNHOF_STYLE } from './hauptbahnhofLayout';

type StationRoute = Pick<DemoRoute, 'line' | 'stations'>;
type Layout = {
  asset: string;
  center: { lat: number; lon: number };
  /** The station frame points north along the line, from the midpoint of the two boarding positions. */
  headingRad: number;
  lines: string[];
  south: string[];
  north: string[];
  hall: StationSpan;
  /** Bend of the surveyed tracks, left of the station frame. */
  lateral: { startM: number; stepM: number; leftM: number[] };
  /** Distance from the centre to each boarding position where the platforms are staggered. */
  stopM?: number;
  tunnelEndM?: number;
  ramp?: { asset: string; hall: StationSpan; mouthM: number };
};
export type SurfaceStation = keyof typeof layouts;

const TRACK_OFFSET_M = 2.1;

export const SURFACE_STATIONS: Record<SurfaceStation, Layout> = layouts;
export const surfaceStationNames = Object.keys(layouts) as SurfaceStation[];

export function isSurfaceStation(name: string): name is SurfaceStation {
  return Object.hasOwn(layouts, name);
}

/** 1 northbound, -1 southbound. */
export function surfaceStationDirection(route: StationRoute, name: SurfaceStation): Direction | undefined {
  const { lines, south, north, center, headingRad, stopM } = SURFACE_STATIONS[name];
  if (!lines.includes(route.line.trim())) return undefined;
  const index = route.stations.findIndex(stop => stop.name === name);
  if (index < 0) return undefined;
  const previous = route.stations[index - 1]?.name ?? '';
  const next = route.stations[index + 1]?.name ?? '';
  if (north.includes(next) || south.includes(previous)) return 1;
  if (south.includes(next) || north.includes(previous)) return -1;

  // Truncated service legs can still identify the direction by the boarding position.
  const { lat, lon } = route.stations[index];
  if (lat === undefined || lon === undefined) return undefined;
  const x = (center.lon - lon) * 73_367;
  const z = (lat - center.lat) * 111_320;
  if (Math.hypot(x, z) > (stopM ?? 0) + 10) return undefined;
  const left = x * Math.cos(headingRad) - z * Math.sin(headingRad);
  const along = x * Math.sin(headingRad) + z * Math.cos(headingRad);
  return (stopM ? along : left) < 0 ? 1 : -1;
}

/** Route distance of the model centre. Trains stop short of it where the platforms are staggered. */
export function surfaceStationCenterM(name: SurfaceStation, stopDistanceM: number): number {
  return stopDistanceM + (SURFACE_STATIONS[name].stopM ?? 0);
}

const spreads = new Map<SurfaceStation, TrackSpreadProfile>();

/** Track centre in the station frame, from the same spread the simulator applies to its rails. */
export function surfaceStationTrackX(name: SurfaceStation, direction: Direction, along: number): number {
  let spread = spreads.get(name);
  if (!spread) {
    spread = new TrackSpreadProfile(islandSpreadZones([{ name, distanceM: 0 }], 'stadtbahn', TRACK_OFFSET_M, HAUPTBAHNHOF_STYLE));
    spreads.set(name, spread);
  }
  return spread.laneOffsetAt(along, -direction * TRACK_OFFSET_M);
}

export function surfaceStationLateralAt(name: SurfaceStation, along: number): number {
  const { startM, stepM, leftM } = SURFACE_STATIONS[name].lateral;
  const position = Math.min(Math.max((along - startM) / stepM, 0), leftM.length - 1);
  const index = Math.min(Math.floor(position), leftM.length - 2);
  return leftM[index] + (leftM[index + 1] - leftM[index]) * (position - index);
}

export function orientSpan(span: StationSpan, direction: number): StationSpan {
  const ends = [span.startM * direction, span.endM * direction];
  return { startM: Math.min(...ends), endM: Math.max(...ends) };
}

/** The U15 street section between Olgaeck and Stelle already strings its own wires. */
export function hasModelledOverhead(route: StationRoute, name: SurfaceStation): boolean {
  return !(name === 'Olgaeck' && route.line === 'U15');
}

/** Route distances whose masts and wires come from a station model. */
export function surfaceStationOverheadSpans(route: StationRoute, style?: string): StationSpan[] {
  if (style !== HAUPTBAHNHOF_STYLE) return [];
  return route.stations.flatMap(({ name, distanceM }) => {
    const direction = isSurfaceStation(name) && surfaceStationDirection(route, name);
    if (!direction || !isSurfaceStation(name)) return [];
    const { hall, ramp } = SURFACE_STATIONS[name];
    const centerM = surfaceStationCenterM(name, distanceM);
    return [...(hasModelledOverhead(route, name) ? [hall] : []), ...(ramp ? [ramp.hall] : [])].map(span => {
      const { startM, endM } = orientSpan(span, direction);
      return { startM: centerM + startM, endM: centerM + endM };
    });
  });
}
