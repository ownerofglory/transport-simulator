import type { Group } from 'three';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { alignStationModelToRoute, loadStationModel } from '../../StationModelGeometry';
import { OPEN_STATIONS, openStationEndsRoute, openStopName, type OpenStation, type OpenStationDirection } from './openStations';

export function loadOpenStation(name: OpenStation): Promise<Group> {
  return loadStationModel(`/data/stations/${OPEN_STATIONS[name].asset}-sbahn.glb.gz`, `${openStopName(name)} · S-Bahn`);
}

/** Fits a model onto the two running tracks that Explore draws itself. */
export function conformOpenStation(
  model: Group, name: OpenStation, ctx: WorldLayerContext, centerM: number, direction: OpenStationDirection
): void {
  model.getObjectByName('RunningWay')!.visible = false;
  const mapped = model.getObjectByName('MappedBuildings');
  if (mapped) mapped.visible = false;
  // The app draws no rails beyond the end of a route. At Böblingen only the S60 ends, the S1 runs on.
  const beyondRoute = model.getObjectByName('RunningWaySouth');
  if (beyondRoute) beyondRoute.visible = openStationEndsRoute(ctx.route, name);
  alignStationModelToRoute(model, ctx, centerM, 1, direction, x => x * direction, 0);
}
