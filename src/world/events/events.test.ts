import { gunzipSync } from 'node:zlib';
import { readFileSync } from 'node:fs';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { describe, expect, it, vi } from 'vitest';
import type { DemoRoute } from '../../route';
import { driveCar, type CarDrive } from './TunnelCar';
import { dropTowerHeight } from './WasenFair';
import { widestGap } from './HorsePassenger';
import { EventModel, EventModelSlot, type EventModelFile } from './eventModel';
import { PlatformSearch } from './platformSpot';
import type { CityEventsContext } from './types';
import type { TunnelCarPlan } from './stuttgartEventPlan';

const load = async (file: EventModelFile) => {
  const bytes = gunzipSync(readFileSync(`public/data/easter-eggs/${file}.glb.gz`));
  const gltf = await new GLTFLoader().parseAsync(Uint8Array.from(bytes).buffer, '');
  return new EventModel(gltf.scene);
};

describe('event models', () => {
  it('contain every part the app asks for', async () => {
    const [tunnel, horse, fans, fair] = await Promise.all((['tunnel', 'horse', 'fans', 'fair'] as const).map(load));
    for (const name of ['tunnel-estate', 'patrol-car', 'cone', 'officer-a-near', 'officer-b-far']) expect(tunnel.part(name)).toBeDefined();
    for (const name of ['horse', 'rider', 'rider-on-foot']) expect(horse.figure(name).children).toHaveLength(1);
    expect(fans.names('').filter(name => !name.startsWith('seated'))).toHaveLength(8);
    expect(fans.part('floodlights')).toBeDefined();
    for (const name of ['ferris-wheel-rotor', 'cabin-3', 'chairoplane-canopy', 'carousel-canopy', 'swing-ship-hull', 'drop-tower-gondola',
      'roller-coaster', 'stalls', 'gate-sign-spring', 'gate-sign-volksfest', 'fruit-column']) expect(fair.part(name)).toBeDefined();
    const size = new THREE.Box3().setFromObject(tunnel.part('tunnel-estate')).getSize(new THREE.Vector3());
    expect(size.z).toBeGreaterThan(4.4);
    expect(size.z).toBeLessThan(5.1);
  });

  it('are dropped when nobody wants them any more', async () => {
    const model = new EventModel(new THREE.Group());
    const dispose = vi.spyOn(model, 'dispose');
    let finish!: (model: EventModel) => void;
    const slot = new EventModelSlot('horse', () => new Promise(resolve => { finish = resolve; }));
    const ready = vi.fn();
    slot.want(ready);
    slot.release();
    finish(model);
    await Promise.resolve();
    expect(ready).not.toHaveBeenCalled();
    expect(dispose).toHaveBeenCalledOnce();
  });
});

describe('driving car', () => {
  const plan: TunnelCarPlan = { sameWay: true, strandedM: 2100, drive: { olgaeckM: 0, hauptbahnhofM: 1300 }, closed: { startM: 0, endM: 2300 } };
  const before: CarDrive = { carM: 0, phase: 'before' };

  it('stays ahead of the ride and is gone well before the police scene', () => {
    let drive = before;
    let seen = false;
    for (let rideM = 0; rideM < 2100; rideM += 0.4) {
      drive = driveCar(drive, plan, rideM, 0.025);
      if (drive.phase !== 'driving') continue;
      seen = true;
      expect(drive.carM).toBeGreaterThan(rideM);
      expect(drive.carM).toBeLessThan(1900);
    }
    expect(seen).toBe(true);
    expect(drive.phase).toBe('gone');
    expect(driveCar(drive, plan, 0, 0.025).phase).toBe('before');
  });

  it('comes towards a ride in the other direction', () => {
    const towards: TunnelCarPlan = { sameWay: false, drive: { olgaeckM: 1300, hauptbahnhofM: 0 }, closed: { startM: 0, endM: 1500 } };
    const start = driveCar(before, towards, 60, 0.1);
    expect(start.carM).toBeGreaterThan(60);
    expect(driveCar(start, towards, 60, 1).carM).toBeLessThan(start.carM);
  });
});

it('the drop tower climbs slowly, falls fast and never leaves its mast', () => {
  const heights = Array.from({ length: 760 }, (_, i) => dropTowerHeight(i / 20));
  expect(Math.min(...heights)).toBeGreaterThanOrEqual(2);
  expect(Math.max(...heights)).toBe(52);
  expect(dropTowerHeight(30)).toBeLessThan(33);
  expect(dropTowerHeight(37.9)).toBeLessThan(2.5);
});

it('the horse picks the longest stretch without seats', () => {
  expect(widestGap([-3, -2, 3, 4])).toBeCloseTo(0.5);
  expect(widestGap([])).toBeCloseTo(0);
});

it('people get clear places on the platform, apart from each other and from machines', () => {
  const ctx = {
    route: { routeLengthM: 500 } as DemoRoute, activeLaneOffsetM: 2.1,
    placeOnTrack: (object: THREE.Group, distanceM: number) => { object.position.set(0, 10, distanceM); },
    // Platform on the positive side only, with a machine from 99 to 101 m.
    platformHeightAt: (point: THREE.Vector3) => point.x < 0 ? undefined : point.z > 99 && point.z < 101 ? 12.8 : 10.9
  } as unknown as CityEventsContext;
  const search = new PlatformSearch(ctx, 100);
  const spots = Array.from({ length: 240 }, () => search.next({ edgeM: 2.7, lengthM: 1 })).filter(spot => spot !== undefined);
  expect(spots.length).toBeGreaterThan(5);
  for (const spot of spots) {
    expect(spot).toMatchObject({ offsetM: 2.7 });
    expect(spot.distanceM <= 99 || spot.distanceM >= 101).toBe(true);
  }
  const along = spots.map(spot => spot.distanceM).sort((a, b) => a - b);
  for (let i = 1; i < along.length; i++) expect(along[i] - along[i - 1]).toBeGreaterThanOrEqual(1);
});
