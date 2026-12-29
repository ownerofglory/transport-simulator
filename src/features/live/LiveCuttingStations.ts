import {
  FENSTER_CENTER, FENSTER_DAYLIGHT, FENSTER_HALL, FENSTER_HEADING,
  STAATSGALERIE_CENTER, STAATSGALERIE_DAYLIGHT, STAATSGALERIE_HALL, STAATSGALERIE_HEADING,
  WEINSTEIGE_CENTER, WEINSTEIGE_DAYLIGHT, WEINSTEIGE_HALL, WEINSTEIGE_HEADING,
  staatsgalerieService, staatsgalerieTrackX, weinsteigeDirection
} from '../../world/stations/styles/vvs/cuttingStations';
import {
  ENBW_CITY_CENTER, ENBW_CITY_DAYLIGHT, ENBW_CITY_HALL, ENBW_CITY_HEADING, enbwCityDirection, enbwCityTrackX
} from '../../world/stations/styles/vvs/enbwCityLayout';
import {
  PRAGSATTEL_CENTER, PRAGSATTEL_DAYLIGHT, PRAGSATTEL_HALL, PRAGSATTEL_HEADING, pragsattelDirection, pragsattelTrackX
} from '../../world/stations/styles/vvs/pragsattelLayout';
import { loadCuttingModel } from '../../world/stations/styles/vvs/cuttingStationModels';
import { serviceTrackX } from '../../world/stations/stationService';
import { LiveStationModel } from './LiveStationModel';
import type { Projection } from './liveProjection';

export function liveCuttingStations(projection: Projection, groundHeight: (x: number, z: number) => number) {
  const weinsteigeTrack = (route: Parameters<typeof weinsteigeDirection>[0]) => {
    const direction = weinsteigeDirection(route);
    return direction === undefined ? undefined : -direction * 2.08;
  };
  return [
    new LiveStationModel(projection, groundHeight, {
      center: WEINSTEIGE_CENTER,
      heading: WEINSTEIGE_HEADING,
      railTopM: 0,
      hall: WEINSTEIGE_HALL,
      daylightSpan: WEINSTEIGE_DAYLIGHT,
      replacesSurface: true,
      trackX: weinsteigeTrack,
      load: () => loadCuttingModel('weinsteige-stadtbahn', 'Weinsteige · Stadtbahn')
    }),
    new LiveStationModel(projection, groundHeight, {
      center: FENSTER_CENTER,
      heading: FENSTER_HEADING,
      railTopM: 0,
      hall: FENSTER_HALL,
      daylightSpan: FENSTER_DAYLIGHT,
      replacesSurface: true,
      trackX: weinsteigeTrack,
      load: () => loadCuttingModel('weinsteige-fenster', 'Weinsteige · Wernhaldenklinge')
    }),
    new LiveStationModel(projection, groundHeight, {
      center: STAATSGALERIE_CENTER,
      heading: STAATSGALERIE_HEADING,
      railTopM: 0,
      hall: STAATSGALERIE_HALL,
      daylightSpan: STAATSGALERIE_DAYLIGHT,
      replacesSurface: true,
      trackX: (route, along, direction) => serviceTrackX(route, 'Staatsgalerie', direction,
        leg => staatsgalerieService(leg)?.direction, leg => {
          const service = staatsgalerieService(leg);
          return service && staatsgalerieTrackX(service.track, along);
        }),
      load: () => loadCuttingModel('staatsgalerie-stadtbahn', 'Staatsgalerie · Stadtbahn')
    }),
    new LiveStationModel(projection, groundHeight, {
      center: ENBW_CITY_CENTER,
      heading: ENBW_CITY_HEADING,
      railTopM: 0,
      hall: ENBW_CITY_HALL,
      daylightSpan: ENBW_CITY_DAYLIGHT,
      replacesSurface: true,
      trackX(route, along) {
        const direction = enbwCityDirection(route);
        return direction && enbwCityTrackX(direction, along);
      },
      load: () => loadCuttingModel('enbw-city-stadtbahn', 'EnBW City · Stadtbahn')
    }),
    new LiveStationModel(projection, groundHeight, {
      center: PRAGSATTEL_CENTER,
      heading: PRAGSATTEL_HEADING,
      railTopM: 0,
      hall: PRAGSATTEL_HALL,
      daylightSpan: PRAGSATTEL_DAYLIGHT,
      replacesSurface: true,
      trackX(route, along) {
        const direction = pragsattelDirection(route);
        return direction && pragsattelTrackX(direction, along);
      },
      load: () => loadCuttingModel('pragsattel-stadtbahn', 'Pragsattel · Stadtbahn')
    })
  ];
}
