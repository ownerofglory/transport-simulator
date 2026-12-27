// @vitest-environment jsdom

import { beforeEach, describe, expect, it } from 'vitest';
import { LAST_RIDE_STORAGE_KEY, readLastRide, resolveStartRide, writeLastRide, type LastRide } from './lastRide';

const saved: LastRide = { city: 'zurich', transport: 'tram', route: 'r4', from: 2, station: 7, camera: 'cab' };

describe('last ride', () => {
  beforeEach(() => window.localStorage.clear());

  it('round-trips and rejects damaged entries', () => {
    expect(readLastRide()).toBeNull();
    writeLastRide(saved);
    expect(readLastRide()).toEqual(saved);
    window.localStorage.setItem(LAST_RIDE_STORAGE_KEY, '{"city":"zurich","station":-1}');
    expect(readLastRide()).toBeNull();
    window.localStorage.setItem(LAST_RIDE_STORAGE_KEY, 'not json');
    expect(readLastRide()).toBeNull();
  });

  it('opens the default ride on a first visit', () => {
    expect(resolveStartRide({}, null)).toEqual({ start: {}, resumed: false });
  });

  it('resumes at the last stop reached, in the same view', () => {
    expect(resolveStartRide({}, saved)).toEqual({
      start: { city: 'zurich', transportMode: 'tram', routeId: 'r4', startStationIndex: 7, cameraMode: 'cab' },
      resumed: true
    });
  });

  it('lets a shared link win', () => {
    const link = { city: 'ulm', transportMode: 'tram', routeId: 'r1', startStationIndex: 3 };
    expect(resolveStartRide(link, saved)).toEqual({ start: link, resumed: false });
    expect(resolveStartRide({ city: 'ulm' }, saved).resumed).toBe(false);
    // The same line shared from another stop is still somebody else's ride.
    const sameLine = { city: 'zurich', transportMode: 'tram', routeId: 'r4', startStationIndex: 5 };
    expect(resolveStartRide(sameLine, saved)).toEqual({ start: sameLine, resumed: false });
  });

  it('treats our own reloaded address as the last ride', () => {
    const own = { city: 'zurich', transportMode: 'tram', routeId: 'r4', startStationIndex: 2, season: 'winter' as const };
    expect(resolveStartRide(own, saved)).toMatchObject({ start: { startStationIndex: 7, season: 'winter' }, resumed: true });
  });
});
