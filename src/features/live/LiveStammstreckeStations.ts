import { curveStationModel } from '../../world/stations/StationModelGeometry';
import { loadStammstreckeStation } from '../../world/stations/styles/db/stammstreckeModels';
import {
  STAMMSTRECKE_STATIONS, stammstreckeDirection, stammstreckeHall, stammstreckeLateralAt, stammstreckeStationNames,
  stammstreckeTrackX
} from '../../world/stations/styles/db/stammstreckeStations';
import { LiveStationModel } from './LiveStationModel';
import type { Projection } from './liveProjection';

export function liveStammstreckeStations(projection: Projection, groundHeight: (x: number, z: number) => number) {
  return stammstreckeStationNames.map(name => {
    const { center, heading } = STAMMSTRECKE_STATIONS[name];
    const lateralAt = (along: number) => stammstreckeLateralAt(name, along);
    return new LiveStationModel(projection, groundHeight, {
      center, heading, lateralAt,
      hall: stammstreckeHall(name),
      railTopM: 0,
      trackX(route, along) {
        const direction = stammstreckeDirection(route, name);
        return direction && stammstreckeTrackX(name, direction, along);
      },
      async load() {
        const model = await loadStammstreckeStation(name);
        for (const side of ['South', 'North']) model.getObjectByName('TunnelEnd' + side)!.visible = false;
        curveStationModel(model, lateralAt);
        return model;
      }
    });
  });
}
