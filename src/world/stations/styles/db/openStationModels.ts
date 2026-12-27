import type { Group } from 'three';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { alignStationModelToRoute, loadStationModel } from '../../StationModelGeometry';
import { OPEN_STATIONS, openStopName, type OpenStation, type OpenStationDirection } from './openStations';

export function loadOpenStation(name: OpenStation): Promise<Group> {
  return loadStationModel(`/data/stations/${OPEN_STATIONS[name].asset}-sbahn.glb.gz`, `${openStopName(name)} · S-Bahn`);
}

/** Fits a model onto the two running tracks that Explore draws itself. */
export function conformOpenStation(
  model: Group, ctx: WorldLayerContext, centerM: number, direction: OpenStationDirection
): void {
  model.getObjectByName('RunningWay')!.visible = false;
  alignStationModelToRoute(model, ctx, centerM, 1, direction, x => x * direction, 0);
}
