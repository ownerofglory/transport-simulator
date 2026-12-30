import * as THREE from 'three';
import { readInteriorFloorY, readSeatAnchors } from '../../vehicles/interiorSeating';
import type { CityEventsContext, CityEventsFrame } from './types';
import { EventModelSlot, type EventModel } from './eventModel';
import { PlatformSearch, standOnPlatform, type PlatformSpot } from './platformSpot';

const LOAD_WITHIN_M = 900;
const AT_STOP_M = 24;
const BOARDING_S = 3.6;
/** Shoulder room the horse needs along the aisle. */
const HORSE_LENGTH_M = 2.6;
const SEARCH_WITHIN_M = 400;
const HORSE_SPOT = { edgeM: 2.75, lengthM: 2.4 };

type Phase = 'waiting' | 'boarding' | 'riding' | 'leaving' | 'left';

/** Middle of the longest stretch between two rows of seats, usually by a door. Beyond the outer rows a driver's cab may follow. */
export function widestGap(seatZ: readonly number[]): number {
  const stops = [...seatZ].sort((a, b) => a - b);
  let best = 0, width = -1;
  for (let index = 1; index < stops.length; index++) {
    const gap = stops[index] - stops[index - 1];
    if (gap > width + 0.05) { width = gap; best = (stops[index] + stops[index - 1]) / 2; }
  }
  return best;
}

/** Waits with its rider in Fellbach, boards when the doors open and gets off again two stops later. */
export class HorsePassenger {
  readonly root = new THREE.Group();
  private readonly slot = new EventModelSlot('horse');
  private phase: Phase = 'waiting';
  private readonly searches: [PlatformSearch, PlatformSearch];
  private spots: [PlatformSpot?, PlatformSpot?] = [];
  private pair?: { horse: THREE.Object3D; mounted: THREE.Object3D; onFoot: THREE.Object3D };
  private readonly from = [new THREE.Vector3(), new THREE.Vector3()];
  private readonly to = [new THREE.Vector3(), new THREE.Vector3()];
  private readonly turn = { from: 0, to: 0 };
  private walkedS = 0;

  constructor(private readonly ctx: CityEventsContext, private readonly plan: { boardsAt: number; leavesAt: number }) {
    this.root.name = 'Horse passenger';
    const { stations } = ctx.route;
    this.searches = [new PlatformSearch(ctx, stations[plan.boardsAt].distanceM), new PlatformSearch(ctx, stations[plan.leavesAt].distanceM)];
  }

  update({ distanceM, doorsOpen, deltaSeconds }: CityEventsFrame): void {
    const { stations } = this.ctx.route;
    const boardM = stations[this.plan.boardsAt].distanceM, leaveM = stations[this.plan.leavesAt].distanceM;
    if (Math.abs(distanceM - boardM) < LOAD_WITHIN_M) this.slot.want(model => this.build(model));
    if (!this.pair) return;
    if (!this.spots[1] && Math.abs(distanceM - leaveM) < SEARCH_WITHIN_M) this.spots[1] = this.searches[1].next(HORSE_SPOT);
    if (!this.spots[0]) {
      if (Math.abs(distanceM - boardM) > SEARCH_WITHIN_M) return;
      this.spots[0] = this.searches[0].next(HORSE_SPOT);
      if (this.spots[0]) this.waitAt(this.spots[0]);
      return;
    }
    if (this.phase === 'waiting' && doorsOpen && Math.abs(distanceM - boardM) < AT_STOP_M) this.board();
    else if (this.phase === 'riding' && doorsOpen && Math.abs(distanceM - leaveM) < AT_STOP_M) this.leave();
    // Going back to an earlier stop starts the story again.
    else if (this.phase !== 'waiting' && this.phase !== 'boarding' && distanceM < boardM - AT_STOP_M) this.waitAt(this.spots[0]);
    if (this.phase === 'boarding' || this.phase === 'leaving') this.walk(deltaSeconds);
  }

  dispose(): void {
    for (const object of this.figures()) object.removeFromParent();
    this.slot.release();
    this.root.clear();
    this.root.removeFromParent();
  }

