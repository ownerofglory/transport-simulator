import { curveStationModel } from '../../world/stations/StationModelGeometry';
import { loadCuttingModel } from '../../world/stations/styles/vvs/cuttingStationModels';
import {
  SURFACE_STATIONS, liveTrackX, surfaceStationDirection, surfaceStationLateralAt, surfaceStationNames, surfaceStopName
} from '../../world/stations/styles/vvs/surfaceStations';
import { serviceTrackX } from '../../world/stations/stationService';
import { LiveStationModel } from './LiveStationModel';
import type { Projection } from './liveProjection';

// The surveyed tracks run close to the GTFS shape, and branch lines leave it soon after the platforms.
const ROUTE_BLEND_M = 24;

export function liveSurfaceStations(projection: Projection, groundHeight: (x: number, z: number) => number) {
  return surfaceStationNames.filter(name => !SURFACE_STATIONS[name].liveHost).flatMap(name => {
    const { asset, center, headingRad: heading, hall, cutting, tunnelEndM, ramp } = SURFACE_STATIONS[name];
    const model = (file: string, span: typeof hall, originM: number, placement: { surface: true } | { daylightSpan: typeof hall }) => {
      const lateralAt = (along: number) => surfaceStationLateralAt(name, along + originM);
      const shift = (s: typeof hall) => ({ startM: s.startM - originM, endM: s.endM - originM });
      return new LiveStationModel(projection, groundHeight, {
        center: {
          lat: center.lat + Math.cos(heading) * originM / 111_320,
          lon: center.lon - Math.sin(heading) * originM / 73_367
        },
        heading, lateralAt, routeBlendM: ROUTE_BLEND_M,
        hall: shift(span),
        railTopM: 0,
        ...('surface' in placement ? placement : { replacesSurface: true, daylightSpan: shift(placement.daylightSpan) }),
        trackX: (route, along, direction) => serviceTrackX(route, surfaceStopName(name), direction,
          service => surfaceStationDirection(service, name), service => liveTrackX(service, name, along + originM)),
        async load() {
          const group = await loadCuttingModel(`${file}-stadtbahn`, `${name} · Stadtbahn`);
          for (const part of group.children) part.position.z -= originM;
          curveStationModel(group, lateralAt);
          return group;
        }
      });
    };
    const station = model(asset, hall, 0,
      cutting ? { daylightSpan: cutting }
        : tunnelEndM === undefined ? { surface: true } : { daylightSpan: { startM: tunnelEndM, endM: hall.endM } });
    if (!ramp) return [station];
    // Anchor the ramp to the street beside it, not to the platforms further up the hill.
    const middleM = (ramp.hall.startM + ramp.hall.endM) / 2;
    return [station, model(ramp.asset, ramp.hall, middleM, { daylightSpan: { startM: ramp.hall.startM, endM: ramp.mouthM } })];
  });
}
