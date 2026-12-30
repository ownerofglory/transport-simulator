import * as THREE from 'three';
import type { CityEventsContext, CityEventsFrame } from './types';
import { EventModelSlot, type EventModel } from './eventModel';
import type { FairSeason } from './stuttgartEventPlan';

// The stop Cannstatter Wasen, origin of the Blender model; its x axis runs along the U19 track.
const ORIGIN = { lat: 48.7965, lon: 9.2201 };
const HEADING_RAD = Math.atan2(-0.638, 0.771);
const CENTRE_X_M = -110;
const LOAD_WITHIN_M = 1500;
const UNLOAD_BEYOND_M = 2100;
const GRAVITY = 9.81;

const NIGHT_LIGHT = 1600;

type Motion = (timeS: number) => void;

/** Height of the gondola over one cycle: a slow climb, a short wait, then the fall into the brakes. */
export function dropTowerHeight(timeS: number): number {
  const LOW = 2, HIGH = 52, t = timeS % 38;
  if (t < 25) return THREE.MathUtils.lerp(LOW, HIGH, t / 25);
  if (t < 28) return HIGH;
  const fallen = GRAVITY / 2 * (t - 28) ** 2;
  if (fallen < 34) return HIGH - fallen;
  const since = t - 28 - Math.sqrt(68 / GRAVITY);
  return LOW + (HIGH - 34 - LOW) * Math.exp(-1.5 * since);
}

/** The fairground beside the U19, for the spring festival and the Volksfest. */
export class WasenFair {
  readonly root = new THREE.Group();
  private readonly slot = new EventModelSlot('fair');
  private readonly centre: THREE.Vector3;
  /** Stands in for the glow of all the lamps, which do not light their surroundings themselves. */
  private readonly nightLight = new THREE.PointLight(0xffc68a, 0, 300, 1.35);
  private motions: Motion[] = [];
  private readonly instanced: THREE.InstancedMesh[] = [];
  private readonly ownGeometries: THREE.BufferGeometry[] = [];
  private daylight = 1;
  private timeS = 0;
  private disposed = false;

  constructor(private readonly ctx: Pick<CityEventsContext, 'projectGeo' | 'groundHeight'>, private readonly season: FairSeason) {
    this.root.name = 'Cannstatter Wasen';
    const origin = ctx.projectGeo(ORIGIN.lat, ORIGIN.lon);
    this.root.position.set(origin.x, 0, origin.z);
    // The model has east on +x and north on -z, the world west on +x and north on +z.
    this.root.rotation.y = Math.PI + HEADING_RAD;
    this.root.updateMatrixWorld(true);
    this.centre = new THREE.Vector3(CENTRE_X_M, 0, 80).applyMatrix4(this.root.matrixWorld);
    this.root.visible = false;
  }

  update({ position, underground, deltaSeconds }: Pick<CityEventsFrame, 'position' | 'underground' | 'deltaSeconds'>): void {
    const awayM = Math.hypot(position.x - this.centre.x, position.z - this.centre.z);
    if (awayM < LOAD_WITHIN_M) this.slot.want(model => void this.build(model));
    else if (awayM > UNLOAD_BEYOND_M && this.slot.model) this.clear();
    this.root.visible = !underground && this.motions.length > 0;
    if (!this.root.visible) return;
    this.timeS += deltaSeconds;
    for (const move of this.motions) move(this.timeS);
  }

  setDaylightFactor(daylight: number): void {
    this.daylight = daylight;
    this.slot.model?.setDaylightFactor(daylight);
    this.nightLight.intensity = (1 - daylight) * NIGHT_LIGHT;
  }

  dispose(): void {
    this.disposed = true;
    this.clear();
    this.nightLight.dispose();
    this.root.removeFromParent();
  }

  private clear(): void {
    this.motions = [];
    for (const mesh of this.instanced) mesh.dispose();
    this.instanced.length = 0;
    for (const geometry of this.ownGeometries) geometry.dispose();
    this.ownGeometries.length = 0;
    this.root.clear();
    this.slot.release();
  }

