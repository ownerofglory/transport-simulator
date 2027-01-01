import type { DemoRoute } from '../../../../route';
import { TrackSpreadProfile } from '../../../trackSpread';
import { serviceAt } from '../../stationService';
import { islandSpreadZones } from '../../trackLayout';
import layouts from './configs/surface-stations.json';
import type { Direction, StationSpan } from './cuttingStations';
import { HAUPTBAHNHOF_STYLE } from './hauptbahnhofLayout';

type StationRoute = Pick<DemoRoute, 'line' | 'stations' | 'sceneryStations'>;
type Layout = {
  asset: string;
  /** Stop name in the feed, where one stop has several models. */
  stop?: string;
  center: { lat: number; lon: number };
  /** The station frame points north along the line, from the midpoint of the two boarding positions. */
  headingRad: number;
  lines: string[];
  south: string[];
  north: string[];
  hall: StationSpan;
  /** Bend of the surveyed tracks, left of the station frame. */
  lateral: { startM: number; stepM: number; leftM: number[] };
  /** Distance from the centre to each boarding position where the platforms are staggered. Negative where trains pass the centre first. */
  stopM?: number;
  tunnelEndM?: number;
  /** Part open to the sky. The model brings the streets around it, and tunnels continue where the hall reaches further. */
  cutting?: StationSpan;
  /** Scene areas [x0, x1, y0, y1] of plain houses that Explore replaces with mapped scenery models. */
  mappedBuildings?: number[][];
  /** Scene outlines [x, y] of houses to hide, because a designed street stands there or the bend tears them open. */
  designedHouses?: number[][][];
  /** Tunnel share of the light in the open part, where a roof covers most of it. */
  daylightShade?: number;
  /** Some lines end here and draw no rails behind the stop. */
  terminus?: boolean;
  ramp?: { asset: string; hall: StationSpan; mouthM: number };
  /** Live shows one model per stop. These are this pair's track centres, left of the other pair's centre line. */
  liveHost?: { station: string; startM: number; stepM: number; northM: number[]; southM: number[] };
};
export type SurfaceStation = keyof typeof layouts;

const TRACK_OFFSET_M = 2.1;

export const SURFACE_STATIONS: Record<SurfaceStation, Layout> = layouts;
export const surfaceStationNames = Object.keys(layouts) as SurfaceStation[];

export function surfaceStopName(name: SurfaceStation): string {
  return SURFACE_STATIONS[name].stop ?? name;
}

/** The model this route uses at a stop. */
export function surfaceStationAt(route: StationRoute, stopName: string): SurfaceStation | undefined {
  const line = route.line.trim();
  const names = surfaceStationNames.filter(name => surfaceStopName(name) === stopName && SURFACE_STATIONS[name].lines.includes(line));
  if (names.length < 2) return names[0];
  // The U9 stops at a different platform pair of Wasenstraße in each direction.
  const stop = route.stations.find(({ name }) => name === stopName);
  if (stop?.lat === undefined || stop.lon === undefined) return names[0];
  const { lat, lon } = stop;
  const distanceM = (name: SurfaceStation) => {
    const { center } = SURFACE_STATIONS[name];
    return Math.hypot((center.lon - lon) * 73_367, (center.lat - lat) * 111_320);
  };
  return names.reduce((nearest, name) => distanceM(name) < distanceM(nearest) ? name : nearest);
}

/** 1 northbound, -1 southbound. */
export function surfaceStationDirection(route: StationRoute, name: SurfaceStation): Direction | undefined {
  const { lines, south, north, center, headingRad, stopM } = SURFACE_STATIONS[name];
  if (!lines.includes(route.line.trim()) || surfaceStationAt(route, surfaceStopName(name)) !== name) return undefined;
  const index = route.stations.findIndex(stop => stop.name === surfaceStopName(name));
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
  if (Math.hypot(x, z) > Math.abs(stopM ?? 0) + 20) return undefined;
  const left = x * Math.cos(headingRad) - z * Math.sin(headingRad);
  const along = x * Math.sin(headingRad) + z * Math.cos(headingRad);
  return (stopM ? along * Math.sign(stopM) : left) < 0 ? 1 : -1;
}

