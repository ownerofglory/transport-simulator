import type { Group } from 'three';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { alignStationModelToRoute } from '../../StationModelGeometry';
import { loadCuttingModel } from './cuttingStationModels';
import type { Direction } from './cuttingStations';
import { ZACKE_STATIONS, type ZackeStation } from './zackeStations';

export function loadZackeStation(name: ZackeStation): Promise<Group> {
  return loadCuttingModel(`${ZACKE_STATIONS[name].asset}-zacke`, `${name} · Zacke`);
}

/** Fits a model onto the single track that Explore draws itself. */
export function conformZackeStation(model: Group, ctx: WorldLayerContext, centerM: number, direction: Direction): void {
  model.getObjectByName('RunningWay')!.visible = false;
  alignStationModelToRoute(model, ctx, centerM, 1, direction, x => x * direction, 0);
}
