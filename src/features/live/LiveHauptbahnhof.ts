import * as THREE from 'three';
import {
  HAUPTBAHNHOF_CENTER, HAUPTBAHNHOF_HALF_LENGTH_M, HAUPTBAHNHOF_HEADING, HAUPTBAHNHOF_RAIL_TOP_M,
  hauptbahnhofTrack, hauptbahnhofTrackX
} from '../../world/stations/styles/vvs/hauptbahnhofLayout';
import { loadHauptbahnhofModel } from '../../world/stations/styles/vvs/hauptbahnhofModel';
import { LiveStationModel } from './LiveStationModel';
import type { Projection } from './liveProjection';

export class LiveHauptbahnhof extends LiveStationModel {
  constructor(projection: Projection, terrainHeight: (x: number, z: number) => number) {
    super(projection, terrainHeight, {
      center: HAUPTBAHNHOF_CENTER,
      heading: HAUPTBAHNHOF_HEADING,
      railTopM: HAUPTBAHNHOF_RAIL_TOP_M,
      hall: { startM: -HAUPTBAHNHOF_HALF_LENGTH_M, endM: HAUPTBAHNHOF_HALF_LENGTH_M },
      trackX(route) {
        const track = hauptbahnhofTrack(route);
        return track === undefined ? undefined : hauptbahnhofTrackX(track);
      },
      load: loadHauptbahnhofModel
    });
  }
}
