import { TrackFootprintIndex } from '../../world/scenery/TrackFootprintIndex';
import type { Band } from '../../world/scenery/RoadEdges';
import type { CorridorTerrain } from '../../world/scenery/CorridorTerrain';
import * as THREE from 'three';
import type { DemoRoute } from '../../route';
import type { CityDefinition } from '../../cities';
import type { GuidewayKind } from '../../domain/transport';
import type { GeoPoint, LandmarkZone } from '../../landmarks';
import { TerrainSampler } from '../../terrain';
import { OsmSceneStreamer } from '../../osm-scene';
import { terminusAxes } from '../../world/stations/styles/vvs/surfaceStations';
import { HauptbahnhofScenery } from '../../world/scenery/HauptbahnhofScenery';
import { streetHeightForRoute } from '../../world/scenery/hauptbahnhofSite';
import { zackeBuildingZones } from '../../world/stations/styles/vvs/zackeStations';
import { LandmarkLayer } from '../../world/layers/LandmarkLayer';
import type { WorldLayerContext } from '../../world/layers/WorldLayerContext';
import type { EngineSystem } from '../core/EngineSystem';

// Far enough to load the station before it comes into view, with a margin against loading it again and again.
const HAUPTBAHNHOF_LOAD_M = 1800;
const HAUPTBAHNHOF_UNLOAD_M = 2400;
const KEEP_OUT_STEP_M = 8;
// Outer edge of the pavements beside the street of a bus line.
const BUS_STREET_HALF_M = 6.55;
// From the middle of a track past the side of a train. Pavements may cover the edge of the ballast.
const TRACK_SIDE_M = 1.8;
// From the middle of the line past a side platform. Islands lie between tracks that are further apart.
const SIDE_PLATFORM_M = 8.2;
const MAX_SIDE_PLATFORM_LANE_M = 2.5;
const PLATFORM_REACH_M = 45;

export type EnvironmentContext = {
  scene: THREE.Scene;
  route: DemoRoute;
  city?: CityDefinition;
  guidewayKind: GuidewayKind;
  routeGeo: GeoPoint[];
  projectGeo(lat: number, lon: number): THREE.Vector3;
  surfaceHeightAt(t: number): number;
  shapeHeightAt(t: number): number;
  nearestSelectedGeoPoint(lat: number, lon: number, points: GeoPoint[]): { distanceM: number; t: number };
};

/**
 * Owns terrain sampling, curated landmarks, streamed OSM scenery, and the
 * ground/underground visibility of those layers.
 *
 * Built in two phases to preserve the world's original construction order:
 * the constructor creates terrain + landmarks (which the static layers may need
 * to sample against); {@link buildScenery} later starts OSM streaming (or a
 * static landmark layer) once the ground mesh exists. The scenery-height blend
 * that keeps streamed buildings sitting on the route corridor lives here too.
 */
export class EnvironmentSystem implements EngineSystem {
  private readonly terrain: TerrainSampler | null;
  private readonly landmarkGroup: THREE.Group;
  private readonly skyline?: THREE.Group;
  private readonly landmarkExclusions: LandmarkZone[];
  private osmScene: OsmSceneStreamer | null = null;
  private hauptbahnhof?: HauptbahnhofScenery;
  private corridor?: CorridorTerrain;
  private trackFootprints?: TrackFootprintIndex;
  private ground: THREE.Mesh | null = null;
  private daylight = 1;

  constructor(private readonly ctx: EnvironmentContext) {
    this.terrain = ctx.route.elevationDatumM !== undefined ? new TerrainSampler(ctx.route.elevationDatumM) : null;
    const landmarkLayer = ctx.city?.landmarkFactory?.(
      ctx.routeGeo,
      (lat, lon) => ctx.projectGeo(lat, lon),
      (lat, lon) => this.terrain?.sample(lat, lon) ?? Promise.resolve(0)
    );
    this.landmarkGroup = landmarkLayer?.group ?? new THREE.Group();
    this.landmarkExclusions = landmarkLayer?.zones ?? [];
    ctx.scene.add(this.landmarkGroup);
    this.skyline = landmarkLayer?.skyline;
    if (this.skyline) ctx.scene.add(this.skyline);
  }

