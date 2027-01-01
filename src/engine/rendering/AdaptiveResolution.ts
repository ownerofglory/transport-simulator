import type * as THREE from 'three';

/** Shares of the full pixel ratio. The lowest draws a quarter of the pixels. */
const LEVELS = [1, 0.75, 0.5];
/** Below this the picture would look blurred even on a screen with large pixels. */
const MIN_RATIO = 0.75;
/** A 60 Hz screen that now and then misses a frame stays above this, as does a 50 Hz screen. */
const SLOW_FPS = 48;
const WINDOW_MS = 2000;
/** A gap this long is a hidden tab or a loading pause. Scenery still loads for a while after it. */
const PAUSE_MS = 500;
const SETTLE_AFTER_PAUSE_MS = 4000;
const SETTLE_AFTER_CHANGE_MS = 300;
const RAISE_WAIT_MS = 10_000;
const MAX_RAISE_WAIT_MS = 320_000;
/** Lower resolution has to gain this much. Otherwise the processor is the limit and the picture stays sharp. */
const MIN_GAIN = 1.1;
const GIVE_UP_MS = 60_000;
const MAX_GIVE_UP_MS = 960_000;

/** Lowers the drawing resolution while frames stay slow, and raises it again once there is room. */
export class AdaptiveResolution {
  private renderer?: THREE.WebGLRenderer;
  private level = 0;
  private ratio = 0;
  private held = false;

  private last = -Infinity;
  private settledAt = 0;
  private elapsed = 0;
  private frames = 0;

  private slowWindows = 0;
  private steadySince = 0;
  /** The level was just raised and has to prove itself. */
  private trial = false;
  private raiseWait = RAISE_WAIT_MS;
  /** Frame rate at full resolution, while the way down from there has not helped yet. */
  private fullFps?: number;
  private givenUpUntil = 0;
  private giveUpWait = GIVE_UP_MS;

  /** `fullRatio` is read every frame, as a window can move to another screen. */
  constructor(private readonly fullRatio: () => number) {}

  /** Takes over the pixel ratio of a renderer. A new one starts at the level found so far. */
  attach(renderer: THREE.WebGLRenderer): void {
    this.renderer = renderer;
    this.ratio = 0;
    this.last = -Infinity;
    this.apply();
  }

  /** Draws at full resolution until released, for pictures that are saved. */
  holdFull(held: boolean): void {
    this.held = held;
    this.last = -Infinity;
    this.apply();
  }

  /** Call before drawing each frame: changing the resolution clears the canvas. */
  frame(nowMs: number): void {
    this.apply();
    if (this.held) return;
    const delta = nowMs - this.last;
    this.last = nowMs;
    if (delta > PAUSE_MS || delta < 0) {
      this.restartWindow(nowMs + SETTLE_AFTER_PAUSE_MS);
      this.steadySince = nowMs;
      return;
    }
    if (nowMs < this.settledAt) return;
    this.elapsed += delta;
    this.frames++;
    if (this.elapsed < WINDOW_MS) return;
    const fps = this.frames * 1000 / this.elapsed;
    this.restartWindow(nowMs);
    if (fps < SLOW_FPS) this.slow(fps, nowMs);
    else this.steady(nowMs);
  }

  private slow(fps: number, nowMs: number): void {
    this.steadySince = nowMs;
    if (this.trial) this.raiseWait = Math.min(this.raiseWait * 2, MAX_RAISE_WAIT_MS);
    else if (this.level === 0 && ++this.slowWindows < 2) return;
    if (this.level === 0) {
      if (nowMs < this.givenUpUntil) return;
      // After a failed raise it is known that the lower level helps.
      this.fullFps = this.trial ? undefined : fps;
    }
    this.trial = false;
    if (this.level < LEVELS.length - 1) {
      this.change(this.level + 1, nowMs);
    } else if (this.fullFps !== undefined) {
      if (fps < this.fullFps * MIN_GAIN) {
        this.givenUpUntil = nowMs + this.giveUpWait;
        this.giveUpWait = Math.min(this.giveUpWait * 2, MAX_GIVE_UP_MS);
        this.change(0, nowMs);
      }
      this.fullFps = undefined;
    }
  }

  private steady(nowMs: number): void {
    this.slowWindows = 0;
    this.fullFps = undefined;
    if (this.trial) this.raiseWait = RAISE_WAIT_MS;
    this.trial = false;
    if (this.level === 0 || nowMs - this.steadySince < this.raiseWait) return;
    this.change(this.level - 1, nowMs);
    this.trial = true;
    this.steadySince = nowMs;
  }

  private change(level: number, nowMs: number): void {
    this.level = level;
    this.slowWindows = 0;
    this.restartWindow(nowMs + SETTLE_AFTER_CHANGE_MS);
    this.apply();
  }

  private restartWindow(settledAt: number): void {
    this.settledAt = settledAt;
    this.elapsed = this.frames = 0;
  }

  private apply(): void {
    const full = this.fullRatio();
    const ratio = this.held ? full : Math.min(full, Math.max(MIN_RATIO, full * LEVELS[this.level]));
    if (ratio === this.ratio) return;
    this.ratio = ratio;
    this.renderer?.setPixelRatio(ratio);
  }
}
