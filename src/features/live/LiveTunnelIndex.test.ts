import { readFileSync } from 'node:fs';
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { GtfsRouteFeed } from '../../route';
import { LiveTunnelIndex } from './LiveTunnelIndex';
import type { TrackedVehicle } from './LiveVehicleStore';

const tracked = (runId: string, lat: number, lon: number): TrackedVehicle => ({
  runId,
  data: { runId, mode: 'light-rail', line: 'U1' },
  render: { lat, lon }
} as unknown as TrackedVehicle);

afterEach(() => vi.unstubAllGlobals());

describe('LiveTunnelIndex', () => {
  it('invalidates an early no-route result when the lazy route feed arrives', async () => {
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({
      ok: true,
      json: async () => ({
        routes: [{
          id: 'u1-tunnel',
          line: 'U1',
          geoPoints: [[48.78, 9.18], [48.7805, 9.18]],
          tunnelMask: [true, true]
        }]
      })
    }));

    const index = new LiveTunnelIndex();
    const vehicle = tracked('run-1', 48.78, 9.18);

    expect(index.isInTunnel(vehicle)).toBe(false);
    await vi.waitFor(() => expect(index.version).toBe(1));
    expect(index.isInTunnel(vehicle)).toBe(true);
    expect(index.routeFor(vehicle)?.id).toBe('u1-tunnel');
  });

  it('picks the destination direction when terminal shapes share the same endpoint', async () => {
    const endpoint = { lat: 48.7994, lon: 9.17134 };
    const away = [48.7994, 9.174];
    const here = [endpoint.lat, endpoint.lon];
    const routes = [
      { id: 'to-killesberg', line: 'U5', geoPoints: [away, here], tunnelMask: [true, true],
        stations: [{ name: 'Leinfelden Neuer Markt' }, { name: 'Killesberg' }] },
      { id: 'from-killesberg', line: 'U5', geoPoints: [here, away], tunnelMask: [true, true],
        stations: [{ name: 'Killesberg' }, { name: 'Leinfelden Neuer Markt' }] }
    ];
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({ routes }) }));
    const index = new LiveTunnelIndex();
    const vehicle = tracked('outbound', endpoint.lat, endpoint.lon);
    Object.assign(vehicle.data, { line: 'U5', direction: 'Leinfelden Neuer Markt' });
    index.isInTunnel(vehicle);
    await vi.waitFor(() => expect(index.version).toBe(1));
    expect(index.routeFor(vehicle)?.id).toBe('from-killesberg');
  });

  it('keeps the destination direction on a single track whose shapes have different points', async () => {
    const { routes } = JSON.parse(readFileSync('public/data/routes-s-bahn.json', 'utf8')) as GtfsRouteFeed;
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: true, json: async () => ({ routes }) }));
    const index = new LiveTunnelIndex();
    const trips = routes.filter(route => ['S4', 'S60'].includes(route.line)).flatMap(route =>
      route.stations.filter(stop => ['Burgstall (M)', 'Erdmannhausen', 'Sindelfingen', 'Maichingen'].includes(stop.name)).map(stop => {
        const vehicle = tracked(`${route.id} ${stop.name}`, stop.lat!, stop.lon!);
        Object.assign(vehicle.data, { mode: 's-bahn', line: route.line, direction: route.stations.at(-1)!.name });
        return { route, vehicle };
      }));
    expect(trips).toHaveLength(8);
    index.isInTunnel(trips[0].vehicle);
    await vi.waitFor(() => expect(index.version).toBe(1));
    for (const { route, vehicle } of trips) expect(index.routeFor(vehicle)?.id, vehicle.runId).toBe(route.id);
  });
});
