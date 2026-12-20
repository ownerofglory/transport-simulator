import type { DemoRoute } from '../../../../route';
import { charlottenplatzHallExtents } from './charlottenplatzLayout';
import { killesbergHallExtents } from './killesbergLayout';
import { rotebuehlplatzHallExtents } from './rotebuehlplatzLayout';
import { schlossplatzHallExtents } from './schlossplatzLayout';

export function vvsStationHallExtents(route: Pick<DemoRoute, 'line' | 'stations' | 'transportMode'>, station: string, style?: string) {
  return schlossplatzHallExtents(route, station, style)
    ?? charlottenplatzHallExtents(route, station, style)
    ?? rotebuehlplatzHallExtents(route, station, style)
    ?? killesbergHallExtents(route, station, style);
}
