import * as THREE from 'three';
import type { CityEventsContext } from './types';

const LOWEST_M = 0.15;
const HIGHEST_M = 1.4;
const LEVEL_TOLERANCE_M = 0.06;
const SEARCH_STEP_M = 0.8;
const SEARCH_REACH_M = 16;
/** A look takes several milliseconds, so the frames in between stay free of them. */
const FRAMES_PER_LOOK = 6;
/** Keeps clear of the last metres of a route, where the track curve ends. */
const ROUTE_END_M = 3;

export type PlatformSpot = { distanceM: number; offsetM: number; heightM: number };
/** `lengthM` runs along the platform, `edgeM` is measured from the middle of the ride's track. */
export type SpotWish = { edgeM: number; lengthM: number };

/**
 * Looks for clear places on the platform beside a stop. Call `next` once per frame; it looks at a
 * candidate now and then, because every look goes through the whole station model. Benches, machines and shelters count as taken.
 */
export class PlatformSearch {
  private frames = 0;
  private tries = 0;
  private readonly taken: { fromM: number; toM: number; edgeM: number }[] = [];
  private side?: { sign: number; heightM: number };

  constructor(private readonly ctx: CityEventsContext, private readonly stopM: number) {}

  /** The side of the track on which passengers board, once known: 1 or -1. */
  get sideSign(): number | undefined { return this.side?.sign; }

  next({ edgeM, lengthM }: SpotWish): PlatformSpot | undefined {
    if (this.frames++ % FRAMES_PER_LOOK) return undefined;
    const turn = this.tries++ % Math.ceil(2 * SEARCH_REACH_M / SEARCH_STEP_M);
    // 0, +1, -1, +2, -2 ... steps from the stop
    const distanceM = this.stopM + Math.ceil(turn / 2) * (turn % 2 ? 1 : -1) * SEARCH_STEP_M;
    const half = lengthM / 2;
    if (distanceM - half < ROUTE_END_M || distanceM + half > this.ctx.route.routeLengthM - ROUTE_END_M) return undefined;
    if (!this.side) this.side = this.findSide(distanceM, edgeM);
    if (!this.side) return undefined;
    const { sign, heightM } = this.side;
    if (this.taken.some(spot => distanceM + half > spot.fromM && distanceM - half < spot.toM && Math.abs(spot.edgeM - edgeM) < 0.7)) return undefined;
    for (const alongM of half > 0.5 ? [0, half, -half] : [0]) {
      const height = this.heightAt(distanceM + alongM, sign * edgeM);
      if (height === undefined || Math.abs(height - heightM) > LEVEL_TOLERANCE_M) return undefined;
    }
    this.taken.push({ fromM: distanceM - half, toM: distanceM + half, edgeM });
    return { distanceM, offsetM: sign * edgeM, heightM };
  }

  private findSide(distanceM: number, edgeM: number): { sign: number; heightM: number } | undefined {
    const outwards = Math.sign(this.ctx.activeLaneOffsetM) || 1;
    for (const sign of [outwards, -outwards]) {
      const heightM = this.heightAt(distanceM, sign * edgeM);
      if (heightM !== undefined && heightM > LOWEST_M && heightM < HIGHEST_M) return { sign, heightM };
    }
    return undefined;
  }

  /** Height above the rails, beside the ride's track. */
  private heightAt(distanceM: number, offsetM: number): number | undefined {
    const holder = new THREE.Group();
    this.ctx.placeOnTrack(holder, distanceM, 1, this.ctx.activeLaneOffsetM);
    // In the frame of a vehicle facing along the route, +x is the positive lane side.
    const point = new THREE.Vector3(offsetM, 0, 0).applyQuaternion(holder.quaternion).add(holder.position);
    const y = this.ctx.platformHeightAt(point);
    return y === undefined ? undefined : y - point.y;
  }
}

/** Puts something on that spot; `turnRad` 0 looks along the route. */
export function standOnPlatform(ctx: CityEventsContext, object: THREE.Object3D, spot: PlatformSpot, turnRad: number): THREE.Group {
  const holder = new THREE.Group();
  ctx.placeOnTrack(holder, spot.distanceM, 1, ctx.activeLaneOffsetM);
  object.position.set(spot.offsetM, spot.heightM, 0);
  object.rotation.set(0, turnRad, 0);
  holder.add(object);
  return holder;
}
