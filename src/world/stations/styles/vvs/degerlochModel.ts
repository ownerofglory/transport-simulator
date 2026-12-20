import type * as THREE from 'three';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { alignStationModelToRoute, loadStationModel } from '../../StationModelGeometry';
import type { StationPlacement } from '../../types';
import type { DegerlochTrack } from './degerlochLayout';

export function loadDegerlochModel(): Promise<THREE.Group> {
  return loadStationModel('/data/stations/degerloch-stadtbahn.glb.gz', 'Degerloch · Stadtbahn');
}

export function conformDegerlochToRoute(
  model: THREE.Group, ctx: WorldLayerContext, placement: StationPlacement, track: DegerlochTrack
): void {
  const runningWay = model.getObjectByName('RunningWay');
  if (runningWay) runningWay.visible = false;
  const direction = track === 1 ? 1 : -1;
  alignStationModelToRoute(model, ctx, placement.station.distanceM, 1, direction, x => x * direction, 0);
}
