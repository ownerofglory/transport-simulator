import { readFileSync } from 'node:fs';
import { expect, it, vi } from 'vitest';
import { LiveTunnelIndex } from '../../../../features/live/LiveTunnelIndex';
import type { TrackedVehicle } from '../../../../features/live/LiveVehicleStore';
import { createRouteCurve, type GtfsRouteFeed } from '../../../../route';
import { serviceAt, serviceTrackX, stationServices } from '../../stationService';
import { charlottenplatzLevel, charlottenplatzTrack } from './charlottenplatzLayout';
import { charlottenplatzProfile } from './charlottenplatzProfile';
import { cityTunnelService, cityTunnelTrackX, isCityTunnelStation } from './cityTunnelStations';
import { staatsgalerieService, staatsgalerieTrackSpread } from './cuttingStations';
import { hauptbahnhofTrack, isHauptbahnhofStadtbahn } from './hauptbahnhofLayout';
import { prepareOldtimerStations } from './oldtimerStations';
import { rotebuehlplatzTrack } from './rotebuehlplatzLayout';
import { schlossplatzTrack } from './schlossplatzLayout';
import { surfaceStationAt, surfaceStationDirection, surfaceStationOverheadSpans } from './surfaceStations';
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

const LINE_23 = ['Mercedesstraße', 'Wilhelma', 'Rosensteinbrücke', 'Glockenstraße', 'Rosensteinpark', 'Nordbahnhof',
  'Mittnachtstraße', 'Milchhof', 'Budapester Platz', 'Olgaeck', 'Eugensplatz', 'Heidehofstraße', 'Stafflenbergstraße',
  'Bubenbad', 'Payerstraße', 'Geroksruhe', 'Stelle'];
const LINE_21 = ['Mercedesstraße', 'Mineralbäder', 'Metzstraße', 'Stöckach', 'Neckartor', 'Staatsgalerie', 'Rathaus',
  'Berliner Platz (Hohe Straße)', 'Berliner Platz (Liederhalle)', 'Börsenplatz',
  'Neckartor', 'Stöckach', 'Metzstraße', 'Mineralbäder', 'Mercedesstraße'];

it('borrows every modelled stop along the track in travel order, each with a direction', () => {
  for (const [i, expected] of [LINE_21, LINE_23, [...LINE_23].reverse()].entries()) {
    const route = prepareOldtimerStations(feed.routes[i]);
    const borrowed = route.sceneryStations!.filter(stop => stop.servedAs);
    expect(borrowed.map(stop => stop.name)).toEqual(expected);
    for (const stop of borrowed) {
      const service = serviceAt(route, stop);
      const surface = surfaceStationAt(service, stop.name);
      const direction = surface ? surfaceStationDirection(service, surface)
        : isCityTunnelStation(stop.name) ? cityTunnelService(service, stop.name)?.direction : staatsgalerieService(service)?.direction;
      expect(direction, stop.name).toBeDefined();
    }
    // Both directions of line 23 meet each platform the opposite way round.
    if (i) expect(surfaceStationDirection(serviceAt(route, borrowed.find(stop => stop.name === 'Olgaeck')!), 'Olgaeck')).toBe(i === 1 ? -1 : 1);
    // The tram calls where the timetable says, not at every stop it borrows.
    expect(route.stations.length).toBeLessThan(borrowed.length);
    // One place per surface stop, with nothing added by the names of its neighbours. Olgaeck also brings its ramp.
    const surfaces = borrowed.filter(stop => surfaceStationAt(serviceAt(route, stop), stop.name)).length;
    expect(surfaceStationOverheadSpans(route, 'vvs-stadtbahn')).toHaveLength(surfaces + (expected.includes('Olgaeck') ? 1 : 0));
  }
});

it('parts the tracks at Staatsgalerie only once, not at the stops beside it', () => {
  const loop = prepareOldtimerStations(feed.routes[0]);
  const zones = stationServices(loop, 'Staatsgalerie').flatMap(service => staatsgalerieTrackSpread(service, 'vvs-stadtbahn'));
  expect(zones.map(zone => zone.centerM)).toEqual([loop.sceneryStations!.find(stop => stop.name === 'Staatsgalerie')!.distanceM]);
});

it('uses the platform for its direction where line 21 passes twice', () => {
  const loop = prepareOldtimerStations(feed.routes[0]);
  const trackX = (direction: 1 | -1) => serviceTrackX(loop, 'Neckartor', direction,
    service => cityTunnelService(service, 'Neckartor')?.direction,
    service => cityTunnelTrackX('Neckartor', cityTunnelService(service, 'Neckartor')!.track, 0));
  expect([trackX(-1), trackX(1)]).toEqual([2.1, -2.1]);
});

it('lays both passes of line 21 on one centre line', () => {
  const loop = prepareOldtimerStations(feed.routes[0]);
  const curve = createRouteCurve(loop);
  const passes = loop.sceneryStations!.filter(stop => stop.name === 'Metzstraße');
  const [out, back] = passes.map(stop => curve.getPointAt(stop.distanceM / loop.routeLengthM));
  const tangent = curve.getTangentAt(passes[0].distanceM / loop.routeLengthM);
  const apart = Math.abs((back.x - out.x) * tangent.z - (back.z - out.z) * tangent.x);
  expect(apart).toBeLessThan(.4);
  expect(Math.abs(back.y - out.y)).toBeLessThan(.2);
  // Line 23 uses each track once and stays as it is.
  expect(prepareOldtimerStations(feed.routes[1]).controlPoints).toBe(feed.routes[1].controlPoints);
});

it('keeps the tunnel clear of the platforms and the track on the ground below the bridges at Nordbahnhof', () => {
  const loop = prepareOldtimerStations(feed.routes[0]);
  const hoheStrasse = loop.sceneryStations!.find(stop => stop.name === 'Berliner Platz (Hohe Straße)')!.distanceM;
  expect(loop.tunnelRanges!.some(({ startM, endM }) => endM > hoheStrasse - 150 && startM < hoheStrasse + 150)).toBe(false);
  for (const route of feed.routes.slice(1)) {
    const { distanceM } = prepareOldtimerStations(route).sceneryStations!.find(stop => stop.name === 'Nordbahnhof')!;
    let travelledM = 0;
    route.controlPoints.forEach((point, i) => {
      if (i) travelledM += Math.hypot(...point.map((v, axis) => v - route.controlPoints[i - 1][axis]));
      if (Math.abs(travelledM - distanceM) < 110) expect(route.surfaceHeightsM![i] - point[1]).toBeCloseTo(0, 1);
    });
  }
});
