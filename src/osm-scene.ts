import type { CorridorTerrain } from './world/scenery/CorridorTerrain';
import { unpack } from './world/scenery/SurveyModels';
import { loadSceneryKit, type SceneryKit } from './world/scenery/sceneryKit';
import { steppedFootprintOrientation } from './world/scenery/SteppedFootprint';
import { StreetBuildings } from './world/scenery/StreetBuildings';
import { HouseCopies, houseGeometry, landmarkWithFarVersion, type HouseGeometry } from './world/scenery/FarDetail';
import { BuildingPoiIndex } from './world/scenery/BuildingPois';
import { isOneWay, pavementWidth, roadMarkings, roadStrip, roadWidth, smoothedSurfaceHeight, subdivideLine, withoutStraightPoints } from './world/scenery/StreamedRoads';
import { RoadEdges, RoadIndex, ROAD_TOP_M, type Band, type Cover, type LaidRoad } from './world/scenery/RoadEdges';
import { layFlat, RoadTextures } from './world/scenery/roadTextures';
import { VectorTile } from '@mapbox/vector-tile';
import { PbfReader } from 'pbf';
import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import type { LandmarkZone } from './landmarks';
import type { MappedSceneryModel, StreetHouseArea } from './cities/types';
import { interiorPoint, loadStreetHouses, mountStreetHouses, type StreetHouses } from './world/scenery/StreetHouses';

export type GeoPoint = { lat: number; lon: number };

type TileEntry = {
  abort: AbortController;
  group: THREE.Group;
  cuttingGroup: THREE.Group;
};

type GeoJsonGeometry = {
  type: string;
  coordinates: unknown;
};

type FeatureProperties = Record<string, string | number | boolean>;

type SurfaceStyle = {
  color: number;
  roughness?: number;
};

const VECTOR_TILE_ZOOM = 14;
const TRACK_FACE_M = 10;
const VISIBLE_RADIUS = 1;
const RETAIN_RADIUS = 2;
const TILEJSON_URL = 'https://tiles.openfreemap.org/planet';
const DEFAULT_BUILDING_HEIGHT_M = 11;
// Shared by land cover and the streets on it, so that only their heights decide which one shows.
const LAND_OFFSET = { polygonOffset: true, polygonOffsetFactor: -1 };

export class OsmSceneStreamer {
  readonly group = new THREE.Group();
  /** Mapped models that open cuttings keep in view. */
  private readonly cuttingGroup = new THREE.Group();
  /** Called with the finished meshes of each tile. */
  onTileReady?: (tile: THREE.Group) => void;
  private readonly tiles = new Map<string, TileEntry>();
  private tileTemplate: Promise<string> | null = null;
  private centerKey = '';
  private disposed = false;
  private kit?: Promise<SceneryKit>;
  /** Shared by all tiles. Freeing one tile only makes the others upload it again. */
  private readonly houseGeometries = new Map<string, HouseGeometry>();
  private readonly modelFiles = new Map<string, Promise<SceneryKit>>();
  private readonly streetFiles = new Map<string, Promise<StreetHouses | undefined>>();
  private daylight = 1;
  private readonly roadTextures = new RoadTextures();
  private readonly glowingMaterials = new Set<THREE.MeshStandardMaterial>();

  constructor(
    scene: THREE.Scene,
    private readonly projectGeo: (lat: number, lon: number) => THREE.Vector3,
    private readonly surfaceHeight: (lat: number, lon: number) => Promise<number>,
    private readonly buildingExclusions: LandmarkZone[] = [],
    private readonly corridor?: CorridorTerrain,
    stuttgartKit = false,
    private readonly trackClearance?: (lat: number, lon: number) => boolean,
    private readonly buildingModels?: (lat: number, lon: number, height?: number) => readonly string[] | undefined,
    private readonly trackFootprintClearance?: (ring: THREE.Vector3[]) => boolean,
    private readonly nearestTrackPoint?: (lat: number, lon: number) => THREE.Vector3,
    private readonly mappedModels: readonly MappedSceneryModel[] = [],
    private readonly runsAlongTrack?: (a: THREE.Vector3, b: THREE.Vector3) => boolean,
    private readonly roadFit: {
      /** Moves a road that runs beside the selected tracks clear of them. */
      besideTrack?: (points: THREE.Vector3[], halfWidthM: number, oneWay: boolean) => THREE.Vector3[];
      /** 0 where roads need the exact surface height to meet the selected line, 1 away from it. */
      heightSmoothing?: (lat: number, lon: number) => number;
      /** The selected line's own tracks, platforms or street, which raised kerbs and markings must not cover. */
      keepOut?: readonly Band[];
    } = {},
    private readonly streetHouseAreas: readonly StreetHouseArea[] = [],
    private readonly blocksTrains?: (ring: THREE.Vector3[]) => boolean
  ) {
    if (stuttgartKit) this.kit = loadSceneryKit('/data/scenery/stuttgart-kit.json.gz').catch(() => ({}));
    this.group.name = 'OpenStreetMap streamed scenery';
    this.cuttingGroup.name = 'Scenery seen from cuttings';
    scene.add(this.group, this.cuttingGroup);
  }

  update(point: GeoPoint | undefined): void {
    if (!point || this.disposed) return;
    const center = geoToTile(point, VECTOR_TILE_ZOOM);
    const key = `${center.x}/${center.y}`;
    if (key === this.centerKey) return;
    this.centerKey = key;

    for (let dx = -VISIBLE_RADIUS; dx <= VISIBLE_RADIUS; dx++) {
      for (let dy = -VISIBLE_RADIUS; dy <= VISIBLE_RADIUS; dy++) {
        this.ensureTile(center.x + dx, center.y + dy);
      }
    }

    for (const [tileKey, entry] of this.tiles) {
      const [x, y] = tileKey.split('/').map(Number);
      if (Math.abs(x - center.x) <= RETAIN_RADIUS && Math.abs(y - center.y) <= RETAIN_RADIUS) continue;
      entry.abort.abort();
      this.disposeObject(entry.group);
      this.disposeObject(entry.cuttingGroup);
      this.group.remove(entry.group);
      this.cuttingGroup.remove(entry.cuttingGroup);
      this.tiles.delete(tileKey);
    }
  }

  dispose(): void {
    this.disposed = true;
    for (const entry of this.tiles.values()) {
      entry.abort.abort();
      this.disposeObject(entry.group);
      this.disposeObject(entry.cuttingGroup);
    }
    this.tiles.clear();
    this.glowingMaterials.clear();
    this.roadTextures.dispose();
    this.group.removeFromParent();
    this.cuttingGroup.removeFromParent();
  }

  setUnderground(underground: boolean, openCutting = false): void {
    this.group.visible = !underground;
    this.cuttingGroup.visible = !underground || openCutting;
  }

  setDaylightFactor(daylight: number): void {
    this.daylight = THREE.MathUtils.clamp(daylight, 0, 1);
    for (const material of this.glowingMaterials) material.emissiveIntensity = (1 - this.daylight) * 1.8;
  }

  private ensureTile(x: number, y: number): void {
    const key = `${x}/${y}`;
    if (this.tiles.has(key)) return;
    const entry: TileEntry = { abort: new AbortController(), group: new THREE.Group(), cuttingGroup: new THREE.Group() };
    entry.group.name = `OSM ${VECTOR_TILE_ZOOM}/${x}/${y}`;
    this.tiles.set(key, entry);
    this.group.add(entry.group);
    this.cuttingGroup.add(entry.cuttingGroup);
    void this.addMappedModels(x, y, key, entry);
    void this.addStreetHouses(x, y, key, entry);
    void this.loadTile(x, y, key, entry);
  }

  private mappedKit(model: MappedSceneryModel): Promise<SceneryKit | undefined> {
    if (!model.file) return Promise.resolve(this.kit);
    let kit = this.modelFiles.get(model.file);
    if (!kit) {
      kit = loadSceneryKit(model.file).catch((error: unknown) => {
        console.warn('Keeping the map buildings.', error);
        return {};
      });
      this.modelFiles.set(model.file, kit);
    }
    return kit;
  }

  /** Designed streets that reach into a tile. */
  private async streetsNear(x: number, y: number): Promise<StreetHouses[]> {
    const areas = this.streetHouseAreas.filter(({ south, west, north, east }) => {
      const a = geoToTileFloat({ lat: north, lon: west }, VECTOR_TILE_ZOOM), b = geoToTileFloat({ lat: south, lon: east }, VECTOR_TILE_ZOOM);
      // Tiles repeat buildings that lie up to 1/64 of a tile beyond their edge.
      return b.x >= x - 1 / 64 && a.x <= x + 1 + 1 / 64 && b.y >= y - 1 / 64 && a.y <= y + 1 + 1 / 64;
    });
    return (await Promise.all(areas.map(({ file }) => {
      if (!this.streetFiles.has(file)) this.streetFiles.set(file, loadStreetHouses(file).catch((error: unknown) => {
        console.warn('Keeping the map buildings.', error);
        return undefined;
      }));
      return this.streetFiles.get(file)!;
    }))).filter(street => street !== undefined);
  }

  private async addStreetHouses(x: number, y: number, key: string, entry: TileEntry): Promise<void> {
    for (const street of await this.streetsNear(x, y)) {
      const houses = street.houses.filter(house => {
        const tile = geoToTile(house, VECTOR_TILE_ZOOM);
        // The route line lies a few metres off its mapped place in spots, so a house can end up on the tracks.
        return tile.x === x && tile.y === y && !this.blocksTrains?.(house.footprint.map(([lat, lon]) => this.projectGeo(lat, lon)));
      });
      const group = await mountStreetHouses(street, houses, this.projectGeo, this.surfaceHeight);
      if (this.disposed || this.tiles.get(key) !== entry || entry.abort.signal.aborted) {
        this.disposeObject(group);
        return;
      }
      entry.cuttingGroup.add(group);
    }
  }

