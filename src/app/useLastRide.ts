import { useEffect } from 'react';
import type { DemoRoute } from '../route';
import type { SimulatorUiSnapshot } from '../features/simulation/SimulatorSnapshotStore';
import type { AppState } from './AppState';
import { writeLastRide } from './lastRide';

/** Remembers the current ride stop by stop, so the next visit opens on it. */
export function useLastRide(state: AppState, ready: boolean, route: DemoRoute | undefined, snapshot: SimulatorUiSnapshot): void {
  // Between a selection and its new world the snapshot still describes the old ride.
  const current = ready && !state.realtimeRoute && route?.id === state.selectedRouteId
    && snapshot.line === route.line && snapshot.destination === route.destination;
  // A finished ride starts over; its last stop is no place to board.
  const station = route && snapshot.stationIndex < route.stations.length - 1 ? snapshot.stationIndex : 0;
  useEffect(() => {
    if (!current) return;
    writeLastRide({
      city: state.selectedCityId,
      transport: state.selectedTransportMode,
      route: state.selectedRouteId,
      from: state.selectedStartStation,
      station,
      camera: state.selectedCameraMode
    });
  }, [current, station, state.selectedCityId, state.selectedTransportMode, state.selectedRouteId, state.selectedStartStation, state.selectedCameraMode]);
}