  /**
   * Starts OSM building streaming (or a static landmark layer for routes without
   * geo points), remembering the ground mesh for underground toggling.
   *
   * Ferry routes are on open water — streaming land buildings from surrounding
   * hills at their real elevation produces floating boxes, so they are skipped.
   */
  buildScenery(layerContext: WorldLayerContext, ground: THREE.Mesh | null, initialGeoPoint: GeoPoint | undefined, corridor?: CorridorTerrain): void {
    this.corridor = corridor;
    this.ground = ground;
    const osmEnabled = this.ctx.guidewayKind !== 'ferry' && this.ctx.routeGeo.length >= 2;
    if (osmEnabled) {
      const stuttgartScenery = this.ctx.city?.id === 'stuttgart'
        && (this.ctx.route.transportMode === 'stadtbahn' || this.ctx.route.transportMode === 's-bahn'
          || this.ctx.route.transportMode === 'zacke' || this.ctx.route.transportMode === 'bus'
          || this.ctx.route.transportMode === 'oldtimer');
      const trackFootprints = stuttgartScenery && this.ctx.route.transportMode !== 'bus'
        ? new TrackFootprintIndex(layerContext.curve, this.ctx.route, t => Math.max(
          ...[layerContext.activeLaneOffsetM, layerContext.oppositeLaneOffsetM].map(lane => Math.abs(layerContext.laneOffsetAtT(t, lane))))) : undefined;
      this.trackFootprints = trackFootprints;
      const terminusFootprints = trackFootprints ? terminusAxes(this.ctx.route, layerContext.stationStyleId).map(axis => {
        const curve = new THREE.CatmullRomCurve3(axis.map(({ lat, lon }) => this.ctx.projectGeo(lat, lon)));
        return new TrackFootprintIndex(curve, { routeLengthM: curve.getLength() });
      }) : [];
      this.osmScene = new OsmSceneStreamer(
        this.ctx.scene,
        (lat, lon) => this.ctx.projectGeo(lat, lon),
        (lat, lon) => this.scenerySurfaceHeight(lat, lon),
        this.ctx.city?.id === 'stuttgart' && this.ctx.guidewayKind === 'zacke'
          ? [...this.landmarkExclusions, ...zackeBuildingZones] : this.landmarkExclusions,
        corridor,
        stuttgartScenery,
        this.ctx.city?.id === 'stuttgart'
          && (this.ctx.route.transportMode === 'stadtbahn' || this.ctx.route.transportMode === 'oldtimer')
          ? (lat, lon) => {
            const nearest = this.ctx.nearestSelectedGeoPoint(lat, lon, this.ctx.routeGeo);
            const distanceM = nearest.t * this.ctx.route.routeLengthM;
            const underground = this.ctx.route.tunnelRanges?.some(range => distanceM >= range.startM && distanceM <= range.endM);
            return !underground && nearest.distanceM < 7;
          } : undefined,
        this.ctx.city?.sceneryBuildingModels && ((lat, lon, height) => this.ctx.city!.sceneryBuildingModels!(this.ctx.route, lat, lon, height)),
        trackFootprints && (ring => trackFootprints.overlaps(ring) || terminusFootprints.some(index => index.overlaps(ring))),
        (lat, lon) => layerContext.curve.getPointAt(this.ctx.nearestSelectedGeoPoint(lat, lon, this.ctx.routeGeo).t),
        this.ctx.city?.mappedSceneryModels?.(this.ctx.route),
        trackFootprints && ((a, b) => trackFootprints.runsAlong(a, b)),
        {
          besideTrack: trackFootprints && ((points, halfWidthM, oneWay) => trackFootprints.roadBeside(points, halfWidthM, oneWay)),
          heightSmoothing: (lat, lon) => {
            const { innerM } = this.heightCorridor();
            return THREE.MathUtils.smoothstep(this.ctx.nearestSelectedGeoPoint(lat, lon, this.ctx.routeGeo).distanceM, innerM, innerM + 30);
          },
          keepOut: this.streetKeepOut(layerContext)
        },
        this.ctx.city?.streetHouseAreas?.(this.ctx.route),
        trackFootprints && (ring => trackFootprints.blocksTrains(ring))
      );
      this.osmScene.setDaylightFactor(this.daylight);
      if (this.ctx.city?.id === 'stuttgart') {
        const hauptbahnhof = this.hauptbahnhof = new HauptbahnhofScenery({
          projectGeo: (lat, lon) => this.ctx.projectGeo(lat, lon),
          groundHeight: (lat, lon) => this.scenerySurfaceHeight(lat, lon),
          streetHeight: terrainM => streetHeightForRoute(this.ctx.route, this.ctx.routeGeo, t => this.ctx.surfaceHeightAt(t), terrainM),
          loadWithinM: HAUPTBAHNHOF_LOAD_M,
          unloadBeyondM: HAUPTBAHNHOF_UNLOAD_M
        });
        hauptbahnhof.setDaylightFactor(this.daylight);
        this.landmarkGroup.add(hauptbahnhof.root);
        this.osmScene.onTileReady = tile => hauptbahnhof.cutOut(tile);
      }
      this.osmScene.update(initialGeoPoint);
    } else if (this.ctx.guidewayKind !== 'ferry') {
      const landmarkLayer = new LandmarkLayer(layerContext);
      landmarkLayer.build();
      this.ctx.scene.add(landmarkLayer.root);
    }
  }

  /** Streams new tiles around the current position (no-op when OSM is disabled). */
  updateStreaming(geoPoint: GeoPoint | undefined): void {
    this.osmScene?.update(geoPoint);
    if (!geoPoint || !this.hauptbahnhof) return;
    const position = this.ctx.projectGeo(geoPoint.lat, geoPoint.lon);
    this.hauptbahnhof.update(position.x, position.z);
  }

