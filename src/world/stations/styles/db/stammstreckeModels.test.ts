import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { describe, expect, it } from 'vitest';
import { liveStammstreckeStations } from '../../../../features/live/LiveStammstreckeStations';
import { makeProjection } from '../../../../features/live/liveProjection';
import type { GtfsRouteFeed } from '../../../../route';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { TrackSpreadProfile } from '../../../trackSpread';
import { undergroundHallHalfLengthM } from '../../hallExtent';
import { islandSpreadZones } from '../../trackLayout';
import { conformStammstreckeStation } from './stammstreckeModels';
import {
  STAMMSTRECKE_STATIONS, STAMMSTRECKE_STYLE, stammstreckeDirection, stammstreckeHall, stammstreckeStationNames,
  stammstreckeTrackX, type StammstreckeStation
} from './stammstreckeStations';

const { routes } = JSON.parse(readFileSync('public/data/routes-s-bahn.json', 'utf8')) as GtfsRouteFeed;
const plain = (object: THREE.Object3D) => object.name.replace(/[^a-z]/gi, '');
const serving = (name: StammstreckeStation) => routes.filter(route => route.stations.some(stop => stop.name === name));

async function readModel(name: StammstreckeStation) {
  const bytes = Uint8Array.from(gunzipSync(readFileSync(
    `public/data/stations/${STAMMSTRECKE_STATIONS[name].asset}-sbahn.glb.gz`)));
  // Node has no image decoder. Geometry and material names are enough here.
  const loader = new GLTFLoader().register(() => ({
    name: 'no-textures', loadTexture: async () => new THREE.Texture()
  }));
  const { scene } = await loader.parseAsync(bytes.buffer, '');
  scene.updateMatrixWorld(true);
  return scene;
}

const spreadOf = (route: (typeof routes)[number]) =>
  new TrackSpreadProfile(islandSpreadZones(route.stations, 's-bahn', 2.35, STAMMSTRECKE_STYLE));

const conformed = async (name: StammstreckeStation, route: (typeof routes)[number]) => {
  const model = await readModel(name);
  const stop = route.stations.find(station => station.name === name)!;
  const direction = stammstreckeDirection(route, name)!;
  conformStammstreckeStation(model, {
    curve: new THREE.LineCurve3(new THREE.Vector3(), new THREE.Vector3(0, 0, route.routeLengthM)),
    route, normalAt: () => new THREE.Vector3(1, 0, 0)
  } as unknown as WorldLayerContext, name, stop.distanceM, direction);
  model.updateMatrixWorld(true);
  return { model, stop, direction };
};

