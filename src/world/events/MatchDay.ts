import * as THREE from 'three';
import type { CityEventsContext, CityEventsFrame } from './types';
import { EventModelSlot, type EventModel } from './eventModel';
import { PlatformSearch, standOnPlatform } from './platformSpot';

const SHOW_WITHIN_M = 260;
const FANS_PER_STOP = 6;
const MOST_TRIES = 540;
// The stadium model stands here, see `mhpArena` in the city definition.
const STADIUM = { lat: 48.7923, lon: 9.232 };
const FLOODLIGHT_HEIGHT_M = 30;
const FLOODLIGHT_REACH_M = 190;
const DUSK = 0.45;
/** Cushion height the seated figures were modelled on. */
const SEAT_M = 0.435;

type Stop = { index: number; group: THREE.Group; search: PlatformSearch; tries: number };

/** Football fans in red and white on the platforms and, on the stadium lines, in the tram, and the floodlights after dusk. */
export class MatchDay {
  readonly root = new THREE.Group();
  private readonly slot = new EventModelSlot('fans');
  private readonly stops: Stop[];
  private readonly seated: THREE.Object3D[] = [];
  private names: string[] = [];
  private seatedWanted: boolean;
  private readonly stadium = new THREE.Group();
  private readonly pitchLight = new THREE.PointLight(0xf2f6ff, 0, FLOODLIGHT_REACH_M, 1.2);
  private lampMaterial?: THREE.MeshBasicMaterial;
  private daylight = 1;
  private disposed = false;

  constructor(private readonly ctx: CityEventsContext, stops: number[], onBoard: boolean) {
    this.root.name = 'Match day';
    this.stops = stops.map(index => {
      const group = new THREE.Group();
      group.name = `Fans at ${ctx.route.stations[index].name}`;
      this.root.add(group);
      return { index, group, search: new PlatformSearch(ctx, ctx.route.stations[index].distanceM), tries: 0 };
    });
    this.seatedWanted = onBoard;
    this.pitchLight.position.y = FLOODLIGHT_HEIGHT_M;
    this.stadium.add(this.pitchLight);
    this.root.add(this.stadium);
    this.stadium.position.copy(ctx.projectGeo(STADIUM.lat, STADIUM.lon));
    void ctx.groundHeight(STADIUM.lat, STADIUM.lon).then(height => { if (!this.disposed) this.stadium.position.y = height; });
  }

  update({ distanceM, underground }: CityEventsFrame): void {
    this.slot.want(model => { this.names = model.names('').filter(name => !name.startsWith('seated')); this.addLamps(model); });
    this.stadium.visible = !underground;
    const model = this.slot.model;
    if (!model) return;
    if (this.seatedWanted) this.seatFans(model);
    for (const stop of this.stops) {
      const near = Math.abs(this.ctx.route.stations[stop.index].distanceM - distanceM) < SHOW_WITHIN_M;
      stop.group.visible = near;
      if (near && stop.group.children.length < FANS_PER_STOP && stop.tries < MOST_TRIES) this.addFan(stop, model);
    }
  }

  setDaylightFactor(daylight: number): void {
    this.daylight = daylight;
    const night = THREE.MathUtils.clamp((DUSK - daylight) / DUSK, 0, 1);
    this.pitchLight.intensity = night * 900;
    this.lampMaterial?.color.setScalar(1 + night * 3);
    const lamps = this.stadium.getObjectByName('floodlights');
    if (lamps) lamps.visible = night > 0;
  }

  dispose(): void {
    this.disposed = true;
    this.pitchLight.dispose();
    this.lampMaterial?.dispose();
    for (const fan of this.seated) fan.removeFromParent();
    this.slot.release();
    this.root.clear();
    this.root.removeFromParent();
  }

  private addLamps(model: EventModel): void {
    this.lampMaterial = model.materials.glow.clone();
    const lamps = model.part('floodlights').clone();
    lamps.traverse(object => { if (object instanceof THREE.Mesh) object.material = this.lampMaterial!; });
    this.stadium.add(lamps);
    this.setDaylightFactor(this.daylight);
  }

  private addFan(stop: Stop, model: EventModel): void {
    const count = stop.group.children.length;
    const spot = stop.search.next({ edgeM: 2.7 + (count % 2) * 0.8, lengthM: 1 });
    // Only tries on a standing platform count; the station model may still be loading.
    if (stop.search.sideSign !== undefined) stop.tries++;
    if (!spot) return;
    const fan = model.figure(this.names[(stop.index * 3 + count) % this.names.length]);
    const facingTrack = -Math.sign(spot.offsetM) * Math.PI / 2;
    stop.group.add(standOnPlatform(this.ctx, fan, spot, facingTrack + ((count * 37) % 7 - 3) * 0.12));
  }

  private seatFans(model: EventModel): void {
    this.seatedWanted = false;
    this.ctx.vehicleCars.forEach((car, index) => {
      for (const name of index % 2 ? ['seated-fan-b'] : ['seated-fan-a', 'seated-fan-b']) {
        const seat = this.ctx.reserveSeat(car);
        if (!seat) return;
        const fan = model.figure(name);
        fan.position.set(seat.x, seat.y - SEAT_M, seat.z);
        fan.rotation.y = seat.yaw;
        car.add(fan);
        this.seated.push(fan);
      }
    });
  }
}
