import type { DemoRoute } from '../../../../route';
import { HAUPTBAHNHOF_STYLE } from './hauptbahnhofLayout';

export const ROTEBUEHLPLATZ_CENTER = { lat: 48.774445845, lon: 9.172815925 };
export const ROTEBUEHLPLATZ_HEADING = Math.atan2(-0.75, -0.66);
export const ROTEBUEHLPLATZ_HALL = { startM: -64, endM: 64 };
export const ROTEBUEHLPLATZ_RAILS = { startM: -69, endM: 69 };
export const ROTEBUEHLPLATZ_TRACK_HALF_SPACING_M = 1.98;

type StationRoute = Pick<DemoRoute, 'line' | 'stations' | 'transportMode'>;
export type RotebuehlplatzTrack = 1 | 2;
const tracks = new WeakMap<StationRoute, RotebuehlplatzTrack | undefined>();

export function isRotebuehlplatzStadtbahn(name: string): boolean {
  return /^Rotebühlplatz(?:\s+(?:\((?:Stadtmitte|Das Gerber)\)|Stadtmitte|Das Gerber))?$/i.test(name);
}

export function rotebuehlplatzTrack(route: StationRoute): RotebuehlplatzTrack | undefined {
  if (!tracks.has(route)) tracks.set(route, resolveTrack(route));
  return tracks.get(route);
}

function resolveTrack(route: StationRoute): RotebuehlplatzTrack | undefined {
  if (route.transportMode === 'oldtimer' && route.line === '21') return 1;
  if (!/^U\d+$/i.test(route.line.trim())) return undefined;
  const index = route.stations.findIndex(stop => isRotebuehlplatzStadtbahn(stop.name));
  if (index < 0) return undefined;
  const previous = route.stations[index - 1]?.name ?? '';
  const next = route.stations[index + 1]?.name ?? '';
  const towardBerlinerPlatz = (name: string) => name.startsWith('Berliner Platz');
  const towardCity = (name: string) => name === 'Rathaus' || name === 'Österreichischer Platz';
  if (towardBerlinerPlatz(next) || towardCity(previous)) return 1;
  if (towardCity(next) || towardBerlinerPlatz(previous)) return 2;
  const { lat, lon } = route.stations[index];
  if (lat === undefined || lon === undefined) return undefined;
  const x = (ROTEBUEHLPLATZ_CENTER.lon - lon) * 73_367;
  const z = (lat - ROTEBUEHLPLATZ_CENTER.lat) * 111_320;
  if (Math.hypot(x, z) > 8) return undefined;
  return x * Math.cos(ROTEBUEHLPLATZ_HEADING) - z * Math.sin(ROTEBUEHLPLATZ_HEADING) < 0 ? 2 : 1;
}

export function rotebuehlplatzTrackX(track: RotebuehlplatzTrack): number {
  return track === 2 ? -ROTEBUEHLPLATZ_TRACK_HALF_SPACING_M : ROTEBUEHLPLATZ_TRACK_HALF_SPACING_M;
}

export function rotebuehlplatzLateralAt(along: number): number {
  return .0009 * Math.max(0, -along - 26) ** 2 - .0013 * Math.max(0, along - 19) ** 2;
}

export function rotebuehlplatzHallExtents(route: StationRoute, station: string, style?: string) {
  if (style === HAUPTBAHNHOF_STYLE && isRotebuehlplatzStadtbahn(station) && rotebuehlplatzTrack(route)) {
    return ROTEBUEHLPLATZ_HALL;
  }
  return undefined;
}