  private figures(): THREE.Object3D[] {
    return this.pair ? [this.pair.horse, this.pair.mounted, this.pair.onFoot] : [];
  }

  private build(model: EventModel): void {
    this.pair = { horse: model.figure('horse'), mounted: model.figure('rider'), onFoot: model.figure('rider-on-foot') };
    this.pair.horse.add(this.pair.mounted);
    this.pair.horse.visible = this.pair.onFoot.visible = false;
    this.root.add(this.pair.horse, this.pair.onFoot);
  }

  private waitAt(spot: PlatformSpot): void {
    const { horse, mounted, onFoot } = this.pair!;
    this.phase = 'waiting';
    // Looks along the platform, a little turned towards the edge.
    standOnPlatform(this.ctx, horse, spot, -Math.sign(spot.offsetM) * 0.2).updateMatrixWorld(true);
    this.root.attach(horse);
    horse.visible = mounted.visible = true;
    onFoot.visible = false;
  }

  private board(): void {
    const { horse, mounted, onFoot } = this.pair!;
    const cars = this.ctx.vehicleCars;
    const car = cars[Math.floor(cars.length / 2)];
    if (!car) return;
    const anchors = readSeatAnchors(car);
    const z = widestGap(anchors.map(seat => seat.z));
    const floorY = readInteriorFloorY(car) ?? 0.95;
    mounted.visible = false;
    onFoot.visible = true;
    onFoot.position.copy(horse.position).add(new THREE.Vector3(0.9, 0, 0).applyQuaternion(horse.quaternion));
    onFoot.rotation.y = horse.rotation.y;
    car.updateWorldMatrix(true, false);
    for (const object of [horse, onFoot]) car.attach(object);
    this.startWalk([new THREE.Vector3(0, floorY, z), new THREE.Vector3(0, floorY, z + HORSE_LENGTH_M / 2 + 0.45)], 0);
    this.phase = 'boarding';
  }

  private leave(): void {
    const { horse, onFoot } = this.pair!;
    // No clear place at that stop: they stay on board.
    const spot = this.spots[1];
    if (!spot) return;
    const target = new THREE.Object3D();
    const place = standOnPlatform(this.ctx, target, spot, 0);
    place.updateMatrixWorld(true);
    for (const object of [horse, onFoot]) this.root.attach(object);
    const horseTo = target.getWorldPosition(new THREE.Vector3());
    const riderTo = target.localToWorld(new THREE.Vector3(0, 0, HORSE_LENGTH_M / 2 + 0.5));
    this.startWalk([horseTo, riderTo], new THREE.Euler().setFromQuaternion(place.quaternion, 'YXZ').y);
    this.phase = 'leaving';
  }

  private startWalk(to: [THREE.Vector3, THREE.Vector3], turnTo: number): void {
    const { horse, onFoot } = this.pair!;
    [horse, onFoot].forEach((object, index) => {
      this.from[index].copy(object.position);
      this.to[index].copy(to[index]);
      // Attaching between frames leaves a full rotation; only the heading matters from here on.
      const heading = new THREE.Euler().setFromQuaternion(object.quaternion, 'YXZ').y;
      object.rotation.set(0, heading, 0);
      if (index === 0) this.turn.from = heading;
    });
    // The shorter way round.
    this.turn.to = this.turn.from + Math.atan2(Math.sin(turnTo - this.turn.from), Math.cos(turnTo - this.turn.from));
    this.walkedS = 0;
  }

  private walk(deltaSeconds: number): void {
    const { horse, onFoot } = this.pair!;
    this.walkedS += deltaSeconds;
    const t = Math.min(1, this.walkedS / BOARDING_S);
    const eased = THREE.MathUtils.smoothstep(t, 0, 1);
    [horse, onFoot].forEach((object, index) => {
      object.position.lerpVectors(this.from[index], this.to[index], eased);
      object.position.y += Math.abs(Math.sin(this.walkedS * 7 + index)) * 0.035 * Math.sin(Math.PI * t);
      object.rotation.y = THREE.MathUtils.lerp(this.turn.from, this.turn.to, eased);
    });
    if (t === 1) this.phase = this.phase === 'boarding' ? 'riding' : 'left';
  }
}