  setDaylightFactor(daylight: number): void {
    this.daylight = daylight;
    this.osmScene?.setDaylightFactor(daylight);
    this.hauptbahnhof?.setDaylightFactor(daylight);
  }

  private fittedHeight(lat: number, lon: number) {
    const p = this.ctx.projectGeo(lat, lon);
    // Only the detail corridor's fitted mesh is real relief. The base route ground
    // just extrudes the track height sideways, so everything else samples terrain.
    return this.corridor?.sample(p.x, p.z)?.height;
  }

  /** Traffic and streamed scenery follow the same triangles as the visible ground. */
  async terrainHeightAt(lat: number, lon: number): Promise<number> {
    return this.fittedHeight(lat, lon) ?? this.terrain?.sample(lat, lon) ?? 0;
  }

  /**
   * Hides ground/scenery/landmarks while the route is in a tunnel. Open cuttings keep the base ground:
   * it never writes depth, so it only fills the view beyond the modelled surroundings.
   */
  setUnderground(underground: boolean, openCutting = false): void {
    if (this.ground) this.ground.visible = !underground || openCutting;
    this.osmScene?.setUnderground(underground, openCutting);
    if (this.skyline) this.skyline.visible = !underground || openCutting;
    this.landmarkGroup.visible = !underground;
  }

  /** Room for the selected line's tracks and platforms, or for the street that a bus line draws itself. */
  private streetKeepOut(layer: WorldLayerContext): Band[] {
    const { routeLengthM, stations, tunnelRanges } = this.ctx.route;
    const bus = this.ctx.guidewayKind === 'bus';
    const count = Math.ceil(routeLengthM / KEEP_OUT_STEP_M);
    const bands: Band[] = [];
    let a = layer.curve.getPointAt(0);
    for (let i = 1; i <= count; i++) {
      const t = (i - 0.5) / count, distanceM = t * routeLengthM, b = layer.curve.getPointAt(i / count);
      if (!tunnelRanges?.some(range => distanceM >= range.startM && distanceM <= range.endM)) {
        const lane = Math.max(...[layer.activeLaneOffsetM, layer.oppositeLaneOffsetM].map(offset => Math.abs(layer.laneOffsetAtT(t, offset))));
        const sidePlatform = lane < MAX_SIDE_PLATFORM_LANE_M && stations.some(station => Math.abs(station.distanceM - distanceM) < PLATFORM_REACH_M);
        bands.push({ a, b, halfM: bus ? BUS_STREET_HALF_M : sidePlatform ? SIDE_PLATFORM_M : lane + TRACK_SIDE_M });
      }
      a = b;
    }
    return bands;
  }

  /** Ground is level with the route up to `innerM` from it and plain terrain beyond `outerM`. */
  private heightCorridor(): { innerM: number; outerM: number } {
    const kind = this.ctx.guidewayKind;
    return kind === 's-bahn' ? { innerM: 28, outerM: 110 } : kind === 'bus' ? { innerM: 20, outerM: 80 } : { innerM: 12, outerM: 52 };
  }

  /**
   * Blends sampled terrain toward the route's own surface height near the
   * corridor so streamed buildings meet the track instead of floating/sinking.
   */
  private async scenerySurfaceHeight(lat: number, lon: number): Promise<number> {
    const fitted = this.fittedHeight(lat, lon);
    if (fitted !== undefined) return fitted;
    const sampledHeight = await (this.terrain?.sample(lat, lon) ?? Promise.resolve(0));
    if (this.ctx.routeGeo.length < 2) return sampledHeight;
    const nearest = this.ctx.nearestSelectedGeoPoint(lat, lon, this.ctx.routeGeo);
    const { innerM: innerCorridorM, outerM: outerCorridorM } = this.heightCorridor();
    if (nearest.distanceM >= outerCorridorM) return sampledHeight;
    let routeSurfaceHeight = this.ctx.surfaceHeightAt(nearest.t);
    // The drawn track is a curve through the shape points. Where they are far apart on a slope it leaves
    // their straight connection by more than a metre, so the ground has to follow.
    const trackHeight = this.trackFootprints?.trackHeightNear(this.ctx.projectGeo(lat, lon), nearest.distanceM + 10);
    if (trackHeight !== undefined) routeSurfaceHeight += trackHeight - this.ctx.shapeHeightAt(nearest.t);
    const blend = THREE.MathUtils.smoothstep(nearest.distanceM, innerCorridorM, outerCorridorM);
    return THREE.MathUtils.lerp(routeSurfaceHeight, sampledHeight, blend);
  }

  dispose(): void {
    this.osmScene?.dispose();
    this.osmScene = null;
    this.hauptbahnhof?.dispose();
    this.hauptbahnhof = undefined;
    this.ground = null;
    this.corridor = undefined;
    this.trackFootprints = undefined;
  }
}
