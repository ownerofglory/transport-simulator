import type { DemoRoute } from '../../../../route';
import { TrackSpreadProfile } from '../../../trackSpread';
import { islandSpreadZones } from '../../trackLayout';

type StationRoute = Pick<DemoRoute, 'line' | 'stations'>;
export type StammstreckeDirection = 1 | -1;

export const STAMMSTRECKE_STYLE = 'db-sbahn';
/** Lane offset of the S-Bahn running tracks between stations. */
export const SBAHN_TRACK_OFFSET_M = 2.35;
// Both match `undergroundHallHalfLengthM`: 210 m platforms, then the tracks swing back together.
// Universität has side platforms, so its tracks never part.
const ISLAND_HALL = { startM: -160, endM: 160 } as const;
const SIDE_HALL = { startM: -111, endM: 111 } as const;
const UNIVERSITAET_RADIUS_M = 750;
// The feed places both boarding positions about 9 m beside the surveyed tracks. Sampled every 20 m from -160 m.
const FLUGHAFEN_LEFT_M = [8.21, 8.21, 8.17, 8.26, 8.53, 8.86, 9.06, 9.12, 9.19, 9.28, 9.37, 9.47, 9.51, 9.68, 9.57, 9.09, 9.09];

const heading = (east: number, north: number) => Math.atan2(-east, north);

// Station frames point toward Bad Cannstatt, from the midpoint of the two boarding positions
// and the common heading of the bundled route shapes over the platform length.
export const STAMMSTRECKE_STATIONS = {
  'Flughafen/Messe': {
    asset: 'flughafen-messe', center: { lat: 48.69075177, lon: 9.193425155 }, heading: heading(-0.9584, -0.2853)
  },
  Universität: {
    // Nearest point of the fitted 750 m curve; the raw boarding positions sit 1.6 m inside it.
    asset: 'universitaet', center: { lat: 48.74511911, lon: 9.10588375 }, heading: heading(-.4274, .9041)
  },
  Schwabstraße: {
    asset: 'schwabstrasse', center: { lat: 48.770143895, lon: 9.156503535 }, heading: heading(.9317, .3633)
  },
  Feuersee: {
    asset: 'feuersee', center: { lat: 48.77260816, lon: 9.16586442 }, heading: heading(.9257, .3782)
  },
  Stadtmitte: {
    asset: 'stadtmitte', center: { lat: 48.776311415, lon: 9.173046845 }, heading: heading(.5947, .804)
  },
  'Stuttgart Hauptbahnhof (tief)': {
    asset: 'hauptbahnhof-tief', center: { lat: 48.783395315, lon: 9.180249275 }, heading: heading(.5134, .8582)
  }
} as const;

export type StammstreckeStation = keyof typeof STAMMSTRECKE_STATIONS;

export function isStammstreckeStation(name: string): name is StammstreckeStation {
  return Object.hasOwn(STAMMSTRECKE_STATIONS, name);
}

export const stammstreckeStationNames = Object.keys(STAMMSTRECKE_STATIONS).filter(isStammstreckeStation);

const ORDER = ['Filderstadt', 'Flughafen/Messe', 'Echterdingen', 'Österfeld',
  ...stammstreckeStationNames.filter(name => name !== 'Flughafen/Messe')];
const NORTHERN_APPROACHES = ['Bad Cannstatt', 'Nordbahnhof'];

function rank(name: string | undefined): number | undefined {
  if (name === undefined) return undefined;
  if (NORTHERN_APPROACHES.includes(name)) return ORDER.length;
  const index = ORDER.indexOf(name);
  return index < 0 ? undefined : index;
}

/** 1 toward Bad Cannstatt, -1 toward Vaihingen, undefined when the route does not serve the stop. */
export function stammstreckeDirection(route: StationRoute, name: StammstreckeStation): StammstreckeDirection | undefined {
  if (!/^S\d+$/i.test(route.line.trim())) return undefined;
  const index = route.stations.findIndex(stop => stop.name === name);
  if (index < 0) return undefined;
  const own = rank(name)!;
  const next = rank(route.stations[index + 1]?.name);
  if (next !== undefined) return next > own ? 1 : -1;
  const previous = rank(route.stations[index - 1]?.name);
  if (previous !== undefined) return previous < own ? 1 : -1;

  // Truncated service legs can still identify the direction by the boarding position.
  const { lat, lon } = route.stations[index];
  if (lat === undefined || lon === undefined) return undefined;
  const station = STAMMSTRECKE_STATIONS[name];
  const x = (station.center.lon - lon) * 73_367;
  const z = (lat - station.center.lat) * 111_320;
  if (Math.hypot(x, z) > 15) return undefined;
  return x * Math.cos(station.heading) - z * Math.sin(station.heading) < 0 ? 1 : -1;
}

const profiles = new Map<StammstreckeStation, TrackSpreadProfile>();

/** Track centre in the station frame, from the same spread the simulator applies to its rails. */
export function stammstreckeTrackX(name: StammstreckeStation, direction: StammstreckeDirection, along: number): number {
  let profile = profiles.get(name);
  if (!profile) {
    profile = new TrackSpreadProfile(
      islandSpreadZones([{ name, distanceM: 0 }], 's-bahn', SBAHN_TRACK_OFFSET_M, STAMMSTRECKE_STYLE));
    profiles.set(name, profile);
  }
  return profile.laneOffsetAt(along, -direction * SBAHN_TRACK_OFFSET_M);
}

export function stammstreckeHall(name: StammstreckeStation) {
  return name === 'Universität' ? SIDE_HALL : ISLAND_HALL;
}

/**
 * Universität lies in a curve throughout. The route leaves the Hauptbahnhof platforms
 * on a gentle bend toward the Neckar.
 */
export function stammstreckeLateralAt(name: StammstreckeStation, along: number): number {
  if (name === 'Universität') return -(along ** 2) / (2 * UNIVERSITAET_RADIUS_M);
  if (name === 'Flughafen/Messe') {
    const position = Math.min(Math.max((along + 160) / 20, 0), FLUGHAFEN_LEFT_M.length - 1);
    const index = Math.min(Math.floor(position), FLUGHAFEN_LEFT_M.length - 2);
    return FLUGHAFEN_LEFT_M[index] + (FLUGHAFEN_LEFT_M[index + 1] - FLUGHAFEN_LEFT_M[index]) * (position - index);
  }
  return name === 'Stuttgart Hauptbahnhof (tief)' ? -.0004 * Math.max(0, along - 40) ** 2 : 0;
}