/** Route distance of the model centre. Trains stop before or behind it where the platforms are staggered. */
export function surfaceStationCenterM(name: SurfaceStation, stopDistanceM: number): number {
  return stopDistanceM + (SURFACE_STATIONS[name].stopM ?? 0);
}

const spreads = new Map<SurfaceStation, TrackSpreadProfile>();

/** Track centre in the station frame, from the same spread the simulator applies to its rails. */
export function surfaceStationTrackX(name: SurfaceStation, direction: Direction, along: number): number {
  let spread = spreads.get(name);
  if (!spread) {
    spread = new TrackSpreadProfile(islandSpreadZones(
      [{ name: surfaceStopName(name), distanceM: 0 }], 'stadtbahn', TRACK_OFFSET_M, HAUPTBAHNHOF_STYLE, SURFACE_STATIONS[name].lines[0]));
    spreads.set(name, spread);
  }
  return spread.laneOffsetAt(along, -direction * TRACK_OFFSET_M);
}

export function surfaceStationLateralAt(name: SurfaceStation, along: number): number {
  const { startM, stepM, leftM } = SURFACE_STATIONS[name].lateral;
  return sampled(leftM, (along - startM) / stepM);
}

/** Track centre in the Live model that shows this station, which may belong to the other track pair of the stop. */
export function liveTrackX(route: StationRoute, model: SurfaceStation, along: number): number | undefined {
  const own = surfaceStationDirection(route, model);
  if (own) return surfaceStationTrackX(model, own, along);
  for (const name of surfaceStationNames) {
    const { liveHost } = SURFACE_STATIONS[name];
    const direction = liveHost?.station === model ? surfaceStationDirection(route, name) : undefined;
    if (liveHost && direction) {
      return sampled(direction === 1 ? liveHost.northM : liveHost.southM, (along - liveHost.startM) / liveHost.stepM);
    }
  }
  return undefined;
}

function sampled(values: number[], at: number): number {
  const position = Math.min(Math.max(at, 0), values.length - 1);
  const index = Math.min(Math.floor(position), values.length - 2);
  return values[index] + (values[index + 1] - values[index]) * (position - index);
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
  return (route.sceneryStations ?? route.stations).flatMap(station => {
    const service = serviceAt(route, station);
    const name = surfaceStationAt(service, station.name);
    const direction = name && surfaceStationDirection(service, name);
    if (!name || !direction) return [];
    const { hall, ramp } = SURFACE_STATIONS[name];
    const centerM = surfaceStationCenterM(name, station.distanceM);
    return [...(hasModelledOverhead(service, name) ? [hall] : []), ...(ramp ? [ramp.hall] : [])].map(span => {
      const { startM, endM } = orientSpan(span, direction);
      return { startM: centerM + startM, endM: centerM + endM };
    });
  });
}

/** Track axes of modelled termini. They reach further than a route that ends at mid-platform, and beside it where another pair has its own platforms. */
export function terminusAxes(route: StationRoute, style?: string): { lat: number; lon: number }[][] {
  if (style !== HAUPTBAHNHOF_STYLE) return [];
  const names = route.stations.flatMap(({ name: stopName }) => surfaceStationAt(route, stopName)
    ? surfaceStationNames.filter(name => (SURFACE_STATIONS[name].stop ?? name) === stopName && SURFACE_STATIONS[name].terminus) : []);
  return names.flatMap(name => {
    const { center, hall, headingRad } = SURFACE_STATIONS[name];
    // Three parallel lines also cover the outer platforms.
    return [-6, 0, 6].map(offset => {
      const points = [];
      for (let along = hall.startM; along <= hall.endM; along += 8) {
        const left = surfaceStationLateralAt(name, along) + offset;
        const west = Math.sin(headingRad) * along + Math.cos(headingRad) * left;
        const north = Math.cos(headingRad) * along - Math.sin(headingRad) * left;
        points.push({ lat: center.lat + north / 111_320, lon: center.lon - west / 73_367 });
      }
      return points;
    });
  });
}
