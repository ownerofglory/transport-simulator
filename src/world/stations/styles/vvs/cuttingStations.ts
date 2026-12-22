import { MathUtils } from 'three';
import type { DemoRoute } from '../../../../route';
import type { TrackSpreadZone } from '../../../trackSpread';

type StationRoute = Pick<DemoRoute, 'line' | 'stations'>;
export type Direction = 1 | -1;
export type StaatsgalerieTrack = 1 | 2 | 3;
export type StationSpan = { startM: number; endM: number };

export const WEINSTEIGE_CENTER = { lat: 48.75495645, lon: 9.17472083 };
export const WEINSTEIGE_HEADING = Math.atan2(.332, -.943);
export const WEINSTEIGE_HALL = { startM: -124, endM: 101 };
export const WEINSTEIGE_DAYLIGHT = { startM: -108, endM: 38 };
export const FENSTER_OFFSET_M = -350;
export const FENSTER_CENTER = { lat: 48.7568749, lon: 9.178168 };
export const FENSTER_HEADING = Math.atan2(.926, -.377);
export const FENSTER_HALL = { startM: -93, endM: 92 };
export const FENSTER_DAYLIGHT = { startM: -64, endM: 72 };

export const STAATSGALERIE_CENTER = { lat: 48.783001, lon: 9.187270 };
export const STAATSGALERIE_HEADING = Math.atan2(-.60, .80);
export const STAATSGALERIE_HALL = { startM: -91, endM: 91 };
export const STAATSGALERIE_DAYLIGHT = { startM: -44, endM: 44 };
const TRACK_CENTERS = [5.62, 1.34, -7.66] as const;
const SPLIT_START_M = 49;
const SPLIT_TAPER_M = 39;

export function insideSpan(along: number, span: StationSpan): boolean {
  return along >= span.startM && along <= span.endM;
}

export function weinsteigeDirection(route: StationRoute): Direction | undefined {
  if (!/^U(?:5|6|8|12)$/i.test(route.line)) return undefined;
  const i = route.stations.findIndex(stop => stop.name === 'Weinsteige');
  if (i < 0) return undefined;
  const previous = route.stations[i - 1]?.name;
  const next = route.stations[i + 1]?.name;
  if (next === 'Degerloch' || previous === 'Bopser' || previous === 'Waldau') return 1;
  if (previous === 'Degerloch' || next === 'Bopser' || next === 'Waldau') return -1;
  const { lat, lon } = route.stations[i];
  if (lat === undefined || lon === undefined ||
    Math.hypot((lat - WEINSTEIGE_CENTER.lat) * 111_320, (lon - WEINSTEIGE_CENTER.lon) * 73_367) > 10) return undefined;
  return lon < WEINSTEIGE_CENTER.lon ? 1 : -1;
}

export type StaatsgalerieService = {
  direction: Direction;
  track: StaatsgalerieTrack;
  opposite: StaatsgalerieTrack;
};

export function staatsgalerieService(route: StationRoute): StaatsgalerieService | undefined {
  if (!/^U(?:1|2|4|9|11|14)$/i.test(route.line)) return undefined;
  const i = route.stations.findIndex(stop => stop.name === 'Staatsgalerie');
  if (i < 0) return undefined;
  const previous = route.stations[i - 1]?.name;
  const next = route.stations[i + 1]?.name;
  if (previous === 'Neckartor') return { direction: -1, track: 1, opposite: next === 'Charlottenplatz' ? 2 : 3 };
  if (next === 'Neckartor') return { direction: 1, track: previous === 'Charlottenplatz' ? 2 : 3, opposite: 1 };

  const { lat, lon } = route.stations[i];
  if (lat === undefined || lon === undefined) return undefined;
  const stops = [
    { lat: 48.78303353, lon: 9.18718098 },
    { lat: 48.78301546, lon: 9.18723534 },
    { lat: 48.78295229, lon: 9.18737118 }
  ];
  const distances = stops.map(stop => Math.hypot((lat - stop.lat) * 111_320, (lon - stop.lon) * 73_367));
  const nearest = Math.min(...distances);
  if (nearest > 12) return undefined;
  const track = (distances.indexOf(nearest) + 1) as StaatsgalerieTrack;
  return track === 1
    ? { direction: -1, track, opposite: /^U(?:2|4|14)$/i.test(route.line) ? 2 : 3 }
    : { direction: 1, track, opposite: 1 };
}

export function staatsgalerieTrackX(track: StaatsgalerieTrack, along: number): number {
  const branch = along < 0 ? [11.3, 1.65, -7.3] : [.65, -1.5, 1.4];
  const t = MathUtils.clamp((Math.abs(along) - (along < 0 ? 52 : 54)) / (along < 0 ? 56 : 54), 0, 1);
  return TRACK_CENTERS[track - 1] + branch[track - 1] * t * t;
}

export function staatsgalerieTrackSpread(route: StationRoute, style?: string): TrackSpreadZone[] {
  if (style !== 'vvs-stadtbahn') return [];
  const service = staatsgalerieService(route);
  const station = route.stations.find(stop => stop.name === 'Staatsgalerie');
  if (!service || !station) return [];
  const spacing = Math.abs(TRACK_CENTERS[service.track - 1] - TRACK_CENTERS[service.opposite - 1]);
  return [{ centerM: station.distanceM, halfLengthM: SPLIT_START_M, taperM: SPLIT_TAPER_M, spreadM: (spacing - 4.2) / 2 }];
}
