import type * as THREE from 'three';
import { describe, expect, it } from 'vitest';
import { AdaptiveResolution } from './AdaptiveResolution';

/** Runs the control against a computer whose frame rate depends on the pixel ratio. */
function computer(fpsAt: (ratio: number) => number, full = 2) {
  const state = { ratio: 0, now: 1000, full, fpsAt, changes: [] as number[] };
  const resolution = new AdaptiveResolution(() => state.full);
  const renderer = { setPixelRatio: (ratio: number) => { state.ratio = ratio; state.changes.push(ratio); } };
  resolution.attach(renderer as unknown as THREE.WebGLRenderer);
  const run = (seconds: number) => {
    const end = state.now + seconds * 1000;
    while (state.now < end) {
      resolution.frame(state.now);
      state.now += 1000 / Math.min(60, state.fpsAt(state.ratio));
    }
  };
  return { state, resolution, run, renderer };
}

describe('AdaptiveResolution', () => {
  it('stays at full resolution while the computer keeps up', () => {
    const { state, run } = computer(() => 60);
    run(120);
    expect(state.changes).toEqual([2]);
  });

  it('goes only as low as needed', () => {
    const { state, run } = computer(ratio => 90 / ratio);
    run(15);
    expect(state.ratio).toBe(1.5);
  });

  it('ignores a short hitch and the pause of a hidden tab', () => {
    const { state, run } = computer(() => 60);
    run(10);
    state.fpsAt = () => 15;
    run(1.5);
    state.fpsAt = () => 60;
    run(10);
    state.now += 60_000;
    state.fpsAt = () => 20; // scenery that loads after the pause
    run(3);
    state.fpsAt = () => 60;
    run(10);
    expect(state.changes).toEqual([2]);
  });

  it('returns to full resolution once there is room', () => {
    const { state, run } = computer(ratio => 60 / ratio);
    run(20);
    expect(state.ratio).toBe(1);
    state.fpsAt = () => 60;
    run(40);
    expect(state.ratio).toBe(2);
  });

  it('tries a higher resolution less and less often when that fails', () => {
    const { state, run } = computer(ratio => 90 / ratio);
    run(600);
    expect(state.changes.length).toBeLessThan(16);
    expect(state.ratio).toBe(1.5);
  });

  it('keeps the picture sharp when lower resolution does not help', () => {
    const { state, run } = computer(() => 30);
    run(30);
    expect(state.ratio).toBe(2);
    expect(state.changes).toEqual([2, 1.5, 1, 2]);
    run(570);
    expect(state.changes.length).toBeLessThan(14);
  });

  it('stays low in a heavy stretch even though that is still slow', () => {
    const { state, run } = computer(ratio => 55 / ratio);
    run(20);
    expect(state.ratio).toBe(1);
    state.fpsAt = ratio => 30 / ratio;
    run(60);
    expect(state.ratio).toBe(1);
  });

  it('does not blur screens with large pixels further than the limit', () => {
    const { state, run } = computer(ratio => 20 / ratio, 1);
    run(20);
    expect(state.ratio).toBe(0.75);
  });

  it('saves pictures at full resolution and keeps the level for the next route', () => {
    const { state, resolution, run, renderer } = computer(ratio => 55 / ratio);
    run(20);
    resolution.holdFull(true);
    expect(state.ratio).toBe(2);
    run(20);
    expect(state.ratio).toBe(2);
    resolution.holdFull(false);
    expect(state.ratio).toBe(1);
    state.ratio = 0;
    resolution.attach(renderer as unknown as THREE.WebGLRenderer);
    expect(state.ratio).toBe(1);
  });

  it('follows the window to another screen', () => {
    const { state, run } = computer(() => 60);
    state.full = 1;
    run(1);
    expect(state.ratio).toBe(1);
  });
});