describe('S-Bahn Stammstrecke models', () => {
  it('resolves both directions, also from an isolated boarding stop', () => {
    for (const name of stammstreckeStationNames) {
      const directions = new Set<number>();
      for (const route of serving(name)) {
        const direction = stammstreckeDirection(route, name);
        const stop = route.stations.find(station => station.name === name)!;
        expect(direction).toBeDefined();
        // The S3 starts and ends at one boarding position of Flughafen/Messe.
        if (!(name === 'Flughafen/Messe' && route.line === 'S3')) {
          expect(stammstreckeDirection({ line: route.line, stations: [stop] }, name)).toBe(direction);
        }
        directions.add(direction!);
      }
      expect(directions.size).toBe(2);
    }
    expect(stammstreckeDirection({ line: 'U2', stations: routes[0].stations }, 'Stadtmitte')).toBeUndefined();
  });

  it('shares its track centres and hall length with the simulator', () => {
    for (const name of stammstreckeStationNames) {
      expect(undergroundHallHalfLengthM('s-bahn', name, STAMMSTRECKE_STYLE)).toBe(stammstreckeHall(name).endM);
      for (const route of serving(name)) {
        const direction = stammstreckeDirection(route, name)!;
        const stop = route.stations.find(station => station.name === name)!;
        for (const along of [-160, -130, -105, 0, 105, 130, 160]) {
          expect(stammstreckeTrackX(name, direction, along) * direction)
            .toBeCloseTo(spreadOf(route).laneOffsetAt(stop.distanceM + direction * along, -2.35));
        }
      }
    }
  });

  it('points along the bundled shapes and gives each stop one Live model', () => {
    for (const name of stammstreckeStationNames) {
      const { center, heading } = STAMMSTRECKE_STATIONS[name];
      const projection = makeProjection(center);
      const forward = new THREE.Vector3(Math.sin(heading), 0, Math.cos(heading));
      for (const route of serving(name)) {
        const direction = stammstreckeDirection(route, name)!;
        const near = route.geoPoints!.map(([lat, lon]) => projection.project(lat, lon)).filter(p => p.length() < 220);
        const travel = near[near.length - 1].clone().sub(near[0]).setY(0).normalize();
        expect(travel.dot(forward) * direction).toBeGreaterThan(.99);
        expect(liveStammstreckeStations(projection, () => 0).filter(model => model.affects(0, 0, route))).toHaveLength(1);
      }
    }
  });

  it.each(stammstreckeStationNames)('keeps rails, platform and car envelope of %s on the running tracks', async name => {
    for (const wanted of [1, -1]) {
      const route = serving(name).find(candidate => stammstreckeDirection(candidate, name) === wanted
        && !/^Schwabstraße$/.test(candidate.destination) && candidate.stations[0].name !== 'Schwabstraße')!;
      const { model, stop, direction } = await conformed(name, route);
      const spread = spreadOf(route);
      // Filderstadt is always the end of the route.
      expect(model.getObjectByName('RunningWaySouth')!.visible).toBe(name === 'Filderstadt');
      const heads: THREE.Mesh[] = [];
      model.traverse(object => {
        if (object instanceof THREE.Mesh && plain(object).includes('Polishedrailheads')) heads.push(object);
      });
      const { endM } = stammstreckeHall(name);
      for (const along of [-150, -130, 0, 129, 150].filter(at => Math.abs(at) < endM)) {
        let outer = -Infinity;
        for (const { geometry } of heads) {
          const points = geometry.getAttribute('position');
          for (let i = 0; i < points.count; i++) {
            if (Math.abs(points.getZ(i) - stop.distanceM - direction * along) < 2) outer = Math.max(outer, points.getX(i));
          }
        }
        expect(Math.abs(outer - spread.laneOffsetAt(stop.distanceM + direction * along, 2.35) - .754)).toBeLessThan(.4);
      }
      const station = model.getObjectByName('Station')!;
      for (const lane of [-2.35, 2.35]) {
        for (let along = 4 - endM; along <= endM - 4; along += 13) {
          const z = stop.distanceM + direction * along;
          const x = spread.laneOffsetAt(z, lane);
          for (const side of [-1.5, 0, 1.5]) {
            const hits = new THREE.Raycaster(
              new THREE.Vector3(x + side, 1.05, z), new THREE.Vector3(0, 1, 0), 0, 3.3).intersectObject(station);
            expect(hits.map(hit => plain(hit.object)), `lane ${lane} at ${along}`).toEqual([]);
          }
        }
        const inward = name === 'Universität' ? -1 : 1;
        const deck = new THREE.Raycaster(
          new THREE.Vector3(spread.laneOffsetAt(stop.distanceM, lane) - inward * Math.sign(lane) * 1.9, 2.5, stop.distanceM + 1.3),
          new THREE.Vector3(0, -1, 0)).intersectObject(station)[0];
        expect(deck.point.y).toBeCloseTo(.2 + .96, 1);
      }
    }
  }, 30_000);

  it('keeps the finished floor above its bedding where the route bends vertically', async () => {
    const name = 'Stuttgart Hauptbahnhof (tief)';
    const model = await readModel(name);
    const routeLengthM = 1000;
    const height = (z: number) => 5 * Math.sin(z / 90); // Radius about 1.6 km at the crests.
    conformStammstreckeStation(model, {
      curve: {
        getPointAt: (t: number) => new THREE.Vector3(0, height(t * routeLengthM), t * routeLengthM),
        getTangentAt: () => new THREE.Vector3(0, 0, 1)
      },
      route: { routeLengthM }, normalAt: () => new THREE.Vector3(1, 0, 0)
    } as unknown as WorldLayerContext, name, 500, 1);
    model.updateMatrixWorld(true);
    const station = model.getObjectByName('Station')!;
    // Centres of the 60 cm slabs, clear of the real joints between them.
    for (let along = -74.1; along < 80; along += 2.4) {
      const z = 500 + along;
      const hit = new THREE.Raycaster(new THREE.Vector3(4.33, height(z) + 2.2, z), new THREE.Vector3(0, -1, 0))
        .intersectObject(station)[0];
      expect(plain(hit.object), `floor at ${along}`).not.toContain('Darkfloorjoints');
    }
  });

  it('keeps Universität on its side platforms and real curve', () => {
    const name = 'Universität';
    const { center } = STAMMSTRECKE_STATIONS[name];
    const projection = makeProjection(center);
    for (const route of serving(name)) {
      const direction = stammstreckeDirection(route, name)!;
      expect(stammstreckeTrackX(name, direction, 0)).toBeCloseTo(-direction * 2.35);
      const live = liveStammstreckeStations(projection, () => 0).find(model => model.affects(0, 0, route))!;
      // The bundled shapes are coarse; none may stray further from the modelled curve than a hall width.
      for (const [lat, lon] of route.geoPoints!) {
        const raw = projection.project(lat, lon);
        if (raw.length() > 100) continue;
        const [moved] = live.conform([raw.clone()], route);
        expect(moved.distanceTo(raw)).toBeLessThan(9);
      }
    }
  });

  it('keeps the route underground up to its end at Filderstadt', () => {
    for (const route of serving('Filderstadt')) {
      const { distanceM } = route.stations.find(stop => stop.name === 'Filderstadt')!;
      expect(route.tunnelRanges!.some(({ startM, endM }) => distanceM >= startM && distanceM <= endM)).toBe(true);
      const end = distanceM < 1 ? 0 : route.controlPoints.length - 1;
      expect(route.surfaceHeightsM![end] - route.controlPoints[end][1]).toBeCloseTo(10, 1);
    }
  });

  it('continues the track beyond the route where services terminate at Schwabstraße', async () => {
    for (const route of [
      routes.find(candidate => candidate.line === 'S4' && candidate.destination === 'Schwabstraße')!,
      routes.find(candidate => candidate.line === 'S4' && candidate.stations[0].name === 'Schwabstraße')!
    ]) {
      const { model } = await conformed('Schwabstraße', route);
      for (const part of ['RunningWay', 'TunnelEnd']) {
        expect(model.getObjectByName(part + 'South')!.visible).toBe(true);
        expect(model.getObjectByName(part + 'North')!.visible).toBe(false);
      }
    }
  });
});
