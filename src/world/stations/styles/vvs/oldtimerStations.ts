import type { DemoRoute } from '../../../../route';
import type { StationConfig } from '../../../../simulator/simulator-types';
import {
  CHARLOTTENPLATZ_HERITAGE_STOP_M, CHARLOTTENPLATZ_LEVELS, charlottenplatzDirection, charlottenplatzTrack
} from './charlottenplatzLayout';
import { HAUPTBAHNHOF_CENTER, isHauptbahnhofStadtbahn } from './hauptbahnhofLayout';
import { ROTEBUEHLPLATZ_CENTER } from './rotebuehlplatzLayout';
import { SCHLOSSPLATZ_CENTER, SCHLOSSPLATZ_HERITAGE_STOP_M, schlossplatzTrack } from './schlossplatzLayout';

type GeoPoint = { lat: number; lon: number };
const LAT_M = 111_320;
const LON_M = 73_367;

/** Keep the hall anchored to the main platform when the tram stops at the low extension. */
export function prepareOldtimerStations(route: DemoRoute): DemoRoute {
  const shape = route.geoPoints;
  if (route.transportMode !== 'oldtimer' || !shape || shape.length < 2) return route;

  const distances = [0];
  for (let i = 1; i < shape.length; i++) {
    distances.push(distances[i - 1] + Math.hypot(
      (shape[i][0] - shape[i - 1][0]) * LAT_M, (shape[i][1] - shape[i - 1][1]) * LON_M));
  }
  const scale = route.routeLengthM / distances[distances.length - 1];
  if (!Number.isFinite(scale)) return route;

  const hallAt = (name: string, origin: GeoPoint): StationConfig | undefined => {
    let best = 30 ** 2;
    let distanceM: number | undefined;
    for (let i = 1; i < shape.length; i++) {
      const [lat, lon] = shape[i - 1];
      const x = (lon - origin.lon) * LON_M;
      const z = (lat - origin.lat) * LAT_M;
      const dx = (shape[i][1] - lon) * LON_M;
      const dz = (shape[i][0] - lat) * LAT_M;
      const t = Math.max(0, Math.min(1, -(x * dx + z * dz) / (dx * dx + dz * dz || 1)));
      const error = (x + t * dx) ** 2 + (z + t * dz) ** 2;
      if (error >= best) continue;
      best = error;
      distanceM = (distances[i - 1] + t * (distances[i] - distances[i - 1])) * scale;
    }
    return distanceM === undefined ? undefined : { name, distanceM, ...origin };
  };

  const hauptbahnhof = hallAt('Hauptbf (A.-Klett-Pl.)', HAUPTBAHNHOF_CENTER);
  const stations = route.stations.filter(stop => !isHauptbahnhofStadtbahn(stop.name));
  const halls = new Map<string, StationConfig>();
  if (hauptbahnhof) halls.set(hauptbahnhof.name, hauptbahnhof);
  if (route.line === '21') {
    const charlottenplatz = hallAt('Charlottenplatz', CHARLOTTENPLATZ_LEVELS.lower.center);
    const rotebuehlplatz = hallAt('Rotebühlplatz', ROTEBUEHLPLATZ_CENTER);
    if (charlottenplatz) halls.set(charlottenplatz.name, charlottenplatz);
    if (rotebuehlplatz) halls.set(rotebuehlplatz.name, rotebuehlplatz);
  }

  const sceneryStations = stations.map(stop => {
    const origin = stop.name === 'Charlottenplatz' ? CHARLOTTENPLATZ_LEVELS.upper.center
      : stop.name === 'Schlossplatz' ? SCHLOSSPLATZ_CENTER : undefined;
    const hall = route.line === '23' && origin ? hallAt(stop.name, origin) : undefined;
    if (hall) halls.set(stop.name, hall);
    return hall ?? stop;
  });
  const result = stations.map(stop => {
    const hall = halls.get(stop.name);
    if (!hall || route.line !== '23') return stop;
    const track = charlottenplatzTrack(route);
    const offsetM = stop.name === 'Schlossplatz'
      ? SCHLOSSPLATZ_HERITAGE_STOP_M * (schlossplatzTrack(route) === 1 ? 1 : -1)
      : track === undefined ? 0 : CHARLOTTENPLATZ_HERITAGE_STOP_M * charlottenplatzDirection(track);
    const distanceM = hall.distanceM + offsetM;
    const position = distanceM / scale;
    const i = distances.findIndex(d => d >= position);
    if (i < 1) return stop;
    const t = (position - distances[i - 1]) / (distances[i] - distances[i - 1]);
    const [a, b] = [shape[i - 1], shape[i]];
    return { ...stop, distanceM, lat: a[0] + t * (b[0] - a[0]), lon: a[1] + t * (b[1] - a[1]) };
  });
  for (const hall of halls.values()) {
    if (!stations.some(stop => stop.name === hall.name)) sceneryStations.push(hall);
  }
  return { ...route, stations: result, sceneryStations: sceneryStations.sort((a, b) => a.distanceM - b.distanceM) };
}
