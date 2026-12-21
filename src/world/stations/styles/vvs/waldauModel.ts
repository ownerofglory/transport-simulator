import type * as THREE from 'three';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { alignStationModelToRoute, loadStationModel } from '../../StationModelGeometry';
import type { StationPlacement } from '../../types';
import type { WaldauDirection } from './waldauLayout';

export function loadWaldauModel(): Promise<THREE.Group> {
  return loadStationModel('/data/stations/waldau-stadtbahn.glb.gz', 'Waldau · Stadtbahn').then(model => {
    model.traverse(object => {
      if ('isMesh' in object) object.castShadow = true;
    });
    return model;
  });
}

export function conformWaldauToRoute(
  model: THREE.Group, ctx: WorldLayerContext, placement: StationPlacement, direction: WaldauDirection
): void {
  const runningWay = model.getObjectByName('RunningWay');
  if (runningWay) runningWay.visible = false;
  alignStationModelToRoute(model, ctx, placement.station.distanceM, 1, direction, x => x * direction, 0);
}
