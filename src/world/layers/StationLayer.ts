import { cityTunnelHallSpan, cityTunnelService, isCityTunnelStation } from '../stations/styles/vvs/cityTunnelStations';
import { conformCityTunnelStation, loadCityTunnelStation } from '../stations/styles/vvs/cityTunnelStationModels';
import {
  FENSTER_DAYLIGHT, FENSTER_HALL, FENSTER_OFFSET_M, STAATSGALERIE_DAYLIGHT, STAATSGALERIE_HALL,
  WEINSTEIGE_DAYLIGHT, WEINSTEIGE_HALL, insideSpan, staatsgalerieService, weinsteigeDirection, type StationSpan
} from '../stations/styles/vvs/cuttingStations';
import {
  ENBW_CITY_DAYLIGHT, ENBW_CITY_HALL, enbwCityDirection
} from '../stations/styles/vvs/enbwCityLayout';
import { PRAGSATTEL_DAYLIGHT, PRAGSATTEL_HALL, pragsattelDirection } from '../stations/styles/vvs/pragsattelLayout';
import { conformEnbwCity, conformPragsattel, conformStaatsgalerie, conformWeinsteige, loadCuttingModel } from '../stations/styles/vvs/cuttingStationModels';
import {
  SURFACE_STATIONS, hasModelledOverhead, orientSpan, surfaceStationAt, surfaceStationCenterM, surfaceStationDirection
} from '../stations/styles/vvs/surfaceStations';
import { conformSurfaceStation } from '../stations/styles/vvs/surfaceStationModels';
import { zackeStationAt, zackeStationDirection } from '../stations/styles/vvs/zackeStations';
import { conformZackeStation, loadZackeStation } from '../stations/styles/vvs/zackeStationModels';
import * as THREE from 'three';
import { makeLabelTexture } from '../../labels';
import type { GuidewayKind } from '../../domain/transport';
import { BuilderRegistry } from '../../engine/builders/BuilderRegistry';
import { serviceAt } from '../stations/stationService';
import { createStationStyleRegistry, orientAlongRoute, resolveStationPlacement } from '../stations';
import type { StationInstance, StationStyleProvider } from '../stations';
import type { WorldLayerContext } from './WorldLayerContext';
import type { StationConfig } from '../../simulator/simulator-types';
import { buildKitStops, loadStopKit, stopDesignFor } from '../stations/stopKit';
import type { WeatherKind } from '../weather';
import { unpack } from '../scenery/SurveyModels';
import { HAUPTBAHNHOF_STYLE, hauptbahnhofTrack, isHauptbahnhofStadtbahn } from '../stations/styles/vvs/hauptbahnhofLayout';
import { conformHauptbahnhofToRoute, loadHauptbahnhofModel } from '../stations/styles/vvs/hauptbahnhofModel';
import { schlossplatzTrack } from '../stations/styles/vvs/schlossplatzLayout';
import { conformSchlossplatzToRoute, loadSchlossplatzModel } from '../stations/styles/vvs/schlossplatzModel';
import { charlottenplatzLevel, charlottenplatzTrack } from '../stations/styles/vvs/charlottenplatzLayout';
import { conformCharlottenplatzToRoute, loadCharlottenplatzModel } from '../stations/styles/vvs/charlottenplatzModel';
import { isRotebuehlplatzStadtbahn, rotebuehlplatzTrack } from '../stations/styles/vvs/rotebuehlplatzLayout';
import { conformRotebuehlplatzToRoute, loadRotebuehlplatzModel } from '../stations/styles/vvs/rotebuehlplatzModel';
import { killesbergDirection } from '../stations/styles/vvs/killesbergLayout';
import { conformKillesbergToRoute, loadKillesbergModel } from '../stations/styles/vvs/killesbergModel';
import { degerlochTrack } from '../stations/styles/vvs/degerlochLayout';
import { conformDegerlochToRoute, loadDegerlochModel } from '../stations/styles/vvs/degerlochModel';
import { WALDAU_PORTAL_M, waldauDirection, type WaldauDirection } from '../stations/styles/vvs/waldauLayout';
import { conformWaldauToRoute, loadWaldauModel } from '../stations/styles/vvs/waldauModel';
import { STAMMSTRECKE_STYLE, isStammstreckeStation, stammstreckeDirection } from '../stations/styles/db/stammstreckeStations';
import { OPEN_STATIONS, openStationAt, openStationCenterM, openStationDirection } from '../stations/styles/db/openStations';
import { conformOpenStation, loadOpenStation } from '../stations/styles/db/openStationModels';
import { conformStammstreckeStation, loadStammstreckeStation } from '../stations/styles/db/stammstreckeModels';
import { disposeStationModel } from '../stations/StationModelGeometry';

// Station models are large, so only those near the train are kept. At line speed this leaves a minute and a half to
// load the next one. Slow lines still load what the camera can see ahead.
const STATION_LOAD_LEAD_S = 90;
const MIN_STATION_LOAD_M = 1500;
// Unloading further out than loading keeps a stop at the limit from loading again and again.
const STATION_UNLOAD_MARGIN_M = 500;
// A platform is a few pixels tall here, yet every stop costs as many draw calls as one beside the train.
const STATION_DRAW_M = 1500;

