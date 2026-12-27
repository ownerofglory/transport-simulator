import type { CameraMode } from '../world/CameraController';
import type { AppUrlState } from './AppUrlState';

export const LAST_RIDE_STORAGE_KEY = 'transit-simulator:last-ride:v1';

/** The ride a returning visitor picks up again. */
export type LastRide = {
  city: string;
  transport: string;
  route: string;
  /** Start stop as written to the URL; tells our own reloaded URL from a shared link. */
  from: number;
  /** Last stop reached. */
  station: number;
  camera: CameraMode;
};

const CAMERAS: readonly string[] = ['chase', 'passenger', 'cab'] satisfies CameraMode[];
const isIndex = (value: unknown): value is number => Number.isInteger(value) && (value as number) >= 0;

export function readLastRide(): LastRide | null {
  try {
    const ride = JSON.parse(window.localStorage.getItem(LAST_RIDE_STORAGE_KEY) ?? 'null') as LastRide | null;
    const valid = ride && [ride.city, ride.transport, ride.route].every((value) => typeof value === 'string' && value)
      && isIndex(ride.from) && isIndex(ride.station) && CAMERAS.includes(ride.camera);
    return valid ? ride : null;
  } catch {
    return null;
  }
}

export function writeLastRide(ride: LastRide): void {
  try {
    window.localStorage.setItem(LAST_RIDE_STORAGE_KEY, JSON.stringify(ride));
  } catch {
    // Private browsing or a full store: the next visit simply opens the default ride.
  }
}

/**
 * Decides which ride opens. A link naming another ride always wins; the address
 * bar also carries the current ride, so reloading that URL resumes at the last
 * stop instead of jumping back to where the ride began.
 */
export function resolveStartRide(
  url: Partial<AppUrlState>,
  saved: LastRide | null
): { start: Partial<AppUrlState>; resumed: boolean } {
  if (!saved || url.realtime) return { start: url, resumed: false };
  const namesRide = !!(url.city || url.transportMode || url.routeId);
  const isSavedRide = url.city === saved.city && url.transportMode === saved.transport
    && url.routeId === saved.route && (url.startStationIndex ?? 0) === saved.from;
  if (namesRide && !isSavedRide) return { start: url, resumed: false };
  return {
    start: {
      ...url,
      city: saved.city,
      transportMode: saved.transport,
      routeId: saved.route,
      startStationIndex: saved.station,
      cameraMode: url.cameraMode ?? saved.camera
    },
    resumed: true
  };
}
