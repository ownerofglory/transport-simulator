// Builds the track of a new rail ride from rides that already run there.
//
// Timetables mostly rearrange lines on the same tracks: the U13 takes over the western end of the U16, or the U1 turns
// back earlier. The current tracks carry surveyed tunnels, ramps and bridges, so they are cut and joined at the stops.

// The current tracks are thinned out and moved onto surveyed bridges, which accounts for up to 11 m. Trains that turn
// back may use a siding beside the modelled track, 16 m away at Heslach Vogelrain.
export const RAIL_COURSE_M = 20;
const LENGTH_M = 30;
const EARTH_M_PER_DEG_LAT = 111_320;
// The scale that import-vvs-gtfs.mjs gives all rail rides.
const LON_SCALE = Math.cos((48.7758 * Math.PI) / 180) * EARTH_M_PER_DEG_LAT;
// A point this close to a cut is left out.
const JOINT_M = 5;

/** The ride on existing tracks, or undefined if part of its way has none. */
export function assembleRide(ride, current, shape) {
  const pieces = [];
  for (let from = 0; from < ride.stations.length - 1;) {
    const piece = longestPiece(ride, from, current, shape);
    if (!piece) return undefined;
    pieces.push(piece);
    from = piece.to;
  }
  return join(ride, pieces);
}

/** The current ride that covers most stops from here on, calling at least where the piece begins and ends. */
function longestPiece(ride, from, current, shape) {
  const course = shape.map(toMetres);
  for (let to = ride.stations.length - 1; to > from; to--) {
    for (const donor of current) {
      const start = donor.stations.findIndex(stop => stop.name === ride.stations[from].name);
      const end = donor.stations.findIndex((stop, i) => i > start && stop.name === ride.stations[to].name);
      if (start < 0 || end < 0) continue;
      const called = ride.stations.slice(from, to + 1).map(({ name }) => donor.stations.findIndex((stop, i) => i >= start && i <= end && stop.name === name));
      if (called.some((index, i) => index < 0 || (i && index <= called[i - 1]))) continue;
      const wanted = ride.stations[to].distanceM - ride.stations[from].distanceM;
      if (Math.abs(donor.stations[end].distanceM - donor.stations[start].distanceM - wanted) > LENGTH_M) continue;
      const piece = cut(donor, start, end);
      if (piece.points.every(({ geo }) => course.some((b, i) => i && toSegment(toMetres(geo), course[i - 1], b) <= RAIL_COURSE_M))) {
        return { ...piece, to, stops: called.map(index => donor.stations[index]) };
      }
    }
  }
  return undefined;
}

/** The points of a ride between two of its stops. `atM` are metres along them, which differ a little from the feed's distances. */
function cut(donor, start, end) {
  const along = [0];
  donor.controlPoints.forEach((point, i) => { if (i) along.push(along[i - 1] + gap(donor.controlPoints[i - 1], point)); });
  const metresAt = distanceM => Math.max(0, Math.min(1, distanceM / donor.routeLengthM)) * along.at(-1);
  const [startM, endM] = [start, end].map(index => metresAt(donor.stations[index].distanceM));
  const inner = along.flatMap((m, i) => m > startM + JOINT_M && m < endM - JOINT_M ? [pointAt(donor, along, m, i)] : []);
  return {
    donor, startM, endM, metresAt,
    points: [pointAt(donor, along, startM), ...inner, pointAt(donor, along, endM)]
  };
}

function pointAt(donor, along, m, exact) {
  const next = exact ?? Math.max(1, along.findIndex(value => value >= m - 1e-6));
  const last = exact ?? next - 1;
  const t = exact === undefined ? (m - along[last]) / (along[next] - along[last] || 1) : 0;
  const mix = (a, b) => a + (b - a) * t;
  const near = t > 0.5 ? next : last;
  const { controlPoints, geoPoints, surfaceHeightsM, tunnelMask, bridgeMask, elevationDatumM } = donor;
  const [lat0, lon0] = geoPoints[0];
  return {
    // On the city's common scale, and above sea level, so that pieces of different rides fit together.
    x: mix(controlPoints[last][0], controlPoints[next][0]) - lon0 * LON_SCALE,
    y: mix(controlPoints[last][1], controlPoints[next][1]) + elevationDatumM,
    z: mix(controlPoints[last][2], controlPoints[next][2]) + lat0 * EARTH_M_PER_DEG_LAT,
    geo: [0, 1].map(axis => Number(mix(geoPoints[last][axis], geoPoints[next][axis]).toFixed(6))),
    surface: mix(surfaceHeightsM[last], surfaceHeightsM[next]) + elevationDatumM,
    tunnel: tunnelMask[near], bridge: bridgeMask[near]
  };
}

function join(ride, pieces) {
  // Where two pieces meet, the stop belongs to the first.
  const points = pieces.flatMap(({ points }, i) => i ? points.slice(1) : points);
  const [lat0, lon0] = points[0].geo;
  const datum = points[0].surface;
  const controlPoints = points.map(({ x, y, z }) => [x + lon0 * LON_SCALE, round(y - datum), z - lat0 * EARTH_M_PER_DEG_LAT]);
  const along = [0];
  controlPoints.forEach((point, i) => { if (i) along.push(along[i - 1] + gap(controlPoints[i - 1], point)); });

  const stations = [], tunnelRanges = [];
  let first = 0;
  for (const { donor, startM, endM, metresAt, stops, points: piece } of pieces) {
    const baseM = along[first], lengthM = along[first + piece.length - 1] - baseM;
    const place = distanceM => baseM + Math.max(0, Math.min(1, (metresAt(distanceM) - startM) / (endM - startM))) * lengthM;
    for (const stop of stops.slice(stations.length ? 1 : 0)) {
      stations.push({ ...stop, distanceM: place(stop.distanceM), scheduledS: ride.stations[stations.length].scheduledS });
    }
    for (const range of donor.tunnelRanges ?? []) {
      const [from, to] = [place(range.startM), place(range.endM)];
      if (to - from < 1) continue;
      const last = tunnelRanges.at(-1);
      if (last && from - last.endM < JOINT_M) last.endM = round(to);
      else tunnelRanges.push({ startM: round(from), endM: round(to) });
    }
    first += piece.length - 1;
  }
  return {
    ...ride, stations, controlPoints, tunnelRanges,
    routeLengthM: along.at(-1),
    geoPoints: points.map(({ geo }) => geo),
    elevationDatumM: round(datum),
    surfaceHeightsM: points.map(({ surface }) => round(surface - datum)),
    tunnelMask: points.map(({ tunnel }) => tunnel),
    bridgeMask: points.map(({ bridge }) => bridge)
  };
}

const gap = (a, b) => Math.hypot(...a.map((value, axis) => value - b[axis]));
const round = value => Math.round(value * 100) / 100;
const toMetres = ([lat, lon]) => [lon * LON_SCALE, lat * EARTH_M_PER_DEG_LAT];

function toSegment(p, a, b) {
  const dx = b[0] - a[0], dy = b[1] - a[1];
  const t = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy || 1)));
  return Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy);
}