interface StationModelSlot {
  readonly centerM: number;
  readonly load: () => Promise<THREE.Group>;
  readonly fallback: THREE.Object3D | undefined;
  readonly align: (model: THREE.Group) => void;
  wanted: boolean;
  loading: boolean;
  model?: THREE.Group;
}

/** Builds platforms, canopies, signage, and stops for every guideway type. */
export class StationLayer {
  /** All meshes go under this group; the world adds it to the scene. */
  readonly root = new THREE.Group();
  // Data-driven station styles selected by the active mode's stationStyleId.
  // Modes without a registered style fall back to the per-guideway builders.
  private readonly styleRegistry = createStationStyleRegistry();
  private activeStyle: StationStyleProvider | undefined;
  private disposed = false;
  private readonly cuttings: { centerM: number; hall: StationSpan; daylight: StationSpan; light: number }[] = [];
  private readonly modelSlots: StationModelSlot[] = [];
  private readonly bounds = new WeakMap<THREE.Object3D, THREE.Box3>();
  private waldauOpening?: { centerM: number; direction: WaldauDirection };
  // Per-guideway station builders; unmapped kinds fall back to rail stations.
  private readonly builders = new BuilderRegistry<GuidewayKind, () => void>()
    .register('bus', () => this.buildStreetStops())
    .register('ferry', () => this.buildFerryStops())
    .register('schwebebahn', () => this.buildSchwebebahnStations())
    .register('s-bahn', () => this.buildSbahnStations())
    .register('zacke', () => this.buildMountainRailwayStops())
    .register('seilbahn', () => this.buildMountainRailwayStops());

  constructor(
    private readonly ctx: WorldLayerContext,
    private readonly replaceTunnelSpan?: (centerM: number, span: StationSpan) => void
  ) {}

  build(): void {
    const style = this.resolveStationStyle();
    if (style) {
      this.activeStyle = style;
      this.buildStyledStations(style);
      return;
    }
    this.builders.resolve(this.ctx.guidewayKind)();
  }

  dispose(): void {
    this.disposed = true;
  }

  /** Loads the models the train comes near to and drops those it has left behind. */
  updateLoading(distanceM: number): void {
    const loadM = Math.max(MIN_STATION_LOAD_M, this.ctx.route.speedLimitMps * STATION_LOAD_LEAD_S);
    for (const slot of this.modelSlots) {
      const awayM = Math.abs(slot.centerM - distanceM);
      if (!slot.wanted && awayM <= loadM) {
        slot.wanted = true;
        this.loadModel(slot);
      } else if (slot.wanted && awayM > loadM + STATION_UNLOAD_MARGIN_M) {
        slot.wanted = false;
        this.unloadModel(slot);
      }
    }
  }

  /** Draws only the stops near the camera. Anything added later joins in by itself. */
  updateVisibility(eye: THREE.Vector3): void {
    for (const stop of this.root.children) {
      let bounds = this.bounds.get(stop);
      if (!bounds) {
        bounds = new THREE.Box3().setFromObject(stop);
        this.bounds.set(stop, bounds);
      }
      stop.visible = bounds.distanceToPoint(eye) <= STATION_DRAW_M && !this.isReplaced(stop);
    }
  }

  enclosureAt(distanceM: number): number | undefined {
    for (const cutting of this.cuttings) {
      if (insideSpan(distanceM, cutting.hall)) return insideSpan(distanceM, cutting.daylight) ? cutting.light : 1;
    }
    const opening = this.waldauOpening;
    if (!opening || Math.abs(distanceM - opening.centerM) >= WALDAU_PORTAL_M) return undefined;
    // The north track has a concrete slab overhead and shares daylight from the south opening.
    return opening.direction === 1 ? 0 : 0.32;
  }

  hasCuttingAt(distanceM: number): boolean {
    return this.cuttings.some(cutting => insideSpan(distanceM, cutting.hall));
  }

  /** Open at one end or both, so trains leave it into the landscape rather than a tunnel. */
  hasOpenCuttingAt(distanceM: number): boolean {
    return this.cuttings.some(({ hall, daylight }) =>
      insideSpan(distanceM, hall) && (daylight.startM <= hall.startM || daylight.endM >= hall.endM));
  }

  private addCutting(centerM: number, direction: number, hall: StationSpan, daylight: StationSpan, light = 0): void {
    const relativeHall = orientSpan(hall, direction);
    const relativeDaylight = orientSpan(daylight, direction);
    this.replaceTunnelSpan?.(centerM, relativeHall);
    // A model that loads again finds its cutting still in place.
    if (this.cuttings.some(cutting => cutting.centerM === centerM)) return;
    this.cuttings.push({
      centerM,
      hall: { startM: centerM + relativeHall.startM, endM: centerM + relativeHall.endM },
      daylight: { startM: centerM + relativeDaylight.startM, endM: centerM + relativeDaylight.endM },
      light
    });
  }

  setWeather(kind: WeatherKind): void {
    this.activeStyle?.setWeather?.(kind);
  }

  // Prefer the mode's explicit stationStyleId; otherwise every stadtbahn-guideway
  // city (Odessa/Ulm/… trams, not just Stuttgart) falls back to the vvs-stadtbahn
  // provider, which is the generic light-rail design the legacy buildRailStations
  // produced. Non-rail guideways use their dedicated builders.
  private resolveStationStyle(): StationStyleProvider | undefined {
    const explicit = this.styleRegistry.resolveOptional(this.ctx.stationStyleId);
    if (explicit) return explicit;
    if (this.ctx.guidewayKind === 'stadtbahn') return this.styleRegistry.resolveOptional('vvs-stadtbahn');
    return undefined;
  }

