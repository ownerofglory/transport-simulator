import type { DemoRoute } from '../../../../route';
import type { StationConfig } from '../../../../simulator/simulator-types';
import { CITY_TUNNEL_STATIONS, cityTunnelStationNames } from './cityTunnelStations';
import {
  CHARLOTTENPLATZ_HERITAGE_STOP_M, CHARLOTTENPLATZ_LEVELS, charlottenplatzDirection, charlottenplatzTrack
} from './charlottenplatzLayout';
import { STAATSGALERIE_CENTER, STAATSGALERIE_HEADING } from './cuttingStations';
import { HAUPTBAHNHOF_CENTER, isHauptbahnhofStadtbahn } from './hauptbahnhofLayout';
import { ROTEBUEHLPLATZ_CENTER } from './rotebuehlplatzLayout';
import { SCHLOSSPLATZ_CENTER, SCHLOSSPLATZ_HERITAGE_STOP_M, schlossplatzTrack } from './schlossplatzLayout';
import {
  SURFACE_STATIONS, surfaceStationCenterM, surfaceStationLateralAt, surfaceStationNames, surfaceStopName
} from './surfaceStations';

type GeoPoint = { lat: number; lon: number };
const LAT_M = 111_320;
const LON_M = 73_367;
// The heritage shapes run on the regular tracks. At Ruhbank line 23 turns off to a loop of its own beside the platforms.
const ON_TRACK_M = 8;
// Line 21 passes some stops once in each direction.
const SEPARATE_PASS_M = 200;

const JOINED_TRACKS_M = 7;
const JOIN_EASE_M = 30;

type Pass = { distanceM: number; direction: 1 | -1 };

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
  const borrowed = borrowedStations(shape, distances, scale);
  const own = sceneryStations.filter(stop =>
    !borrowed.some(({ name, distanceM }) => name === stop.name && Math.abs(distanceM - stop.distanceM) < SEPARATE_PASS_M));
  return {
    ...route, stations: result, controlPoints: joinPasses(route.controlPoints, distances, scale),
    sceneryStations: [...own, ...borrowed].sort((a, b) => a.distanceM - b.distanceM)
  };
}

/**
 * Line 21 returns on the other track of the same line, and each pass draws both. The shapes follow the rails, so the
 * passes would lie a track apart. This moves both to the centre line between them, where the two pairs coincide.
 */
function joinPasses(points: DemoRoute['controlPoints'], distances: number[], scale: number): DemoRoute['controlPoints'] {
  const shifts = points.map(([x, y, z], i) => {
    const before = points[Math.max(0, i - 1)], after = points[Math.min(points.length - 1, i + 1)];
    const [ux, uz] = [after[0] - before[0], after[2] - before[2]];
    let best = JOINED_TRACKS_M;
    let shift = [0, 0, 0];
    for (let j = 1; j < points.length; j++) {
      if (Math.abs(distances[j] - distances[i]) * scale < SEPARATE_PASS_M) continue;
      const [ax, ay, az] = points[j - 1];
      const [dx, dy, dz] = [points[j][0] - ax, points[j][1] - ay, points[j][2] - az];
      const lengthSq = dx * dx + dz * dz;
      if (!lengthSq || (ux * dx + uz * dz) > -.9 * Math.hypot(ux, uz) * Math.sqrt(lengthSq)) continue;
      const t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / lengthSq));
      const off = [ax + t * dx - x, ay + t * dy - y, az + t * dz - z];
      const offM = Math.hypot(off[0], off[2]);
      // Tracks on another level belong to another line.
      if (offM >= best || Math.abs(off[1]) > 3) continue;
      best = offM;
      shift = off.map(value => value / 2);
    }
    return shift;
  });
  if (shifts.every(shift => shift.every(value => value === 0))) return points;
  // Ease in and out where the passes part.
  return points.map((point, i) => {
    let weights = 0;
    const eased = [0, 0, 0];
    for (let j = 0; j < points.length; j++) {
      const weight = 1 - Math.abs(distances[j] - distances[i]) * scale / JOIN_EASE_M;
      if (weight <= 0) continue;
      weights += weight;
      shifts[j].forEach((value, axis) => { eased[axis] += value * weight; });
    }
    return point.map((value, axis) => value + eased[axis] / weights) as [number, number, number];
  });
}

