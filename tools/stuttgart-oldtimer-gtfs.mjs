export function isStuttgartOldtimerRoute(route, agencyName) {
  return ['21', '23'].includes(route.route_short_name) &&
    /^(Straßenbahnwelt Stuttgart|Museumsstraßenbahn\s*\(SHB\))$/i.test(agencyName?.trim() ?? '');
}
