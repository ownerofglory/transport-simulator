import { curveStationModel } from '../../world/stations/StationModelGeometry';
import { loadCityTunnelStation } from '../../world/stations/styles/vvs/cityTunnelStationModels';
import {
  CITY_TUNNEL_STATIONS, cityTunnelLateralAt, cityTunnelService, cityTunnelStationNames, cityTunnelTrackX
} from '../../world/stations/styles/vvs/cityTunnelStations';
import { serviceTrackX } from '../../world/stations/stationService';
import { LiveStationModel } from './LiveStationModel';
import type { Projection } from './liveProjection';

export function liveCityTunnelStations(projection: Projection, groundHeight: (x: number, z: number) => number) {
  return cityTunnelStationNames.map(name => {
    const { center, heading, hall } = CITY_TUNNEL_STATIONS[name];
    const lateralAt = (along: number) => cityTunnelLateralAt(name, along);
    return new LiveStationModel(projection, groundHeight, {
      center, heading, hall, lateralAt, railTopM: 0,
      trackX: (route, along, direction) => serviceTrackX(route, name, direction,
        leg => cityTunnelService(leg, name)?.direction, leg => {
          const service = cityTunnelService(leg, name);
          return service && cityTunnelTrackX(name, service.track, along);
        }),
      async load() {
        const model = await loadCityTunnelStation(name);
        curveStationModel(model, lateralAt);
        return model;
      }
    });
  });
}
