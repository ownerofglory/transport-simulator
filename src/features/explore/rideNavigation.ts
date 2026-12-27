import type { DemoRoute } from '../../route';

export type LineEntry = { line: string; color?: string; routes: DemoRoute[] };

const byLine = new Intl.Collator('en', { numeric: true, sensitivity: 'base' });

/** Groups a mode's routes (directions and short runs) by line, in natural order. */
export function groupLines(routes: readonly DemoRoute[]): LineEntry[] {
  const lines = new Map<string, LineEntry>();
  for (const route of routes) {
    const entry = lines.get(route.line);
    if (entry) entry.routes.push(route);
    else lines.set(route.line, { line: route.line, color: route.color, routes: [route] });
  }
  return [...lines.values()].sort((a, b) => byLine.compare(a.line, b.line));
}

/** The line's fullest run; the feed's first one wins a tie. */
export function mainRoute(entry: LineEntry): DemoRoute {
  return entry.routes.reduce((best, route) => (route.stations.length > best.stations.length ? route : best));
}

export function stepLine(lines: readonly LineEntry[], line: string, step: 1 | -1): LineEntry | undefined {
  if (!lines.length) return undefined;
  const index = lines.findIndex((entry) => entry.line === line);
  return lines[(Math.max(0, index) + step + lines.length) % lines.length];
}

/** The same line's run in the other direction, preferring the exact reverse. */
export function oppositeRoute(routes: readonly DemoRoute[], route: DemoRoute): DemoRoute | undefined {
  const first = route.stations[0]?.name;
  const last = route.stations.at(-1)?.name;
  if (first === last) return undefined;
  const score = (other: DemoRoute) =>
    (other.stations[0]?.name === last ? 2 : 0) + (other.stations.at(-1)?.name === first ? 1 : 0);
  let best: DemoRoute | undefined;
  for (const other of routes) {
    if (other.id === route.id || other.line !== route.line || !score(other)) continue;
    // Sharing only one end can still mean the same direction, just a shorter run.
    if (!runsAgainst(other, route)) continue;
    if (!best || score(other) > score(best)
      || (score(other) === score(best) && other.stations.length > best.stations.length)) best = other;
  }
  return best;
}

function runsAgainst(a: DemoRoute, b: DemoRoute): boolean {
  const order = new Map(b.stations.map((station, index) => [station.name, index]));
  const shared = a.stations.map((station) => order.get(station.name)).filter((index) => index !== undefined);
  return shared.length < 2 || shared[0]! > shared.at(-1)!;
}

/** Where to board `route` at a named stop; the last stop is no place to start. */
export function boardingIndex(route: DemoRoute, stationName: string | undefined): number {
  const index = route.stations.findIndex((station) => station.name === stationName);
  return index > 0 && index < route.stations.length - 1 ? index : 0;
}

export type LineMatch = { entry: LineEntry; route: DemoRoute; stationIndex: number };

/** Finds lines by name, or by a stop they serve; a stop match boards there. */
export function searchLines(lines: readonly LineEntry[], query: string): LineMatch[] {
  const text = query.trim().toLowerCase();
  return lines.flatMap((entry): LineMatch[] => {
    if (!text || entry.line.toLowerCase().includes(text)) return [{ entry, route: mainRoute(entry), stationIndex: 0 }];
    const candidates = [mainRoute(entry), ...entry.routes];
    for (const route of candidates) {
      const stop = route.stations.find((station) => station.name.toLowerCase().includes(text));
      if (stop) return [{ entry, route, stationIndex: boardingIndex(route, stop.name) }];
    }
    return [];
  });
}

/**
 * At a route's first stop the outside camera sits behind the start of the
 * route. When that start is in a tunnel there is nothing to see out there.
 */
export function startsUnderground(route: DemoRoute, stationIndex: number): boolean {
  return stationIndex === 0 && !!route.tunnelRanges?.some((range) => range.startM <= 0 && range.endM > 0);
}

export function formatDistance(metres: number): string {
  if (metres >= 1000) return `${(metres / 1000).toFixed(1)} km`;
  return `${Math.max(0, Math.round(metres / 10) * 10)} m`;
}

/** GTFS colours are not always readable together, so the ink is derived. */
export function lineColors(color: string | undefined): { background: string; color: string } {
  const background = /^#[0-9a-f]{6}$/i.test(color ?? '') ? color! : '#ffdf00';
  const [r, g, b] = [1, 3, 5].map((at) => {
    const value = parseInt(background.slice(at, at + 2), 16) / 255;
    return value <= 0.03928 ? value / 12.92 : ((value + 0.055) / 1.055) ** 2.4;
  });
  // 0.179 is where black and white reach equal WCAG contrast.
  return { background, color: 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.179 ? '#14171a' : '#ffffff' };
}
