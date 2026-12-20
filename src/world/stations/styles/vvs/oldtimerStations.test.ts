import { readFileSync } from 'node:fs';
import { expect, it, vi } from 'vitest';
import { LiveTunnelIndex } from '../../../../features/live/LiveTunnelIndex';
import type { TrackedVehicle } from '../../../../features/live/LiveVehicleStore';
import { createRouteCurve, type GtfsRouteFeed } from '../../../../route';
import { charlottenplatzLevel, charlottenplatzTrack } from './charlottenplatzLayout';
import { charlottenplatzProfile } from './charlottenplatzProfile';
import { hauptbahnhofTrack, isHauptbahnhofStadtbahn } from './hauptbahnhofLayout';
import { prepareOldtimerStations } from './oldtimerStations';
import { rotebuehlplatzTrack } from './rotebuehlplatzLayout';
import { schlossplatzTrack } from './schlossplatzLayout';
import { vvsStationHallExtents } from './vvsStationHallExtents';

const feed = JSON.parse(readFileSync('public/data/routes-oldtimer.json', 'utf8')) as GtfsRouteFeed;

it('renders through stations with no passenger dwell on either heritage line', () => {
  const routes = feed.routes.map(prepareOldtimerStations);
  expect(routes.map(hauptbahnhofTrack)).toEqual([2, 4, 3]);
  for (const route of routes) {
    expect(route.stations.some(stop => isHauptbahnhofStadtbahn(stop.name))).toBe(false);
    expect(route.sceneryStations?.filter(stop => isHauptbahnhofStadtbahn(stop.name))).toHaveLength(1);
    expect(route.sceneryStations?.filter(stop => stop.name === 'Charlottenplatz')).toHaveLength(1);
  }
  const loop = routes[0];
  expect(rotebuehlplatzTrack(loop)).toBe(1);
  expect(charlottenplatzTrack(loop)).toBe(2);
  expect(loop.sceneryStations?.some(stop => stop.name === 'Rotebühlplatz')).toBe(true);
  expect(loop.stations.some(stop => ['Rotebühlplatz', 'Charlottenplatz'].includes(stop.name))).toBe(false);
  const t = loop.sceneryStations!.find(stop => stop.name === 'Charlottenplatz')!.distanceM / loop.routeLengthM;
  const curve = createRouteCurve(loop);
  expect(curve.getPointAt(t).y - charlottenplatzProfile(loop, curve).getPointAt(t).y).toBeCloseTo(9.45);
});

it('centers line 23 at the low platform while keeping each hall centered on the tunnel opening', () => {
  for (const raw of feed.routes.filter(route => route.line === '23')) {
    const route = prepareOldtimerStations(raw);
    const dir = schlossplatzTrack(route) === 1 ? 1 : -1;
    expect(charlottenplatzLevel(charlottenplatzTrack(route)!)).toBe('upper');
    for (const [name, offset] of [['Schlossplatz', 60], ['Charlottenplatz', 56]] as const) {
      const stop = route.stations.find(stop => stop.name === name)!;
      const hall = route.sceneryStations!.find(stop => stop.name === name)!;
      const extents = vvsStationHallExtents(route, name, 'vvs-stadtbahn')!;
      expect(stop.distanceM - hall.distanceM).toBeCloseTo(offset * dir);
      expect(stop.distanceM).toBeGreaterThan(hall.distanceM + extents.startM);
      expect(stop.distanceM).toBeLessThan(hall.distanceM + extents.endM);
    }
  }
});

it('loads the heritage alignment for a bus-coded Live Follow vehicle', async () => {
  const route = feed.routes[1];
  const stop = route.stations.find(stop => stop.name === 'Schlossplatz')!;
  const request = vi.fn(async () => new Response(JSON.stringify(feed)));
  vi.stubGlobal('fetch', request);
  try {
    const index = new LiveTunnelIndex();
    const vehicle = {
      runId: '23', data: { mode: 'bus', routeId: route.routeId, shapeId: route.shapeId },
      render: { lat: stop.lat, lon: stop.lon }
    } as TrackedVehicle;
    expect(index.isInTunnel(vehicle)).toBe(false);
    await vi.waitFor(() => expect(index.version).toBe(1));
    expect(index.isInTunnel(vehicle)).toBe(true);
    expect(index.routeFor(vehicle)?.id).toBe(route.id);
    expect(request).toHaveBeenCalledExactlyOnceWith('/data/routes-oldtimer.json');
  } finally { vi.unstubAllGlobals(); }
});
