import type { DemoRoute } from '../../../../route';
import type { TrackSpreadZone } from '../../../trackSpread';
import { HAUPTBAHNHOF_STYLE, isHauptbahnhofStadtbahn } from './hauptbahnhofLayout';
import { isRotebuehlplatzStadtbahn } from './rotebuehlplatzLayout';

type CityTunnelRoute = Pick<DemoRoute, 'line' | 'stations' | 'transportMode'>;
type Track = 1 | 2 | 3;
type Direction = 1 | -1;
type Service = { direction: Direction; track: Track; opposite: Track };

// Physical boarding locations from the bundled VVS stops, including short service legs.
const boardingLocations = {
  Börsenplatz: [[48.78015512, 9.17635292], [48.78012810, 9.17638004]],
  Rathaus: [[48.77371102, 9.17993559], [48.77368396, 9.17998991], [48.77359380, 9.18013924]],
  'Österreichischer Platz': [[48.77039004, 9.17593769], [48.77029997, 9.17603261]],
  Marienplatz: [[48.76427790, 9.16813569], [48.76424191, 9.16814918]],
  Neckartor: [[48.78613098, 9.19017276], [48.78610394, 9.19021348]],
  Stadtbibliothek: [[48.79068670, 9.18115329], [48.79068661, 9.18120773]]
} as const;

function boardingDirection(route: CityTunnelRoute, index: number, name: CityTunnelStation, northbound: Track): Direction | undefined {
  const { lat, lon } = route.stations[index];
  if (lat === undefined || lon === undefined) return undefined;
  const [south, north] = [1, northbound].map(track => {
    const [y, x] = boardingLocations[name][track - 1];
    return Math.hypot((lat - y) * 111_320, (lon - x) * 73_367);
  });
  return Math.min(south, north) < 8 ? (south <= north ? -1 : 1) : undefined;
}

export const CITY_TUNNEL_STATIONS = {
  Börsenplatz: {
    asset: 'boersenplatz', center: { lat: 48.7801416, lon: 9.1763665 }, heading: Math.atan2(-.59, .807),
    hall: { startM: -72, endM: 72 }
  },
  Rathaus: {
    asset: 'rathaus', center: { lat: 48.773690, lon: 9.180010 }, heading: Math.atan2(-.57, .82),
    hall: { startM: -96, endM: 96 }
  },
  'Österreichischer Platz': {
    asset: 'oesterreichischer-platz', center: { lat: 48.770345005, lon: 9.17598515 }, heading: Math.atan2(-.72, .694),
    hall: { startM: -65, endM: 65 }
  },
  Marienplatz: {
    asset: 'marienplatz', center: { lat: 48.764259905, lon: 9.168142435 }, heading: Math.atan2(-.96, .28),
    hall: { startM: -65, endM: 65 }
  },
  Neckartor: {
    asset: 'neckartor', center: { lat: 48.78611746, lon: 9.19019312 }, heading: Math.atan2(-.75, .662),
    hall: { startM: -57, endM: 91 }
  },
  Stadtbibliothek: {
    asset: 'stadtbibliothek', center: { lat: 48.79068666, lon: 9.18118051 }, heading: Math.atan2(-.06, .998),
    hall: { startM: -72, endM: 72 }
  }
} as const;

export type CityTunnelStation = keyof typeof CITY_TUNNEL_STATIONS;

export function isCityTunnelStation(name: string): name is CityTunnelStation {
  return Object.hasOwn(CITY_TUNNEL_STATIONS, name);
}

export const cityTunnelStationNames = Object.keys(CITY_TUNNEL_STATIONS).filter(isCityTunnelStation);

export function cityTunnelHallSpan(name: CityTunnelStation, direction: Direction) {
  const { startM, endM } = CITY_TUNNEL_STATIONS[name].hall;
  return direction === 1 ? { startM, endM } : { startM: -endM, endM: -startM };
}

export function cityTunnelTrackX(name: CityTunnelStation, track: Track, along: number): number {
  if (name !== 'Rathaus') {
    const halfGap = name === 'Börsenplatz' ? 2 : name === 'Stadtbibliothek' ? 2.08 : 2.1;
    return track === 1 ? halfGap : -halfGap;
  }
  const centers = [5.62, 1.34, -7.66];
  const branch = along < -60 ? [12.5, 4.7, -1.9] : [.95, -2.1, -6.6];
  const progress = Math.min(1, Math.max(0, along < 0 ? (-along - 60) / 66 : (along - 63) / 66));
  return centers[track - 1] + branch[track - 1] * progress ** 2;
}

