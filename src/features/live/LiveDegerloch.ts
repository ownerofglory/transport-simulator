import {
  DEGERLOCH_CENTER, DEGERLOCH_HALL, DEGERLOCH_HEADING, DEGERLOCH_RAILS, degerlochTrack, degerlochTrackX
} from '../../world/stations/styles/vvs/degerlochLayout';
import { loadDegerlochModel } from '../../world/stations/styles/vvs/degerlochModel';
import { LiveStationModel } from './LiveStationModel';
import type { Projection } from './liveProjection';

export class LiveDegerloch extends LiveStationModel {
  constructor(projection: Projection, terrainHeight: (x: number, z: number) => number) {
    super(projection, terrainHeight, {
      center: DEGERLOCH_CENTER,
      heading: DEGERLOCH_HEADING,
      railTopM: 0,
      hall: DEGERLOCH_HALL,
      rails: DEGERLOCH_RAILS,
      trackX(route, along) {
        const track = degerlochTrack(route);
        return track === undefined ? undefined : degerlochTrackX(track, along);
      },
      load: loadDegerlochModel
    });
  }
}
