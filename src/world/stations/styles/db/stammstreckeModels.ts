import type { Group } from 'three';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { alignStationModelToRoute, loadStationModel } from '../../StationModelGeometry';
import {
  STAMMSTRECKE_STATIONS, stammstreckeHall, type StammstreckeDirection, type StammstreckeStation
} from './stammstreckeStations';

export function loadStammstreckeStation(name: StammstreckeStation): Promise<Group> {
  return loadStationModel(`/data/stations/${STAMMSTRECKE_STATIONS[name].asset}-sbahn.glb.gz`, `${name} · S-Bahn`);
}

export function conformStammstreckeStation(
  model: Group, ctx: WorldLayerContext, name: StammstreckeStation, centerM: number, direction: StammstreckeDirection
): void {
  const hall = stammstreckeHall(name);
  for (const [side, along] of [['South', hall.startM], ['North', hall.endM]] as const) {
    // Explore lays its own rails along the route. S4 to S60 terminate at Schwabstraße, where the
    // authored track carries on past the end of the route and a dark cap closes the tunnel.
    const end = centerM + direction * along;
    const beyondRoute = end < 0 || end > ctx.route.routeLengthM;
    model.getObjectByName('RunningWay' + side)!.visible = beyondRoute;
    model.getObjectByName('TunnelEnd' + side)!.visible = beyondRoute;
  }
  alignStationModelToRoute(model, ctx, centerM, 1, direction, x => x * direction, 0);
}
