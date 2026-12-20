import type * as THREE from 'three';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { alignStationModelToRoute, loadStationModel } from '../../StationModelGeometry';
import type { StationPlacement } from '../../types';
import { SCHLOSSPLATZ_RAIL_TOP_M, SCHLOSSPLATZ_TRACK_X } from './schlossplatzLayout';

export function loadSchlossplatzModel(): Promise<THREE.Group> {
  return loadStationModel('/data/stations/schlossplatz-stadtbahn.glb.gz', 'Schlossplatz · Stadtbahn');
}

export function conformSchlossplatzToRoute(
  model: THREE.Group, ctx: WorldLayerContext, placement: StationPlacement, track: 1 | 2
): void {
  const runningWay = model.getObjectByName('RunningWay');
  if (runningWay) runningWay.visible = false;
  const direction = track === 1 ? 1 : -1;
  alignStationModelToRoute(model, ctx, placement.station.distanceM, 1, direction,
    x => ctx.activeLaneOffsetM + (x - SCHLOSSPLATZ_TRACK_X[track]) * direction, SCHLOSSPLATZ_RAIL_TOP_M);
  const meterRails = model.getObjectByName('ExploreMeterRails');
  if (meterRails) {
    meterRails.visible = ctx.railGaugeM !== 1;
    meterRails.position.y = 0.10;
  }
}