  private async build(model: EventModel): Promise<void> {
    model.setDaylightFactor(this.daylight);
    const fair = model.part('wasen-fairground');
    const heights = new Map<THREE.Object3D, number>();
    const spot = new THREE.Vector3();
    const heightAt = async (x: number, z: number) => {
      const { lat, lon } = this.geoAt(spot.set(x, 0, z).clone());
      return this.ctx.groundHeight(lat, lon);
    };
    const rides = [...fair.children];
    const stallSpots = rides.find(ride => ride.name === 'stalls')!.children
      .map(kind => ({ kind, spots: triples(kind.userData.spots) }));
    const [, stallHeights] = await Promise.all([
      Promise.all(rides.map(async ride => {
        if (ride.name.startsWith('light-strings')) {
          const samples = await Promise.all([-340, -200, -60, 80].map(x => heightAt(x, ride.position.z)));
          heights.set(ride, samples.reduce((sum, height) => sum + height, 0) / samples.length);
        } else heights.set(ride, await heightAt(ride.position.x, ride.position.z));
      })),
      Promise.all(stallSpots.map(({ spots }) => Promise.all(spots.map(([x, y]) => heightAt(x, -y)))))
    ]);
    if (this.disposed || this.slot.model !== model) return;

    const holder = fair.clone();
    const named = (name: string) => holder.getObjectByName(name);
    rides.forEach((ride, index) => { holder.children[index].position.y = heights.get(ride)!; });
    named(this.season === 'spring' ? 'gate-sign-volksfest' : 'gate-sign-spring')?.removeFromParent();
    if (this.season === 'spring') named('fruit-column')?.removeFromParent();

    const stalls = named('stalls')!;
    stalls.position.y = 0;
    stallSpots.forEach(({ kind, spots }, index) => {
      const up = new THREE.Vector3(0, 1, 0);
      const matrices = spots.map(([x, y, turn], copy) => new THREE.Matrix4().compose(
        new THREE.Vector3(x, stallHeights[index][copy], -y), new THREE.Quaternion().setFromAxisAngle(up, turn), new THREE.Vector3(1, 1, 1)));
      this.instances(kind, matrices.length).forEach(mesh => {
        matrices.forEach((matrix, copy) => mesh.setMatrixAt(copy, matrix));
        stalls.add(mesh);
      });
      stalls.getObjectByName(kind.name)?.removeFromParent();
    });
    this.nightLight.position.set(-70, heights.get(rides.find(ride => ride.name === 'ferris-wheel')!)! + 24, -60);
    this.root.add(holder, this.nightLight);
    this.motions = [
      this.ferrisWheel(named('ferris-wheel')!, model),
      spin(named('chairoplane-canopy')!, 7), spin(named('carousel-canopy')!, 18),
      swing(named('swing-ship-hull')!),
      gondola(named('drop-tower-gondola')!),
      this.coaster(named('roller-coaster')!, fair.userData, model)
    ];
  }

  private geoAt(local: THREE.Vector3): { lat: number; lon: number } {
    const c = Math.cos(HEADING_RAD), s = Math.sin(HEADING_RAD);
    const x = local.x, y = -local.z;
    const east = x * c - y * s, north = x * s + y * c;
    return { lat: ORIGIN.lat + north / 111_320, lon: ORIGIN.lon + east / (111_320 * Math.cos(ORIGIN.lat * Math.PI / 180)) };
  }

  /** Instanced copies of every mesh below `part`; the caller sets the matrices. */
  private instances(part: THREE.Object3D, count: number): THREE.InstancedMesh[] {
    const meshes: THREE.InstancedMesh[] = [];
    part.traverse(object => {
      if (!(object instanceof THREE.Mesh) || object instanceof THREE.InstancedMesh) return;
      const mesh = new THREE.InstancedMesh(object.geometry, object.material, count);
      mesh.castShadow = object.castShadow;
      // Copies are spread far beyond the bounds of the first one.
      mesh.frustumCulled = false;
      meshes.push(mesh);
      this.instanced.push(mesh);
    });
    return meshes;
  }

  private ferrisWheel(ride: THREE.Object3D, model: EventModel): Motion {
    const wheel = ride.getObjectByName('ferris-wheel-rotor')!;
    const cabins = [0, 1, 2, 3].map(kind => {
      const part = model.part(`cabin-${kind}`);
      wheel.getObjectByName(`cabin-${kind}`)?.removeFromParent();
      const spots = triples(part.userData.spots).map(([x, , z]) => ({ radius: Math.hypot(x, z), angle: Math.atan2(z, x) }));
      const meshes = this.instances(part, spots.length);
      ride.add(...meshes);
      return { spots, meshes };
    });
    const hub = wheel.position.clone();
    const matrix = new THREE.Matrix4();
    return time => {
      const turn = time * Math.PI * 2 / 240;
      wheel.rotation.z = turn;
      for (const { spots, meshes } of cabins) {
        spots.forEach(({ radius, angle }, index) => {
          matrix.makeTranslation(hub.x + radius * Math.cos(angle + turn), hub.y + radius * Math.sin(angle + turn), hub.z);
          for (const mesh of meshes) mesh.setMatrixAt(index, matrix);
        });
        for (const mesh of meshes) mesh.instanceMatrix.needsUpdate = true;
      }
    };
  }

