import * as THREE from 'three';
import type { CityEventsContext, CityEventsFrame } from './types';
import { EventModelSlot, type EventModel } from './eventModel';
import type { TunnelCarPlan } from './stuttgartEventPlan';

const LOAD_WITHIN_M = 1500;
const SHOW_WITHIN_M = 420;
/** People and cones stand on the track bed, below the rail tops the vehicles stand on. */
const TRACK_BED_M = -0.13;

// Metres behind the stranded car and to the side of its track where the other track runs.
const SCENE: { part: string; behindM: number; sideM: number; turnRad?: number; person?: boolean }[] = [
  { part: 'tunnel-estate', behindM: 0, sideM: 0 },
  { part: 'patrol-car', behindM: 9.2, sideM: 0 },
  { part: 'officer-a', behindM: 2.9, sideM: 1.7, turnRad: -0.61, person: true },
  { part: 'officer-b', behindM: 4.6, sideM: -1.45, turnRad: 0.35, person: true },
  { part: 'cone', behindM: -4.2, sideM: -0.9 }, { part: 'cone', behindM: -4.8, sideM: 0.35 },
  { part: 'cone', behindM: -4.2, sideM: 1.4 }, { part: 'cone', behindM: -1.2, sideM: 1.7 }
];

const CRUISE_MPS = 9;
const HURRY_MPS = 17;
const CLOSE_LEAD_M = 45;
const FAR_LEAD_M = 130;
const GONE_LEAD_M = 230;
/** The ride has pulled out of a stop by this much when the car turns up. */
const AFTER_STOP_M = 35;
const ONCOMING_START_M = 330;

export type CarDrive = { carM: number; phase: 'before' | 'driving' | 'gone' };

/** Moves the driving car along the route. It keeps ahead of a ride going the same way and meets one coming towards it. */
export function driveCar(drive: CarDrive, plan: TunnelCarPlan, rideM: number, deltaSeconds: number): CarDrive {
  if (!plan.drive) return drive;
  const { olgaeckM, hauptbahnhofM } = plan.drive;
  const firstM = Math.min(olgaeckM, hauptbahnhofM), lastM = Math.max(olgaeckM, hauptbahnhofM);
  // A new ride, a restart or a jump to another stop starts over.
  if (rideM < firstM + AFTER_STOP_M) return { carM: 0, phase: 'before' };
  if (drive.phase === 'before') {
    if (rideM > lastM - AFTER_STOP_M) return { carM: 0, phase: 'gone' };
    return { carM: rideM + (plan.sameWay ? CLOSE_LEAD_M : ONCOMING_START_M), phase: 'driving' };
  }
  if (drive.phase === 'gone') return drive;
  // Never on the move in sight of the place where it is already stuck.
  const endM = plan.strandedM ?? Infinity;
  if (plan.sameWay && Math.max(drive.carM, rideM + CLOSE_LEAD_M) > endM - GONE_LEAD_M) return { carM: drive.carM, phase: 'gone' };
  const leadM = drive.carM - rideM;
  let speed = CRUISE_MPS;
  if (plan.sameWay) {
    const leaving = drive.carM > hauptbahnhofM;
    if (leadM < CLOSE_LEAD_M || leaving) speed = HURRY_MPS;
    // Out of sight it waits, so that it is there again after the ride's stop.
    else if (leadM > FAR_LEAD_M) speed = 0;
    if (leaving && leadM > GONE_LEAD_M) return { carM: drive.carM, phase: 'gone' };
    return { carM: Math.max(rideM + 25, drive.carM + speed * deltaSeconds), phase: 'driving' };
  }
  if (leadM < -FAR_LEAD_M) return { carM: drive.carM, phase: 'gone' };
  return { carM: drive.carM - speed * deltaSeconds, phase: 'driving' };
}

/** The car in the tunnel, driving at first and later stranded with the police around it. */
export class TunnelCar {
  readonly root = new THREE.Group();
  private readonly slot = new EventModelSlot('tunnel');
  private readonly scene = new THREE.Group();
  private readonly moving = new THREE.Group();
  // Placed once, so that switching the blue light never changes the number of lights in the world.
  private readonly blueLight = new THREE.PointLight(0x2a62ff, 0, 34, 1.6);
  /** Headlights of the patrol car, which light up the scene between the blue flashes. */
  private readonly headlight = new THREE.PointLight(0xfff0d8, 0, 24, 1.5);
  private readonly ownMaterials: THREE.Material[] = [];
  private hazard?: THREE.MeshBasicMaterial;
  private blue?: THREE.MeshBasicMaterial;
  private drive: CarDrive = { carM: 0, phase: 'before' };
  private clockS = 0;

