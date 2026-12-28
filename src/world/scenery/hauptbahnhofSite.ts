import type { GeoPoint } from '../../landmarks';
import type { DemoRoute } from '../../route';
import site from './hauptbahnhof-site.json';

/** Metres in the station frame: x along the façade towards the park, y along the tracks out of town. */
export type SitePoint = { x: number; y: number };

const M_PER_DEG = 111_320;
const [EAST, NORTH] = site.tracksEastNorth;
const LON_SCALE = M_PER_DEG * Math.cos(site.center.lat * Math.PI / 180);
const [TRACKS_X0, TRACKS_X1, TRACKS_Y0, TRACKS_Y1] = site.areas[3];
// Trains leave the level of the platforms for the rough terrain of the app over this distance.
const TRACK_BLEND_M = 160;
// Platform 3/4, beside the S-Bahn ramp, ends here.
const S_BAHN_RAMP_M = 430;
const STREET_REACH_M = 30;
// Some stored route heights are far off the terrain. The station cannot meet both.
const MAX_ROUTE_OFFSET_M = 12;
const RAIL_CLEARANCE_M = 0.25;
const TRACK_BED_M = 3.9;

export const HAUPTBAHNHOF_SITE = site;

export function toSite({ lat, lon }: GeoPoint): SitePoint {
  const east = (lon - site.center.lon) * LON_SCALE, north = (lat - site.center.lat) * M_PER_DEG;
  return { x: east * NORTH - north * EAST, y: east * EAST + north * NORTH };
}

export function fromSite({ x, y }: SitePoint): GeoPoint {
  return {
    lat: site.center.lat + (y * NORTH - x * EAST) / M_PER_DEG,
    lon: site.center.lon + (x * NORTH + y * EAST) / LON_SCALE
  };
}

export function insideSite({ x, y }: SitePoint): boolean {
  return site.areas.some(([x0, x1, y0, y1]) => x > x0 && x < x1 && y > y0 && y < y1);
}

function fall({ x, y }: SitePoint): number {
  const { alongTracks, alongTracksFromM, towardsPark, towardsParkFromM } = site.fall;
  return alongTracks * Math.max(0, y - alongTracksFromM) + towardsPark * Math.max(0, x - towardsParkFromM);
}

const smoothstep = (from: number, to: number, value: number) => {
  const t = Math.min(1, Math.max(0, (value - from) / (to - from)));
  return t * t * (3 - 2 * t);
};

/** Ground of the model above the street in front of the station, as laid out in the Blender scene. */
export function siteGroundM(point: SitePoint): number {
  const { x, y } = point;
  const level = x < -97 ? 4.95 * smoothstep(25, 138, y)
    : y > 142.9 && x < 82.5 ? TRACK_BED_M
      : -0.9 * smoothstep(95, 200, x) - 0.8 * smoothstep(230, 330, x);
  return level - fall(point);
}

/** Rail height above the street, and how far the model decides it there. */
export function siteRail(point: SitePoint): { heightM: number; weight: number } | undefined {
  const { x, y } = point;
  if (x < TRACKS_X0 || x > TRACKS_X1 || y < TRACKS_Y0 - 20 || y > TRACKS_Y1 + TRACK_BLEND_M) return undefined;
  return { heightM: site.railTopM - fall(point), weight: 1 - smoothstep(TRACKS_Y1, TRACKS_Y1 + TRACK_BLEND_M, y) };
}

type FittedRoute = Pick<DemoRoute, 'routeLengthM' | 'tunnelRanges'>;

/**
 * Height of the station's street in a world whose heights follow one route. Undefined where the route runs through
 * the model or its stored heights contradict the terrain.
 */
export function streetHeightForRoute(
  route: FittedRoute, geo: readonly GeoPoint[], surfaceHeightAt: (t: number) => number, terrainStreetM: number
): number | undefined {
  const points = geo.map(toSite);
  const distances = [0];
  for (let i = 1; i < points.length; i++) {
    distances.push(distances[i - 1] + Math.hypot(points[i].x - points[i - 1].x, points[i].y - points[i - 1].y));
  }
  const total = distances.at(-1) || 1;
  const rails: number[] = [], streets: number[] = [];
  for (let i = 1; i < points.length; i++) {
    const a = points[i - 1], b = points[i];
    if (Math.min(Math.hypot(a.x, a.y), Math.hypot(b.x, b.y)) > 1500 + distances[i] - distances[i - 1]) continue;
    const steps = Math.max(1, Math.ceil((distances[i] - distances[i - 1]) / 10));
    for (let step = 0; step < steps; step++) {
      const mix = step / steps;
      const point = { x: a.x + (b.x - a.x) * mix, y: a.y + (b.y - a.y) * mix };
      const t = (distances[i - 1] + (distances[i] - distances[i - 1]) * mix) / total;
      const along = t * route.routeLengthM;
      if (route.tunnelRanges?.some(range => along >= range.startM && along <= range.endM)) continue;
      const rail = siteRail(point);
      if (rail && point.y <= TRACKS_Y1) {
        if (point.y < S_BAHN_RAMP_M) return undefined;
        rails.push(surfaceHeightAt(t) - rail.heightM - RAIL_CLEARANCE_M);
      } else if (point.x > -100 && point.x < 90 && point.y < -46 && point.y > -46 - STREET_REACH_M) {
        streets.push(surfaceHeightAt(t));
      }
    }
  }
  const height = rails.length ? Math.min(...rails)
    : streets.length ? streets.reduce((sum, value) => sum + value, 0) / streets.length : terrainStreetM;
  return Math.abs(height - terrainStreetM) <= MAX_ROUTE_OFFSET_M ? height : undefined;
}