  // Coordinator path for data-driven station styles: resolve placement + a
  // visual definition per stop, then let the provider build it.
  private buildStyledStations(style: StationStyleProvider): void {
    const buildContext = { layer: this.ctx, root: this.root };
    // A heritage tram that passes a stop in both directions needs its fallback once.
    const borrowed = new Map<string, StationInstance>();
    (this.ctx.route.sceneryStations ?? this.ctx.route.stations).forEach((station, index) => {
      const placement = resolveStationPlacement(station, index, this.ctx);
      const service = serviceAt(this.ctx.route, station);
      const definition = style.resolve(station, { layer: this.ctx, placement });
      const fallback = (station.servedAs && borrowed.get(station.name)) || style.build(definition, placement, buildContext);
      if (station.servedAs) borrowed.set(station.name, fallback);
      const surfaceName = this.ctx.stationStyleId === HAUPTBAHNHOF_STYLE
        ? surfaceStationAt(service, station.name) : undefined;
      if (this.ctx.stationStyleId === HAUPTBAHNHOF_STYLE && station.name === 'Weinsteige') {
        const direction = weinsteigeDirection(this.ctx.route);
        if (direction) {
          this.installModel(station.distanceM, () => loadCuttingModel('weinsteige-stadtbahn', 'Weinsteige · Stadtbahn'), fallback.root, model => {
            conformWeinsteige(model, this.ctx, station.distanceM, direction);
            this.addCutting(station.distanceM, direction, WEINSTEIGE_HALL, WEINSTEIGE_DAYLIGHT);
          });
          const center = station.distanceM + direction * FENSTER_OFFSET_M;
          if (center > 0 && center < this.ctx.route.routeLengthM) {
            this.installModel(center, () => loadCuttingModel('weinsteige-fenster', 'Weinsteige · Wernhaldenklinge'), undefined, model => {
              conformWeinsteige(model, this.ctx, center, direction);
              this.addCutting(center, direction, FENSTER_HALL, FENSTER_DAYLIGHT);
            });
          }
        }
      } else if (this.ctx.stationStyleId === HAUPTBAHNHOF_STYLE && station.name === 'Staatsgalerie') {
        const tracks = staatsgalerieService(service);
        if (tracks) {
          this.installModel(station.distanceM, () => loadCuttingModel('staatsgalerie-stadtbahn', 'Staatsgalerie · Stadtbahn'), fallback.root, model => {
            conformStaatsgalerie(model, this.ctx, station.distanceM, tracks);
            this.addCutting(station.distanceM, tracks.direction, STAATSGALERIE_HALL, STAATSGALERIE_DAYLIGHT,
              tracks.track === 3 ? 0.32 : 0);
          });
        }
      } else if (this.ctx.stationStyleId === HAUPTBAHNHOF_STYLE && station.name === 'EnBW City') {
        const direction = enbwCityDirection(this.ctx.route);
        if (direction) {
          this.installModel(station.distanceM, () => loadCuttingModel('enbw-city-stadtbahn', 'EnBW City · Stadtbahn'), fallback.root, model => {
            conformEnbwCity(model, this.ctx, station.distanceM, direction);
            // Daylight falls through the central slot, with the shells still covering both tracks.
            this.addCutting(station.distanceM, direction, ENBW_CITY_HALL, ENBW_CITY_DAYLIGHT, 0.25);
          });
        }
      } else if (this.ctx.stationStyleId === HAUPTBAHNHOF_STYLE && station.name === 'Pragsattel') {
        const direction = pragsattelDirection(this.ctx.route);
        if (direction) {
          this.installModel(station.distanceM, () => loadCuttingModel('pragsattel-stadtbahn', 'Pragsattel · Stadtbahn'), fallback.root, model => {
            conformPragsattel(model, this.ctx, station.distanceM, direction);
            this.addCutting(station.distanceM, direction, PRAGSATTEL_HALL, PRAGSATTEL_DAYLIGHT);
          });
        }
      } else if (surfaceName) {
        const name = surfaceName;
        const direction = surfaceStationDirection(service, name);
        if (direction) {
          const { asset, cutting, daylightShade, hall, ramp, tunnelEndM } = SURFACE_STATIONS[name];
          const centerM = surfaceStationCenterM(name, station.distanceM);
          this.installModel(centerM, () => loadCuttingModel(`${asset}-stadtbahn`, `${name} · Stadtbahn`), fallback.root, model => {
            conformSurfaceStation(model, this.ctx, name, centerM, direction, hasModelledOverhead(service, name));
            if (cutting) this.addCutting(centerM, direction, hall, cutting, daylightShade);
            if (tunnelEndM !== undefined) this.replaceTunnelSpan?.(centerM, orientSpan(hall, direction));
          });
          if (ramp) this.installModel(centerM, () => loadCuttingModel(`${ramp.asset}-stadtbahn`, `${name} · Tunnelrampe`), undefined, model => {
            conformSurfaceStation(model, this.ctx, name, centerM, direction, true);
            this.replaceTunnelSpan?.(centerM, orientSpan(ramp.hall, direction));
          });
        }
      }
      if (placement.underground && this.ctx.stationStyleId === HAUPTBAHNHOF_STYLE) {
        if (isCityTunnelStation(station.name)) {
          const name = station.name;
          const tracks = cityTunnelService(service, name);
          if (tracks) this.installModel(station.distanceM, () => loadCityTunnelStation(name), fallback.root, model => {
            conformCityTunnelStation(model, this.ctx, name, station.distanceM, tracks);
            this.replaceTunnelSpan?.(station.distanceM, cityTunnelHallSpan(name, tracks.direction));
          });
        } else if (isHauptbahnhofStadtbahn(station.name)) {
          const track = hauptbahnhofTrack(this.ctx.route);
          if (track) this.installModel(station.distanceM, () => loadHauptbahnhofModel(), fallback.root,
            model => conformHauptbahnhofToRoute(model, this.ctx, placement, track));
        } else if (station.name === 'Charlottenplatz') {
          const track = charlottenplatzTrack(this.ctx.route);
          if (track) this.installModel(station.distanceM, () => loadCharlottenplatzModel(charlottenplatzLevel(track)), fallback.root,
            model => conformCharlottenplatzToRoute(model, this.ctx, placement, track));
        } else if (isRotebuehlplatzStadtbahn(station.name)) {
          const track = rotebuehlplatzTrack(this.ctx.route);
          if (track) this.installModel(station.distanceM, () => loadRotebuehlplatzModel(), fallback.root,
            model => conformRotebuehlplatzToRoute(model, this.ctx, placement, track));
        } else if (station.name === 'Killesberg') {
          const direction = killesbergDirection(this.ctx.route);
          if (direction) this.installModel(station.distanceM, () => loadKillesbergModel(), fallback.root,
            model => conformKillesbergToRoute(model, this.ctx, placement, direction));
        } else if (station.name === 'Degerloch') {
          const track = degerlochTrack(this.ctx.route);
          if (track) this.installModel(station.distanceM, () => loadDegerlochModel(), fallback.root,
            model => conformDegerlochToRoute(model, this.ctx, placement, track));
        } else if (station.name === 'Waldau') {
          const direction = waldauDirection(this.ctx.route);
          if (direction) this.installModel(station.distanceM, () => loadWaldauModel(), fallback.root, model => {
            conformWaldauToRoute(model, this.ctx, placement, direction);
            this.waldauOpening = { centerM: station.distanceM, direction };
          });
        } else if (station.name === 'Schlossplatz') {
          const track = schlossplatzTrack(this.ctx.route);
          if (track) this.installModel(station.distanceM, () => loadSchlossplatzModel(), fallback.root,
            model => conformSchlossplatzToRoute(model, this.ctx, placement, track));
        }
      }

      if (placement.underground && this.ctx.stationStyleId === STAMMSTRECKE_STYLE && isStammstreckeStation(station.name)) {
        const direction = stammstreckeDirection(this.ctx.route, station.name);
        const name = station.name;
        if (direction) this.installModel(station.distanceM, () => loadStammstreckeStation(name), fallback.root,
          model => conformStammstreckeStation(model, this.ctx, name, station.distanceM, direction));
      }
      const openName = this.ctx.stationStyleId === STAMMSTRECKE_STYLE ? openStationAt(this.ctx.route, station.name) : undefined;
      const openDirection = openName && openStationDirection(this.ctx.route, openName);
      if (openName && openDirection) {
        const { hall } = OPEN_STATIONS[openName];
        const centerM = openStationCenterM(this.ctx.route, openName, openDirection);
        this.installModel(centerM, () => loadOpenStation(openName), fallback.root, model => {
          conformOpenStation(model, openName, this.ctx, centerM, openDirection);
          this.addCutting(centerM, openDirection, hall, hall);
        });
      }

      const model = this.ctx.survey?.data.stations?.[station.name];
      if (model && !placement.underground) {
        const group = new THREE.Group();
        group.name = `Blender station ${station.name}`;
        group.position.copy(placement.center);
        const direction = placement.tangent.clone();
        if (direction.z < 0) direction.negate();
        orientAlongRoute(group, direction);
        const mesh = new THREE.Mesh(unpack(model), new THREE.MeshStandardMaterial({
          vertexColors: true, roughness: 0.75, side: THREE.DoubleSide
        }));
        mesh.castShadow = mesh.receiveShadow = true;
        group.add(mesh);
        const signMaterial = new THREE.MeshBasicMaterial({
          map: makeLabelTexture(station.name, { width: 768, height: 128, bg: '#174a73', fg: '#fff' }),
          side: THREE.DoubleSide
        });
        const sign = new THREE.Mesh(new THREE.PlaneGeometry(3.2, 0.6), signMaterial);
        sign.position.set(0, 3.2, -13);
        sign.rotation.y = Math.PI / 2;
        group.add(sign);
        this.ctx.stationMarkers.push(sign);
        this.root.add(group);
      }
    });
  }

