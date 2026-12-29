import type { DemoRoute } from '../../route';
import type { RouteStation } from './types';

type StationRoute = Pick<DemoRoute, 'line' | 'stations' | 'sceneryStations'>;

/** The route as this stop's model knows it: the regular line where a heritage tram borrows its platforms. */
export function serviceAt<T extends StationRoute>(route: T, station: RouteStation): T {
  const { servedAs } = station;
  if (!servedAs) return route;
  // The neighbours only tell the direction. They are not stops at these distances.
  const neighbour = (name: string, offsetM: number) => ({ name, distanceM: station.distanceM + offsetM });
  return {
    ...route, line: servedAs.line, sceneryStations: undefined,
    stations: [neighbour(servedAs.previous, -1), station, neighbour(servedAs.next, 1)]
  };
}

/** The services at one stop: one for each time a heritage tram passes it, or the route itself on a regular line. */
export function stationServices<T extends StationRoute>(route: T, stopName: string): T[] {
  const borrowed = route.sceneryStations?.filter(station => station.servedAs);
  if (!borrowed?.length) return [route];
  return borrowed.filter(station => station.name === stopName).map(station => serviceAt(route, station));
}

/** Track position at a stop. A tram that passes in both directions has one for each. */
export function serviceTrackX<T extends StationRoute>(
  route: T, stopName: string, direction: 1 | -1 | undefined,
  directionOf: (service: T) => 1 | -1 | undefined, trackX: (service: T) => number | undefined
): number | undefined {
  for (const service of stationServices(route, stopName)) {
    const own = service === route || !direction ? undefined : directionOf(service);
    if (own && own !== direction) continue;
    const x = trackX(service);
    if (x !== undefined) return x;
  }
  return undefined;
}
