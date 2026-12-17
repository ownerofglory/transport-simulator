import { MathUtils } from 'three';
import type { DemoRoute } from '../../route';

// Extend paving under both platform approaches.
export const APPROACH_M = 53;

export type DetailSection = { startM: number; endM: number; streetRunning?: boolean };

export function betweenStops(route: DemoRoute, a: string, b: string): DetailSection | undefined {
  const first = route.stations.findIndex(s => s.name === a);
  const second = route.stations.findIndex(s => s.name === b);
  if (first < 0 || second < 0 || first === second) return;
  const startM = route.stations[Math.min(first, second)].distanceM;
  const endM = route.stations[Math.max(first, second)].distanceM;
  if (endM > startM && endM <= route.routeLengthM) return { startM, endM };
}

export function detailWeight(section: DetailSection | undefined, distanceM: number): number {
  if (!section) return 0;
  const outsideM = Math.max(section.startM - distanceM, distanceM - section.endM);
  return 1 - MathUtils.smoothstep(outsideM, 0, 80);
}
