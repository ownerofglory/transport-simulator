import * as THREE from 'three';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { alignStationModelToRoute, loadStationModel } from '../../StationModelGeometry';
export { disposeStationModel as disposeHauptbahnhofModel } from '../../StationModelGeometry';
import { undergroundHallHalfLengthM } from '../../hallExtent';
import type { StationPlacement } from '../../types';
import {
  HAUPTBAHNHOF_HALF_LENGTH_M, HAUPTBAHNHOF_RAIL_TOP_M,
  hauptbahnhofOppositeTrack, hauptbahnhofTrackX, type HauptbahnhofTrack
} from './hauptbahnhofLayout';

const MODEL_URL = '/data/stations/hauptbahnhof-stadtbahn.glb.gz';

export async function loadHauptbahnhofModel(): Promise<THREE.Group> {
  return loadStationModel(MODEL_URL, 'Hauptbahnhof · Arnulf-Klett-Platz');
}

export function conformHauptbahnhofToRoute(
  model: THREE.Group, ctx: WorldLayerContext, placement: StationPlacement, track: HauptbahnhofTrack
): void {
  const opposite = hauptbahnhofOppositeTrack(track);
  const ownX = hauptbahnhofTrackX(track);
  const oppositeX = hauptbahnhofTrackX(opposite);
  const extraSpacing = ctx.oppositeLaneOffsetM - ctx.activeLaneOffsetM - Math.abs(oppositeX - ownX);
  // Widen the gap between each pair while retaining the authored platform
  // clearance beside each train. Scaling the whole hall would widen that gap.
  const expandedX = (x: number) => x + extraSpacing * (
    THREE.MathUtils.smoothstep(x, -8.13, -6.46) + THREE.MathUtils.smoothstep(x, 6.46, 8.13)
  );
  const originX = expandedX(ownX);
  const direction = ownX < oppositeX ? 1 : -1;
  // Explore already lays the travelled pair. Keep the second pair from the GLB
  // and align the hall to the same route spline, including grade and curvature.
  for (const number of [track, opposite]) {
    const occupied = model.getObjectByName(`Track${number}`);
    if (occupied) occupied.visible = false;
  }
  const spanScale = undergroundHallHalfLengthM(ctx.guidewayKind, placement.station.name, ctx.stationStyleId)
    / HAUPTBAHNHOF_HALF_LENGTH_M;
  alignStationModelToRoute(model, ctx, placement.station.distanceM, spanScale, direction,
    x => ctx.activeLaneOffsetM + (expandedX(x) - originX) * direction, HAUPTBAHNHOF_RAIL_TOP_M);
}