  constructor(private readonly ctx: CityEventsContext, private readonly plan: TunnelCarPlan) {
    this.root.name = 'Car in the tunnel';
    this.root.add(this.scene, this.moving, this.blueLight, this.headlight);
    this.scene.visible = this.moving.visible = false;
    ctx.closeOppositeTrack(plan.closed);
    // It drove from Olgaeck northwards on the track the ride does not use.
    const direction = plan.sameWay ? 1 : -1;
    if (plan.strandedM === undefined) return;
    const beacon = new THREE.Group();
    ctx.placeOnTrack(beacon, plan.strandedM - direction * 9.5, direction, ctx.oppositeLaneOffsetM);
    this.blueLight.position.copy(beacon.position).add(new THREE.Vector3(0, 2, 0));
    ctx.placeOnTrack(beacon, plan.strandedM - direction * 5.5, direction, ctx.oppositeLaneOffsetM);
    this.headlight.position.copy(beacon.position).add(new THREE.Vector3(0, 1.5, 0));
  }

  update({ distanceM, deltaSeconds }: CityEventsFrame): void {
    this.clockS += deltaSeconds;
    const { closed, strandedM } = this.plan;
    if (distanceM > closed.startM - LOAD_WITHIN_M && distanceM < closed.endM + 200) this.slot.want(model => this.build(model));
    this.scene.visible = strandedM !== undefined && Math.abs(distanceM - strandedM) < SHOW_WITHIN_M;
    this.drive = driveCar(this.drive, this.plan, distanceM, deltaSeconds);
    this.moving.visible = this.drive.phase === 'driving' && this.moving.children.length > 0;
    if (this.moving.visible) this.ctx.placeOnTrack(this.moving, this.drive.carM, this.plan.sameWay ? 1 : -1, this.ctx.oppositeLaneOffsetM);

    const hazardOn = this.clockS % 0.8 < 0.4;
    this.hazard?.color.setScalar(hazardOn ? 1.6 : 0.12);
    // Two quick flashes, then a pause.
    const beat = this.clockS % 0.95;
    const blueOn = beat < 0.09 || (beat > 0.17 && beat < 0.26);
    this.blue?.color.setScalar(blueOn ? 2 : 0.18);
    this.headlight.intensity = this.scene.visible && this.slot.model ? 22 : 0;
    this.blueLight.intensity = this.scene.visible && this.slot.model && blueOn ? 160 : 0;
  }

  setDaylightFactor(): void {
    // Always dark down there.
    this.slot.model?.setDaylightFactor(0);
  }

  dispose(): void {
    this.ctx.closeOppositeTrack(null);
    for (const material of this.ownMaterials) material.dispose();
    this.slot.release();
    this.blueLight.dispose();
    this.headlight.dispose();
    this.root.clear();
    this.root.removeFromParent();
  }

  private build(model: EventModel): void {
    model.setDaylightFactor(0);
    const lamp = () => {
      const material = model.materials.flash.clone();
      this.ownMaterials.push(material);
      return material;
    };
    this.hazard = lamp();
    this.blue = lamp();
    const off = lamp();
    off.color.setScalar(0.12);
    if (this.plan.strandedM !== undefined) this.buildScene(model, this.plan.strandedM);
    const car = model.part('tunnel-estate').clone();
    relight(car, model.materials.flash, off);
    this.moving.add(car);
  }

  private buildScene(model: EventModel, strandedM: number): void {
    const direction = this.plan.sameWay ? 1 : -1;
    // Seen in driving direction the ride's track lies to the right of the car, or to the left of an oncoming one.
    const side = this.plan.sameWay ? -1 : 1;
    for (const { part, behindM, sideM, turnRad = 0, person } of SCENE) {
      const holder = new THREE.Group();
      const object = person ? model.figure(part) : model.part(part).clone();
      if (part === 'tunnel-estate') relight(object, model.materials.flash, this.hazard!);
      if (part === 'patrol-car') relight(object, model.materials.flash, this.blue!);
      object.position.set(sideM * side, person || part === 'cone' ? TRACK_BED_M : 0, 0);
      object.rotation.y = turnRad * side;
      holder.add(object);
      this.ctx.placeOnTrack(holder, strandedM - direction * behindM, direction, this.ctx.oppositeLaneOffsetM);
      this.scene.add(holder);
    }
  }
}

function relight(object: THREE.Object3D, from: THREE.Material, to: THREE.Material): void {
  object.traverse(child => { if (child instanceof THREE.Mesh && child.material === from) child.material = to; });
}
