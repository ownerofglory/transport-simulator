import * as THREE from 'three';
import { warpStationModel } from '../../world/stations/StationModelGeometry';
import {
  SCHLOSSPLATZ_CENTER, SCHLOSSPLATZ_CURVE, SCHLOSSPLATZ_HALL, SCHLOSSPLATZ_HEADING,
  SCHLOSSPLATZ_RAILS, SCHLOSSPLATZ_RAIL_TOP_M, SCHLOSSPLATZ_TRACK_X, schlossplatzTrack
} from '../../world/stations/styles/vvs/schlossplatzLayout';
import { loadSchlossplatzModel } from '../../world/stations/styles/vvs/schlossplatzModel';
import { LiveStationModel } from './LiveStationModel';
import type { Projection } from './liveProjection';

// The straight export is re-curved around the modern stop in Live. The same
// lateral displacement is applied to the live rail centerlines.
function lateralAt(along: number): number {
  return SCHLOSSPLATZ_CURVE * along * along;
}

export class LiveSchlossplatz extends LiveStationModel {
  constructor(projection: Projection, terrainHeight: (x: number, z: number) => number) {
    super(projection, terrainHeight, {
      center: SCHLOSSPLATZ_CENTER,
      heading: SCHLOSSPLATZ_HEADING,
      railTopM: SCHLOSSPLATZ_RAIL_TOP_M,
      hall: SCHLOSSPLATZ_HALL,
      rails: SCHLOSSPLATZ_RAILS,
      lateralAt,
      trackX(route) {
        const track = schlossplatzTrack(route);
        return track === undefined ? undefined : SCHLOSSPLATZ_TRACK_X[track];
      },
      async load() {
        const model = await loadSchlossplatzModel();
        const extraRails = model.getObjectByName('ExploreMeterRails');
        if (extraRails) extraRails.visible = false;
        const lateral = new THREE.Vector3(1, 0, 0);
        const samples = new Map<number, { center: THREE.Vector3; lateral: THREE.Vector3 }>();
        warpStationModel(model, z => {
          const cached = samples.get(z);
          if (cached) return cached;
          const frame = { center: new THREE.Vector3(lateralAt(z), 0, z), lateral };
          samples.set(z, frame);
          return frame;
        }, 1, x => x, 0);
        return model;
      }
    });
  }
}