  private installModel(
    centerM: number, load: () => Promise<THREE.Group>, fallback: THREE.Object3D | undefined,
    align: (model: THREE.Group) => void
  ): void {
    this.modelSlots.push({ centerM, load, fallback, align, wanted: false, loading: false });
  }

  private loadModel(slot: StationModelSlot): void {
    // A request still running from the last approach fills the slot.
    if (slot.loading || slot.model) return;
    slot.loading = true;
    void slot.load().then(model => {
      if (this.disposed || !slot.wanted) {
        disposeStationModel(model);
        return;
      }
      try {
        slot.align(model);
        if (slot.fallback) slot.fallback.visible = false;
        this.root.add(model);
        slot.model = model;
      } catch (error) {
        disposeStationModel(model);
        throw error;
      }
    }).catch(error => console.warn('Station model unavailable. Using the station fallback.', error))
      .finally(() => { slot.loading = false; });
  }

  private unloadModel(slot: StationModelSlot): void {
    if (!slot.model) return;
    disposeStationModel(slot.model);
    slot.model = undefined;
    if (slot.fallback) slot.fallback.visible = !this.isReplaced(slot.fallback);
  }

  private isReplaced(stop: THREE.Object3D): boolean {
    return this.modelSlots.some(slot => slot.fallback === stop && slot.model);
  }

