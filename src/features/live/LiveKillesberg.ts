import {
  KILLESBERG_CENTER, KILLESBERG_HALL, KILLESBERG_HEADING, KILLESBERG_RAILS, killesbergDirection, killesbergTrackX
} from '../../world/stations/styles/vvs/killesbergLayout';
import { loadKillesbergModel } from '../../world/stations/styles/vvs/killesbergModel';
import { LiveStationModel } from './LiveStationModel';
import type { Projection } from './liveProjection';

export class LiveKillesberg extends LiveStationModel {
  constructor(projection: Projection, terrainHeight: (x: number, z: number) => number) {
    super(projection, terrainHeight, {
      center: KILLESBERG_CENTER,
      heading: KILLESBERG_HEADING,
      railTopM: 0,
      hall: KILLESBERG_HALL,
      rails: KILLESBERG_RAILS,
      terminalExtensionM: -KILLESBERG_RAILS.startM,
      trackX(route, along) {
        const direction = killesbergDirection(route);
        return direction === undefined ? undefined : killesbergTrackX(direction, along);
      },
      load: loadKillesbergModel
    });
  }
}
