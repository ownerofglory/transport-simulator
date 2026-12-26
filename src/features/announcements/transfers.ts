import type { DemoRoute } from '../../route';

/** line → stop name → names of the stops directly before or after it, over all GTFS variants. */
export type LineGraph = ReadonlyMap<string, ReadonlyMap<string, ReadonlySet<string>>>;

export function buildLineGraph(routes: readonly DemoRoute[]): LineGraph {
  const graph = new Map<string, Map<string, Set<string>>>();
  for (const { line, stations } of routes) {
    let stops = graph.get(line);
    if (!stops) graph.set(line, stops = new Map());
    stations.forEach(({ name }, i) => {
      let neighbours = stops.get(name);
      if (!neighbours) stops.set(name, neighbours = new Set());
      if (i > 0) neighbours.add(stations[i - 1].name);
      if (i < stations.length - 1) neighbours.add(stations[i + 1].name);
    });
  }
  return graph;
}

/**
 * Lines to announce as a transfer at one stop of a trip.
 *
 * Sharing a stop is not enough: a line running alongside for several stops is
 * announced once per shared stretch. That is where it joins, or, when the trip
 * already began alongside it, the last shared stop before it turns away.
 */
export function transferLines(
  route: DemoRoute, stopIndex: number, startIndex: number, graph: LineGraph, eventLines: readonly string[] = []
): string[] {
  const names = route.stations.map((station) => station.name);
  const lines: string[] = [];
  for (const [line, stops] of graph) {
    if (line === route.line || eventLines.includes(line) || !stops.has(names[stopIndex])) continue;
    const linked = (a: number, b: number) => !!stops.get(names[a])?.has(names[b]);
    let first = stopIndex;
    while (first > startIndex && linked(first, first - 1)) first--;
    let last = stopIndex;
    while (last < names.length - 1 && linked(last, last + 1)) last++;
    // Changing only helps where the other line reaches a stop this one does not go to next.
    const branches = (i: number) =>
      [...stops.get(names[i])!].some((name) => name !== names[i - 1] && name !== names[i + 1]);
    const anchor = first > startIndex && branches(first) ? first : branches(last) ? last : -1;
    if (anchor === stopIndex) lines.push(line);
  }
  return lines.sort((a, b) => a.localeCompare(b, 'de', { numeric: true }));
}
