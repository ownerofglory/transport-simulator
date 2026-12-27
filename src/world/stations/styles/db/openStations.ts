import type { DemoRoute } from '../../../../route';
import { TrackSpreadProfile, type TrackSpreadZone } from '../../../trackSpread';
import { islandTaperM } from '../../trackLayout';
import layouts from './configs/db-open-stations.json';
import { SBAHN_TRACK_OFFSET_M, STAMMSTRECKE_STYLE } from './stammstreckeStations';

type StationRoute = Pick<DemoRoute, 'line' | 'stations'>;
type Span = { startM: number; endM: number };
/** 1 toward Stuttgart Hauptbahnhof, -1 away from it. */
export type OpenStationDirection = 1 | -1;
type Layout = {
  asset: string;
  /** Stop name in the feed, where one stop has two models. */
  stop?: string;
  center: { lat: number; lon: number };
  /** The station frame points toward Stuttgart Hauptbahnhof, from the middle between both S-Bahn tracks. */
  headingRad: number;
  lines: string[];
  south: string[];
  north: string[];
  hall: Span;
  /**
   * Distance of each S-Bahn track from the centre line. Main-line tracks run between or beside them.
   * Zero where trains in both directions share one platform track.
   */
  trackOffsetM: number;
  /** Bend of the surveyed tracks, left of the station frame. */
  lateral: { startM: number; stepM: number; leftM: number[] };
  /** Where the feed places both boarding positions well beside the surveyed tracks. */
  feedLeftM?: number;
  /** How far toward Hauptbahnhof trains away from it really board, where the feed stops them partly beside the platform. */
  awayBoardingM?: number;
  island?: boolean;
  /** Some routes start or end here. The model carries on the tracks south of the platform stop. */
  terminus?: boolean;
};
export type OpenStation = keyof typeof layouts;

export const OPEN_STATIONS: Record<OpenStation, Layout> = layouts;
export const openStationNames = Object.keys(layouts) as OpenStation[];

export function openStopName(name: OpenStation): string {
  return OPEN_STATIONS[name].stop ?? name;
}

/**
 * The model this route uses at a stop. The S6 has its own viaduct platforms at Zuffenhausen,
 * the S3 its own platforms at Waiblingen, and the S4 its own at Backnang.
 */
export function openStationAt(route: StationRoute, stopName: string): OpenStation | undefined {
  const line = route.line.trim();
  return openStationNames.find(name => openStopName(name) === stopName && OPEN_STATIONS[name].lines.includes(line));
}

export function openStationDirection(route: StationRoute, name: OpenStation): OpenStationDirection | undefined {
  const stopName = openStopName(name);
  if (openStationAt(route, stopName) !== name) return undefined;
  const index = route.stations.findIndex(stop => stop.name === stopName);
  if (index < 0) return undefined;
  const { south, north } = OPEN_STATIONS[name];
  const previous = route.stations[index - 1]?.name ?? '';
  const next = route.stations[index + 1]?.name ?? '';
  if (north.includes(next) || south.includes(previous)) return 1;
  if (south.includes(next) || north.includes(previous)) return -1;

  // Truncated service legs can still identify the direction by the boarding position.
  const position = stopPosition(route.stations[index], name);
  if (!position || Math.hypot(position.left, position.along) > 80) return undefined;
  return position.left < lateralAt(name, position.along) + (OPEN_STATIONS[name].feedLeftM ?? 0) ? 1 : -1;
}

export function openStationEndsRoute({ stations }: StationRoute, name: OpenStation): boolean {
  const stopName = openStopName(name);
  return stations[0]?.name === stopName || stations[stations.length - 1]?.name === stopName;
}

/** Route distance of the model centre. Boarding positions can lie well before or behind it. */
export function openStationCenterM(route: StationRoute, name: OpenStation, direction: OpenStationDirection): number {
  const stop = route.stations.find(station => station.name === openStopName(name))!;
  const boardingM = direction === -1 ? OPEN_STATIONS[name].awayBoardingM ?? 0 : 0;
  return stop.distanceM - direction * ((stopPosition(stop, name)?.along ?? 0) + boardingM);
}

function stopPosition({ lat, lon }: StationRoute['stations'][number], name: OpenStation) {
  if (lat === undefined || lon === undefined) return undefined;
  const { center, headingRad } = OPEN_STATIONS[name];
  const west = (center.lon - lon) * 73_367;
  const north = (lat - center.lat) * 111_320;
  return {
    left: west * Math.cos(headingRad) - north * Math.sin(headingRad),
    along: west * Math.sin(headingRad) + north * Math.cos(headingRad)
  };
}

function spreadZone(name: OpenStation, centerM: number): TrackSpreadZone {
  const { hall, trackOffsetM } = OPEN_STATIONS[name];
  // Main-line tracks lie between some pairs, so the tracks stay apart over the whole model.
  return {
    centerM, halfLengthM: Math.max(-hall.startM, hall.endM), taperM: islandTaperM('s-bahn'),
    spreadM: trackOffsetM - SBAHN_TRACK_OFFSET_M
  };
}

const spreads = new Map<OpenStation, TrackSpreadProfile>();

/** Track centre in the station frame, from the same spread the simulator applies to its rails. */
export function openStationTrackX(name: OpenStation, direction: OpenStationDirection, along: number): number {
  let spread = spreads.get(name);
  if (!spread) {
    spread = new TrackSpreadProfile([spreadZone(name, 0)]);
    spreads.set(name, spread);
  }
  return spread.laneOffsetAt(along, -direction * SBAHN_TRACK_OFFSET_M);
}

function lateralAt(name: OpenStation, along: number): number {
  const { startM, stepM, leftM } = OPEN_STATIONS[name].lateral;
  const position = Math.min(Math.max((along - startM) / stepM, 0), leftM.length - 1);
  const index = Math.min(Math.floor(position), leftM.length - 2);
  return leftM[index] + (leftM[index + 1] - leftM[index]) * (position - index);
}
export { lateralAt as openStationLateralAt };

export function orientOpenSpan({ startM, endM }: Span, direction: OpenStationDirection): Span {
  return direction === 1 ? { startM, endM } : { startM: -endM, endM: -startM };
}

function served(route: StationRoute, style?: string) {
  if (style !== STAMMSTRECKE_STYLE) return [];
  return route.stations.flatMap(({ name: stopName }) => {
    const name = openStationAt(route, stopName);
    const direction = name && openStationDirection(route, name);
    return name && direction ? [{ name, direction, centerM: openStationCenterM(route, name, direction) }] : [];
  });
}

/** Where the running tracks part around island platforms and main-line tracks, or merge at single-track stops. */
export function openStationTrackSpread(route: StationRoute, style?: string): TrackSpreadZone[] {
  return served(route, style).map(({ name, centerM }) => spreadZone(name, centerM)).filter(zone => zone.spreadM !== 0);
}

/** Route distances whose masts and wires come from a station model. */
export function openStationOverheadSpans(route: StationRoute, style?: string): Span[] {
  return served(route, style).map(({ name, direction, centerM }) => {
    const { startM, endM } = orientOpenSpan(OPEN_STATIONS[name].hall, direction);
    return { startM: centerM + startM, endM: centerM + endM };
  });
}
