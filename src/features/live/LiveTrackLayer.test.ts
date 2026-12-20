import { describe, it, expect } from 'vitest';
import * as THREE from 'three';
import { LiveTrackLayer } from './LiveTrackLayer';
import { makeProjection } from './liveProjection';
import type { LiveTunnelIndex } from './LiveTunnelIndex';
import type { TrackedVehicle } from './LiveVehicleStore';

const ORIGIN = { lat: 48.78, lon: 9.18 };

type Route = { id: string; geoPoints: [number, number][]; tunnelMask?: boolean[]; transportMode?: string };

// A straight north-south alignment, optionally shifted east by `lonOffset`.
function line(id: string, lonOffset = 0): Route {
  const geoPoints: [number, number][] = [];
  for (let i = 0; i <= 10; i++) geoPoints.push([ORIGIN.lat + i * 0.0005, ORIGIN.lon + lonOffset]);
  return { id, geoPoints };
}

function makeLayer(routes: Record<string, Route>) {
  const index = { routeFor: (v: TrackedVehicle) => routes[v.runId] ?? null } as unknown as LiveTunnelIndex;
  return new LiveTrackLayer(makeProjection(ORIGIN), index, () => 0);
}

const vehicle = (runId: string) => ({ runId }) as unknown as TrackedVehicle;

describe('LiveTrackLayer de-duplication', () => {
  it('draws track for the first route on an alignment', () => {
    const layer = makeLayer({ a: line('a') });
    layer.update([vehicle('a')], 500, 1);
    expect(layer.group.children.length).toBeGreaterThan(0);
  });

  it('does not redraw a second route sharing the same alignment', () => {
    const routes = { a: line('a'), b: line('b') };
    const layer = makeLayer(routes);
    layer.update([vehicle('a')], 500, 1);
    const afterFirst = layer.group.children.length;
    layer.update([vehicle('b')], 500, 1);
    expect(layer.group.children.length).toBe(afterFirst);
  });

  it('adds heritage contact wire over shared surface rails only once', () => {
    const layer = makeLayer({
      modern: line('modern'),
      heritage: { ...line('heritage'), transportMode: 'oldtimer' },
      reverse: { ...line('reverse'), transportMode: 'oldtimer' }
    });
    try {
      layer.update([vehicle('modern')], 500, 1);
      expect(layer.group.getObjectByName('Live Oltimer contact wire')).toBeUndefined();
      layer.update([vehicle('heritage')], 500, 1);
      layer.update([vehicle('reverse')], 500, 1);
      expect(layer.group.getObjectsByProperty('name', 'Live Oltimer contact wire')).toHaveLength(1);
    } finally { layer.dispose(); }
  });

  it('still draws a genuinely separate parallel track', () => {
    // ~73 m east — far beyond the de-dup radius, so it is real second infrastructure.
    const routes = { a: line('a'), far: line('far', 0.001) };
    const layer = makeLayer(routes);
    layer.update([vehicle('a')], 500, 1);
    const afterFirst = layer.group.children.length;
    layer.update([vehicle('far')], 500, 1);
    expect(layer.group.children.length).toBeGreaterThan(afterFirst);
  });

  it('skips building entirely above the altitude cutoff', () => {
    const layer = makeLayer({ a: line('a') });
    layer.update([vehicle('a')], 5000, 1);
    expect(layer.group.children.length).toBe(0);
  });

  it('does not build against the flat terrain placeholder (revision 0)', () => {
    // Ground height is baked into the rails, so building before the heightfield
    // lands would strand them at y=0 while the train rides real terrain.
    const layer = makeLayer({ a: line('a') });
    layer.update([vehicle('a')], 500, 0);
    expect(layer.group.children.length).toBe(0);
    layer.update([vehicle('a')], 500, 1);
    expect(layer.group.children.length).toBeGreaterThan(0);
  });

  it('rebuilds at corrected heights when the terrain revision changes', () => {
    const layer = makeLayer({ a: line('a') });
    layer.update([vehicle('a')], 500, 1);
    const afterFirst = layer.group.children.length;
    // A recenter changes ground heights, so the route is rebuilt rather than
    // left stale — same geometry count, freshly placed.
    layer.update([vehicle('a')], 500, 2);
    expect(layer.group.children.length).toBe(afterFirst);
  });
});

describe('LiveTrackLayer ballast', () => {
  it('faces the ballast bed up so it is not back-face culled from above', () => {
    const layer = makeLayer({ a: line('a') });
    layer.update([vehicle('a')], 500, 1);
    const ballast = layer.group.children.find((o) => o.name !== 'Live rail') as THREE.Mesh;
    const index = ballast.geometry.index!;
    const pos = ballast.geometry.getAttribute('position');
    const a = new THREE.Vector3(), b = new THREE.Vector3(), c = new THREE.Vector3();
    for (let i = 0; i < index.count; i += 3) {
      a.fromBufferAttribute(pos, index.getX(i));
      b.fromBufferAttribute(pos, index.getX(i + 1));
      c.fromBufferAttribute(pos, index.getX(i + 2));
      // Counter-clockwise (front-facing) triangles seen from above have an upward normal.
      const normal = b.sub(a).cross(c.sub(a));
      expect(normal.y).toBeGreaterThan(0);
    }
  });
});

describe('LiveTrackLayer tunnel rails', () => {
  function tunnelled(id: string): Route {
    const route = line(id);
    // Middle of the alignment runs underground.
    route.tunnelMask = route.geoPoints.map((_, i) => i >= 3 && i <= 7);
    return route;
  }

  it('lays rails through tunnel ranges at bore depth, in their own group', () => {
    const layer = makeLayer({ a: tunnelled('a') });
    layer.update([vehicle('a')], 500, 1);
    const rails = layer.tunnelGroup.children.filter((o) => o.name === 'Live rail') as THREE.Mesh[];
    expect(rails.length).toBeGreaterThan(0);
    for (const rail of rails) {
      rail.geometry.computeBoundingBox();
      expect(rail.geometry.boundingBox!.max.y).toBeLessThan(-4);
    }
    // Surface ranges keep their at-grade rails.
    expect(layer.group.children.some((o) => o.name === 'Live rail')).toBe(true);
  });

  it('does not let a surface line above suppress the tunnel rails below it', () => {
    const layer = makeLayer({ surface: line('surface'), tunnel: tunnelled('tunnel') });
    layer.update([vehicle('surface')], 500, 1);
    layer.update([vehicle('tunnel')], 500, 1);
    expect(layer.tunnelGroup.children.length).toBeGreaterThan(0);
  });

  it('shows tunnel rails only while the camera is underground', () => {
    const layer = makeLayer({ a: tunnelled('a') });
    expect(layer.tunnelGroup.visible).toBe(false);
    layer.setUnderground(true);
    expect(layer.tunnelGroup.visible).toBe(true);
    layer.setUnderground(false);
    expect(layer.tunnelGroup.visible).toBe(false);
  });
});
