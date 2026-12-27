import { curveStationModel } from '../../world/stations/StationModelGeometry';
import { loadOpenStation } from '../../world/stations/styles/db/openStationModels';
import {
  OPEN_STATIONS, openStationDirection, openStationLateralAt, openStationNames, openStationTrackX
} from '../../world/stations/styles/db/openStations';
import { LiveStationModel } from './LiveStationModel';
import type { Projection } from './liveProjection';

export function liveOpenSBahnStations(projection: Projection, groundHeight: (x: number, z: number) => number) {
  return openStationNames.map(name => {
    const { center, headingRad: heading, hall, terminus } = OPEN_STATIONS[name];
    const lateralAt = (along: number) => openStationLateralAt(name, along);
    return new LiveStationModel(projection, groundHeight, {
      center, heading, hall, lateralAt,
      railTopM: 0,
      // The model brings its own streets and embankments.
      replacesSurface: true, daylightSpan: hall,
      terminalExtensionM: terminus ? -hall.startM : 0,
      trackX(route, along) {
        const direction = openStationDirection(route, name);
        return direction && openStationTrackX(name, direction, along);
      },
      async load() {
        const model = await loadOpenStation(name);
        curveStationModel(model, lateralAt);
        return model;
      }
    });
  });
}