  private buildSbahnStations(): void {
    const platformMaterial = new THREE.MeshStandardMaterial({ color: 0xb6b3aa, roughness: 0.96 });
    const edgeMaterial = new THREE.MeshStandardMaterial({ color: 0x777a7b, roughness: 0.9 });
    const tactileMaterial = new THREE.MeshStandardMaterial({ color: 0xe9e4d3, roughness: 0.94 });
    const dbBlue = new THREE.MeshStandardMaterial({ color: 0x173f73, roughness: 0.5 });
    const steel = new THREE.MeshStandardMaterial({ color: 0x747b7f, roughness: 0.45, metalness: 0.55 });
    const glass = new THREE.MeshStandardMaterial({ color: 0xaacbd4, transparent: true, opacity: 0.34, roughness: 0.1, side: THREE.DoubleSide });
    const displayMaterial = new THREE.MeshBasicMaterial({ color: 0x101417 });
    const undergroundMaterial = new THREE.MeshStandardMaterial({ color: 0xc8c8c3, roughness: 0.9 });

    for (const station of this.ctx.route.stations) {
      const t = THREE.MathUtils.clamp(station.distanceM / this.ctx.route.routeLengthM, 0, 1);
      const halfLengthM = 78;
      const startT = THREE.MathUtils.clamp((station.distanceM - halfLengthM) / this.ctx.route.routeLengthM, 0, 1);
      const endT = THREE.MathUtils.clamp((station.distanceM + halfLengthM) / this.ctx.route.routeLengthM, 0, 1);
      const center = this.ctx.curve.getPointAt(t);
      const tangent = this.ctx.curve.getTangentAt(t).normalize();
      const yaw = Math.atan2(tangent.x, tangent.z);
      const underground = this.ctx.stationIsUnderground(t);
      const stationGroup = new THREE.Group();
      stationGroup.name = `DB S-Bahn station ${station.name}`;
      stationGroup.position.copy(center);
      orientAlongRoute(stationGroup, tangent);
      this.root.add(stationGroup);

      for (const side of [-1, 1]) {
        const platform = new THREE.Mesh(this.ctx.makeRouteStrip(side * 6.25, 5.7, startT, endT, 72, 0.28), platformMaterial);
        platform.receiveShadow = true;
        platform.name = `S-Bahn 96cm platform ${station.name}`;
        this.root.add(platform);
        const edge = new THREE.Mesh(this.ctx.makeRouteStrip(side * 3.55, 0.35, startT, endT, 76, 0.31), edgeMaterial);
        this.root.add(edge);
        const tactile = new THREE.Mesh(this.ctx.makeRouteStrip(side * 3.95, 0.55, startT, endT, 76, 0.335), tactileMaterial);
        this.root.add(tactile);

        for (const z of [-48, 0, 48]) {
          const sign = new THREE.Mesh(
            new THREE.PlaneGeometry(5.8, 0.88),
            new THREE.MeshBasicMaterial({ map: makeLabelTexture(station.name, { width: 768, height: 128, bg: '#164279', fg: '#fff' }), side: THREE.DoubleSide })
          );
          sign.position.set(side * 7.55, 2.65, z);
          sign.rotation.y = side > 0 ? -Math.PI / 2 : Math.PI / 2;
          stationGroup.add(sign);
          this.ctx.stationMarkers.push(sign);
        }

        const canopy = new THREE.Mesh(new THREE.BoxGeometry(4.8, 0.2, 28), steel);
        canopy.position.set(side * 6.55, 4.15, 5);
        stationGroup.add(canopy);
        const glassBack = new THREE.Mesh(new THREE.BoxGeometry(0.08, 2.45, 18), glass);
        glassBack.position.set(side * 8.3, 2.35, 5);
        stationGroup.add(glassBack);
        for (const z of [-7, 5, 17]) {
          const post = new THREE.Mesh(new THREE.BoxGeometry(0.14, 3.4, 0.14), steel);
          post.position.set(side * 6.55, 2.25, z);
          stationGroup.add(post);
        }

        const dfi = new THREE.Mesh(new THREE.BoxGeometry(0.16, 0.82, 3.6), displayMaterial);
        dfi.position.set(side * 6.5, 3.45, -15);
        stationGroup.add(dfi);
        const clock = new THREE.Mesh(new THREE.CylinderGeometry(0.48, 0.48, 0.08, 24), new THREE.MeshBasicMaterial({ color: 0xf7f7f2 }));
        clock.rotation.z = Math.PI / 2;
        clock.position.set(side * 6.5, 3.45, 22);
        stationGroup.add(clock);
        const sBadge = new THREE.Sprite(new THREE.SpriteMaterial({ map: makeLabelTexture('S', { width: 256, height: 256, bg: '#07864b', fg: '#fff' }) }));
        sBadge.position.set(side * 7.1, 4.7, -24);
        sBadge.scale.set(2.2, 2.2, 1);
        stationGroup.add(sBadge);
      }

      if (underground) {
        const ceiling = new THREE.Mesh(new THREE.BoxGeometry(24, 0.42, 155), undergroundMaterial);
        ceiling.position.y = 5.7;
        stationGroup.add(ceiling);
        for (const side of [-1, 1]) {
          const wall = new THREE.Mesh(new THREE.BoxGeometry(0.38, 5.2, 155), undergroundMaterial);
          wall.position.set(side * 11.7, 2.75, 0);
          stationGroup.add(wall);
        }
        // Invert slab: the box is otherwise open below the platform edges, which
        // shows as daylight under the station where it meets the tunnel bore.
        const floor = new THREE.Mesh(new THREE.BoxGeometry(24, 0.4, 155), undergroundMaterial);
        floor.position.y = -0.32;
        stationGroup.add(floor);
      }
    }
  }