  private async addMappedModels(x: number, y: number, key: string, entry: TileEntry): Promise<void> {
    const models = this.mappedModels.filter(model => {
      const tile = geoToTile(model, VECTOR_TILE_ZOOM);
      return tile.x === x && tile.y === y;
    });
    if (!models.length) return;
    for (const model of models) {
      const kit = await this.mappedKit(model);
      if (!kit?.[model.key]) continue;
      const height = await this.surfaceHeight(model.lat, model.lon);
      if (this.disposed || this.tiles.get(key) !== entry || entry.abort.signal.aborted) return;
      const mesh = new THREE.Mesh(unpack(kit[model.key]), new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.84, side: THREE.DoubleSide }));
      mesh.name = 'Stuttgart · ' + model.key;
      mesh.userData.placedModel = true;
      const position = this.projectGeo(model.lat, model.lon).setY(height);
      mesh.position.copy(position);
      mesh.rotation.y = model.yaw ?? 0;
      mesh.castShadow = mesh.receiveShadow = true;
      // Lit panes only fit the full model.
      (model.seenFromCuttings ? entry.cuttingGroup : entry.group).add(model.glowKey ? mesh : landmarkWithFarVersion(mesh));
      if (model.glowKey && kit[model.glowKey]) {
        const material = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.6, side: THREE.DoubleSide,
          emissive: 0x006dff, emissiveIntensity: (1 - this.daylight) * 1.8 });
        const glow = new THREE.Mesh(unpack(kit[model.glowKey]), material);
        glow.name = model.key + ' illuminated glazing';
        glow.userData.placedModel = true;
        glow.position.copy(position);
        glow.rotation.y = model.yaw ?? 0;
        entry.group.add(glow);
        this.glowingMaterials.add(material);
      }
    }
  }

  private async loadTile(x: number, y: number, key: string, entry: TileEntry): Promise<void> {
    try {
      const template = await this.getTileTemplate();
      const url = template.replace('{z}', String(VECTOR_TILE_ZOOM)).replace('{x}', String(x)).replace('{y}', String(y));
      const response = await fetch(url, { signal: entry.abort.signal });
      if (!response.ok) throw new Error(`vector tile request failed: ${response.status}`);
      const tile = new VectorTile(new PbfReader(new Uint8Array(await response.arrayBuffer())));
      if (this.disposed || this.tiles.get(key) !== entry) return;

      await Promise.all([
        this.addLandSurfaces(tile, x, y, entry.group),
        this.addWater(tile, x, y, entry.group),
        this.addRoads(tile, x, y, entry.group),
        this.addTransportInfrastructure(tile, x, y, entry.group),
        this.addBuildings(tile, x, y, entry.group),
        this.addTrees(tile, x, y, entry.group),
        this.addStreetLights(tile, x, y, entry.group),
        this.addPois(tile, x, y, entry.group),
        this.addFences(tile, x, y, entry.group)
      ]);
      if (!this.disposed && this.tiles.get(key) === entry) this.onTileReady?.(entry.group);
    } catch (error) {
      if (!entry.abort.signal.aborted) console.warn(`Could not load real-world scenery tile ${key}.`, error);
    }
  }

  private getTileTemplate(): Promise<string> {
    if (!this.tileTemplate) {
      this.tileTemplate = fetch(TILEJSON_URL)
        .then(async (response) => {
          if (!response.ok) throw new Error(`OpenFreeMap metadata request failed: ${response.status}`);
          const metadata = (await response.json()) as { tiles?: string[] };
          if (!metadata.tiles?.[0]) throw new Error('OpenFreeMap metadata did not contain a tile URL.');
          return metadata.tiles[0];
        });
    }
    return this.tileTemplate;
  }

  private async addLandSurfaces(tile: VectorTile, tileX: number, tileY: number, target: THREE.Group): Promise<void> {
    const batches = new Map<string, { style: SurfaceStyle; geometries: THREE.BufferGeometry[] }>();
    for (const layerName of ['landcover', 'landuse']) {
      const layer = tile.layers[layerName];
      if (!layer) continue;
      for (let index = 0; index < layer.length; index++) {
        const feature = layer.feature(index);
        const properties = feature.properties as FeatureProperties;
        const kind = String(properties.class ?? '');
        const subclass = String(properties.subclass ?? '');
        const style = this.landSurfaceStyle(layerName, kind, subclass);
        if (!style) continue;
        const geoJson = feature.toGeoJSON(tileX, tileY, VECTOR_TILE_ZOOM);
        const geometry = geoJson.geometry as GeoJsonGeometry;
        const polygons = geometry.type === 'Polygon'
          ? [geometry.coordinates as number[][][]]
          : geometry.type === 'MultiPolygon'
            ? geometry.coordinates as number[][][][]
            : [];
        const batchKey = `${style.color}/${style.roughness ?? 0.96}`;
        let batch = batches.get(batchKey);
        if (!batch) {
          batch = { style, geometries: [] };
          batches.set(batchKey, batch);
        }
        for (const polygon of polygons) {
          const surface = await this.terrainPolygonGeometry(polygon, layerName === 'landuse' ? 0.055 : 0.025);
          if (surface) batch.geometries.push(surface);
        }
      }
    }

    for (const { style, geometries } of batches.values()) {
      this.addMergedMesh(
        target,
        geometries,
        new THREE.MeshStandardMaterial({ color: style.color, roughness: style.roughness ?? 0.96, depthWrite: false, ...LAND_OFFSET }),
        'Streamed OSM land cover',
        false,
        true,
        // Its large faces cut across dips and bumps. Like the base ground it is drawn first and hides nothing.
        -98
      );
    }
  }

  private landSurfaceStyle(layerName: string, kind: string, subclass: string): SurfaceStyle | null {
    const precise = subclass || kind;
    if (layerName === 'landcover') {
      const styles: Record<string, SurfaceStyle> = {
        vineyard: { color: 0x71864a },
        orchard: { color: 0x78945c },
        allotments: { color: 0x829b62 },
        garden: { color: 0x77966b },
        flowerbed: { color: 0x8a9c68 },
        farmland: { color: 0x9a9f67 },
        farm: { color: 0x9a9f67 },
        grass: { color: 0x668854 },
        grassland: { color: 0x6f8e57 },
        meadow: { color: 0x76935b },
        wood: { color: 0x466d45 },
        forest: { color: 0x466d45 },
        scrub: { color: 0x5f7850 },
        shrubbery: { color: 0x607b52 },
        heath: { color: 0x817a58 },
        wetland: { color: 0x617d68 },
        marsh: { color: 0x617d68 },
        reedbed: { color: 0x6d8262 },
        sand: { color: 0xb6aa7b },
        bare_rock: { color: 0x86837b },
        rock: { color: 0x86837b },
        scree: { color: 0x8d887c }
      };
      return styles[precise] ?? styles[kind] ?? null;
    }

    const styles: Record<string, SurfaceStyle> = {
      railway: { color: 0x74716c },
      cemetery: { color: 0x56785b },
      industrial: { color: 0x777778 },
      commercial: { color: 0x817a75 },
      retail: { color: 0x8d7c78 },
      garages: { color: 0x77736f },
      school: { color: 0xa0876d },
      university: { color: 0x927c68 },
      college: { color: 0x927c68 },
      kindergarten: { color: 0xa88d70 },
      hospital: { color: 0x9b7775 },
      stadium: { color: 0x66866a },
      pitch: { color: 0x4f8654 },
      playground: { color: 0xa18a62 },
      track: { color: 0x8d7358 },
      bus_station: { color: 0x6e7376 },
      quarry: { color: 0x817e76 },
      zoo: { color: 0x66805a }
    };
    return styles[kind] ?? null;
  }

  private async addTransportInfrastructure(tile: VectorTile, tileX: number, tileY: number, target: THREE.Group): Promise<void> {
    const layer = tile.layers.transportation;
    if (!layer) return;
    const ballast: THREE.BufferGeometry[] = [];
    const rails: THREE.BufferGeometry[] = [];
    const footways: THREE.BufferGeometry[] = [];
    const cycleways: THREE.BufferGeometry[] = [];
    const platforms: THREE.BufferGeometry[] = [];
    const bridges: THREE.BufferGeometry[] = [];
    let lineCount = 0;

    for (let index = 0; index < layer.length && lineCount < 260; index++) {
      const feature = layer.feature(index);
      const properties = feature.properties as FeatureProperties;
      const featureClass = String(properties.class ?? '');
      const subclass = String(properties.subclass ?? '');
      const brunnel = String(properties.brunnel ?? '');
      if (brunnel === 'tunnel') continue;
      const railway = this.isRailway(featureClass, subclass);
      const pedestrian = this.isPedestrianFeature(featureClass, subclass);
      if (!railway && !pedestrian && brunnel !== 'bridge') continue;
      const geoJson = feature.toGeoJSON(tileX, tileY, VECTOR_TILE_ZOOM);
      const geometry = geoJson.geometry as GeoJsonGeometry;

      const polygons = geometry.type === 'Polygon'
        ? [geometry.coordinates as number[][][]]
        : geometry.type === 'MultiPolygon'
          ? geometry.coordinates as number[][][][]
          : [];
      if (pedestrian && polygons.length) {
        for (const polygon of polygons) {
          if (subclass === 'platform' && this.touchesSelectedTrack(polygon[0] ?? [])) continue;
          const surface = await this.terrainPolygonGeometry(polygon, subclass === 'platform' ? 0.18 : 0.1);
          if (surface) (subclass === 'platform' ? platforms : footways).push(surface);
        }
      }
      if (featureClass === 'bridge' && polygons.length) {
        for (const polygon of polygons) {
          const ring = polygon[0];
          // OpenMapTiles bridge polygons lack deck elevation. Do not invent a
          // low deck over the selected surface track or its station platforms.
          if (ring && this.touchesSelectedTrack(ring)) continue;
          const surface = await this.terrainPolygonGeometry(polygon, 2.22);
          if (surface) bridges.push(surface);
        }
      }

      const lines = geometry.type === 'LineString'
        ? [geometry.coordinates as number[][]]
        : geometry.type === 'MultiLineString'
          ? geometry.coordinates as number[][][]
          : [];
      const drawn = pedestrian && !railway && !brunnel ? lines.flatMap(line => this.clearOfSelectedTrack(line)) : lines;
      for (const line of drawn) {
        if (line.length < 2 || lineCount++ >= 260) break;
        if (subclass === 'platform' && this.touchesSelectedTrack(line)) continue;
        if (subclass === 'light_rail' && this.doublesSelectedTrack(line)) continue;
        const lift = brunnel === 'bridge' ? 2.4 : 0;
        const points = await this.projectLine(line, lift);
        if (railway) {
          ballast.push(this.polylineStrip(points, 3.15, 0.09, !lift));
          rails.push(this.polylineStrip(this.offsetPolyline(points, -0.72), 0.11, 0.2, !lift));
          rails.push(this.polylineStrip(this.offsetPolyline(points, 0.72), 0.11, 0.2, !lift));
        } else if (pedestrian) {
          const collection = subclass === 'cycleway' ? cycleways : subclass === 'platform' ? platforms : footways;
          const width = subclass === 'platform' ? 4.4 : subclass === 'pedestrian' ? 3.2 : subclass === 'cycleway' ? 2.3 : 1.75;
          collection.push(this.polylineStrip(points, width, 0.12, !lift));
        }
        if (brunnel === 'bridge') {
          const width = railway ? 4.2 : Math.max(3, roadWidth(properties) + 1.5);
          bridges.push(this.polylineStrip(points, width, -0.18, false));
        }
      }
    }

    this.addMergedMesh(target, bridges, new THREE.MeshStandardMaterial({ color: 0x777a7b, roughness: 0.82 }), 'Streamed OSM bridge decks', true, true);
    this.addMergedMesh(target, ballast, new THREE.MeshStandardMaterial({ color: 0x5e5b55, roughness: 1 }), 'Streamed OSM railway ballast', false, true);
    this.addMergedMesh(target, rails, new THREE.MeshStandardMaterial({ color: 0x9da1a2, roughness: 0.35, metalness: 0.72 }), 'Streamed OSM railway rails', false, true);
    this.addMergedMesh(target, footways, new THREE.MeshStandardMaterial({ color: 0xa49d91, roughness: 0.98 }), 'Streamed OSM footways and steps', false, true);
    this.addMergedMesh(target, cycleways, new THREE.MeshStandardMaterial({ color: 0x8e7770, roughness: 0.96 }), 'Streamed OSM cycleways', false, true);
    this.addMergedMesh(target, platforms, new THREE.MeshStandardMaterial({ color: 0xb4afa3, roughness: 0.94 }), 'Streamed OSM public transport platforms', false, true);
  }

  private async addRoads(tile: VectorTile, tileX: number, tileY: number, target: THREE.Group): Promise<void> {
    const layer = tile.layers.transportation;
    if (!layer) return;
    const roadGeometries: THREE.BufferGeometry[] = [];
    const laid: { road: LaidRoad; hidden: Cover[] }[] = [];
    const west = tileLon(tileX), east = tileLon(tileX + 1), north = tileLat(tileY), south = tileLat(tileY + 1);
    const outside = ([lon, lat]: number[]) => lon < west || lon > east || lat > north || lat < south;
    const roadHeight = smoothedSurfaceHeight(this.surfaceHeight, this.roadFit.heightSmoothing);

    // Every road is drawn: the data lists main roads last, so a limit would drop those first.
    for (let index = 0; index < layer.length; index++) {
      const feature = layer.feature(index);
      const properties = feature.properties as FeatureProperties;
      const roadClass = String(properties.class ?? '');
      const subclass = String(properties.subclass ?? '');
      const bridge = properties.brunnel === 'bridge';
      if (properties.brunnel === 'tunnel' || this.isRailway(roadClass, subclass) || this.isPedestrianFeature(roadClass, subclass)) continue;
      const width = roadWidth(properties);
      if (width <= 0) continue;
      const geoJson = feature.toGeoJSON(tileX, tileY, VECTOR_TILE_ZOOM);
      const geometry = geoJson.geometry as GeoJsonGeometry;
      const lines = geometry.type === 'LineString'
        ? [geometry.coordinates as number[][]]
        : geometry.type === 'MultiLineString'
          ? geometry.coordinates as number[][][]
          : [];

      for (const line of lines) {
        const coordinates = subdivideLine(line);
        const mapped = await Promise.all(coordinates.map(async ([lon, lat]) => {
          const point = this.projectGeo(lat, lon);
          point.y = await roadHeight(lat, lon) + (bridge ? 2.4 : 0);
          return point;
        }));
        if (mapped.length < 2) continue;
        const pavementM = pavementWidth(properties);
        let points = this.roadFit.besideTrack && !bridge ? this.roadFit.besideTrack(mapped, width / 2 + pavementM, isOneWay(properties)) : mapped;
        const draped = !bridge && points.some(p => this.corridor?.sample(p.x, p.z));

        // The surveyed street has its own surfaces, and a neighbouring tile repeats what lies beyond this one.
        const hidden: Cover[] = [];
        let from = 0;
        for (let i = 1; i < points.length; i++) {
          const a = points[i - 1], b = points[i], to = from + Math.hypot(b.x - a.x, b.z - a.z);
          const surveyed = this.corridor?.survey && (this.corridor.sample((a.x + b.x) / 2, (a.z + b.z) / 2)?.distance ?? Infinity) < 137;
          if (surveyed || outside(coordinates[i - 1]) && outside(coordinates[i])) hidden.push({ from, to, cut: false });
          from = to;
        }
        points = draped ? this.fitToCorridor(points) : withoutStraightPoints(points);
        roadGeometries.push(draped ? this.polylineStrip(points, width, ROAD_TOP_M) : roadStrip(points, width, ROAD_TOP_M));
        laid.push({ road: { points, widthM: width, pavementM, markings: roadMarkings(properties), fitted: draped }, hidden });
      }
    }

    const index = new RoadIndex(laid.map(entry => entry.road), this.roadFit.keepOut);
    const edges = new RoadEdges(index, this.corridor && ((x, z) => this.corridor!.sample(x, z)?.height));
    for (const { road, hidden } of laid) edges.add(road, hidden);
    edges.addCorners(laid.map(entry => entry.road));
    const { pavement, kerb, paint } = edges.geometries();
    if (pavement) {
      const mesh = new THREE.Mesh(layFlat(pavement), new THREE.MeshStandardMaterial({ color: 0xb4b3ad, map: this.roadTextures.paving, roughness: 0.96, ...LAND_OFFSET }));
      mesh.name = 'Streamed OSM sidewalks';
      mesh.receiveShadow = true;
      target.add(mesh);
    }

    const roads = roadGeometries.length ? layFlat(mergeGeometries(roadGeometries, false)) : null;
    for (const geometry of roadGeometries) geometry.dispose();
    if (roads) {
      const mesh = new THREE.Mesh(roads, new THREE.MeshStandardMaterial({ color: 0x6c6d6b, map: this.roadTextures.asphalt, roughness: 0.92, ...LAND_OFFSET }));
      mesh.name = 'Streamed OSM roads';
      mesh.receiveShadow = true;
      target.add(mesh);
    }

    if (kerb) {
      const mesh = new THREE.Mesh(kerb, new THREE.MeshStandardMaterial({ color: 0xb9b7b0, roughness: 0.9, ...LAND_OFFSET }));
      mesh.name = 'Streamed OSM kerbs';
      mesh.receiveShadow = true;
      target.add(mesh);
    }
    if (paint) {
      const mesh = new THREE.Mesh(paint, new THREE.MeshStandardMaterial({ color: 0xe4e4de, roughness: 0.75, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2 }));
      mesh.name = 'Streamed road markings';
      mesh.receiveShadow = true;
      target.add(mesh);
    }
  }

  private async addWater(tile: VectorTile, tileX: number, tileY: number, target: THREE.Group): Promise<void> {
    const geometries: THREE.BufferGeometry[] = [];
    const waterLayer = tile.layers.water;
    if (waterLayer) {
      for (let index = 0; index < waterLayer.length; index++) {
        const feature = waterLayer.feature(index);
        const geoJson = feature.toGeoJSON(tileX, tileY, VECTOR_TILE_ZOOM);
        const geometry = geoJson.geometry as GeoJsonGeometry;
        const polygons = geometry.type === 'Polygon'
          ? [geometry.coordinates as number[][][]]
          : geometry.type === 'MultiPolygon'
            ? geometry.coordinates as number[][][][]
            : [];
        for (const polygon of polygons) {
          // A mapped model draws its own pools.
          if (this.mappedModels.some(model => ringInsideFootprint(polygon[0], model.footprint))) continue;
          const water = await this.terrainPolygonGeometry(polygon, 0.16);
          if (water) geometries.push(water);
        }
      }
    }

    const waterwayLayer = tile.layers.waterway;
    if (waterwayLayer) {
      for (let index = 0; index < waterwayLayer.length; index++) {
        const feature = waterwayLayer.feature(index);
        if (feature.properties.brunnel === 'tunnel') continue; // buried streams run below the streets
        const kind = String(feature.properties.class ?? feature.properties.subclass ?? 'stream');
        const width = this.waterwayWidth(kind);
        const geoJson = feature.toGeoJSON(tileX, tileY, VECTOR_TILE_ZOOM);
        const geometry = geoJson.geometry as GeoJsonGeometry;
        const lines = geometry.type === 'LineString'
          ? [geometry.coordinates as number[][]]
          : geometry.type === 'MultiLineString'
            ? geometry.coordinates as number[][][]
            : [];
        for (const line of lines) {
          if (line.length < 2) continue;
          const points = await Promise.all(line.map(async ([lon, lat]) => {
            const point = this.projectGeo(lat, lon);
            point.y = await this.surfaceHeight(lat, lon);
            return point;
          }));
          geometries.push(this.polylineStrip(points, width, 0.14, true, false));
        }
      }
    }

    const merged = geometries.length ? mergeGeometries(geometries, false) : null;
    for (const geometry of geometries) geometry.dispose();
    if (!merged) return;
    const water = new THREE.Mesh(
      merged,
      new THREE.MeshStandardMaterial({
        color: 0x3b91b5,
        roughness: 0.2,
        metalness: 0.08,
        transparent: true,
        opacity: 0.84,
        side: THREE.DoubleSide
      })
    );
    water.name = 'Streamed OSM rivers and lakes';
    water.receiveShadow = true;
    target.add(water);
  }

  private waterwayWidth(kind: string): number {
    const widths: Record<string, number> = {
      river: 14,
      canal: 9,
      stream: 4,
      ditch: 2.4,
      drain: 1.8
    };
    return widths[kind] ?? 3.2;
  }

  /** Adds enough points to follow the fitted ground. */
  private fitToCorridor(points: THREE.Vector3[]): THREE.Vector3[] {
    const sampled = [points[0]];
    for (let i = 1; i < points.length; i++) {
      const a = points[i - 1], b = points[i];
      const steps = Math.ceil(a.distanceTo(b) / 4);
      for (let j = 1; j < steps; j++) sampled.push(a.clone().lerp(b, j / steps));
      sampled.push(b);
    }
    return sampled;
  }

  private polylineStrip(points: THREE.Vector3[], width: number, heightOffset: number, drape = true, transport = true): THREE.BufferGeometry {
    const vertices: number[] = [];
    const indices: number[] = [];
    const corridor = this.corridor;
    const fit = drape && corridor && points.some(p => corridor.sample(p.x, p.z));
    if (fit) points = this.fitToCorridor(points);
    for (let index = 0; index < points.length; index++) {
      const previous = points[Math.max(0, index - 1)];
      const next = points[Math.min(points.length - 1, index + 1)];
      const direction = next.clone().sub(previous).setY(0).normalize();
      const normal = new THREE.Vector3(direction.z, 0, -direction.x).multiplyScalar(width / 2);
      const center = points[index].clone().add(new THREE.Vector3(0, heightOffset, 0));
      const left = center.clone().sub(normal);
      const right = center.clone().add(normal);
      if (fit) {
        for (const edge of [left, right]) {
          const sample = corridor.sample(edge.x, edge.z);
          if (sample) edge.y = sample.height + heightOffset;
        }
      }
      vertices.push(left.x, left.y, left.z, right.x, right.y, right.z);
      if (index < points.length - 1) {
        const base = index * 2;
        if (transport && fit && corridor.survey && (corridor.sample(center.x, center.z)?.distance ?? Infinity) < 137) continue;
        indices.push(base, base + 2, base + 1, base + 1, base + 2, base + 3);
      }
    }
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3));
    geometry.setIndex(indices);
    geometry.computeVertexNormals();
    return geometry;
  }

  private async addBuildings(tile: VectorTile, tileX: number, tileY: number, target: THREE.Group): Promise<void> {
    const details = new StreetBuildings();
    const freibergDetails = new StreetBuildings();
    const shopfronts = new StreetBuildings();
    const layer = tile.layers.building;
    if (!layer) return;
    const pois = new BuildingPoiIndex();
    const poiLayer = tile.layers.poi;
    if (this.kit && poiLayer) for (let i = 0; i < poiLayer.length; i++) {
      const feature = poiLayer.feature(i);
      const geometry = feature.toGeoJSON(tileX, tileY, VECTOR_TILE_ZOOM).geometry as GeoJsonGeometry;
      const points = geometry.type === 'Point' ? [geometry.coordinates as number[]]
        : geometry.type === 'MultiPoint' ? geometry.coordinates as number[][] : [];
      for (const [lon, lat] of points) pois.add(lon, lat, String(feature.properties.class ?? ''), String(feature.properties.subclass ?? ''));
    }
    const geometries: THREE.BufferGeometry[] = [];
    const kit = await this.kit;
    const instances = new Map<string, THREE.Matrix4[]>();
    // A large footprint can reach into tiles other than the one that holds its model.
    const mapped = (await Promise.all(this.mappedModels.map(async model => {
      // Tiles repeat buildings that lie up to 1/64 of a tile beyond their edge.
      const reachesTile = !model.file || model.footprint.some(([lat, lon]) => {
        const corner = geoToTileFloat({ lat, lon }, VECTOR_TILE_ZOOM);
        return Math.abs(corner.x - tileX - 0.5) <= 0.5 + 1 / 64 && Math.abs(corner.y - tileY - 0.5) <= 0.5 + 1 / 64;
      });
      return reachesTile && (await this.mappedKit(model))?.[model.key] ? [model] : [];
    }))).flat();
    const designed = (await this.streetsNear(tileX, tileY)).flatMap(street => street.houses);

    for (let index = 0; index < layer.length; index++) {
      const feature = layer.feature(index);
      if (feature.properties.hide_3d === true) continue;
      const geoJson = feature.toGeoJSON(tileX, tileY, VECTOR_TILE_ZOOM);
      const geometry = geoJson.geometry as GeoJsonGeometry;
      const polygons = geometry.type === 'Polygon'
        ? [geometry.coordinates as number[][][]]
        : geometry.type === 'MultiPolygon'
          ? geometry.coordinates as number[][][][]
          : [];
      const height = numberProperty(feature.properties.render_height, DEFAULT_BUILDING_HEIGHT_M);
      const minHeight = Math.min(numberProperty(feature.properties.render_min_height, 0), height - 0.5);

      for (const polygon of polygons) {
        const anchor = polygon[0]?.[0];
        if (anchor && this.buildingIsExcluded(anchor[1], anchor[0])) continue;
        const ringPoints = polygon[0]?.slice(0, -1) ?? [];
        if (ringPoints.length && mapped.some(model => pointInsideFootprint(
          ringPoints.reduce((sum, p) => sum + p[1], 0) / ringPoints.length,
          ringPoints.reduce((sum, p) => sum + p[0], 0) / ringPoints.length, model.footprint))) continue;
        if (ringPoints.length > 2 && designed.length) {
          const [lon, lat] = interiorPoint(ringPoints);
          if (designed.some(house => pointInsideFootprint(lat, lon, house.footprint))) continue;
        }
        if (this.trackClearance && polygon[0]?.some(([lon, lat], index, ring) => {
          const next = ring[(index + 1) % ring.length];
          return this.trackClearance!(lat, lon) || this.trackClearance!((lat + next[1]) / 2, (lon + next[0]) / 2);
        })) continue;
        if (anchor && this.buildingModels?.(anchor[1], anchor[0]) && this.trackFootprintClearance?.(
          polygon[0].map(([lon, lat]) => this.projectGeo(lat, lon)))) continue;
        const shape = this.polygonShape(polygon);
        if (!shape) continue;
        if (this.corridor?.survey && anchor) {
          const p = this.projectGeo(anchor[1], anchor[0]);
          if ((this.corridor.sample(p.x, p.z)?.distance ?? Infinity) < 150) continue;
        }
        let baseHeight = anchor ? await this.surfaceHeight(anchor[1], anchor[0]) : 0;
        let foundation = 0;
        const buildingPois = kit && anchor && !minHeight ? pois.within(polygon) : [];
        if (buildingPois.length && anchor && polygon.length === 1 && this.nearestTrackPoint) {
          const ring = polygon[0].map(([lon, lat]) => this.projectGeo(lat, lon));
          const track = this.nearestTrackPoint(anchor[1], anchor[0]);
          const centre = new THREE.Box3().setFromPoints(ring).getCenter(new THREE.Vector3());
          if (Math.hypot(centre.x - track.x, centre.z - track.z) < 160) {
            const heights = await Promise.all(polygon[0].map(([lon, lat]) => this.surfaceHeight(lat, lon)));
            baseHeight = heights.reduce((a, b) => a + b, 0) / heights.length;
            if (buildingPois.some(p => p.kind === 'shop')) shopfronts.addShopfront(ring, baseHeight, track);
            if (buildingPois.some(p => p.kind === 'office') && height >= 6) {
              details.addOffice(ring, baseHeight, height, Math.min(...heights) - 0.35);
              continue;
            }
          }
        }
        // Limit this style to the mapped tall residential blocks in the northern U7 area.
        const freiberg = this.kit && anchor && anchor[1] >= 48.837 && anchor[1] <= 48.847
          && anchor[0] >= 9.201 && anchor[0] <= 9.225 && height >= 20 && minHeight === 0 && polygon.length === 1;
        if (freiberg && polygon[0].length >= 4) {
          const ring = polygon[0].map(([lon, lat]) => this.projectGeo(lat, lon));
          const heights = await Promise.all(polygon[0].map(([lon, lat]) => this.surfaceHeight(lat, lon)));
          baseHeight = heights.reduce((a, b) => a + b, 0) / heights.length;
          freibergDetails.addFreiberg(ring, baseHeight, height, index, Math.min(...heights) - 0.35);
          continue;
        }
        if (this.corridor && !minHeight) {
          const ring = polygon[0].map(([lon, lat]) => this.projectGeo(lat, lon));
          const profile = this.corridor.footprint(ring);
          if (profile) {
            if (profile.distance < 14) continue;
            baseHeight = profile.base;
            foundation = baseHeight - profile.bottom;
            if (profile.distance < 135 && height >= 3 && polygon.length === 1) {
              details.add(ring, baseHeight, height, index, profile.bottom);
              continue;
            }
          }
        }
        if (kit && !minHeight && polygon.length === 1 && polygon[0].length >= 5 && height >= 6) {
          const [lon, lat] = polygon[0][0];
          const preferred = this.buildingModels?.(lat, lon, height);
          const north = (lat >= 48.827 && lat <= 48.849 && lon >= 9.201 && lon <= 9.241)
            || (lat >= 48.826 && lat <= 48.835 && lon >= 9.168 && lon <= 9.185);
          const ring = polygon[0].slice(0, -1).map(([x, y]) => this.projectGeo(y, x));
          const edges = ring.map((point, i) => ring[(i + 1) % ring.length].clone().sub(point));
          let rectangle: { width: number; depth: number; axis: THREE.Vector3; center: THREE.Vector3; area: number } | undefined;
          if (north || preferred?.length || ring.length === 4) for (const edge of edges) {
            if (edge.lengthSq() < 1e-6) continue;
            const axis = edge.clone().normalize(), normal = new THREE.Vector3(-axis.z, 0, axis.x);
            const along = ring.map(p => p.dot(axis)), across = ring.map(p => p.dot(normal));
            const left = Math.min(...along), right = Math.max(...along), bottom = Math.min(...across), top = Math.max(...across);
            const area = (right - left) * (top - bottom);
            if (!rectangle || area < rectangle.area) rectangle = { width: right - left, depth: top - bottom, axis, area,
              center: axis.clone().multiplyScalar((left + right) / 2).addScaledVector(normal, (bottom + top) / 2) };
          }
          if (rectangle) {
            let { width, depth, axis, center } = rectangle;
            if (depth > width) { [width, depth] = [depth, width]; axis = new THREE.Vector3(-axis.z, 0, axis.x); }
            const area = Math.abs(ring.reduce((sum, p, i) => sum + p.x * ring[(i + 1) % ring.length].z - p.z * ring[(i + 1) % ring.length].x, 0)) / 2;
            const keys = preferred?.length ? preferred : north && height >= 14
              ? ['northModern', 'northSlab', 'northTower', 'sillenbuch', 'heumaden', 'silberwald']
              : height > 10 ? ['sillenbuch', 'heumaden', 'silberwald'] : ['heumaden', 'silberwald', 'terrace', 'rowHouse'];
            const steppedYaw = keys.includes('u12Apartment') ? steppedFootprintOrientation(ring, center, axis, width, depth) : undefined;
            const candidates = keys.filter(key => kit[key] && (key !== 'u12Apartment' || steppedYaw !== undefined)).map(key => ({ key, scale: [width / kit[key].size[0], height / kit[key].size[1], depth / kit[key].size[2]] }));
            const chosen = candidates.sort((a, b) => Math.max(...a.scale.map(v => Math.abs(v - 1))) - Math.max(...b.scale.map(v => Math.abs(v - 1))))[0];
            const slab = chosen?.key === 'northSlab';
            const fits = chosen && Math.min(...chosen.scale) >= 0.7 && chosen.scale[0] <= (slab ? 1.4 : 1.3)
              && chosen.scale[1] <= 1.3 && chosen.scale[2] <= 1.3;
            if (chosen && fits && area / rectangle.area > (chosen.key === 'u12Apartment' ? 0.7 : slab ? 0.88 : 0.9)) {
              const heights = await Promise.all(polygon[0].slice(0, -1).map(([x, y]) => this.surfaceHeight(y, x)));
              if (Math.max(...heights) - Math.min(...heights) <= 1.5) {
                center.y = heights.reduce((a, b) => a + b, 0) / heights.length;
                let yaw = -Math.atan2(axis.z, axis.x) + (chosen.key === 'u12Apartment' ? steppedYaw ?? 0 : 0);
                if ((chosen.key.startsWith('dobel') || chosen.key.startsWith('olgaeck')) && this.nearestTrackPoint) {
                  const track = this.nearestTrackPoint(lat, lon);
                  if (Math.sin(yaw) * (track.x - center.x) + Math.cos(yaw) * (track.z - center.z) < 0) yaw += Math.PI;
                }
                const matrix = new THREE.Matrix4().compose(center, new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw), new THREE.Vector3(...chosen.scale as [number, number, number]));
                if (!instances.has(chosen.key)) instances.set(chosen.key, []);
                instances.get(chosen.key)!.push(matrix);
                continue;
              }
            }
          }
        }
        if (kit && !minHeight && polygon.length === 1 && height >= 6 && anchor && this.buildingModels && this.nearestTrackPoint) {
          const ring = polygon[0].map(([lon, lat]) => this.projectGeo(lat, lon));
          const track = this.nearestTrackPoint(anchor[1], anchor[0]);
          const centre = new THREE.Box3().setFromPoints(ring).getCenter(new THREE.Vector3());
          if (Math.hypot(centre.x - track.x, centre.z - track.z) < 160) {
            const heights = await Promise.all(polygon[0].map(([lon, lat]) => this.surfaceHeight(lat, lon)));
            const base = heights.reduce((a, b) => a + b, 0) / heights.length;
            if (height >= 20) details.addFreiberg(ring, base, height, index, Math.min(...heights) - 0.35);
            else {
              const style = this.buildingModels(anchor[1], anchor[0], height);
              const suburban = !!style?.some(key => ['sillenbuch', 'heumaden', 'silberwald', 'u12House', 'terrace', 'rowHouse'].includes(key));
              details.add(ring, base, height, index, Math.min(...heights) - 0.35, suburban);
            }
            continue;
          }
        }
        const building = new THREE.ExtrudeGeometry(shape, {
          depth: Math.max(0.5, height - minHeight + foundation),
          bevelEnabled: false,
          curveSegments: 1
        });
        building.translate(0, 0, minHeight + baseHeight - foundation);
        building.rotateX(-Math.PI / 2);
        const color = this.buildingColor(feature.properties.colour);
        const colors = new Float32Array(building.attributes.position.count * 3);
        for (let i = 0; i < building.attributes.position.count; i++) color.toArray(colors, i * 3);
        building.setAttribute('color', new THREE.BufferAttribute(colors, 3));
        geometries.push(building);
      }
    }

    if (this.disposed || !target.parent) return;
    details.mount(target);
    shopfronts.mount(target, 'POI storefronts');
    freibergDetails.mount(target, 'Freiberg high-rise façades');
    for (const [name, matrices] of instances) {
      let geometry = this.houseGeometries.get(name);
      if (!geometry) this.houseGeometries.set(name, geometry = houseGeometry(unpack(kit![name])));
      const material = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.84, side: THREE.DoubleSide });
      target.add(new HouseCopies('Stuttgart buildings · ' + name, geometry, material, matrices));
    }
    if (!geometries.length) return;
    const merged = mergeGeometries(geometries, false);
    for (const geometry of geometries) geometry.dispose();
    if (!merged) return;
    merged.computeVertexNormals();
    const mesh = new THREE.Mesh(
      merged,
      new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.78, metalness: 0.03 })
    );
    mesh.name = 'Real OSM buildings';
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    target.add(mesh);
  }

  private async addTrees(tile: VectorTile, tileX: number, tileY: number, target: THREE.Group): Promise<void> {
    const samples: THREE.Vector3[] = [];
    const shrubs: THREE.Vector3[] = [];
    for (const layerName of ['landcover', 'park']) {
      const layer = tile.layers[layerName];
      if (!layer) continue;
      for (let index = 0; index < layer.length; index++) {
        const feature = layer.feature(index);
        const kind = String(feature.properties.class ?? '');
        const subclass = String(feature.properties.subclass ?? '');
        const treeArea = layerName === 'park' || kind === 'wood' || ['forest', 'wood', 'orchard'].includes(subclass);
        const shrubArea = ['vineyard', 'scrub', 'shrubbery', 'allotments'].includes(subclass);
        if (!treeArea && !shrubArea) continue;
        const geoJson = feature.toGeoJSON(tileX, tileY, VECTOR_TILE_ZOOM);
        const geometry = geoJson.geometry as GeoJsonGeometry;
        const polygons = geometry.type === 'Polygon'
          ? [geometry.coordinates as number[][][]]
          : geometry.type === 'MultiPolygon'
            ? geometry.coordinates as number[][][][]
            : [];
        for (const polygon of polygons) {
          const output = shrubArea ? shrubs : samples;
          const density = shrubArea ? 22 : kind === 'wood' ? 16 : 8;
          await this.samplePolygon(polygon, feature.id ?? index, density, output);
        }
      }
    }
    const kit = await this.kit;
    if (this.disposed || !target.parent) return;
    if (samples.length && kit?.streetTree) {
      for (const [i, name] of ['streetTree', 'slender', 'pine'].entries()) {
        if (!kit[name]) continue;
        this.addInstances(target, 'Stuttgart · ' + name, unpack(kit[name]),
          new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.9, side: THREE.DoubleSide }),
          samples.filter((_, index) => index % 3 === i), 0, true);
      }
    } else if (samples.length) {
      const trunks = new THREE.InstancedMesh(
        new THREE.CylinderGeometry(0.18, 0.24, 2.5, 6),
        new THREE.MeshStandardMaterial({ color: 0x66503a, roughness: 0.95 }),
        samples.length
      );
      const crowns = new THREE.InstancedMesh(
        new THREE.ConeGeometry(1.8, 4.8, 7),
        new THREE.MeshStandardMaterial({ color: 0x3f7542, roughness: 0.92 }),
        samples.length
      );
      const matrix = new THREE.Matrix4();
      samples.forEach((point, index) => {
        const scale = 0.8 + seeded(index + point.x * 0.01) * 0.55;
        matrix.compose(point.clone().add(new THREE.Vector3(0, 1.25 * scale, 0)), new THREE.Quaternion(), new THREE.Vector3(scale, scale, scale));
        trunks.setMatrixAt(index, matrix);
        matrix.compose(point.clone().add(new THREE.Vector3(0, 4.2 * scale, 0)), new THREE.Quaternion(), new THREE.Vector3(scale, scale, scale));
        crowns.setMatrixAt(index, matrix);
      });
      trunks.name = 'Streamed OSM tree trunks';
      crowns.name = 'Streamed OSM tree crowns';
      trunks.castShadow = true;
      crowns.castShadow = true;
      target.add(trunks, crowns);
    }
    if (shrubs.length) {
      this.addInstances(
        target,
        'Streamed OSM vineyards and shrubs',
        new THREE.DodecahedronGeometry(0.62, 0),
        new THREE.MeshStandardMaterial({ color: 0x527442, roughness: 0.96 }),
        shrubs,
        0.55,
        true
      );
    }
  }

  private async addFences(tile: VectorTile, tileX: number, tileY: number, target: THREE.Group): Promise<void> {
    const kit = await this.kit;
    if (!kit?.fence) return;
    const matrices = new Map<string, THREE.Matrix4[]>();
    for (const layer of Object.values(tile.layers)) {
      for (let i = 0; i < layer.length; i++) {
        const feature = layer.feature(i);
        const type = String(feature.properties.subclass ?? feature.properties.class ?? '');
        const key = type === 'fence' ? 'fence' : type === 'guard_rail' || type === 'guardrail' ? 'guardrail' : '';
        if (!key || !kit[key]) continue;
        const geometry = feature.toGeoJSON(tileX, tileY, VECTOR_TILE_ZOOM).geometry as GeoJsonGeometry;
        const lines = geometry.type === 'LineString' ? [geometry.coordinates as number[][]]
          : geometry.type === 'MultiLineString' ? geometry.coordinates as number[][][] : [];
        for (const line of lines) for (let j = 1; j < line.length; j++) {
          const [lon0, lat0] = line[j - 1], [lon1, lat1] = line[j];
          const a = this.projectGeo(lat0, lon0), b = this.projectGeo(lat1, lon1);
          const length = a.distanceTo(b), count = Math.ceil(length / kit[key].size[0]);
          if (!Number.isFinite(count) || count > 1000) continue;
          for (let k = 0; k < count; k++) {
            const t = (k + 0.5) / count;
            const point = a.clone().lerp(b, t);
            point.y = await this.surfaceHeight(THREE.MathUtils.lerp(lat0, lat1, t), THREE.MathUtils.lerp(lon0, lon1, t));
            const yaw = -Math.atan2(b.z - a.z, b.x - a.x);
            const transform = new THREE.Matrix4().compose(point, new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw), new THREE.Vector3(length / count / kit[key].size[0], 1, 1));
            if (!matrices.has(key)) matrices.set(key, []);
            matrices.get(key)!.push(transform);
          }
        }
      }
    }
    if (this.disposed || !target.parent) return;
    for (const [key, transforms] of matrices) {
      const mesh = new THREE.InstancedMesh(unpack(kit[key]), new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.84, side: THREE.DoubleSide }), transforms.length);
      transforms.forEach((transform, i) => mesh.setMatrixAt(i, transform));
      mesh.name = 'Stuttgart · ' + key;
      mesh.computeBoundingSphere();
      mesh.castShadow = mesh.receiveShadow = true;
      target.add(mesh);
    }
  }

  private async addStreetLights(tile: VectorTile, tileX: number, tileY: number, target: THREE.Group): Promise<void> {
    const layer = tile.layers.transportation;
    if (!layer) return;
    const positions: THREE.Vector3[] = [];

    for (let index = 0; index < layer.length && positions.length < 100; index++) {
      const feature = layer.feature(index);
      const roadClass = String(feature.properties.class ?? '');
      if (!['primary', 'secondary', 'tertiary', 'minor'].includes(roadClass)) continue;
      const geoJson = feature.toGeoJSON(tileX, tileY, VECTOR_TILE_ZOOM);
      const geometry = geoJson.geometry as GeoJsonGeometry;
      const lines = geometry.type === 'LineString'
        ? [geometry.coordinates as number[][]]
        : geometry.type === 'MultiLineString'
          ? geometry.coordinates as number[][][]
          : [];
      for (const line of lines) {
        await this.sampleRoadLights(line, positions);
      }
    }
    if (positions.length === 0) return;

    const poles = new THREE.InstancedMesh(
      new THREE.CylinderGeometry(0.055, 0.075, 5.8, 6),
      new THREE.MeshStandardMaterial({ color: 0x60686c, roughness: 0.5, metalness: 0.65 }),
      positions.length
    );
    const lamps = new THREE.InstancedMesh(
      new THREE.SphereGeometry(0.22, 7, 5),
      new THREE.MeshStandardMaterial({ color: 0xfff0bb, emissive: 0x6f5b28, emissiveIntensity: 0.35 }),
      positions.length
    );
    const matrix = new THREE.Matrix4();
    positions.forEach((point, index) => {
      matrix.makeTranslation(point.x, point.y + 2.9, point.z);
      poles.setMatrixAt(index, matrix);
      matrix.makeTranslation(point.x, point.y + 5.85, point.z);
      lamps.setMatrixAt(index, matrix);
    });
    poles.castShadow = true;
    target.add(poles, lamps);
  }

  private async addPois(tile: VectorTile, tileX: number, tileY: number, target: THREE.Group): Promise<void> {
    const layer = tile.layers.poi;
    if (!layer) return;
    const buckets = new Map<string, THREE.Vector3[]>();
    const limits: Record<string, number> = {
      transit: 60,
      traffic_signal: 35,
      parking: 35,
      bench: 25,
      waste: 25,
      bicycle: 30,
      fountain: 18,
      bollard: 40,
      amenity: 35
    };

    for (let index = 0; index < layer.length; index++) {
      const feature = layer.feature(index);
      const properties = feature.properties as FeatureProperties;
      const kind = this.poiKind(String(properties.class ?? ''), String(properties.subclass ?? ''));
      if (!kind) continue;
      const bucket = buckets.get(kind) ?? [];
      if (bucket.length >= limits[kind]) continue;
      const rank = numberProperty(properties.rank, 99);
      if (kind === 'amenity' && rank > 12) continue;
      const geoJson = feature.toGeoJSON(tileX, tileY, VECTOR_TILE_ZOOM);
      const geometry = geoJson.geometry as GeoJsonGeometry;
      const coordinates = geometry.type === 'Point'
        ? [geometry.coordinates as number[]]
        : geometry.type === 'MultiPoint'
          ? geometry.coordinates as number[][]
          : [];
      for (const [lon, lat] of coordinates) {
        if (bucket.length >= limits[kind]) break;
        const point = this.projectGeo(lat, lon);
        const mappedSignal = kind === 'traffic_signal' && this.corridor?.survey?.data.models?.signal;
        if ((this.corridor?.sample(point.x, point.z)?.distance ?? Infinity) < (mappedSignal ? 125 : 14)) continue;
        point.y = await this.surfaceHeight(lat, lon);
        bucket.push(point);
        buckets.set(kind, bucket);
      }
    }

    const grey = new THREE.MeshStandardMaterial({ color: 0x5f6669, roughness: 0.55, metalness: 0.55 });
    const dark = new THREE.MeshStandardMaterial({ color: 0x242a2d, roughness: 0.62 });
    const blue = new THREE.MeshStandardMaterial({ color: 0x17659a, roughness: 0.58 });
    const red = new THREE.MeshStandardMaterial({ color: 0xc7332f, emissive: 0x57110e, emissiveIntensity: 0.5 });

    const kit = await this.kit;
    if (this.disposed || !target.parent) return;
    for (const [kind, positions] of buckets) {
      const model = kit?.[({ traffic_signal: 'signal', bench: 'bench', waste: 'bin', fountain: 'fountain' } as Record<string, string>)[kind]];
      if (model) {
        this.addInstances(target, 'Stuttgart · ' + kind, unpack(model), new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.84, side: THREE.DoubleSide }), positions, 0, true);
        continue;
      }
      if (kind === 'transit') {
        this.addInstances(target, 'Streamed transit stop poles', new THREE.CylinderGeometry(0.055, 0.065, 2.5, 6), grey, positions, 1.25);
        this.addInstances(target, 'Streamed transit stop signs', new THREE.BoxGeometry(0.58, 0.72, 0.12), blue, positions, 2.3);
      } else if (kind === 'traffic_signal') {
        this.addInstances(target, 'Streamed traffic signal poles', new THREE.CylinderGeometry(0.065, 0.085, 3.4, 7), grey, positions, 1.7);
        this.addInstances(target, 'Streamed traffic signal heads', new THREE.BoxGeometry(0.34, 0.95, 0.3), dark, positions, 3.25);
        this.addInstances(target, 'Streamed traffic signal lights', new THREE.SphereGeometry(0.105, 7, 5), red, positions, 3.5);
      } else if (kind === 'parking') {
        this.addInstances(target, 'Streamed parking sign poles', new THREE.CylinderGeometry(0.045, 0.055, 1.9, 6), grey, positions, 0.95);
        this.addInstances(target, 'Streamed parking signs', new THREE.BoxGeometry(0.55, 0.55, 0.08), blue, positions, 1.95);
      } else if (kind === 'bench') {
        this.addInstances(target, 'Streamed benches', new THREE.BoxGeometry(1.7, 0.16, 0.48), new THREE.MeshStandardMaterial({ color: 0x79583c, roughness: 0.9 }), positions, 0.58, true);
      } else if (kind === 'waste') {
        this.addInstances(target, 'Streamed bins and recycling points', new THREE.CylinderGeometry(0.26, 0.3, 0.9, 8), dark, positions, 0.45);
      } else if (kind === 'bicycle') {
        this.addInstances(target, 'Streamed bicycle racks', new THREE.TorusGeometry(0.52, 0.055, 6, 10, Math.PI), grey, positions, 0.55, true);
      } else if (kind === 'fountain') {
        this.addInstances(target, 'Streamed fountains', new THREE.CylinderGeometry(1.25, 1.4, 0.38, 12), new THREE.MeshStandardMaterial({ color: 0x777e80, roughness: 0.72 }), positions, 0.19);
      } else if (kind === 'bollard') {
        this.addInstances(target, 'Streamed bollards', new THREE.CylinderGeometry(0.09, 0.12, 0.8, 7), dark, positions, 0.4);
      } else {
        this.addInstances(target, 'Streamed local POI markers', new THREE.CylinderGeometry(0.12, 0.18, 1.7, 6), new THREE.MeshStandardMaterial({ color: 0xd0a82f, roughness: 0.65 }), positions, 0.85);
      }
    }
  }

  private poiKind(featureClass: string, subclass: string): string | null {
    if (subclass === 'traffic_signals') return 'traffic_signal';
    if (['bus_stop', 'tram_stop', 'station', 'halt', 'subway_entrance'].includes(subclass) || ['bus', 'railway', 'entrance'].includes(featureClass)) return 'transit';
    if (['parking', 'parking_entrance'].includes(subclass) || featureClass === 'car') return 'parking';
    if (subclass === 'bench') return 'bench';
    if (['waste_basket', 'recycling', 'waste_disposal'].includes(subclass)) return 'waste';
    if (['bicycle_parking', 'bicycle_rental'].includes(subclass)) return 'bicycle';
    if (subclass === 'fountain') return 'fountain';
    if (subclass === 'bollard') return 'bollard';
    if (['fuel', 'cafe', 'fast_food', 'shop', 'atm', 'post', 'library', 'hospital', 'school', 'attraction', 'castle', 'stadium'].includes(featureClass)) return 'amenity';
    return null;
  }

  private isRailway(featureClass: string, subclass: string): boolean {
    return featureClass === 'rail' || ['rail', 'narrow_gauge', 'preserved', 'funicular', 'subway', 'light_rail', 'monorail', 'tram'].includes(subclass);
  }

  private isPedestrianFeature(featureClass: string, subclass: string): boolean {
    return featureClass === 'path' || ['pedestrian', 'path', 'footway', 'cycleway', 'steps', 'bridleway', 'corridor', 'platform'].includes(subclass);
  }

  private async projectLine(line: number[][], heightOffset = 0): Promise<THREE.Vector3[]> {
    return Promise.all(line.map(async ([lon, lat]) => {
      const point = this.projectGeo(lat, lon);
      point.y = await this.surfaceHeight(lat, lon) + heightOffset;
      return point;
    }));
  }

  /** The selected route's stops bring their own platforms, on tracks that can lie beside the mapped ones. */
  /** Drops the parts of a path that lie along the selected tracks. Paths across them stay. */
  private clearOfSelectedTrack(line: number[][]): number[][][] {
    if (!this.runsAlongTrack) return [line];
    const points = line.map(([lon, lat]) => this.projectGeo(lat, lon));
    const runs: number[][][] = [[line[0]]];
    for (let i = 1; i < line.length; i++) {
      if (this.runsAlongTrack(points[i - 1], points[i])) runs.push([line[i]]);
      else runs.at(-1)!.push(line[i]);
    }
    return runs.filter(run => run.length > 1);
  }

  /** The app centres its tracks on the route line, so the mapped pair can lie a whole island platform beside them and run on past the last stop. */
  private doublesSelectedTrack(line: number[][]): boolean {
    return !!this.trackClearance && !!this.nearestTrackPoint && line.every(([lon, lat]) => {
      const point = this.projectGeo(lat, lon);
      const track = this.nearestTrackPoint!(lat, lon);
      return Math.hypot(point.x - track.x, point.z - track.z) < 25;
    });
  }

  private touchesSelectedTrack(ring: number[][]): boolean {
    return !!this.trackClearance && ring.some(([lon, lat], index) => {
      const next = ring[(index + 1) % ring.length];
      return this.trackClearance!(lat, lon) || this.trackClearance!((lat + next[1]) / 2, (lon + next[0]) / 2);
    });
  }

  private offsetPolyline(points: THREE.Vector3[], offsetM: number): THREE.Vector3[] {
    return points.map((point, index) => {
      const previous = points[Math.max(0, index - 1)];
      const next = points[Math.min(points.length - 1, index + 1)];
      const direction = next.clone().sub(previous).setY(0).normalize();
      return point.clone().add(new THREE.Vector3(direction.z, 0, -direction.x).multiplyScalar(offsetM));
    });
  }

  private async terrainPolygonGeometry(rings: number[][][], heightOffset: number): Promise<THREE.BufferGeometry | null> {
    const validRings = rings
      .filter((ring) => ring.length >= 4)
      .map((ring) => {
        const copy = ring.slice();
        const first = copy[0];
        const last = copy.at(-1);
        if (last && first[0] === last[0] && first[1] === last[1]) copy.pop();
        return copy;
      })
      .filter((ring) => ring.length >= 3);
    if (!validRings.length) return null;

    const projectedRings = validRings.map((ring) => ring.map(([lon, lat]) => this.projectGeo(lat, lon)));
    const contour = projectedRings[0].map((point) => new THREE.Vector2(point.x, -point.z));
    const holes = projectedRings.slice(1).map((ring) => ring.map((point) => new THREE.Vector2(point.x, -point.z)));
    const faces = THREE.ShapeUtils.triangulateShape(contour, holes);
    if (!faces.length) return null;

    const coordinates = validRings.flat();
    const projected = projectedRings.flat();
    const heights = await Promise.all(coordinates.map(([lon, lat]) => this.surfaceHeight(lat, lon)));
    await this.splitTrackFaces(faces, coordinates, projected, heights);
    const positions: number[] = [];
    projected.forEach((point, index) => positions.push(point.x, heights[index] + heightOffset, point.z));
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
    // Large land-use triangles can span a valley and cover the street.
    // The fitted mesh already supplies ground cover in the detailed corridor.
    const corridor = this.corridor;
    const visible = corridor ? faces.filter(face => {
      const [a, b, c] = face.map(i => projected[i]);
      const center = corridor.sample((a.x + b.x + c.x) / 3, (a.z + b.z + c.z) / 3);
      if (center && center.distance < 15) return false;
      return !center || Math.abs(center.height - (heights[face[0]] + heights[face[1]] + heights[face[2]]) / 3) < 0.25;
    }) : faces;
    geometry.setIndex(visible.flat());
    geometry.computeVertexNormals();
    return geometry;
  }

  /** Large faces cut across dips in the ground and would cover the selected track and its platforms. */
  private async splitTrackFaces(faces: number[][], coordinates: number[][], projected: THREE.Vector3[], heights: number[]): Promise<void> {
    if (!this.trackFootprintClearance) return;
    const middles = new Map<string, number>();
    const given = coordinates.length;
    for (let index = 0; index < faces.length; index++) {
      for (;;) {
        const face = faces[index];
        const lengths = face.map((from, i) => projected[from].distanceTo(projected[face[(i + 1) % 3]]));
        const longest = lengths.indexOf(Math.max(...lengths));
        if (lengths[longest] <= TRACK_FACE_M || !this.trackFootprintClearance(face.map(i => projected[i]))) break;
        const [a, b, c] = [face[longest], face[(longest + 1) % 3], face[(longest + 2) % 3]];
        const edge = a < b ? `${a}/${b}` : `${b}/${a}`;
        let middle = middles.get(edge);
        if (middle === undefined) {
          middle = coordinates.length;
          middles.set(edge, middle);
          coordinates.push([(coordinates[a][0] + coordinates[b][0]) / 2, (coordinates[a][1] + coordinates[b][1]) / 2]);
          projected.push(projected[a].clone().add(projected[b]).multiplyScalar(0.5));
        }
        faces[index] = [a, middle, c];
        faces.push([middle, b, c]);
      }
    }
    heights.push(...await Promise.all(coordinates.slice(given).map(([lon, lat]) => this.surfaceHeight(lat, lon))));
  }

  private addMergedMesh(
    target: THREE.Group,
    geometries: THREE.BufferGeometry[],
    material: THREE.Material,
    name: string,
    castShadow: boolean,
    receiveShadow: boolean,
    renderOrder = 0
  ): void {
    if (!geometries.length) {
      material.dispose();
      return;
    }
    const merged = mergeGeometries(geometries, false);
    for (const geometry of geometries) geometry.dispose();
    if (!merged) {
      material.dispose();
      return;
    }
    const mesh = new THREE.Mesh(merged, material);
    mesh.name = name;
    mesh.renderOrder = renderOrder;
    mesh.castShadow = castShadow;
    mesh.receiveShadow = receiveShadow;
    target.add(mesh);
  }

  private addInstances(
    target: THREE.Group,
    name: string,
    geometry: THREE.BufferGeometry,
    material: THREE.Material,
    positions: THREE.Vector3[],
    yOffset: number,
    randomYaw = false
  ): void {
    if (!positions.length) {
      geometry.dispose();
      material.dispose();
      return;
    }
    const mesh = new THREE.InstancedMesh(geometry, material, positions.length);
    const matrix = new THREE.Matrix4();
    const quaternion = new THREE.Quaternion();
    positions.forEach((position, index) => {
      quaternion.setFromAxisAngle(new THREE.Vector3(0, 1, 0), randomYaw ? seeded(position.x + position.z + index) * Math.PI : 0);
      matrix.compose(position.clone().add(new THREE.Vector3(0, yOffset, 0)), quaternion, new THREE.Vector3(1, 1, 1));
      mesh.setMatrixAt(index, matrix);
    });
    mesh.name = name;
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    target.add(mesh);
  }

  private polygonShape(rings: number[][][]): THREE.Shape | null {
    if (!rings[0] || rings[0].length < 4) return null;
    const outer = rings[0].map(([lon, lat]) => this.projectGeo(lat, lon));
    const shape = new THREE.Shape(outer.map((point) => new THREE.Vector2(point.x, -point.z)));
    for (const ring of rings.slice(1)) {
      if (ring.length < 4) continue;
      const hole = ring.map(([lon, lat]) => this.projectGeo(lat, lon));
      shape.holes.push(new THREE.Path(hole.map((point) => new THREE.Vector2(point.x, -point.z))));
    }
    return shape;
  }

  private async samplePolygon(rings: number[][][], seed: number, count: number, output: THREE.Vector3[]): Promise<void> {
    const ring = rings[0];
    if (!ring || ring.length < 4) return;
    const points = ring.map(([lon, lat]) => this.projectGeo(lat, lon));
    const minLon = Math.min(...ring.map(([lon]) => lon));
    const maxLon = Math.max(...ring.map(([lon]) => lon));
    const minLat = Math.min(...ring.map(([, lat]) => lat));
    const maxLat = Math.max(...ring.map(([, lat]) => lat));
    const minX = Math.min(...points.map((point) => point.x));
    const maxX = Math.max(...points.map((point) => point.x));
    const minZ = Math.min(...points.map((point) => point.z));
    const maxZ = Math.max(...points.map((point) => point.z));
    if ((maxX - minX) * (maxZ - minZ) < 400) return;
    let accepted = 0;
    for (let attempt = 0; attempt < count * 5 && accepted < count; attempt++) {
      const lon = THREE.MathUtils.lerp(minLon, maxLon, seeded(seed * 31 + attempt * 2));
      const lat = THREE.MathUtils.lerp(minLat, maxLat, seeded(seed * 47 + attempt * 2 + 1));
      const point = this.projectGeo(lat, lon);
      if ((this.corridor?.sample(point.x, point.z)?.distance ?? Infinity) < (this.corridor?.survey?.data.models?.pine ? 120 : 13)) continue;
      if (pointInPolygon(point.x, point.z, points)) {
        point.y = await this.surfaceHeight(lat, lon);
        output.push(point);
        accepted++;
      }
    }
  }

  private async sampleRoadLights(line: number[][], output: THREE.Vector3[]): Promise<void> {
    if (line.length < 2) return;
    const points = line.map(([lon, lat]) => this.projectGeo(lat, lon));
    let carried = 0;
    for (let i = 1; i < points.length && output.length < 100; i++) {
      const start = points[i - 1];
      const end = points[i];
      const segment = end.clone().sub(start);
      const length = segment.length();
      if (length < 1) continue;
      const direction = segment.clone().normalize();
      const normal = new THREE.Vector3(direction.z, 0, -direction.x);
      for (let distance = 55 - carried; distance < length; distance += 55) {
        const fraction = distance / length;
        const lon = THREE.MathUtils.lerp(line[i - 1][0], line[i][0], fraction);
        const lat = THREE.MathUtils.lerp(line[i - 1][1], line[i][1], fraction);
        const point = start.clone().add(direction.clone().multiplyScalar(distance)).add(normal.clone().multiplyScalar(4.5));
        const fitted = this.corridor?.sample(point.x, point.z);
        if (fitted && fitted.distance < (this.corridor?.survey?.data.models?.lamp ? 125 : 13)) continue;
        point.y = fitted?.height ?? await this.surfaceHeight(lat, lon);
        output.push(point);
      }
      carried = (carried + length) % 55;
    }
  }

  private buildingColor(value: number | string | boolean | undefined): THREE.Color {
    if (typeof value === 'string') {
      if (value.toLowerCase() === 'transparent') return new THREE.Color(0xc6c1b7);
      const aliases: Record<string, string> = {
        anthrazit: '#383e42',
        light_blue: '#add8e6',
        light_grey: '#d3d3d3',
        dark_grey: '#555b5e'
      };
      const normalized = aliases[value.toLowerCase()] ?? value;
      if (/^#[0-9a-f]{3,8}$/i.test(normalized) || /^(rgb|hsl)a?\(/i.test(normalized) || CSS.supports('color', normalized)) {
        return new THREE.Color().setStyle(normalized);
      }
    }
    return new THREE.Color(0xc6c1b7);
  }

  private buildingIsExcluded(lat: number, lon: number): boolean {
    const lonScale = Math.cos((lat * Math.PI) / 180) * 111_320;
    return this.buildingExclusions.some((zone) => zone.footprint ? pointInsideFootprint(lat, lon, zone.footprint) : Math.hypot(
      (lat - zone.lat) * 111_320,
      (lon - zone.lon) * lonScale
    ) <= zone.radiusM);
  }

  private disposeObject(object: THREE.Object3D): void {
    object.traverse((child) => {
      if (!(child instanceof THREE.Mesh || child instanceof THREE.Line || child instanceof THREE.Points)) return;
      child.geometry.dispose();
      if (child instanceof THREE.InstancedMesh) child.dispose();
      const materials = Array.isArray(child.material) ? child.material : [child.material];
      for (const material of materials) {
        if (material instanceof THREE.MeshStandardMaterial) this.glowingMaterials.delete(material);
        material.dispose();
      }
    });
  }
}

