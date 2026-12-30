import type { Group } from 'three';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { alignStationModelToRoute } from '../../StationModelGeometry';
import type { Direction } from './cuttingStations';
import { SURFACE_STATIONS, type SurfaceStation } from './surfaceStations';

/** Fits a model between the rails, streets and buildings that Explore draws itself. */
export function conformSurfaceStation(
  model: Group, ctx: WorldLayerContext, name: SurfaceStation, centerM: number, direction: Direction, overhead: boolean
): void {
  model.getObjectByName('RunningWay')!.visible = false;
  model.getObjectByName('Overhead')!.visible = overhead;
  const surroundings = model.getObjectByName('Surroundings');
  // Explore hides its own streets inside a cutting.
  if (surroundings) surroundings.visible = SURFACE_STATIONS[name].cutting !== undefined;
  const mapped = model.getObjectByName('MappedBuildings');
  if (mapped) mapped.visible = false;
  // A route that ends at this stop draws no rails behind it.
  const behindM = centerM - direction * 10;
  const south = model.getObjectByName('RunningWaySouth');
  if (south) south.visible = behindM < 0 || behindM > ctx.route.routeLengthM;
  alignStationModelToRoute(model, ctx, centerM, 1, direction, x => x * direction, 0);
}