  private buildMountainRailwayStops(): void {
    const platformMaterial = new THREE.MeshStandardMaterial({ color: 0xb4b0a5, roughness: 0.95 });
    const postMaterial = new THREE.MeshStandardMaterial({ color: 0x174a73, roughness: 0.55 });
    const wood = new THREE.MeshStandardMaterial({ color: 0x70472c, roughness: 0.82 });
    for (const station of this.ctx.route.stations) {
      const t = THREE.MathUtils.clamp(station.distanceM / this.ctx.route.routeLengthM, 0, 1);
      const group = new THREE.Group();
      group.position.copy(this.ctx.curve.getPointAt(t));
      group.rotation.y = Math.atan2(this.ctx.curve.getTangentAt(t).x, this.ctx.curve.getTangentAt(t).z);
      const length = this.ctx.guidewayKind === 'seilbahn' ? 14 : 28;
      const platform = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.22, length), platformMaterial);
      platform.position.set(2.15, 0.08, 0);
      group.add(platform);
      const shelter = new THREE.Mesh(new THREE.BoxGeometry(2.5, 0.18, 5.5), this.ctx.guidewayKind === 'seilbahn' ? wood : postMaterial);
      shelter.position.set(2.2, 3.05, 0);
      group.add(shelter);
      for (const z of [-2.4, 2.4]) {
        const post = new THREE.Mesh(new THREE.BoxGeometry(0.12, 2.8, 0.12), postMaterial);
        post.position.set(2.2, 1.55, z);
        group.add(post);
      }
      const sign = new THREE.Sprite(new THREE.SpriteMaterial({ map: makeLabelTexture(`${this.ctx.route.line}  ${station.name}`, { width: 768, height: 160, bg: '#174a73', fg: '#fff' }) }));
      sign.position.set(2.2, 3.75, 0);
      sign.scale.set(7, 1.45, 1);
      group.add(sign);
      this.ctx.stationMarkers.push(sign);
      this.root.add(group);
      const zackeName = this.ctx.guidewayKind === 'zacke' ? zackeStationAt(this.ctx.route, station.name) : undefined;
      const direction = zackeName && zackeStationDirection(this.ctx.route, zackeName);
      if (zackeName && direction) {
        this.installModel(station.distanceM, () => loadZackeStation(zackeName), group,
          model => conformZackeStation(model, this.ctx, station.distanceM, direction));
      }
    }
  }

  private buildSchwebebahnStations(): void {
    const platformMaterial = new THREE.MeshStandardMaterial({ color: 0xc8c5bb, roughness: 0.94 });
    const edgeMaterial = new THREE.MeshStandardMaterial({ color: 0x777c7e, roughness: 0.88 });
    const steel = new THREE.MeshStandardMaterial({ color: 0x5f6b73, roughness: 0.44, metalness: 0.58 });
    const blue = new THREE.MeshStandardMaterial({ color: 0x245d85, roughness: 0.5, metalness: 0.24 });
    const glass = new THREE.MeshStandardMaterial({
      color: 0xb6d8e4,
      transparent: true,
      opacity: 0.32,
      roughness: 0.08,
      side: THREE.DoubleSide
    });

    for (const station of this.ctx.route.stations) {
      const t = THREE.MathUtils.clamp(station.distanceM / this.ctx.route.routeLengthM, 0, 1);
      const halfLengthM = 18;
      const startT = THREE.MathUtils.clamp((station.distanceM - halfLengthM) / this.ctx.route.routeLengthM, 0, 1);
      const endT = THREE.MathUtils.clamp((station.distanceM + halfLengthM) / this.ctx.route.routeLengthM, 0, 1);
      const center = this.ctx.curve.getPointAt(t);
      const tangent = this.ctx.curve.getTangentAt(t).normalize();
      const yaw = Math.atan2(tangent.x, tangent.z);

      const platform = new THREE.Mesh(this.ctx.makeRouteStrip(0, 4.9, startT, endT, 42, -1.38), platformMaterial);
      platform.name = `Schwebebahn island platform ${station.name}`;
      platform.receiveShadow = true;
      this.root.add(platform);

      for (const edgeOffset of [-1.48, 1.48]) {
        const edge = new THREE.Mesh(this.ctx.makeRouteStrip(edgeOffset, 0.18, startT, endT, 44, -1.31), edgeMaterial);
        edge.name = `Schwebebahn platform edge ${station.name}`;
        this.root.add(edge);
      }

      const stationGroup = new THREE.Group();
      stationGroup.name = `Schwebebahn station hall ${station.name}`;
      stationGroup.position.copy(center);
      stationGroup.rotation.y = yaw;
      this.root.add(stationGroup);

      const roof = new THREE.Mesh(new THREE.BoxGeometry(6.4, 0.22, 19.5), steel);
      roof.position.set(0, 0.95, 0);
      roof.castShadow = true;
      stationGroup.add(roof);
      const ridge = new THREE.Mesh(new THREE.BoxGeometry(1.1, 0.24, 19.7), blue);
      ridge.position.set(0, 1.12, 0);
      stationGroup.add(ridge);

      for (const x of [-2.45, 2.45]) {
        const wall = new THREE.Mesh(new THREE.BoxGeometry(0.1, 2.55, 17.6), glass);
        wall.position.set(x, -0.22, 0);
        stationGroup.add(wall);
      }
      for (const z of [-7.8, 0, 7.8]) {
        for (const x of [-2.5, 2.5]) {
          const post = new THREE.Mesh(new THREE.BoxGeometry(0.16, 2.8, 0.16), steel);
          post.position.set(x, -0.2, z);
          post.castShadow = true;
          stationGroup.add(post);
        }
      }

      const overheadBeam = new THREE.Mesh(new THREE.BoxGeometry(4.2, 0.2, 0.55), steel);
      overheadBeam.position.set(0, 2.15, 0);
      stationGroup.add(overheadBeam);

      const signTexture = makeLabelTexture(`60  ${station.name}`, {
        width: 1024,
        height: 180,
        bg: '#174a73',
        fg: '#ffffff'
      });
      for (const z of [-6.4, 6.4]) {
        const sign = new THREE.Mesh(
          new THREE.PlaneGeometry(4.8, 0.9),
          new THREE.MeshBasicMaterial({ map: signTexture, side: THREE.DoubleSide })
        );
        sign.position.set(0, 0.2, z);
        sign.rotation.y = Math.PI / 2;
        stationGroup.add(sign);
        this.ctx.stationMarkers.push(sign);
      }

      const dfi = new THREE.Mesh(
        new THREE.PlaneGeometry(3.6, 0.62),
        new THREE.MeshBasicMaterial({ map: makeLabelTexture(`60  ${this.ctx.route.destination}`, { width: 768, height: 140, bg: '#111820', fg: '#ffb300' }), side: THREE.DoubleSide })
      );
      dfi.position.set(0, 0.02, -8.3);
      dfi.rotation.y = Math.PI;
      stationGroup.add(dfi);
    }
  }

  private buildStreetStops(): void {
    const { route, stopKit } = this.ctx;
    if (!stopKit) {
      this.buildBusStops(route.stations);
      return;
    }
    void loadStopKit(stopKit).then(({ data, kit }) => {
      if (this.disposed) {
        disposeStationModel(kit);
        return;
      }
      const stops = route.stations.map(station => ({ station, design: stopDesignFor(data, station) }));
      const equipped = stops.flatMap(({ station, design }) => design ? [{ station, design }] : []);
      if (equipped.length) this.root.add(buildKitStops(this.ctx, kit, equipped));
      this.buildBusStops(stops.filter(({ design }) => !design).map(({ station }) => station));
    }).catch(error => {
      console.warn('Stop kit unavailable. Using the generic stops.', error);
      if (!this.disposed) this.buildBusStops(route.stations);
    });
  }

  private buildBusStops(stations: readonly StationConfig[]): void {
    const poleMaterial = new THREE.MeshStandardMaterial({ color: 0x4c555a, roughness: 0.58, metalness: 0.55 });
    const yellowMaterial = new THREE.MeshStandardMaterial({ color: 0xffdf00, roughness: 0.48 });
    const stopGreenMaterial = new THREE.MeshStandardMaterial({ color: 0x16723a, roughness: 0.5 });
    const shelterMaterial = new THREE.MeshStandardMaterial({
      color: 0xb9dce7,
      transparent: true,
      opacity: 0.32,
      roughness: 0.1,
      side: THREE.DoubleSide
    });
    const seatMaterial = new THREE.MeshStandardMaterial({ color: 0x234e68, roughness: 0.75 });

    for (const station of stations) {
      const t = THREE.MathUtils.clamp(station.distanceM / this.ctx.route.routeLengthM, 0, 1);
      const tangent = this.ctx.curve.getTangentAt(t).normalize();
      const normal = this.ctx.normalAt(t);
      const group = new THREE.Group();
      group.name = `Bus stop ${station.name}`;
      group.position.copy(this.ctx.curve.getPointAt(t)).add(normal.multiplyScalar(-7.2));
      group.rotation.y = Math.atan2(tangent.x, tangent.z);

      const pole = new THREE.Mesh(new THREE.CylinderGeometry(0.055, 0.065, 3.3, 10), poleMaterial);
      pole.position.y = 1.65;
      group.add(pole);
      const discBorder = new THREE.Mesh(new THREE.CylinderGeometry(0.4, 0.4, 0.075, 24), stopGreenMaterial);
      discBorder.rotation.z = Math.PI / 2;
      discBorder.position.set(0, 2.85, 0);
      group.add(discBorder);
      const hBadge = new THREE.Sprite(new THREE.SpriteMaterial({ map: makeLabelTexture('H', { width: 256, height: 256, bg: '#ffdf00', fg: '#176f39' }) }));
      hBadge.position.set(0.06, 2.85, 0);
      hBadge.scale.set(0.65, 0.65, 1);
      group.add(hBadge);

      const label = new THREE.Sprite(new THREE.SpriteMaterial({
        map: makeLabelTexture(`${this.ctx.route.line}  ${station.name}`, { width: 768, height: 160, bg: '#174a73', fg: '#fff' })
      }));
      label.position.set(0, 3.65, 0);
      label.scale.set(7.2, 1.5, 1);
      group.add(label);

      const dfi = new THREE.Mesh(
        new THREE.PlaneGeometry(4.6, 0.82),
        new THREE.MeshBasicMaterial({ map: makeLabelTexture(`${this.ctx.route.line}  ${this.ctx.route.destination}`, { width: 768, height: 140, bg: '#111820', fg: '#ffb300' }), side: THREE.DoubleSide })
      );
      dfi.position.set(-0.65, 3.18, 1.25);
      group.add(dfi);

      const back = new THREE.Mesh(new THREE.BoxGeometry(0.1, 2.25, 5.6), shelterMaterial);
      back.position.set(-1.7, 1.42, 2.8);
      group.add(back);
      const roof = new THREE.Mesh(new THREE.BoxGeometry(2.1, 0.12, 5.8), poleMaterial);
      roof.position.set(-0.7, 2.58, 2.8);
      group.add(roof);
      const fascia = new THREE.Mesh(new THREE.BoxGeometry(2.18, 0.18, 5.95), yellowMaterial);
      fascia.position.set(-0.7, 2.68, 2.8);
      group.add(fascia);
      const seat = new THREE.Mesh(new THREE.BoxGeometry(0.7, 0.18, 3.2), seatMaterial);
      seat.position.set(-1.25, 0.72, 2.8);
      group.add(seat);
      this.root.add(group);
      this.ctx.stationMarkers.push(label);
    }
  }

  private buildFerryStops(): void {
    const dockMaterial = new THREE.MeshStandardMaterial({ color: 0xb8b3a6, roughness: 0.96 });
    const postMaterial = new THREE.MeshStandardMaterial({ color: 0x1f5e88, roughness: 0.56 });
    const roofMaterial = new THREE.MeshStandardMaterial({ color: 0xe6ecee, roughness: 0.48 });
    const glassMaterial = new THREE.MeshStandardMaterial({
      color: 0xb6dbe4,
      transparent: true,
      opacity: 0.3,
      roughness: 0.12,
      side: THREE.DoubleSide
    });
    for (const station of this.ctx.route.stations) {
      const t = THREE.MathUtils.clamp(station.distanceM / this.ctx.route.routeLengthM, 0, 1);
      const tangent = this.ctx.curve.getTangentAt(t).normalize();
      const normal = this.ctx.normalAt(t);
      const group = new THREE.Group();
      group.name = `Ferry dock ${station.name}`;
      group.position.copy(this.ctx.curve.getPointAt(t)).add(normal.multiplyScalar(6));
      group.rotation.y = Math.atan2(tangent.x, tangent.z);

      const pier = new THREE.Mesh(new THREE.BoxGeometry(4.8, 0.28, 18), dockMaterial);
      pier.position.y = 0.08;
      group.add(pier);
      const pontoon = new THREE.Mesh(new THREE.BoxGeometry(3.6, 0.4, 8.5), dockMaterial);
      pontoon.position.set(0, -0.12, -4.2);
      group.add(pontoon);
      const shelterRoof = new THREE.Mesh(new THREE.BoxGeometry(3.2, 0.14, 5.4), roofMaterial);
      shelterRoof.position.set(0, 2.55, 3.1);
      group.add(shelterRoof);
      for (const x of [-1.2, 1.2]) {
        const post = new THREE.Mesh(new THREE.BoxGeometry(0.12, 2.4, 0.12), postMaterial);
        post.position.set(x, 1.26, 3.1);
        group.add(post);
      }
      const glassBack = new THREE.Mesh(new THREE.BoxGeometry(2.85, 1.8, 0.08), glassMaterial);
      glassBack.position.set(0, 1.55, 4.55);
      group.add(glassBack);
      const sign = new THREE.Sprite(new THREE.SpriteMaterial({
        map: makeLabelTexture(`${this.ctx.route.line}  ${station.name}`, { width: 768, height: 160, bg: '#1f5e88', fg: '#ffffff' })
      }));
      sign.position.set(0, 3.3, 3.1);
      sign.scale.set(7, 1.45, 1);
      group.add(sign);
      this.ctx.stationMarkers.push(sign);
      this.root.add(group);
    }
  }
}
