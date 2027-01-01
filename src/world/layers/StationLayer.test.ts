import { readFileSync } from 'node:fs';
import * as THREE from 'three';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import type { DemoRoute } from '../../route';
import { loadZackeStation } from '../stations/styles/vvs/zackeStationModels';
import { StationLayer } from './StationLayer';
import type { WorldLayerContext } from './WorldLayerContext';

vi.mock('../../labels', () => ({ makeLabelTexture: () => new THREE.Texture() }));
vi.mock('../stations/styles/vvs/zackeStationModels', () => ({
  loadZackeStation: vi.fn(), conformZackeStation: vi.fn()
}));

const zacke = (JSON.parse(readFileSync('public/data/routes-zacke.json', 'utf8')) as { routes: DemoRoute[] }).routes[0];
const loadStation = vi.mocked(loadZackeStation);
const settled = () => new Promise(resolve => setTimeout(resolve));

function createLayer(speedLimitMps = zacke.speedLimitMps) {
  const route = { ...zacke, speedLimitMps };
  const layer = new StationLayer({
    route,
    guidewayKind: 'zacke',
    stationMarkers: [],
    curve: new THREE.CatmullRomCurve3([new THREE.Vector3(), new THREE.Vector3(0, 0, route.routeLengthM)])
  } as unknown as WorldLayerContext);
  layer.build();
  return layer;
}

const modelsIn = (layer: StationLayer) => layer.root.children.filter(child => child.name.startsWith('model '));
const fallbacksIn = (layer: StationLayer) => layer.root.children.filter(child => !child.name.startsWith('model '));

describe('Station model loading', () => {
  beforeEach(() => {
    loadStation.mockReset();
    loadStation.mockImplementation(async name => {
      const model = new THREE.Group();
      model.name = `model ${name}`;
      return model;
    });
  });

  it('requests nothing until the train position is known, then only the stops nearby', async () => {
    const layer = createLayer();
    expect(loadStation).not.toHaveBeenCalled();
    layer.updateLoading(0);
    layer.updateLoading(1);
    await settled();
    const near = zacke.stations.filter(station => station.distanceM <= 1500).length;
    expect(near).toBeLessThan(zacke.stations.length);
    expect(loadStation).toHaveBeenCalledTimes(near);
    expect(modelsIn(layer)).toHaveLength(near);
    expect(fallbacksIn(layer).filter(stop => !stop.visible)).toHaveLength(near);
  });

  it('looks further ahead on a faster line', () => {
    createLayer(40).updateLoading(0);
    expect(loadStation).toHaveBeenCalledTimes(zacke.stations.length);
  });

  it('drops a stop left behind, shows its fallback, and loads it again on return', async () => {
    const layer = createLayer();
    layer.updateLoading(0);
    await settled();
    const loaded = modelsIn(layer).length;
    layer.updateLoading(5000);
    expect(modelsIn(layer)).toHaveLength(0);
    expect(fallbacksIn(layer).every(stop => stop.visible)).toBe(true);
    layer.updateLoading(0);
    await settled();
    expect(modelsIn(layer)).toHaveLength(loaded);
  });

  it('discards a model that arrives after the train has gone', async () => {
    const layer = createLayer();
    layer.updateLoading(0);
    layer.updateLoading(5000);
    await settled();
    expect(modelsIn(layer)).toHaveLength(0);
    expect(fallbacksIn(layer).every(stop => stop.visible)).toBe(true);
  });

  it('draws only the stops near the camera', async () => {
    const layer = createLayer();
    const drawn = () => layer.root.children.filter(child => child.visible);
    const nearby = (eyeM: number) => zacke.stations.filter(station => Math.abs(station.distanceM - eyeM) < 1400).length;
    layer.updateVisibility(new THREE.Vector3());
    expect(drawn().length).toBeGreaterThanOrEqual(nearby(0));
    expect(drawn().length).toBeLessThan(zacke.stations.length);
    layer.updateVisibility(new THREE.Vector3(0, 0, 50_000));
    expect(drawn()).toHaveLength(0);
    layer.updateVisibility(new THREE.Vector3());
    expect(drawn().length).toBeGreaterThanOrEqual(nearby(0));
  });

  it('does not bring back a fallback that its model replaces', async () => {
    const layer = createLayer();
    layer.updateLoading(0);
    await settled();
    const replaced = fallbacksIn(layer).filter(stop => !stop.visible);
    expect(replaced.length).toBeGreaterThan(0);
    layer.updateVisibility(new THREE.Vector3(0, 0, 50_000));
    layer.updateVisibility(new THREE.Vector3());
    expect(replaced.every(stop => !stop.visible)).toBe(true);
  });

  it('keeps the fallback when a model fails', async () => {
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {});
    loadStation.mockRejectedValue(new Error('offline'));
    const layer = createLayer();
    layer.updateLoading(0);
    layer.updateLoading(0);
    await settled();
    expect(fallbacksIn(layer).every(stop => stop.visible)).toBe(true);
    const attempts = loadStation.mock.calls.length;
    layer.updateLoading(0);
    expect(loadStation).toHaveBeenCalledTimes(attempts);
    warn.mockRestore();
  });
});
