import type { DemoRoute } from '../../route';
import type { SimulatorState } from '../../simulator/simulator-types';
import { composeStopAnnouncement } from './stopAnnouncement';
import { buildLineGraph, type LineGraph } from './transfers';
import type { AnnouncementProfile, AnnouncementSentence } from './types';

/** Share of the way to the next stop after which it is announced. */
const ANNOUNCE_AT = 0.75;

export interface AnnouncementOutput {
  /** Fetches the clips ahead of time so speech starts on cue. */
  prepare(profile: AnnouncementProfile, sentences: AnnouncementSentence[]): void;
  play(profile: AnnouncementProfile, sentences: AnnouncementSentence[]): void;
  stop(): void;
}

type Trip = { route: DemoRoute; startIndex: number; profile: AnnouncementProfile; graph: LineGraph };

/** Announces each stop once per trip, driven by the simulator state every frame. */
export class StopAnnouncer {
  private trip: Trip | null = null;
  private leg = -1;
  private pending: AnnouncementSentence[] | null = null;

  constructor(private readonly output: AnnouncementOutput) {}

  /** Begins a trip, or silences the announcer when the city has no voice for this mode. */
  start(route: DemoRoute, networkRoutes: readonly DemoRoute[], startIndex: number, profile?: AnnouncementProfile): void {
    this.output.stop();
    this.leg = -1;
    this.pending = null;
    // Only scheduled GTFS trips end where the service does; realtime legs stop at the rider's exit.
    this.trip = profile && route.tripId
      ? { route, startIndex, profile, graph: buildLineGraph(networkRoutes) }
      : null;
  }

  update(state: Pick<SimulatorState, 'stationIndex' | 'distanceM' | 'dwelling' | 'tripComplete'>): void {
    if (!this.trip || state.dwelling || state.tripComplete) return;
    const { route, startIndex, profile, graph } = this.trip;
    const from = route.stations[state.stationIndex];
    const to = route.stations[state.stationIndex + 1];
    if (!from || !to) return;
    if (this.leg !== state.stationIndex) {
      this.leg = state.stationIndex;
      this.pending = composeStopAnnouncement(route, this.leg + 1, startIndex, graph, profile);
      this.output.prepare(profile, this.pending);
    }
    if (!this.pending || state.distanceM < from.distanceM + (to.distanceM - from.distanceM) * ANNOUNCE_AT) return;
    this.output.play(profile, this.pending);
    this.pending = null;
  }
}
