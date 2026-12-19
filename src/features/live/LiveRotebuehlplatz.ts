import { curveStationModel } from '../../world/stations/StationModelGeometry';
import {
  ROTEBUEHLPLATZ_CENTER, ROTEBUEHLPLATZ_HALL, ROTEBUEHLPLATZ_HEADING, ROTEBUEHLPLATZ_RAILS,
  rotebuehlplatzLateralAt, rotebuehlplatzTrack, rotebuehlplatzTrackX
} from '../../world/stations/styles/vvs/rotebuehlplatzLayout';
import { loadRotebuehlplatzModel } from '../../world/stations/styles/vvs/rotebuehlplatzModel';
import { LiveStationModel } from './LiveStationModel';
import type { Projection } from './liveProjection';

export class LiveRotebuehlplatz extends LiveStationModel {
  constructor(projection: Projection, terrainHeight: (x: number, z: number) => number) {
    super(projection, terrainHeight, {
      center: ROTEBUEHLPLATZ_CENTER,
      heading: ROTEBUEHLPLATZ_HEADING,
      railTopM: 0,
      hall: ROTEBUEHLPLATZ_HALL,
      rails: ROTEBUEHLPLATZ_RAILS,
      lateralAt: rotebuehlplatzLateralAt,
      trackX(route) {
        const track = rotebuehlplatzTrack(route);
        return track === undefined ? undefined : rotebuehlplatzTrackX(track);
      },
      async load() {
        const model = await loadRotebuehlplatzModel();
        curveStationModel(model, rotebuehlplatzLateralAt);
        return model;
      }
    });
  }
}
