import type { DemoRoute } from '../../../../route';
import { charlottenplatzHallExtents } from './charlottenplatzLayout';
import { rotebuehlplatzHallExtents } from './rotebuehlplatzLayout';
import { schlossplatzHallExtents } from './schlossplatzLayout';

export function vvsStationHallExtents(route: Pick<DemoRoute, 'line' | 'stations'>, station: string, style?: string) {
  return schlossplatzHallExtents(route, station, style)
    ?? charlottenplatzHallExtents(route, station, style)
    ?? rotebuehlplatzHallExtents(route, station, style);
}
