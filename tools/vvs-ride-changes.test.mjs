import { describe, expect, it } from 'vitest';
import { compareRides } from './vvs-ride-changes.mjs';

const M_PER_DEG_LAT = 111_320;
const LON = 9.18;
/** A ride due north with a stop every kilometre. Each ride counts from its own start, on ground that rises by 10 m per kilometre. */
function ride(line, names, { fromKm = 0, tunnel, eastDeg = 0, ...rest } = {}) {
  const points = Array.from({ length: (names.length - 1) * 2 + 1 }, (_, i) => i * 500);
  const geo = m => [48.7 + (fromKm * 1000 + m) / M_PER_DEG_LAT, LON + eastDeg];
  return {
    id: `${line}-${names[0]}`, line, shapeId: `${line}-shape`, source: 'old', routeLengthM: points.at(-1),
    stations: names.map((name, i) => ({ name, distanceM: i * 1000, scheduledS: i * 90, lat: geo(i * 1000)[0], lon: LON + eastDeg })),
    geoPoints: points.map(geo), controlPoints: points.map(m => [0, m / 100, m]),
    elevationDatumM: 200 + fromKm * 10, surfaceHeightsM: points.map(m => m / 100),
    tunnelMask: points.map(m => !!tunnel && m >= tunnel[0] && m <= tunnel[1]), bridgeMask: points.map(() => false),
    tunnelRanges: tunnel ? [{ startM: tunnel[0], endM: tunnel[1] }] : [], ...rest
  };
}
const compare = (current, next, isBus = false) => compareRides(current, next, Object.fromEntries(next.map(route => [route.shapeId, route.geoPoints])), isBus);

describe('comparing timetables', () => {
  const west = ride('U16', ['A', 'B', 'C'], { tunnel: [1400, 2000] });
  const east = ride('U13', ['C', 'D', 'E'], { fromKm: 2, tunnel: [0, 300] });

  it('keeps an unchanged ride and its address, with the new times and ids', () => {
    const next = { ...ride('U16', ['A', 'B', 'C']), id: 'new-id', shapeId: 'new-shape', source: 'new' };
    next.stations = next.stations.map(stop => ({ ...stop, scheduledS: stop.scheduledS + 5, lat: stop.lat + 0.0001 }));
    const { rides: [{ ride: kept }], rebuilt, removed, newShapes } = compare([west], [next]);
    expect(kept).toMatchObject({ id: west.id, shapeId: 'new-shape', source: 'new', tunnelRanges: west.tunnelRanges });
    expect(kept.stations.map(stop => stop.scheduledS)).toEqual([5, 95, 185]);
    expect(kept.stations[0].lat).toBe(west.stations[0].lat);
    expect([rebuilt, removed, newShapes]).toEqual([[], [], true]);
  });

  it('joins a longer line from the tracks it runs on, at one height and with one tunnel across the joint', () => {
    const { joined: [joined], removed } = compare([west, east], [ride('U13', ['A', 'B', 'C', 'D', 'E'])]);
    expect(joined.stations.map(stop => Math.round(stop.distanceM / 10))).toEqual([0, 100, 200, 300, 400]);
    expect(joined.controlPoints.map(([x, y, z]) => [Math.round(x), Math.round(y), Math.round(z / 10)]))
      .toEqual(Array.from({ length: 9 }, (_, i) => [0, i * 5, i * 50]));
    expect(joined.tunnelRanges).toHaveLength(1);
    expect(joined.tunnelRanges[0].startM).toBeCloseTo(1400, 0);
    expect(joined.tunnelRanges[0].endM).toBeCloseTo(2300, 0);
    expect(removed).toHaveLength(2);
    // The next update has to leave it alone.
    expect(compare([joined], [ride('U13', ['A', 'B', 'C', 'D', 'E'])]).rides[0].kept).toBe(true);
  });

  it('cuts a line that turns back earlier', () => {
    const { joined: [joined] } = compare([west], [ride('U1', ['B', 'C'], { fromKm: 1 })]);
    expect(joined.routeLengthM).toBeCloseTo(1000, 0);
    expect(joined.elevationDatumM).toBe(210);
    expect(joined.surfaceHeightsM[0]).toBe(0);
  });

  it('rebuilds a ride that leaves the known tracks, and every changed bus', () => {
    const away = ride('U16', ['A', 'B', 'C'], { eastDeg: 0.0004 });
    expect(compare([west], [away]).rebuilt).toHaveLength(1);
    expect(compare([west], [ride('U16', ['A', 'B'])], true).rebuilt).toHaveLength(1);
    expect(compare([west], [ride('U16', ['A', 'B', 'X'])]).rebuilt).toHaveLength(1);
  });

  it('gives a new ride another address when a kept one has it', () => {
    const { rides } = compare([west], [ride('U16', ['A', 'B', 'C']), { ...ride('U16', ['A', 'X']), id: west.id }]);
    expect(new Set(rides.map(({ ride: route }) => route.id)).size).toBe(2);
  });
});
