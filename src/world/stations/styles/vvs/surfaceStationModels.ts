import type { Group } from 'three';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { alignStationModelToRoute } from '../../StationModelGeometry';
import type { Direction } from './cuttingStations';

/** Fits a model between the rails, streets and buildings that Explore draws itself. */
export function conformSurfaceStation(
  model: Group, ctx: WorldLayerContext, centerM: number, direction: Direction, overhead: boolean
): void {
  model.getObjectByName('RunningWay')!.visible = false;
  model.getObjectByName('Overhead')!.visible = overhead;
  const surroundings = model.getObjectByName('Surroundings');
  if (surroundings) surroundings.visible = false;
  alignStationModelToRoute(model, ctx, centerM, 1, direction, x => x * direction, 0);
}
