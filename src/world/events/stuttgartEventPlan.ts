import type { EventChoice } from '../../app/types';
import type { DemoRoute } from '../../route';

export type FairSeason = 'spring' | 'volksfest';
export type ActiveEvents = { fair?: FairSeason; matchDay: boolean; tunnelCar: boolean; horse: boolean };
export type Range = { startM: number; endM: number };

const DAY_MS = 86_400_000;
const SURPRISE_CHANCE = 0.1;

/** First day of `month` that falls on `weekday` on or after `from`. */
function dayFrom(year: number, month: number, from: number, weekday: number): number {
  const first = Date.UTC(year, month, from);
  return first + ((weekday - new Date(first).getUTCDay() + 7) % 7) * DAY_MS;
}

/**
 * The spring festival opens on the third Saturday in April for 23 days, the Volksfest on the Friday
 * between 22 and 28 September for 17 days. This matches the published dates of both for 2024 to 2027 as far as known.
 */
export function fairOn(date: Date): FairSeason | undefined {
  const year = date.getFullYear();
  const today = Date.UTC(year, date.getMonth(), date.getDate());
  const during = (start: number, days: number) => today >= start && today < start + days * DAY_MS;
  if (during(dayFrom(year, 3, 15, 6), 23)) return 'spring';
  if (during(dayFrom(year, 8, 22, 5), 17)) return 'volksfest';
  return undefined;
}

/** Saturdays of the football season. The app knows no fixtures, so home and away games look the same. */
export function isMatchDay(date: Date): boolean {
  const month = date.getMonth();
  return date.getDay() === 6 && month !== 5 && month !== 6;
}

/** `rolls` are two random numbers per ride, so a surprise stays a surprise but does not come and go. */
export function activeEvents(choice: EventChoice, date: Date, rolls: readonly [number, number]): ActiveEvents {
  switch (choice) {
    case 'spring': case 'volksfest': return { fair: choice, matchDay: false, tunnelCar: false, horse: false };
    case 'match': return { matchDay: true, tunnelCar: false, horse: false };
    case 'surprises': return { matchDay: false, tunnelCar: true, horse: true };
    case 'none': return { matchDay: false, tunnelCar: false, horse: false };
    default: return {
      fair: fairOn(date), matchDay: isMatchDay(date),
      tunnelCar: rolls[0] < SURPRISE_CHANCE, horse: rolls[1] < SURPRISE_CHANCE
    };
  }
}

export type TunnelCarPlan = {
  /** Whether the ride goes the same way as the car did, from Olgaeck towards the north. */
  sameWay: boolean;
  /** Where the car broke down; absent on lines that turn off before. */
  strandedM?: number;
  /** Stretch on which the car is seen driving; absent when the ride meets the stranded car first. */
  drive?: { olgaeckM: number; hauptbahnhofM: number };
  /** Tunnel closed for oncoming services. */
  closed: Range;
};

const TUNNEL_LINES = new Set(['U5', 'U6', 'U7', 'U12', 'U15']);
/** From the middle of Stadtbibliothek station back into the tunnel towards Hauptbahnhof. */
const STRANDED_BEFORE_STOP_M = 135;
/** Oncoming trains stay visible until they are well inside the closed tunnel. */
const PORTAL_MARGIN_M = 70;

const stopAt = (route: DemoRoute, name: string) => route.stations.find(station => station.name.startsWith(name))?.distanceM;

/** The estate car that turned into the Stadtbahn tunnel at Olgaeck on 19 December 2026 and got stuck before Stadtbibliothek. */
export function tunnelCarPlan(route: DemoRoute): TunnelCarPlan | undefined {
  if (route.transportMode !== 'stadtbahn' || !TUNNEL_LINES.has(route.line)) return undefined;
  const olgaeckM = stopAt(route, 'Olgaeck'), hauptbahnhofM = stopAt(route, 'Hauptbf');
  if (olgaeckM === undefined || hauptbahnhofM === undefined) return undefined;
  const sameWay = olgaeckM < hauptbahnhofM;
  const tunnel = route.tunnelRanges?.find(range => range.startM < hauptbahnhofM && range.endM > hauptbahnhofM);
  if (!tunnel) return undefined;
  const library = stopAt(route, 'Stadtbibliothek');
  const strandedM = library === undefined ? undefined : library + (sameWay ? -1 : 1) * STRANDED_BEFORE_STOP_M;
  return {
    sameWay, strandedM,
    // Coming from the library the ride has already passed the broken-down car.
    drive: sameWay || strandedM === undefined ? { olgaeckM, hauptbahnhofM } : undefined,
    closed: { startM: tunnel.startM + PORTAL_MARGIN_M, endM: tunnel.endM - PORTAL_MARGIN_M }
  };
}

const HORSE_STOP = 'Fellbach Schwabenlandhalle';
const HORSE_RIDES_STOPS = 2;

/** The horse waits on the platform in Fellbach and rides along for up to two stops. */
export function horsePlan(route: DemoRoute): { boardsAt: number; leavesAt: number } | undefined {
  if (route.transportMode !== 'stadtbahn' || route.line !== 'U1') return undefined;
  const boardsAt = route.stations.findIndex(station => station.name === HORSE_STOP);
  if (boardsAt < 0 || boardsAt === route.stations.length - 1) return undefined;
  return { boardsAt, leavesAt: Math.min(boardsAt + HORSE_RIDES_STOPS, route.stations.length - 1) };
}

const MATCH_LINES = new Set(['U11', 'U19']);
const MATCH_STOPS = ['NeckarPark', 'Neckarpark', 'Cannstatter Wasen', 'Mercedesstraße', 'Bad Cannstatt', 'Hauptbf', 'Hauptbahnhof'];

/** Stops where fans wait: everywhere on the stadium lines, near the stadium and at Hauptbahnhof on the others. */
export function matchDayStops(route: DemoRoute): number[] {
  if (route.transportMode !== 'stadtbahn' && route.transportMode !== 's-bahn') return [];
  return route.stations.flatMap((station, index) =>
    MATCH_LINES.has(route.line) || MATCH_STOPS.some(name => station.name.startsWith(name)) ? [index] : []);
}

export const ridesToStadium = (route: DemoRoute): boolean => MATCH_LINES.has(route.line);
