import type * as THREE from 'three';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { alignStationModelToRoute, loadStationModel } from '../../StationModelGeometry';
import type { StationPlacement } from '../../types';
import {
  ROTEBUEHLPLATZ_TRACK_HALF_SPACING_M, rotebuehlplatzTrackX, type RotebuehlplatzTrack
} from './rotebuehlplatzLayout';

export function loadRotebuehlplatzModel(): Promise<THREE.Group> {
  return loadStationModel('/data/stations/rotebuehlplatz-stadtbahn.glb.gz', 'Rotebühlplatz · Stadtbahn');
}

export function conformRotebuehlplatzToRoute(
  model: THREE.Group, ctx: WorldLayerContext, placement: StationPlacement, track: RotebuehlplatzTrack
): void {
  const runningWay = model.getObjectByName('RunningWay');
  if (runningWay) runningWay.visible = false;
  const direction = track === 2 ? 1 : -1;
  const spacingScale = (ctx.oppositeLaneOffsetM - ctx.activeLaneOffsetM) / (2 * ROTEBUEHLPLATZ_TRACK_HALF_SPACING_M);
  alignStationModelToRoute(model, ctx, placement.station.distanceM, 1, direction,
    x => ctx.activeLaneOffsetM + (x - rotebuehlplatzTrackX(track)) * direction * spacingScale, 0);
}