  private coaster(ride: THREE.Object3D, data: Record<string, unknown>, model: EventModel): Motion {
    ride.getObjectByName('roller-coaster-train')?.removeFromParent();
    const read = (value: unknown) => triples(value).map(([x, y, z]) => new THREE.Vector3(x, z, -y));
    const points = read(data.track), ups = read(data.trackUp);
    const lengths = points.map((point, index) => point.distanceTo(points[(index + 1) % points.length]));
    const totalM = lengths.reduce((sum, length) => sum + length, 0);
    const topM = Math.max(...points.map(point => point.y));
    const car = coasterCar();
    this.ownGeometries.push(car);
    const cars = new THREE.InstancedMesh(car, model.materials.gloss, 5);
    cars.frustumCulled = false;
    this.instanced.push(cars);
    ride.add(cars);

    const position = new THREE.Vector3(), up = new THREE.Vector3(), ahead = new THREE.Vector3(), side = new THREE.Vector3();
    const matrix = new THREE.Matrix4();
    const sample = (distanceM: number, out: THREE.Vector3, outUp?: THREE.Vector3) => {
      let rest = ((distanceM % totalM) + totalM) % totalM, index = 0;
      while (rest > lengths[index]) rest -= lengths[index++];
      const next = (index + 1) % points.length, t = rest / lengths[index];
      out.lerpVectors(points[index], points[next], t);
      outUp?.lerpVectors(ups[index], ups[next], t).normalize();
    };
    let headM = 0, last = 0, speed = 4;
    return time => {
      const dt = Math.min(0.1, Math.max(0, time - last));
      last = time;
      sample(headM, position);
      sample(headM + 2, ahead);
      // Pulled up at a steady pace, then it lives off the height it has gained, less some friction.
      const free = Math.sqrt(Math.max(0, 2 * GRAVITY * (topM - position.y) * 0.8));
      const climbing = headM < liftEndM;
      const target = climbing ? 5 : Math.max(6, free);
      speed += (target - speed) * Math.min(1, dt * 3);
      headM = (headM + speed * dt) % totalM;
      for (let i = 0; i < 5; i++) {
        sample(headM - i * 2.25, position, up);
        sample(headM - i * 2.25 + 0.6, ahead);
        ahead.sub(position).normalize();
        side.crossVectors(up, ahead).normalize();
        up.crossVectors(ahead, side);
        matrix.makeBasis(side, up, ahead).setPosition(position.addScaledVector(up, 0.45));
        cars.setMatrixAt(i, matrix);
      }
      cars.instanceMatrix.needsUpdate = true;
    };
  }
}

/** The track starts in the station and climbs to its top within its first part. */
const liftEndM = 100;

function triples(value: unknown): [number, number, number][] {
  const flat = Array.from(value as ArrayLike<number>);
  return Array.from({ length: flat.length / 3 }, (_, i) => [flat[i * 3], flat[i * 3 + 1], flat[i * 3 + 2]]);
}

function spin(part: THREE.Object3D, secondsPerTurn: number): Motion {
  const rest = part.quaternion.clone(), turn = new THREE.Quaternion(), axis = new THREE.Vector3(0, 1, 0);
  return time => { part.quaternion.copy(rest).multiply(turn.setFromAxisAngle(axis, time * Math.PI * 2 / secondsPerTurn)); };
}

function swing(part: THREE.Object3D): Motion {
  return time => { part.rotation.set(0, 0, 0.95 * Math.sin(time * Math.PI * 2 / 6)); };
}

function gondola(part: THREE.Object3D): Motion {
  return time => { part.position.y = dropTowerHeight(time); };
}

function coasterCar(): THREE.BufferGeometry {
  const colour = new THREE.Color(0x1f5fbf);
  const body = new THREE.BoxGeometry(1.25, 0.62, 1.95);
  const colours = new Float32Array(body.attributes.position.count * 3);
  for (let i = 0; i < colours.length; i += 3) colour.toArray(colours, i);
  body.setAttribute('color', new THREE.BufferAttribute(colours, 3));
  return body;
}
