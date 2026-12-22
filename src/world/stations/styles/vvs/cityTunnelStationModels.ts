import { MathUtils, type Group } from 'three';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { alignStationModelToRoute, loadStationModel } from '../../StationModelGeometry';
import { CITY_TUNNEL_STATIONS, cityTunnelService, cityTunnelTrackX, type CityTunnelStation } from './cityTunnelStations';

export function loadCityTunnelStation(name: CityTunnelStation): Promise<Group> {
  const { asset } = CITY_TUNNEL_STATIONS[name];
  return loadStationModel(`/data/stations/${asset}-stadtbahn.glb.gz`, `${name} · Stadtbahn`);
}

export function conformCityTunnelStation(
  model: Group, ctx: WorldLayerContext, name: CityTunnelStation, centerM: number,
  service: NonNullable<ReturnType<typeof cityTunnelService>>
): void {
  const { direction, track, opposite } = service;
  for (const number of [track, opposite]) {
    const runningWay = model.getObjectByName(`Track${number}`);
    if (runningWay) runningWay.visible = false;
  }
  alignStationModelToRoute(model, ctx, centerM, 1, direction, (x, along) => {
    const t = MathUtils.clamp((centerM + direction * along) / ctx.route.routeLengthM, 0, 1);
    const ownX = cityTunnelTrackX(name, track, along);
    const gap = Math.abs(cityTunnelTrackX(name, opposite, along) - ownX);
    const active = ctx.laneOffsetAtT(t, ctx.activeLaneOffsetM);
    const other = ctx.laneOffsetAtT(t, ctx.oppositeLaneOffsetM);
    const shifted = (x - ownX) * direction;
    // Keep platform clearances and gauge at both running tracks as their spacing changes.
    const clearance = 1.36;
    const weight = MathUtils.clamp((shifted - clearance) / (gap - 2 * clearance), 0, 1);
    return active + shifted + (other - active - gap) * weight;
  }, 0);
}
