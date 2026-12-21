import {
  WALDAU_CENTER, WALDAU_HALL, WALDAU_HEADING, WALDAU_PORTAL_M, waldauDirection, waldauTrackX
} from '../../world/stations/styles/vvs/waldauLayout';
import { loadWaldauModel } from '../../world/stations/styles/vvs/waldauModel';
import type { Projection } from './liveProjection';
import { LiveStationModel } from './LiveStationModel';

export class LiveWaldau extends LiveStationModel {
  constructor(projection: Projection, terrainHeight: (x: number, z: number) => number) {
    super(projection, terrainHeight, {
      center: WALDAU_CENTER,
      heading: WALDAU_HEADING,
      railTopM: 0,
      hall: WALDAU_HALL,
      daylightHalfLengthM: WALDAU_PORTAL_M,
      trackX(route, along) {
        const direction = waldauDirection(route);
        return direction === undefined ? undefined : waldauTrackX(direction, along);
      },
      load: loadWaldauModel
    });
  }
}
