import { curveStationModel } from '../../world/stations/StationModelGeometry';
import { loadZackeStation } from '../../world/stations/styles/vvs/zackeStationModels';
import {
  ZACKE_STATIONS, zackeStationDirection, zackeStationLateralAt, zackeStationNames
} from '../../world/stations/styles/vvs/zackeStations';
import { LiveStationModel } from './LiveStationModel';
import type { Projection } from './liveProjection';

const ROUTE_BLEND_M = 24;

export function liveZackeStations(projection: Projection, groundHeight: (x: number, z: number) => number) {
  return zackeStationNames.map(name => {
    const { center, headingRad: heading, hall } = ZACKE_STATIONS[name];
    const lateralAt = (along: number) => zackeStationLateralAt(name, along);
    return new LiveStationModel(projection, groundHeight, {
      center, heading, hall, lateralAt,
      routeBlendM: ROUTE_BLEND_M,
      railTopM: 0,
      surface: true,
      trackX: route => zackeStationDirection(route, name) && 0,
      async load() {
        const model = await loadZackeStation(name);
        curveStationModel(model, lateralAt);
        return model;
      }
    });
  });
}