export function cityTunnelService(route: CityTunnelRoute, name: CityTunnelStation): Service | undefined {
  const index = route.stations.findIndex(stop => stop.name === name);
  if (index < 0) return undefined;
  const previous = route.stations[index - 1]?.name ?? '';
  const next = route.stations[index + 1]?.name ?? '';
  const line = route.line.trim().toUpperCase();
  const northbound: Track = name === 'Rathaus' && line !== 'U14' && line !== 'U1' ? 3 : 2;
  let direction: Direction | undefined;
  if (name === 'Börsenplatz') {
    if (!/^U(?:1|9|11)$/.test(line)) return undefined;
    if (isHauptbahnhofStadtbahn(next) || previous.startsWith('Berliner Platz')) direction = 1;
    else if (isHauptbahnhofStadtbahn(previous) || next.startsWith('Berliner Platz')) direction = -1;
  } else if (name === 'Rathaus') {
    if (!/^U(?:1|2|4|11|14)$/.test(line)) return undefined;
    const south = (stop: string) => isRotebuehlplatzStadtbahn(stop) || stop === 'Österreichischer Platz';
    if (next === 'Charlottenplatz' || south(previous)) direction = 1;
    else if (previous === 'Charlottenplatz' || south(next)) direction = -1;
  } else if (name === 'Neckartor') {
    if (!/^U(?:1|2|4|9|11|14)$/.test(line)) return undefined;
    if (next === 'Stöckach' || previous === 'Staatsgalerie') direction = 1;
    else if (previous === 'Stöckach' || next === 'Staatsgalerie') direction = -1;
  } else if (name === 'Stadtbibliothek') {
    if (!/^U(?:5|6|7|15)$/.test(line)) return undefined;
    if (next === 'Pragfriedhof' || isHauptbahnhofStadtbahn(previous)) direction = 1;
    else if (previous === 'Pragfriedhof' || isHauptbahnhofStadtbahn(next)) direction = -1;
  } else {
    if (!/^U(?:1|14)$/.test(line)) return undefined;
    const north = name === 'Marienplatz'
      ? (stop: string) => stop === 'Österreichischer Platz'
      : (stop: string) => stop === 'Rathaus' || isRotebuehlplatzStadtbahn(stop);
    const south = name === 'Marienplatz' ? 'Erwin-Schoettle-Platz' : 'Marienplatz';
    if (north(next) || previous === south) direction = 1;
    else if (north(previous) || next === south) direction = -1;
  }
  direction ??= boardingDirection(route, index, name, northbound);
  if (!direction) return undefined;
  return { direction, track: direction === 1 ? northbound : 1, opposite: direction === 1 ? 1 : northbound };
}

export function cityTunnelTrackSpread(route: CityTunnelRoute, style?: string): TrackSpreadZone[] {
  if (style !== HAUPTBAHNHOF_STYLE) return [];
  const service = cityTunnelService(route, 'Rathaus');
  const stop = route.stations.find(station => station.name === 'Rathaus');
  if (!service || !stop) return [];
  const spacing = Math.abs(cityTunnelTrackX('Rathaus', service.track, 0) - cityTunnelTrackX('Rathaus', service.opposite, 0));
  return [{ centerM: stop.distanceM, halfLengthM: 64, taperM: 29, spreadM: (spacing - 4.2) / 2 }];
}

export function cityTunnelLateralAt(name: CityTunnelStation, along: number): number {
  // Fit the live model to the prevailing bends in the bundled route shapes.
  if (name === 'Rathaus') return -.033 * along + .00045 * Math.max(0, along) ** 2;
  if (name === 'Österreichischer Platz') return -.115 * along - .00012 * along * Math.abs(along);
  if (name === 'Marienplatz') {
    const south = Math.min(65, Math.max(-along, 0));
    return along < 0 ? .0039 * south ** 2 + .09 * Math.max(0, -along - 65) : -.13 * along;
  }
  if (name === 'Stadtbibliothek') return .0028 * Math.max(0, -along - 60) ** 2;
  if (name === 'Neckartor') {
    const south = Math.min(57, Math.max(-along, 0));
    return along < 0 ? -.0042 * south ** 2 - .46 * Math.max(0, -along - 57) : .014 * along;
  }
  const u = Math.min(40, Math.max(0, -along));
  return along < 0
    ? .0074 * u ** 2 + .14 * u + Math.max(0, -along - u) * .64
    : .0065 * Math.max(0, along - 18) ** 2;
}
