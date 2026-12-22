import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import { Box3, LineCurve3, Mesh, Vector3 } from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { describe, expect, it } from 'vitest';
import { liveCityTunnelStations } from '../../../../features/live/LiveCityTunnelStations';
import { makeProjection } from '../../../../features/live/liveProjection';
import type { GtfsRouteFeed } from '../../../../route';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { TrackSpreadProfile } from '../../../trackSpread';
import { disposeStationModel } from '../../StationModelGeometry';
import { conformCityTunnelStation } from './cityTunnelStationModels';
import { vvsStationHallExtents } from './vvsStationHallExtents';
import { CITY_TUNNEL_STATIONS, cityTunnelLateralAt, cityTunnelService, cityTunnelStationNames, cityTunnelTrackSpread, cityTunnelTrackX } from './cityTunnelStations';

const { routes } = JSON.parse(readFileSync('public/data/routes-stadtbahn.json', 'utf8')) as GtfsRouteFeed;
const names = cityTunnelStationNames;

describe('Stuttgart city tunnel models', () => {
  it('resolves every bundled route and isolated boarding stop to the same physical track', () => {
    for (const name of names) {
      const tracks = new Set<number>();
      for (const route of routes) {
        const stop = route.stations.find(stop => stop.name === name);
        if (!stop) continue;
        const service = cityTunnelService(route, name);
        expect(service).toBeDefined();
        expect(cityTunnelService({ ...route, stations: [stop] }, name)).toEqual(service);
        const north = name === 'Rathaus' && route.line !== 'U14' ? 3 : 2;
        expect(service?.track).toBe(service?.direction === 1 ? north : 1);
        tracks.add(service!.track);
      }
      expect([...tracks].sort()).toEqual(name === 'Rathaus' ? [1, 2, 3] : [1, 2]);
    }
  });

  it('places the longer Neckartor approach at the Stöckach end in both route directions', () => {
    const serving = routes.filter(route => route.stations.some(stop => stop.name === 'Neckartor'));
    for (const route of serving) {
      const index = route.stations.findIndex(stop => stop.name === 'Neckartor');
      const toStoeckach = route.stations[index + 1]?.name === 'Stöckach';
      const span = vvsStationHallExtents(route, 'Neckartor', 'vvs-stadtbahn');
      expect(span).toEqual(toStoeckach ? { startM: -57, endM: 91 } : { startM: -91, endM: 57 });
      expect(vvsStationHallExtents(route, 'Neckartor', 'kvv-stadtbahn')).toBeUndefined();
    }
  });

  it('aligns Live shapes to the corresponding curved tracks through each station', () => {
    const projection = makeProjection(CITY_TUNNEL_STATIONS.Rathaus.center);
    const models = liveCityTunnelStations(projection, () => 270);
    try {
      for (const [index, name] of names.entries()) {
        const { center, heading } = CITY_TUNNEL_STATIONS[name];
        const origin = projection.project(center.lat, center.lon);
        const forward = new Vector3(Math.sin(heading), 0, Math.cos(heading));
        const right = new Vector3(forward.z, 0, -forward.x);
        for (const route of routes) {
          const service = cityTunnelService(route, name);
          if (!service) continue;
          for (const along of [-50, 0, 60, 165]) {
            const point = origin.clone().addScaledVector(forward, along);
            models[index].conform([point], route);
            const expected = along === 165 ? 0
              : cityTunnelLateralAt(name, along) + cityTunnelTrackX(name, service.track, along);
            expect(point.sub(origin).dot(right)).toBeCloseTo(expected);
          }
        }
      }
    } finally {
      for (const model of models) model.dispose();
    }
  });

  it.each(names)('aligns the exported %s rails to the route and retains its unused tracks', async name => {
    const { asset, hall } = CITY_TUNNEL_STATIONS[name];
    const bytes = Uint8Array.from(gunzipSync(readFileSync(`public/data/stations/${asset}-stadtbahn.glb.gz`)));
    for (const track of name === 'Rathaus' ? [1, 2, 3] : [1, 2]) {
      const route = routes.find(route => cityTunnelService(route, name)?.track === track)!;
      const service = cityTunnelService(route, name)!;
      const stop = route.stations.find(stop => stop.name === name)!;
      const spread = new TrackSpreadProfile(cityTunnelTrackSpread(route, 'vvs-stadtbahn'));
      const { routeLengthM } = route;
      const ctx = {
        curve: new LineCurve3(new Vector3(), new Vector3(0, 0, routeLengthM)),
        route, activeLaneOffsetM: -2.1, oppositeLaneOffsetM: 2.1,
        normalAt: () => new Vector3(1, 0, 0),
        laneOffsetAtT: (t: number, x: number) => spread.laneOffsetAt(t * routeLengthM, x)
      } as unknown as WorldLayerContext;
      const { scene } = await new GLTFLoader().parseAsync(bytes.buffer, '');
      try {
        const bounds = new Box3().setFromObject(scene);
        expect(bounds.min.z).toBeCloseTo(hall.startM);
        expect(bounds.max.z).toBeCloseTo(hall.endM);
        conformCityTunnelStation(scene, ctx, name, stop.distanceM, service);
        for (const number of name === 'Rathaus' ? [1, 2, 3] : [1, 2]) {
          const runningWay = scene.getObjectByName(`Track${number}`)!;
          expect(runningWay.visible).toBe(number !== track && number !== service.opposite);
          if (runningWay.visible) continue;
          const rail = runningWay.children.find(obj => obj instanceof Mesh && obj.name.includes('Polished')) as Mesh;
          const points = rail.geometry.getAttribute('position');
          for (const along of [-50, 0, 60]) {
            const z = stop.distanceM + service.direction * along;
            const x = spread.laneOffsetAt(z, number === track ? -2.1 : 2.1);
            const near: number[] = [];
            for (let i = 0; i < points.count; i++) {
              if (Math.abs(points.getZ(i) - z) < 1) near.push(points.getX(i));
            }
            expect(Math.min(...near)).toBeCloseTo(x - .754, 1);
            expect(Math.max(...near)).toBeCloseTo(x + .754, 1);
          }
        }
      } finally {
        disposeStationModel(scene);
      }
    }
  });
});
