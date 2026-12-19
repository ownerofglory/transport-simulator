import type * as THREE from 'three';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { alignStationModelToRoute, loadStationModel } from '../../StationModelGeometry';
import type { StationPlacement } from '../../types';
import type { KillesbergDirection } from './killesbergLayout';

export function loadKillesbergModel(): Promise<THREE.Group> {
  return loadStationModel('/data/stations/killesberg-stadtbahn.glb.gz', 'Killesberg · Stadtbahn');
}

export function conformKillesbergToRoute(
  model: THREE.Group, ctx: WorldLayerContext, placement: StationPlacement, direction: KillesbergDirection
): void {
  // Explore already has both tracks on the route spline. The authored track
  // past the endpoint supplies the rest of the berths and the buffer stops.
  const approach = model.getObjectByName('ApproachRunningWay');
  if (approach) approach.visible = false;
  alignStationModelToRoute(model, ctx, placement.station.distanceM, 1, direction, x => x * direction, 0);
  const terminal = model.getObjectByName('TerminalRunningWay');
  if (terminal) terminal.position.y = .07;
}
