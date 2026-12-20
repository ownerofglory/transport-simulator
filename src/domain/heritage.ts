export const STUTTGART_OLDTIMER_WIRE_HEIGHT_M = 5.5;

export function isStuttgartOldtimerRouteId(routeId: string | undefined): boolean {
  return /^de:vvs:6202[13]_:$/.test(routeId ?? '');
}
