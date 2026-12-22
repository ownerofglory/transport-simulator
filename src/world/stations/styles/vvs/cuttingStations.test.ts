import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { describe, expect, it } from 'vitest';
import type { GtfsRouteFeed } from '../../../../route';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { TrackSpreadProfile } from '../../../trackSpread';
import { disposeStationModel } from '../../StationModelGeometry';
import { conformStaatsgalerie, conformWeinsteige } from './cuttingStationModels';
import {
  FENSTER_DAYLIGHT, FENSTER_HALL, FENSTER_OFFSET_M, STAATSGALERIE_HALL, WEINSTEIGE_DAYLIGHT,
  staatsgalerieService, staatsgalerieTrackSpread, weinsteigeDirection, type StaatsgalerieTrack
} from './cuttingStations';

const { routes } = JSON.parse(readFileSync('public/data/routes-stadtbahn.json', 'utf8')) as GtfsRouteFeed;

async function readModel(name: string) {
  const bytes = Uint8Array.from(gunzipSync(readFileSync('public/data/stations/' + name + '.glb.gz')));
  return (await new GLTFLoader().parseAsync(bytes.buffer, '')).scene;
}

describe('Weinsteige and Staatsgalerie', () => {
  it('resolves every bundled route and identifies short service legs from the boarding positions', () => {
    const seen = new Set<number>();
    for (const route of routes) {
      const w = route.stations.find(stop => stop.name === 'Weinsteige');
      if (w) {
        expect(weinsteigeDirection(route)).toBeDefined();
        expect(weinsteigeDirection({ line: route.line, stations: [w] })).toBe(weinsteigeDirection(route));
      }
      const s = route.stations.find(stop => stop.name === 'Staatsgalerie');
      if (s) {
        const service = staatsgalerieService(route)!;
        seen.add(service.track);
        expect(staatsgalerieService({ line: route.line, stations: [s] })?.track).toBe(service.track);
      }
    }
    expect(seen).toEqual(new Set([1, 2, 3]));
  });

  it('keeps the third Staatsgalerie track while routing the trains along the correct two rails', async () => {
    for (const physicalTrack of [1, 2, 3] as StaatsgalerieTrack[]) {
      const route = routes.find(route => staatsgalerieService(route)?.track === physicalTrack)!;
      const layout = staatsgalerieService(route)!;
      const station = route.stations.find(stop => stop.name === 'Staatsgalerie')!;
      const spread = new TrackSpreadProfile(staatsgalerieTrackSpread(route, 'vvs-stadtbahn'));
      const { routeLengthM } = route;
      const curve = new THREE.LineCurve3(new THREE.Vector3(0, 0, 0), new THREE.Vector3(0, 0, routeLengthM));
      const ctx = {
        curve, route, activeLaneOffsetM: -2.1, oppositeLaneOffsetM: 2.1,
        normalAt: () => new THREE.Vector3(1, 0, 0), laneOffsetAtT: (t: number, x: number) => spread.laneOffsetAt(t * routeLengthM, x)
      } as unknown as WorldLayerContext;
      const model = await readModel('staatsgalerie-stadtbahn');
      try {
        conformStaatsgalerie(model, ctx, station.distanceM, layout);
        for (const track of [1, 2, 3]) {
          const group = model.getObjectByName('Track' + track)!;
          expect(group.visible).toBe(track !== layout.track && track !== layout.opposite);
          if (group.visible) continue;
          const rail = group.children.find(object => object.name.replace(/[^a-z]/gi, '').includes('Polishedrailheads')) as THREE.Mesh;
          const positions = rail.geometry.getAttribute('position');
          for (const along of [-83, -37, 0, 37, 83]) {
            const z = station.distanceM + layout.direction * along;
            const x = spread.laneOffsetAt(z, track === layout.track ? -2.1 : 2.1);
            const near: number[] = [];
            for (let i = 0; i < positions.count; i++) {
              if (Math.abs(positions.getZ(i) - z) < 1) near.push(positions.getX(i));
            }
            expect(Math.abs(Math.min(...near) - (x - .7175 - .038))).toBeLessThan(.16);
            expect(Math.abs(Math.max(...near) - (x + .7175 + .038))).toBeLessThan(.16);
          }
        }
        expect(STAATSGALERIE_HALL.endM).toBeGreaterThan(83);
      } finally { disposeStationModel(model); }
    }
  });

  it.each(['weinsteige-stadtbahn', 'weinsteige-fenster'])('keeps the uphill terrain on the left toward Dürrlewang in %s', async asset => {
    const centerM = 150;
    const routeLengthM = centerM * 2;
    const ctx = {
      curve: new THREE.LineCurve3(new THREE.Vector3(), new THREE.Vector3(0, 0, routeLengthM)),
      route: { routeLengthM },
      normalAt: () => new THREE.Vector3(1, 0, 0)
    } as unknown as WorldLayerContext;
    const servingRoutes = routes.filter(route => route.line === 'U12' && route.stations.some(stop => stop.name === 'Weinsteige'));
    expect(servingRoutes).toHaveLength(2);
    for (const route of servingRoutes) {
      const direction = weinsteigeDirection(route)!;
      const model = await readModel(asset);
      try {
        expect(direction).toBe(route.destination === 'Dürrlewang' ? 1 : -1);
        conformWeinsteige(model, ctx, centerM, direction);
        model.updateMatrixWorld(true);
        const terrainHeight = (x: number) => new THREE.Raycaster(
          new THREE.Vector3(x, 35, centerM), new THREE.Vector3(0, -1, 0)
        ).intersectObject(model).find(hit => hit.object.name.replace(/[^a-z]/gi, '').includes('Woodedslopeandlitter'))?.point.y;
        const uphill = terrainHeight(26 * direction);
        const downhill = terrainHeight(-26 * direction);
        expect(uphill).toBeDefined();
        expect(downhill).toBeDefined();
        expect(uphill! - downhill!).toBeGreaterThan(5);
      } finally {
        disposeStationModel(model);
      }
    }
  });

  it('exports the Weinsteige platforms and a separate daylight window bounded by tunnel roof', async () => {
    const station = await readModel('weinsteige-stadtbahn');
    const fenster = await readModel('weinsteige-fenster');
    try {
      expect(station.getObjectByName('RunningWay')).toBeDefined();
      expect(fenster.getObjectByName('RunningWay')).toBeDefined();
      fenster.updateMatrixWorld(true);
      const roof = (z: number) => new THREE.Raycaster(new THREE.Vector3(-2.08, 3.1, z), new THREE.Vector3(0, 1, 0), 0, 3.8)
        .intersectObject(fenster).some(hit => hit.object.name.replace(/[^a-z]/gi, '').includes('Sootstainedlining'));
      expect(roof(0)).toBe(false);
      expect(roof(FENSTER_DAYLIGHT.startM - 12)).toBe(true);
      expect(roof(FENSTER_DAYLIGHT.endM + 12)).toBe(true);
      expect(FENSTER_OFFSET_M + FENSTER_HALL.endM).toBeLessThan(WEINSTEIGE_DAYLIGHT.startM);
    } finally {
      disposeStationModel(station);
      disposeStationModel(fenster);
    }
  });
});
