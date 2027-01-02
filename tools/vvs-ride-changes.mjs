// Compares the rides of a new timetable with the current ones.

import { RAIL_COURSE_M, assembleRide } from './vvs-track-reuse.mjs';

const BUS_COURSE_M = 15;
const LENGTH_M = 30;
// Rail stops stay where their models stand, even if VVS moves the point along the platform.
const RAIL_STOP_M = 30;
const BUS_STOP_M = 15;
const EARTH_M_PER_DEG_LAT = 111_320;

/**
 * Pairs every new ride with the current one that has the same stops and course.
 *
 * `rides` are the new rides in order. `kept` rides have their whole track from the current one, `joined` rides are put
 * together from several current tracks, and `rebuilt` ones have none yet. `newShapes` tells that kept rides refer to
 * other GTFS shapes than before, which live vehicles are matched by.
 */
export function compareRides(current, next, shapes, isBus) {
  const candidates = new Map();
  for (const ride of current) candidates.set(stopKey(ride), [...candidates.get(stopKey(ride)) ?? [], ride]);
  const used = new Set();
  let newShapes = false;
  const rides = next.map(ride => {
    const match = (candidates.get(stopKey(ride)) ?? []).find(old => !used.has(old) && sameCourse(old, ride, shapes[ride.shapeId], isBus));
    if (!match) {
      const joined = isBus ? undefined : assembleRide(ride, current, shapes[ride.shapeId]);
      return { ride: joined ?? ride, kept: false, joined: !!joined };
    }
    used.add(match);
    newShapes ||= match.shapeId !== ride.shapeId;
    return { ride: refresh(match, ride), kept: true };
  });
  // A ride that is new must not take the address of one that is kept.
  const ids = new Set(rides.filter(({ kept }) => kept).map(({ ride }) => ride.id));
  for (const { ride, kept } of rides) {
    if (kept) continue;
    const base = ride.id;
    for (let n = 2; ids.has(ride.id); n++) ride.id = `${base}-${n}`;
    ids.add(ride.id);
  }
  const only = test => rides.filter(test).map(({ ride }) => ride);
  return {
    rides, joined: only(({ joined }) => joined), rebuilt: only(({ kept, joined }) => !kept && !joined),
    removed: current.filter(ride => !used.has(ride)), newShapes
  };
}

const stopKey = ride => [ride.line, ...ride.stations.map(stop => stop.name)].join('|');

/** The current ride with everything that the timetable owns taken from the new one. */
function refresh(old, { source, routeId, tripId, shapeId, destination, description, color, textColor, stations }) {
  return {
    ...old, source, routeId, tripId, shapeId, destination, description, color, textColor,
    stations: old.stations.map((stop, i) => ({ ...stop, scheduledS: stations[i].scheduledS }))
  };
}

function sameCourse(old, ride, shape, isBus) {
  const metres = metresFrom(old.geoPoints[0]);
  const stopM = isBus ? BUS_STOP_M : RAIL_STOP_M;
  if (old.stations.some((stop, i) => distance(metres([stop.lat, stop.lon]), metres([ride.stations[i].lat, ride.stations[i].lon])) > stopM)) return false;
  const courseM = isBus ? BUS_COURSE_M : RAIL_COURSE_M;
  const course = shape.map(metres), points = old.geoPoints.map(metres);
  // The length of a bus ride in the feed is that of the drawn curve, so there the points are measured instead.
  const longer = isBus ? length(points) - length(course) : old.routeLengthM - ride.routeLengthM;
  if (Math.abs(longer) > LENGTH_M) return false;
  return points.every(point => course.some((to, i) => i && toSegment(point, course[i - 1], to) <= courseM));
}

function metresFrom([lat0, lon0]) {
  const lonScale = Math.cos((lat0 * Math.PI) / 180) * EARTH_M_PER_DEG_LAT;
  return ([lat, lon]) => [(lon - lon0) * lonScale, (lat - lat0) * EARTH_M_PER_DEG_LAT];
}

const distance = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
const length = points => points.reduce((sum, point, i) => i ? sum + distance(points[i - 1], point) : 0, 0);

function toSegment(p, a, b) {
  const dx = b[0] - a[0], dy = b[1] - a[1];
  const t = Math.max(0, Math.min(1, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / (dx * dx + dy * dy || 1)));
  return Math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy);
}
