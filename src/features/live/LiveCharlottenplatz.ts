import { CHARLOTTENPLATZ_DEPTH_BLEND_M, CHARLOTTENPLATZ_LEVELS, charlottenplatzLevel, charlottenplatzTrack,
  charlottenplatzTrackX, charlottenplatzUpperLateralAt, type CharlottenplatzLevel
} from '../../world/stations/styles/vvs/charlottenplatzLayout';
import { loadCharlottenplatzModel } from '../../world/stations/styles/vvs/charlottenplatzModel';
import { LiveStationModel } from './LiveStationModel';
import type { Projection } from './liveProjection';

export class LiveCharlottenplatz extends LiveStationModel {
  constructor(projection: Projection, terrainHeight: (x: number, z: number) => number, level: CharlottenplatzLevel) {
    super(projection, terrainHeight, {
      ...CHARLOTTENPLATZ_LEVELS[level],
      railTopM: 0,
      depthBlendM: level === 'lower' ? CHARLOTTENPLATZ_DEPTH_BLEND_M : undefined,
      lateralAt: level === 'upper' ? charlottenplatzUpperLateralAt : undefined,
      trackX(route) {
        const track = charlottenplatzTrack(route);
        return track && charlottenplatzLevel(track) === level ? charlottenplatzTrackX(track) : undefined;
      },
      load: () => loadCharlottenplatzModel(level)
    });
  }
}
