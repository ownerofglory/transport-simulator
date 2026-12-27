import { describe, expect, it } from 'vitest';
import type { DemoRoute } from '../../route';
import {
  boardingIndex, formatDistance, groupLines, lineColors, mainRoute, oppositeRoute, searchLines, startsUnderground, stepLine
} from './rideNavigation';

function route(id: string, line: string, stops: string[], extra: Partial<DemoRoute> = {}): DemoRoute {
  return {
    id, line, destination: stops.at(-1)!, description: '', freeRideLabel: '', speedLimitMps: 10,
    routeLengthM: (stops.length - 1) * 500, controlPoints: [],
    stations: stops.map((name, index) => ({ name, distanceM: index * 500 })),
    ...extra
  };
}

const out = route('u1-out', 'U1', ['Alpha', 'Beta', 'Gamma', 'Delta']);
const back = route('u1-back', 'U1', ['Delta', 'Gamma', 'Beta', 'Alpha']);
const shortOut = route('u1-short', 'U1', ['Beta', 'Gamma', 'Delta']);
const u10 = route('u10', 'U10', ['Alpha', 'Omega', 'Zeta']);
const u2 = route('u2', 'U2', ['Kappa', 'Lambda']);
const routes = [shortOut, out, u10, back, u2];

describe('ride navigation', () => {
  it('groups lines in natural order and prefers the fullest run', () => {
    const lines = groupLines(routes);
    expect(lines.map((entry) => entry.line)).toEqual(['U1', 'U2', 'U10']);
    expect(mainRoute(lines[0]).id).toBe('u1-out');
  });

  it('steps through lines and wraps at both ends', () => {
    const lines = groupLines(routes);
    expect(stepLine(lines, 'U10', 1)?.line).toBe('U1');
    expect(stepLine(lines, 'U1', -1)?.line).toBe('U10');
    expect(stepLine([], 'U1', 1)).toBeUndefined();
  });

  it('finds the exact reverse, never a short run the same way', () => {
    expect(oppositeRoute(routes, out)?.id).toBe('u1-back');
    expect(oppositeRoute([out, shortOut], out)).toBeUndefined();
    expect(oppositeRoute(routes, u2)).toBeUndefined();
  });

  it('boards at a named stop but never at the last one', () => {
    expect(boardingIndex(out, 'Gamma')).toBe(2);
    expect(boardingIndex(out, 'Delta')).toBe(0);
    expect(boardingIndex(out, undefined)).toBe(0);
  });

  it('searches by line name or by stop, and boards at the stop', () => {
    const lines = groupLines(routes);
    expect(searchLines(lines, '')).toHaveLength(3);
    expect(searchLines(lines, 'u10').map((match) => match.entry.line)).toEqual(['U10']);
    expect(searchLines(lines, 'GAMMA')).toMatchObject([{ route: { id: 'u1-out' }, stationIndex: 2 }]);
    expect(searchLines(lines, 'nowhere')).toEqual([]);
  });

  it('knows when the outside view would open inside a tunnel wall', () => {
    const tunnel = route('t', 'M1', ['A', 'B'], { tunnelRanges: [{ startM: 0, endM: 200 }] });
    expect(startsUnderground(tunnel, 0)).toBe(true);
    expect(startsUnderground(tunnel, 1)).toBe(false);
    expect(startsUnderground(out, 0)).toBe(false);
  });

  it('formats distances and picks readable line colours', () => {
    expect(formatDistance(1870)).toBe('1.9 km');
    expect(formatDistance(347)).toBe('350 m');
    expect(formatDistance(-3)).toBe('0 m');
    expect(lineColors('#FFFFFF').color).toBe('#14171a');
    expect(lineColors('#0b4ea2').color).toBe('#ffffff');
    expect(lineColors(undefined).background).toBe('#ffdf00');
  });
});
