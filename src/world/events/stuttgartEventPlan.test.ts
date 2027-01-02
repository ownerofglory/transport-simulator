import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import type { DemoRoute } from '../../route';
import { activeEvents, fairOn, horsePlan, isMatchDay, matchDayStops, tunnelCarPlan } from './stuttgartEventPlan';

const routes = (JSON.parse(readFileSync('public/data/routes-stadtbahn.json', 'utf8')) as { routes: DemoRoute[] }).routes
  .map(route => ({ ...route, transportMode: 'stadtbahn' }) as DemoRoute);
const never = [0.99, 0.99] as const;

describe('Stuttgart event calendar', () => {
  it('follows the published festival dates', () => {
    expect(fairOn(new Date(2027, 3, 16))).toBeUndefined();
    expect(fairOn(new Date(2027, 3, 17))).toBe('spring');
    expect(fairOn(new Date(2027, 4, 9, 23))).toBe('spring');
    expect(fairOn(new Date(2027, 4, 10))).toBeUndefined();
    expect(fairOn(new Date(2026, 8, 24))).toBeUndefined();
    expect(fairOn(new Date(2026, 8, 25))).toBe('volksfest');
    expect(fairOn(new Date(2026, 9, 11))).toBe('volksfest');
    expect(fairOn(new Date(2026, 9, 12))).toBeUndefined();
  });

  it('has match days on Saturdays outside the summer break', () => {
    expect(isMatchDay(new Date(2026, 9, 17))).toBe(true);
    expect(isMatchDay(new Date(2026, 9, 18))).toBe(false);
    expect(isMatchDay(new Date(2026, 6, 4))).toBe(false);
  });

  it('keeps surprises rare unless they are asked for', () => {
    const day = new Date(2027, 0, 13);
    expect(activeEvents('auto', day, never)).toEqual({ fair: undefined, matchDay: false, tunnelCar: false, horse: false });
    expect(activeEvents('auto', day, [0.05, 0.99]).tunnelCar).toBe(true);
    expect(activeEvents('surprises', day, never)).toMatchObject({ tunnelCar: true, horse: true });
    expect(activeEvents('none', new Date(2027, 3, 20), [0, 0])).toEqual({ matchDay: false, tunnelCar: false, horse: false });
  });
});

describe('Car in the tunnel', () => {
  it('appears on exactly the lines through Olgaeck and Hauptbahnhof', () => {
    expect([...new Set(routes.filter(tunnelCarPlan).map(route => route.line))].sort()).toEqual(['U12', 'U15', 'U5', 'U6', 'U7']);
  });

  it('is stuck between Hauptbahnhof and Stadtbibliothek, and only drives on the U12', () => {
    for (const route of routes) {
      const plan = tunnelCarPlan(route);
      if (!plan) continue;
      const stop = (name: string) => route.stations.find(station => station.name.startsWith(name))?.distanceM;
      if (route.line === 'U12') { expect(plan.strandedM).toBeUndefined(); expect(plan.drive).toBeDefined(); continue; }
      const ends = [stop('Hauptbf')!, stop('Stadtbibliothek')!].sort((a, b) => a - b);
      expect(plan.strandedM).toBeGreaterThan(ends[0]);
      expect(plan.strandedM).toBeLessThan(ends[1]);
      expect(plan.strandedM).toBeGreaterThan(plan.closed.startM);
      expect(plan.strandedM).toBeLessThan(plan.closed.endM);
    }
  });
});

it('the horse boards the U1 in Fellbach where the line goes on from there', () => {
  const onward = routes.filter(route => route.line === 'U1' && route.stations.slice(0, -1).some(({ name }) => name === 'Fellbach Schwabenlandhalle'));
  const plans = onward.map(horsePlan).filter(plan => plan !== undefined);
  expect(plans.length).toBeGreaterThan(0);
  expect(plans).toHaveLength(onward.length);
  for (const plan of plans) expect(plan.leavesAt).toBeGreaterThan(plan.boardsAt);
  expect(routes.filter(route => route.line !== 'U1').some(horsePlan)).toBe(false);
});

it('fans wait at every stop of the stadium line, but not on unrelated lines', () => {
  const stadium = routes.find(route => route.line === 'U19')!;
  expect(matchDayStops(stadium)).toHaveLength(stadium.stations.length);
  expect(matchDayStops(routes.find(route => route.line === 'U3')!)).toEqual([]);
});
