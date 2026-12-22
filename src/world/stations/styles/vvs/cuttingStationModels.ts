import { MathUtils, Mesh, type Group } from 'three';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { alignStationModelToRoute, loadStationModel } from '../../StationModelGeometry';
import { staatsgalerieTrackX, type Direction, type StaatsgalerieService } from './cuttingStations';

export async function loadCuttingModel(asset: string, name: string): Promise<Group> {
  const model = await loadStationModel('/data/stations/' + asset + '.glb.gz', name);
  model.traverse(object => {
    if (object instanceof Mesh) object.castShadow = true;
  });
  return model;
}

export function conformWeinsteige(
  model: Group, ctx: WorldLayerContext, centerM: number, direction: Direction
): void {
  model.getObjectByName('RunningWay')!.visible = false;
  alignStationModelToRoute(model, ctx, centerM, 1, direction, x => x * direction, 0);
}

export function conformEnbwCity(
  model: Group, ctx: WorldLayerContext, centerM: number, direction: Direction
): void {
  model.getObjectByName('RunningWay')!.visible = false;
  alignStationModelToRoute(model, ctx, centerM, 1, direction, x => x * direction, 0);
}

export function conformPragsattel(
  model: Group, ctx: WorldLayerContext, centerM: number, direction: Direction
): void {
  model.getObjectByName('RunningWay')!.visible = false;
  alignStationModelToRoute(model, ctx, centerM, 1, direction, x => x * direction, 0);
}

export function conformStaatsgalerie(
  model: Group, ctx: WorldLayerContext, centerM: number, service: StaatsgalerieService
): void {
  const { direction, track, opposite } = service;
  for (const number of [track, opposite]) model.getObjectByName('Track' + number)!.visible = false;
  alignStationModelToRoute(model, ctx, centerM, 1, direction, (x, along) => {
    const t = MathUtils.clamp((centerM + direction * along) / ctx.route.routeLengthM, 0, 1);
    const ownX = staatsgalerieTrackX(track, along);
    const oppositeX = staatsgalerieTrackX(opposite, along);
    const active = ctx.laneOffsetAtT(t, ctx.activeLaneOffsetM);
    const other = ctx.laneOffsetAtT(t, ctx.oppositeLaneOffsetM);
    // Keep track gauge and platform clearances while the gap between the running tracks tapers.
    const clearance = 1.36;
    const shifted = (x - ownX) * direction;
    const gap = Math.abs(oppositeX - ownX);
    const weight = MathUtils.clamp((shifted - clearance) / (gap - 2 * clearance), 0, 1);
    return active + shifted + (other - active - gap) * weight;
  }, 0);
}
