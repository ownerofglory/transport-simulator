import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import * as THREE from 'three';
import { describe, expect, it, vi } from 'vitest';
import { badenWuerttembergRailCity } from '../cities/baden-wuerttemberg-rail';
import { freiburgCity } from '../cities/freiburg';
import { karlsruheCity } from '../cities/karlsruhe';
import { stuttgartCity } from '../cities/stuttgart';
import { LiveFollowVehicle } from '../features/live/LiveFollowVehicle';
import { resolveLiveVehicleDefinition } from '../features/live/liveVehicleDefinition';
import { demoRoute } from '../route';
import { readSeatAnchors } from './interiorSeating';
import { citylinkAsset, mireoAsset } from './regionalTrainAssets';
import { BW_MIREO_DESIGN_ID, resolveRouteVehicleDefinition } from './VehicleDefinition';
import { vehicleVisualFactory } from './VehicleVisualFactory';

describe('Regional train selection', () => {
  it.each(['RE 8', 'RB18', 'MEX 13'])('uses Mireo for Stuttgart Live %s', line => {
    expect(resolveLiveVehicleDefinition({ line, mode: 'rail' }, stuttgartCity).vehicleDesignId).toBe(BW_MIREO_DESIGN_ID);
  });

  it('keeps Stuttgart S-Bahn, long-distance rail and replacement buses outside the Mireo assignment', () => {
    for (const [mode, line] of [['s-bahn', 'S1'], ['rail', 'ICE 515'], ['bus', 'RE 8']] as const) {
      expect(mireoAsset.matches(resolveLiveVehicleDefinition({ line, mode }, stuttgartCity))).toBe(false);
    }
    const freiburgRail = resolveLiveVehicleDefinition({ line: 'RE 7', mode: 'rail' }, freiburgCity);
    expect(mireoAsset.matches(freiburgRail)).toBe(false);
    const karlsruheTram = resolveLiveVehicleDefinition({ line: '2', mode: 'tram' }, karlsruheCity);
    expect(citylinkAsset.matches(karlsruheTram)).toBe(false);
  });

  it('assigns the same Mireo to Freiburg S-Bahn and BW Regional', () => {
    const freiburg = freiburgCity.transportModes.find(mode => mode.id === 's-bahn')!;
    const bw = badenWuerttembergRailCity.transportModes[0];
    expect(mireoAsset.matches(resolveRouteVehicleDefinition(demoRoute, freiburgCity, freiburg))).toBe(true);
    expect(mireoAsset.matches(resolveRouteVehicleDefinition(demoRoute, badenWuerttembergRailCity, bw))).toBe(true);
    expect(mireoAsset.matches(resolveLiveVehicleDefinition({ line: 'S1', mode: 's-bahn' }, freiburgCity))).toBe(true);
  });
});

describe.each([
  { asset: citylinkAsset, name: 'CITYLINK', city: karlsruheCity, mode: 'stadtbahn', liveCity: karlsruheCity,
    liveMode: 'light-rail', line: 'S4', leaves: 16, halfLength: 18.6 },
  { asset: mireoAsset, name: 'Mireo', city: badenWuerttembergRailCity, mode: 'rail', liveCity: stuttgartCity,
    liveMode: 'rail', line: 'RE 8', leaves: 24, halfLength: 34.9 },
] as const)('$name Blender model', ({ asset, name, city, mode, liveCity, liveMode, line, leaves, halfLength }) => {
  it('loads one shared export for the simulator and live follow and operates the detailed train', async () => {
    const modeDefinition = city.transportModes.find(entry => entry.id === mode)!;
    const route = { ...demoRoute, line, destination: 'Hauptbahnhof', transportMode: mode };
    const definition = resolveRouteVehicleDefinition(route, city, modeDefinition);
    const liveDefinition = resolveLiveVehicleDefinition({ line, direction: route.destination, mode: liveMode }, liveCity);
    expect(definition.vehicleDesignId).toBe(liveDefinition.vehicleDesignId);
    expect(asset.matches(definition)).toBe(true);
    const bytes = Uint8Array.from(gunzipSync(readFileSync('public' + asset.path)));
    const fetchModel = vi.fn(async () => new Response(bytes, { headers: { 'content-encoding': 'gzip' } }));
    vi.stubGlobal('WebGL2RenderingContext', class {});
    vi.stubGlobal('fetch', fetchModel);
    const visual = vehicleVisualFactory.create(definition, { route, city, modeDefinition });
    const followed = new LiveFollowVehicle(new THREE.Scene(), liveDefinition);
    try {
      await vi.waitFor(() => {
        expect(visual.root.getObjectByName('car2')).toBeDefined();
        expect(followed.root.getObjectByName('car2')).toBeDefined();
      });
      expect(fetchModel).toHaveBeenCalledExactlyOnceWith(asset.path);
      expect(followed.trainHalfLengthM).toBe(halfLength);
      expect(followed.cars).toHaveLength(3);
      expect(readSeatAnchors(followed.cars[2]).length).toBeGreaterThan(15);
      expect(followed.root.getObjectsByProperty('name', name + ' next-stop display')).toHaveLength(12);

      const pivots = followed.root.getObjectsByProperty('name', name + ' sliding door pivot');
      expect(pivots).toHaveLength(leaves);
      const closed = pivots.map(pivot => pivot.position.z);
      const frame = {
        x: 4, z: 70, bearing: 0, centerY: .25,
        offsetPose: (offset: number) => ({ x: 4 + offset / 12, z: 70 + offset, bearing: 0 }),
        mode: 'passenger' as const, nextStop: 'Hauptbahnhof', doorsOpen: true, daylightFactor: .1, dt: .1,
      };
      for (let i = 0; i < 20; i++) followed.update(frame);
      expect(pivots.every((pivot, i) => Math.abs(pivot.position.z - closed[i]) > .70)).toBe(true);
      expect(pivots.every(pivot => Math.abs(pivot.position.x) > .07)).toBe(true);
      expect(followed.root.getObjectByName('gangway0')!.position.x).not.toBe(0);
      const beam = followed.root.getObjectByName('Exterior lamp headlight beam') as THREE.SpotLight;
      expect(beam.intensity).toBeGreaterThan(0);

      for (let i = 0; i < 20; i++) followed.update({ ...frame, doorsOpen: false, daylightFactor: .91, mode: 'cab' });
      expect(beam.intensity).toBe(0);
      expect(pivots.every((pivot, i) => Math.abs(pivot.position.z - closed[i]) < .001)).toBe(true);
      expect(followed.root.getObjectsByProperty('name', name + ' destination display').every(board => !board.visible)).toBe(true);
    } finally {
      visual.dispose();
      followed.dispose();
      vi.unstubAllGlobals();
    }
  });
});
