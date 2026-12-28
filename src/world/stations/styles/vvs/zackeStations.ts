import type { DemoRoute } from '../../../../route';
import layouts from './configs/zacke-stations.json';
import type { Direction, StationSpan } from './cuttingStations';

type StationRoute = Pick<DemoRoute, 'line' | 'stations'>;
type Layout = {
  asset: string;
  center: { lat: number; lon: number };
  /** The station frame points uphill to Degerloch along the running track, from the boarding position. */
  headingRad: number;
  hall: StationSpan;
  /** Bend of the surveyed track, left of the station frame. */
  lateral: { startM: number; stepM: number; leftM: number[] };
  /** Which end of the model lies beyond the end of the line. */
  ends?: string;
  /** Buildings of the city scenery that the model shows in detail, by their corners. */
  replaces?: { lat: number; lon: number; radiusM: number }[];
};
export type ZackeStation = keyof typeof layouts;

export const ZACKE_STATIONS: Record<ZackeStation, Layout> = layouts;
/** In order from Marienplatz up to Degerloch. */
export const zackeStationNames = Object.keys(layouts) as ZackeStation[];

export function zackeStationAt(route: StationRoute, stopName: string): ZackeStation | undefined {
  // Other cities share the rack railway guideway, and Degerloch is also a Stadtbahn stop.
  return route.line.trim() === '10' ? zackeStationNames.find(name => name === stopName) : undefined;
}

/** 1 uphill, -1 downhill. */
export function zackeStationDirection(route: StationRoute, name: ZackeStation): Direction | undefined {
  if (zackeStationAt(route, name) !== name) return undefined;
  const order = route.stations.map(stop => zackeStationNames.indexOf(stop.name as ZackeStation));
  const index = order.indexOf(zackeStationNames.indexOf(name));
  const neighbour = order[index + 1] ?? order[index - 1];
  if (index < 0 || neighbour === undefined || neighbour < 0) return undefined;
  return (neighbour > order[index]) === (index + 1 < order.length) ? 1 : -1;
}

export function zackeStationLateralAt(name: ZackeStation, along: number): number {
  const { startM, stepM, leftM } = ZACKE_STATIONS[name].lateral;
  const position = Math.min(Math.max((along - startM) / stepM, 0), leftM.length - 1);
  const index = Math.min(Math.floor(position), leftM.length - 2);
  return leftM[index] + (leftM[index + 1] - leftM[index]) * (position - index);
}

/** Where the city scenery leaves its plain buildings to the station models. */
export const zackeBuildingZones = zackeStationNames.flatMap(name => ZACKE_STATIONS[name].replaces ?? []);

/** Route distances whose masts and wires come from a station model. */
export function zackeStationOverheadSpans(route: StationRoute): StationSpan[] {
  return route.stations.flatMap(({ name: stopName, distanceM }) => {
    const name = zackeStationAt(route, stopName);
    const direction = name && zackeStationDirection(route, name);
    if (!name || !direction) return [];
    const { startM, endM } = ZACKE_STATIONS[name].hall;
    return [direction === 1
      ? { startM: distanceM + startM, endM: distanceM + endM }
      : { startM: distanceM - endM, endM: distanceM - startM }];
  });
}
