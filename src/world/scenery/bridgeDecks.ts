import type { DemoRoute } from '../../route';
import decks from './bridge-decks.json';

type DeckRoute = Pick<DemoRoute, 'line' | 'routeLengthM' | 'geoPoints' | 'controlPoints'>;

// The feed holds the axis points exactly (tools/fix-bridge-decks.mjs), so this only allows for rounding.
const SAME_POINT_DEG = 2e-6;

/** Where a route runs on a modelled bridge, in metres along the route. Journeys that end before the bridge have none. */
export function bridgeDeckSpans(route: DeckRoute): { startM: number; endM: number }[] {
  const { geoPoints, controlPoints } = route;
  if (!geoPoints?.length) return [];
  return decks.filter(bridge => bridge.lines.includes(route.line)).flatMap(({ axis, deck }) => {
    const ends = deck.map(i => geoPoints.findIndex(([lat, lon]) =>
      Math.abs(lat - axis[i][0]) < SAME_POINT_DEG && Math.abs(lon - axis[i][1]) < SAME_POINT_DEG));
    if (ends.includes(-1)) return [];
    const travelled = [0];
    for (let i = 1; i < controlPoints.length; i++) {
      travelled.push(travelled[i - 1] + Math.hypot(...controlPoints[i].map((v, a) => v - controlPoints[i - 1][a])));
    }
    const scale = route.routeLengthM / (travelled.at(-1) || 1);
    const [a, b] = ends.map(i => travelled[i] * scale).sort((p, q) => p - q);
    return [{ startM: a, endM: b }];
  });
}
