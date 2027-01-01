import type { DemoRoute } from '../route';
import type { CityDefinition } from './types';

/** Credit for street houses built from survey data, on routes that pass within about a kilometre of them. */
export function streetHouseCredit(city: Pick<CityDefinition, 'streetHouseAreas'> | null | undefined, route: DemoRoute): string | undefined {
  return city?.streetHouseAreas?.(route).find(area => area.attribution && route.geoPoints?.some(([lat, lon]) =>
    lat > area.south - 0.01 && lat < area.north + 0.01 && lon > area.west - 0.014 && lon < area.east + 0.014))?.attribution;
}
