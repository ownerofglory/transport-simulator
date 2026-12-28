import type { CityDefinition } from '../../cities';
import type { VehicleKind } from '../../domain/transport';
import { isStuttgartOldtimerRouteId } from '../../domain/heritage';
import {
  BW_MIREO_DESIGN_ID,
  defaultInteriorCameraProfile,
  defaultLineAccentColor,
  resolveFormation,
  type VehicleDefinition
} from '../../vehicles/VehicleDefinition';
import type { LiveMode, LiveVehicle } from './liveTypes';

export const STUTTGART_ZACKE_ROUTE_ID = 'de:vvs:21010_:';

// The feed's fallback route type is 'bus' for these railways. Match the GTFS
// routes themselves so a replacement bus with the same line still uses a bus.
function stuttgartMountainRailway(vehicle: LiveVehicle, city: CityDefinition | undefined): VehicleKind | undefined {
  if (city?.id !== 'stuttgart') return;
  if (vehicle.routeId === STUTTGART_ZACKE_ROUTE_ID) return 'zacke';
  if (vehicle.routeId === 'de:vvs:21020_:') return 'seilbahn';
}

// Maps a live traffic mode to a vehicle kind. Light-rail/tram share the Stadtbahn
// body; s-bahn/rail share the S-Bahn body.
function liveModeToKind(mode: LiveMode | undefined): VehicleKind {
  if (mode === 'bus') return 'bus';
  if (mode === 's-bahn' || mode === 'rail') return 's-bahn';
  return 'stadtbahn';
}

/**
 * Resolves a live vehicle into the same {@link VehicleDefinition} the simulator's
 * route resolver produces for the equivalent vehicle. It reads the vehicle's kind's
 * mode from the city so design id, interior-camera profile and accent match the
 * simulator; only when no city is available does it fall back to per-kind defaults.
 */
export function resolveLiveVehicleDefinition(vehicle: LiveVehicle, city: CityDefinition | undefined): VehicleDefinition {
  // Identify heritage runs by their feed IDs even when the realtime feed marks them as buses.
  const heritageMode = city?.id === 'stuttgart' && isStuttgartOldtimerRouteId(vehicle.routeId)
    ? city.transportModes.find(mode => mode.id === 'oldtimer') : undefined;
  const kind = heritageMode?.vehicleKind ?? stuttgartMountainRailway(vehicle, city) ?? liveModeToKind(vehicle.mode);
  const preferredMode = vehicle.mode === 'light-rail' ? 'stadtbahn' : vehicle.mode;
  const mode = heritageMode ?? city?.transportModes.find(m => m.id === preferredMode && m.vehicleKind === kind)
    ?? city?.transportModes.find(m => m.vehicleKind === kind);
  const line = vehicle.line ?? '';
  const regionalFallback = city?.id === 'stuttgart' && vehicle.mode === 'rail' &&
    /^(?:MEX|RE|RB)(?=\s|\d|$)/i.test(line.trim());
  return {
    cityId: city?.id,
    modeId: mode?.id ?? kind,
    vehicleKind: kind,
    vehicleDesignId: city?.vehicleDesignId ?? (regionalFallback ? BW_MIREO_DESIGN_ID : mode?.vehicleDesignId),
    interiorCameraProfile: mode?.interiorCameraProfile ?? defaultInteriorCameraProfile(kind),
    ...(kind === 'seilbahn' ? { funicularFacesBackward: /südheimer/i.test(vehicle.direction ?? '') } : {}),
    line,
    destination: vehicle.direction ?? '',
    lineAccentColor: regionalFallback ? '#f2d21b' : mode?.lineAccentColor ?? defaultLineAccentColor(kind),
    formation: resolveFormation(kind, line, city?.id)
  };
}