/** Whether a GeoJSON ring (longitude first) lies completely inside a footprint. */
export function ringInsideFootprint(ring: readonly number[][], footprint: readonly (readonly [number, number])[]): boolean {
  return ring.length > 0 && ring.every(([lon, lat]) => pointInsideFootprint(lat, lon, footprint));
}

export function pointInsideFootprint(lat: number, lon: number, footprint: readonly (readonly [number, number])[]): boolean {
  let inside = false;
  for (let i = 0, j = footprint.length - 1; i < footprint.length; j = i++) {
    const [aLat, aLon] = footprint[i], [bLat, bLon] = footprint[j];
    if ((aLat > lat) !== (bLat > lat) && lon < (bLon - aLon) * (lat - aLat) / (bLat - aLat) + aLon) inside = !inside;
  }
  return inside;
}

function geoToTile(point: GeoPoint, zoom: number): { x: number; y: number } {
  const { x, y } = geoToTileFloat(point, zoom);
  return { x: Math.floor(x), y: Math.floor(y) };
}

function geoToTileFloat(point: GeoPoint, zoom: number): { x: number; y: number } {
  const latRad = (point.lat * Math.PI) / 180;
  const n = 2 ** zoom;
  return {
    x: ((point.lon + 180) / 360) * n,
    y: ((1 - Math.log(Math.tan(latRad) + 1 / Math.cos(latRad)) / Math.PI) / 2) * n
  };
}

function tileLon(x: number): number {
  return x / 2 ** VECTOR_TILE_ZOOM * 360 - 180;
}

function tileLat(y: number): number {
  return Math.atan(Math.sinh(Math.PI * (1 - 2 * y / 2 ** VECTOR_TILE_ZOOM))) * 180 / Math.PI;
}

function numberProperty(value: number | string | boolean | undefined, fallback: number): number {
  const parsed = typeof value === 'number' ? value : Number(value);
  return Number.isFinite(parsed) ? parsed : fallback;
}

function seeded(value: number): number {
  const x = Math.sin(value * 12.9898) * 43758.5453;
  return x - Math.floor(x);
}

function pointInPolygon(x: number, z: number, polygon: THREE.Vector3[]): boolean {
  let inside = false;
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const a = polygon[i];
    const b = polygon[j];
    const intersects = a.z > z !== b.z > z && x < ((b.x - a.x) * (z - a.z)) / (b.z - a.z) + a.x;
    if (intersects) inside = !inside;
  }
  return inside;
}
