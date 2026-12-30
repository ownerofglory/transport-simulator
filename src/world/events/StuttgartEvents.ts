import * as THREE from 'three';
import type { EventChoice } from '../../app/types';
import { HorsePassenger } from './HorsePassenger';
import { MatchDay } from './MatchDay';
import { TunnelCar } from './TunnelCar';
import { WasenFair } from './WasenFair';
import { activeEvents, horsePlan, matchDayStops, ridesToStadium, tunnelCarPlan, type ActiveEvents, type FairSeason } from './stuttgartEventPlan';
import type { CityEvents, CityEventsContext, CityEventsFrame } from './types';

type Piece = { root: THREE.Object3D; update(frame: CityEventsFrame): void; setDaylightFactor?(daylight: number): void; dispose(): void };

/** Fairs, match days and two surprises from the local news. Each piece loads its model only when the ride gets close. */
export class StuttgartEvents implements CityEvents {
  readonly root = new THREE.Group();
  private readonly rolls: readonly [number, number] = [Math.random(), Math.random()];
  private readonly pieces = new Map<string, Piece>();
  private daylight = 1;

  constructor(private readonly ctx: CityEventsContext, private readonly today = () => new Date()) {
    this.root.name = 'City events';
  }

  setChoice(choice: EventChoice): void {
    const active = activeEvents(choice, this.today(), this.rolls);
    const wanted = this.wanted(active);
    for (const [key, piece] of this.pieces) {
      if (wanted.has(key)) continue;
      piece.dispose();
      this.pieces.delete(key);
    }
    for (const [key, create] of wanted) {
      if (this.pieces.has(key)) continue;
      const piece = create();
      piece.setDaylightFactor?.(this.daylight);
      this.pieces.set(key, piece);
      this.root.add(piece.root);
    }
  }

  setDaylightFactor(daylight: number): void {
    this.daylight = daylight;
    for (const piece of this.pieces.values()) piece.setDaylightFactor?.(daylight);
  }

  update(frame: CityEventsFrame): void {
    for (const piece of this.pieces.values()) piece.update(frame);
  }

  dispose(): void {
    for (const piece of this.pieces.values()) piece.dispose();
    this.pieces.clear();
    this.root.removeFromParent();
  }

  private wanted(active: ActiveEvents): Map<string, () => Piece> {
    const { ctx } = this;
    const wanted = new Map<string, () => Piece>();
    if (active.fair) {
      const season: FairSeason = active.fair;
      wanted.set(`fair ${season}`, () => new WasenFair(ctx, season));
    }
    const stops = active.matchDay ? matchDayStops(ctx.route) : [];
    if (stops.length) wanted.set('match day', () => new MatchDay(ctx, stops, ridesToStadium(ctx.route)));
    const tunnel = active.tunnelCar && tunnelCarPlan(ctx.route);
    if (tunnel) wanted.set('tunnel car', () => new TunnelCar(ctx, tunnel));
    const horse = active.horse && horsePlan(ctx.route);
    if (horse) wanted.set('horse', () => new HorsePassenger(ctx, horse));
    return wanted;
  }
}
