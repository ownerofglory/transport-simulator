import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import * as THREE from 'three';
import { describe, expect, it, vi } from 'vitest';
import { stuttgartCity } from '../../cities/stuttgart';
import { demoRoute } from '../../route';
import { clearMeetingPhase, OpposingTrafficLayer } from './OpposingTrafficLayer';

describe('Explore oncoming traffic', () => {
  it('meets the player only where the route has two tracks', () => {
    const routeLengthM = 42_000;
    const isShared = (distanceM: number) => Math.abs(distanceM - 5_300) < 180;
    const phaseM = clearMeetingPhase(routeLengthM / 4, routeLengthM, isShared);
    for (const meetingM of [phaseM / 2, phaseM / 2 + routeLengthM / 2]) {
      expect((routeLengthM - meetingM + phaseM) % routeLengthM).toBeCloseTo(meetingM);
      for (let offset = -300; offset <= 300; offset += 50) expect(isShared(meetingM + offset)).toBe(false);
    }
    expect(clearMeetingPhase(1_000, routeLengthM, () => false)).toBe(1_000);
  });

  it('does not spawn, fetch or place an opposing vehicle for Stuttgart Seilbahn', () => {
    const modeDefinition = stuttgartCity.transportModes.find(entry => entry.id === 'seilbahn')!;
    const fetchModel = vi.fn();
    const updateArticulatedVehicle = vi.fn();
    vi.stubGlobal('WebGL2RenderingContext', class {});
    vi.stubGlobal('fetch', fetchModel);
    const layer = new OpposingTrafficLayer({
      route: { ...demoRoute, transportMode: 'seilbahn', line: '20' },
      guidewayKind: 'seilbahn',
      oppositeLaneOffsetM: 0,
      updateArticulatedVehicle,
      laneOffsetAtT: (_t, baseOffsetM) => baseOffsetM,
      wrapDistance: distance => distance,
    }, { city: stuttgartCity, modeDefinition });
    try {
      layer.build();
      layer.update(125);
      expect(layer.root.children).toHaveLength(0);
      expect(fetchModel).not.toHaveBeenCalled();
      expect(updateArticulatedVehicle).not.toHaveBeenCalled();
    } finally {
      layer.dispose();
      vi.unstubAllGlobals();
    }
  });

  it.each([
    { mode: 'stadtbahn', line: 'U7', asset: 'dt812', cars: 4, joint: 'gangway' },
    { mode: 's-bahn', line: 'S2', asset: 'br430', cars: 4, joint: 'gangway0' },
    { mode: 'bus', line: '43', asset: 'ecitaro-g', cars: 2, joint: 'gangway0' },
  ] as const)('loads the detailed $mode model and places its articulation on the opposite lane', async ({ mode, line, asset, cars, joint }) => {
    const path = `/data/vehicles/${asset}.glb.gz`;
    const bytes = Uint8Array.from(gunzipSync(readFileSync('public' + path)));
    const fetchModel = vi.fn(async () => new Response(bytes, { headers: { 'content-encoding': 'gzip' } }));
    vi.stubGlobal('WebGL2RenderingContext', class {});
    vi.stubGlobal('fetch', fetchModel);
    const updateArticulatedVehicle = vi.fn((root: THREE.Group, sections: THREE.Group[], distance: number, direction: 1 | -1, lane: number) => {
      root.position.set(lane, 0, distance);
      root.rotation.y = direction === -1 ? Math.PI : 0;
      sections.forEach(section => section.position.z = section.userData.centerOffsetM);
    });
    const modeDefinition = stuttgartCity.transportModes.find(entry => entry.id === mode)!;
    const layer = new OpposingTrafficLayer({
      route: { ...demoRoute, transportMode: mode, line, routeLengthM: 6000 },
      guidewayKind: modeDefinition.guidewayKind,
      oppositeLaneOffsetM: 2.1,
      updateArticulatedVehicle,
      laneOffsetAtT: (_t, baseOffsetM) => baseOffsetM,
      wrapDistance: distance => distance % 6000,
    }, { city: stuttgartCity, modeDefinition });
    const scene = new THREE.Scene();
    scene.add(layer.root);
    try {
      layer.build();
      layer.updateExteriorLights(.1);
      expect(layer.root.children).toHaveLength(3);
      await vi.waitFor(() => {
        for (const service of layer.root.children) expect(service.getObjectByName('car0')).toBeDefined();
      });
      // One download for the route design, with separate visual state for each service.
      expect(fetchModel).toHaveBeenCalledExactlyOnceWith(path);
      expect(layer.root.getObjectsByProperty('isLight', true)).toHaveLength(0);
      layer.update(125);
      expect(updateArticulatedVehicle).toHaveBeenCalledTimes(3);
      const [service, sections] = updateArticulatedVehicle.mock.calls[0];
      expect(sections).toHaveLength(cars);
      expect(updateArticulatedVehicle).toHaveBeenNthCalledWith(1, service, sections, 1375, -1, 2.1);
      const connection = service.getObjectByName(joint)!;
      const before = connection.position.x;
      // Use the nearest half of the first articulation for each formation.
      const adjacent = mode === 'bus' ? sections[0] : sections[1];
      adjacent.position.x = 2;
      layer.update(125);
      expect(connection.position.x).toBeCloseTo(before + 1);
    } finally {
      layer.dispose();
      vi.unstubAllGlobals();
    }
    expect(scene.children).toHaveLength(0);
    expect(layer.root.children).toHaveLength(0);
  });
});