/** The modelled stops of the regular lines along this track, whether or not the tram calls there. */
function borrowedStations(shape: [number, number][], distances: number[], scale: number): StationConfig[] {
  const stations: StationConfig[] = [];
  const add = (name: string, center: GeoPoint, headingRad: number, line: string, south: string, north: string, offsetM = 0) => {
    for (const { distanceM, direction } of passesAt(shape, distances, scale, center, headingRad)) {
      stations.push({
        name, distanceM: distanceM - offsetM, ...center,
        servedAs: direction === 1 ? { line, previous: south, next: north } : { line, previous: north, next: south }
      });
    }
  };
  for (const name of surfaceStationNames) {
    const { center, headingRad, lines, south, north } = SURFACE_STATIONS[name];
    // The centre is the midpoint of the boarding positions, which lies off the track in a bend.
    const left = surfaceStationLateralAt(name, 0);
    add(surfaceStopName(name), {
      lat: center.lat - Math.sin(headingRad) * left / LAT_M,
      lon: center.lon - Math.cos(headingRad) * left / LON_M
    }, headingRad, lines[0], south[0] ?? '', north[0] ?? '', surfaceStationCenterM(name, 0));
  }
  for (const name of cityTunnelStationNames) {
    const { center, heading } = CITY_TUNNEL_STATIONS[name];
    add(name, center, heading, ...CITY_TUNNEL_SERVICES[name]);
  }
  add('Staatsgalerie', STAATSGALERIE_CENTER, STAATSGALERIE_HEADING, 'U4', 'Charlottenplatz', 'Neckartor');
  return stations;
}

/** A line using the same tracks as the heritage tram, and the stops south and north of it. */
const CITY_TUNNEL_SERVICES: Record<(typeof cityTunnelStationNames)[number], [line: string, south: string, north: string]> = {
  Börsenplatz: ['U9', 'Berliner Platz (Liederhalle)', 'Hauptbf (A.-Klett-Pl.)'],
  Rathaus: ['U4', 'Rotebühlplatz', 'Charlottenplatz'],
  'Österreichischer Platz': ['U1', 'Marienplatz', 'Rathaus'],
  Marienplatz: ['U1', 'Erwin-Schoettle-Platz', 'Österreichischer Platz'],
  Neckartor: ['U4', 'Staatsgalerie', 'Stöckach'],
  Stadtbibliothek: ['U7', 'Hauptbf (A.-Klett-Pl.)', 'Pragfriedhof']
};

function passesAt(shape: [number, number][], distances: number[], scale: number, center: GeoPoint, headingRad: number): Pass[] {
  const found: (Pass & { offM: number })[] = [];
  for (let i = 1; i < shape.length; i++) {
    const x = (shape[i - 1][1] - center.lon) * LON_M;
    const z = (shape[i - 1][0] - center.lat) * LAT_M;
    const dx = (shape[i][1] - shape[i - 1][1]) * LON_M;
    const dz = (shape[i][0] - shape[i - 1][0]) * LAT_M;
    const lengthM = Math.hypot(dx, dz);
    if (!lengthM) continue;
    const alongM = Math.max(0, Math.min(lengthM, -(x * dx + z * dz) / lengthM));
    const offM = Math.hypot(x + dx * alongM / lengthM, z + dz * alongM / lengthM);
    if (offM > ON_TRACK_M) continue;
    // Station frames point north along the line, with west to their left.
    const forward = dz * Math.cos(headingRad) - dx * Math.sin(headingRad);
    found.push({ offM, distanceM: (distances[i - 1] + alongM) * scale, direction: forward > 0 ? 1 : -1 });
  }
  const passes: Pass[] = [];
  for (const { distanceM, direction } of found.sort((a, b) => a.offM - b.offM)) {
    if (passes.every(pass => Math.abs(pass.distanceM - distanceM) > SEPARATE_PASS_M)) passes.push({ distanceM, direction });
  }
  return passes;
}
