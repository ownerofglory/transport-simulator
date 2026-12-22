import { cityTunnelHallSpan, cityTunnelService, isCityTunnelStation } from './cityTunnelStations';
import { HAUPTBAHNHOF_STYLE } from './hauptbahnhofLayout';
import type { DemoRoute } from '../../../../route';
import { charlottenplatzHallExtents } from './charlottenplatzLayout';
import { degerlochHallExtents } from './degerlochLayout';
import { killesbergHallExtents } from './killesbergLayout';
import { rotebuehlplatzHallExtents } from './rotebuehlplatzLayout';
import { schlossplatzHallExtents } from './schlossplatzLayout';
import { waldauHallExtents } from './waldauLayout';

export function vvsStationHallExtents(route: Pick<DemoRoute, 'line' | 'stations' | 'transportMode'>, station: string, style?: string) {
  if (style === HAUPTBAHNHOF_STYLE && isCityTunnelStation(station)) {
    const service = cityTunnelService(route, station);
    if (service) return cityTunnelHallSpan(station, service.direction);
  }
  return schlossplatzHallExtents(route, station, style)
    ?? charlottenplatzHallExtents(route, station, style)
    ?? rotebuehlplatzHallExtents(route, station, style)
    ?? killesbergHallExtents(route, station, style)
    ?? degerlochHallExtents(route, station, style)
    ?? waldauHallExtents(route, station, style);
}
