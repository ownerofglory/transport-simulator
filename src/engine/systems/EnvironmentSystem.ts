import { TrackFootprintIndex } from '../../world/scenery/TrackFootprintIndex';
import type { CorridorTerrain } from '../../world/scenery/CorridorTerrain';
import * as THREE from 'three';
import type { DemoRoute } from '../../route';
import type { CityDefinition } from '../../cities';
import type { GuidewayKind } from '../../domain/transport';
import type { GeoPoint, LandmarkZone } from '../../landmarks';
import { TerrainSampler } from '../../terrain';
import { OsmSceneStreamer } from '../../osm-scene';
import { LandmarkLayer } from '../../world/layers/LandmarkLayer';
import type { WorldLayerContext } from '../../world/layers/WorldLayerContext';
import type { EngineSystem } from '../core/EngineSystem';

export type EnvironmentContext = {
  scene: THREE.Scene;
  route: DemoRoute;
  city?: CityDefinition;
  guidewayKind: GuidewayKind;
  routeGeo: GeoPoint[];
  projectGeo(lat: number, lon: number): THREE.Vector3;
  surfaceHeightAt(t: number): number;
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
  private readonly landmarkExclusions: LandmarkZone[];
  private osmScene: OsmSceneStreamer | null = null;
  private corridor?: CorridorTerrain;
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
          || this.ctx.route.transportMode === 'zacke' || this.ctx.route.transportMode === 'bus');
      const trackFootprints = stuttgartScenery && this.ctx.route.transportMode !== 'bus'
        ? new TrackFootprintIndex(layerContext.curve, this.ctx.route) : undefined;
      this.osmScene = new OsmSceneStreamer(
        this.ctx.scene,
        (lat, lon) => this.ctx.projectGeo(lat, lon),
        (lat, lon) => this.scenerySurfaceHeight(lat, lon),
        this.landmarkExclusions,
        corridor,
        stuttgartScenery,
        this.ctx.city?.id === 'stuttgart' && this.ctx.route.transportMode === 'stadtbahn'
          ? (lat, lon) => {
            const nearest = this.ctx.nearestSelectedGeoPoint(lat, lon, this.ctx.routeGeo);
            const distanceM = nearest.t * this.ctx.route.routeLengthM;
            const underground = this.ctx.route.tunnelRanges?.some(range => distanceM >= range.startM && distanceM <= range.endM);
            return !underground && nearest.distanceM < 7;
          } : undefined,
        this.ctx.city?.sceneryBuildingModels && ((lat, lon, height) => this.ctx.city!.sceneryBuildingModels!(this.ctx.route, lat, lon, height)),
        trackFootprints && (ring => trackFootprints.overlaps(ring)),
        (lat, lon) => layerContext.curve.getPointAt(this.ctx.nearestSelectedGeoPoint(lat, lon, this.ctx.routeGeo).t),
        this.ctx.city?.mappedSceneryModels?.(this.ctx.route)
      );
      this.osmScene.setDaylightFactor(this.daylight);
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
  }

  setDaylightFactor(daylight: number): void {
    this.daylight = daylight;
    this.osmScene?.setDaylightFactor(daylight);
  }

  private fittedHeight(lat: number, lon: number) {
    const p = this.ctx.projectGeo(lat, lon);
    const fitted = this.corridor?.sample(p.x, p.z)?.height;
    if (fitted !== undefined) return fitted;
    if (!this.ctx.route.surfaceHeightsM?.length || !this.ground) return;
    const geometry = this.ground.geometry;
    if (!(geometry instanceof THREE.PlaneGeometry)) return;
    const { widthSegments: columns, heightSegments: rows } = geometry.parameters;
    const positions = geometry.getAttribute('position');
    const x0 = positions.getX(0), z0 = positions.getZ(0);
    const dx = positions.getX(1) - x0, dz = positions.getZ(columns + 1) - z0;
    const u = (p.x - x0) / dx, v = (p.z - z0) / dz;
    if (!Number.isFinite(u) || !Number.isFinite(v) || u < 0 || v < 0 || u >= columns || v >= rows) return;
    const x = Math.floor(u), z = Math.floor(v), fx = u - x, fz = v - z;
    const index = z * (columns + 1) + x;
    const a = positions.getY(index), b = positions.getY(index + 1), c = positions.getY(index + columns + 1);
    const d = positions.getY(index + columns + 2);
    return fx + fz <= 1 ? a * (1 - fx - fz) + b * fx + c * fz
      : d * (fx + fz - 1) + b * (1 - fz) + c * (1 - fx);
  }

  /** Traffic and streamed scenery follow the same triangles as the visible ground. */
  async terrainHeightAt(lat: number, lon: number): Promise<number> {
    return this.fittedHeight(lat, lon) ?? this.terrain?.sample(lat, lon) ?? 0;
  }

  /** Hides ground/scenery/landmarks while the route is in a tunnel. */
  setUnderground(underground: boolean): void {
    if (this.ground) this.ground.visible = !underground;
    if (this.osmScene) this.osmScene.group.visible = !underground;
    this.landmarkGroup.visible = !underground;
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
    const innerCorridorM = this.ctx.guidewayKind === 's-bahn' ? 28 : this.ctx.guidewayKind === 'bus' ? 20 : 12;
    const outerCorridorM = this.ctx.guidewayKind === 's-bahn' ? 110 : this.ctx.guidewayKind === 'bus' ? 80 : 52;
    if (nearest.distanceM >= outerCorridorM) return sampledHeight;
    const routeSurfaceHeight = this.ctx.surfaceHeightAt(nearest.t);
    const blend = THREE.MathUtils.smoothstep(nearest.distanceM, innerCorridorM, outerCorridorM);
    return THREE.MathUtils.lerp(routeSurfaceHeight, sampledHeight, blend);
  }

  dispose(): void {
    this.osmScene?.dispose();
    this.osmScene = null;
    this.ground = null;
    this.corridor = undefined;
  }
}
