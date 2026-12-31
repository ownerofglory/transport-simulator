import type { DetailSection } from '../world/scenery/detailSection';
import * as THREE from 'three';
import type { AnnouncementProfile } from '../features/announcements/types';
import type { DemoRoute, RouteFeedManifest } from '../route';
import type { LandmarkZone } from '../landmarks';
import type { CityEvents, CityEventsContext } from '../world/events/types';
import type { TransportMode, TransportModeDefinition } from '../domain/transport';

// Lightweight city entry used by the public city catalog.
export type CityCatalogEntry = {
  id: string;
  name: string;
  title: string;
  description?: string;
  manifestFile: string;
  defaultTransportMode: TransportMode;
};

// Top-level city catalog loaded before city-specific route manifests.
export type CityCatalog = {
  generatedAt: string;
  cities: CityCatalogEntry[];
};

// Optional city hook for adding curated landmark silhouettes near a route.
export type CityLandmarkFactory = (
  route: Array<{ lat: number; lon: number }>,
  projectGeo: (lat: number, lon: number) => THREE.Vector3,
  surfaceHeight: (lat: number, lon: number) => Promise<number>
) => { group: THREE.Group; zones: LandmarkZone[]; skyline?: THREE.Group };

export type MappedSceneryModel = {
  key: string;
  lat: number;
  lon: number;
  footprint: readonly (readonly [number, number])[];
  yaw?: number;
  glowKey?: string;
  /** Own model file, loaded only with the map tiles around it. Otherwise the shared kit holds the model. */
  file?: string;
  /** Stays in view from open cuttings, where the other map scenery is hidden. */
  seenFromCuttings?: boolean;
};

/** Street of designed houses, loaded with the map tiles that its bounds touch. */
export type StreetHouseArea = { file: string; south: number; west: number; north: number; east: number; attribution?: string };

// Full in-code city definition used by the app controller after catalog selection.
export type CityDefinition = CityCatalogEntry & {
  shortLabel: string;
  menuTitle: string;
  noticeNetworkName: string;
  freeRideNotice: string;
  transportModes: TransportModeDefinition[];

  // Optional correction for generated local route coordinates.
  mirrorRouteX?: boolean;

  // Optional city-wide vehicle registry id override; lower priority than route/mode overrides.
  vehicleDesignId?: string;

  // Opt-in to the live-traffic view. Present only for cities the backend covers
  // (currently VVS/Stuttgart). Absent → the Live entry point never renders and
  // no live-traffic code loads for that city (concept §1 scope gate).
  liveTraffic?: { network: 'vvs' };

  // Opt-in public-transport passenger itineraries. The browser always uses the
  // simulator backend; this only declares that its routing graph covers a city.
  passengerTransit?: { network: 'vvs' };

  // Optional spoken stop announcements per mode; modes without one stay silent.
  announcements?: Partial<Record<TransportMode, AnnouncementProfile>>;

  // Fallback data keeps the app usable when generated city files fail to load.
  routeManifestFallback: RouteFeedManifest;
  demoRoutesFallback: DemoRoute[];

  // Optional exact default route per mode; takes priority over defaultLineByMode.
  defaultRouteIdByMode?: Partial<Record<TransportMode, string>>;

  // Preferred initial line per mode when no exact route id is configured.
  defaultLineByMode: Partial<Record<TransportMode, string>>;

  // Optional procedural landmark layer and OSM-building exclusion zones.
  corridorAsset?: (route: DemoRoute) => { url: string; attribution: string };
  routeProfile?: (route: DemoRoute, curve: THREE.CatmullRomCurve3) => THREE.CatmullRomCurve3;
  prepareRoute?: (route: DemoRoute) => DemoRoute;
  detailSection?: (route: DemoRoute) => DetailSection | undefined;
  sceneryBuildingModels?: (route: DemoRoute, lat: number, lon: number, height?: number) => readonly string[] | undefined;
  mappedSceneryModels?: (route: DemoRoute) => readonly MappedSceneryModel[];
  streetHouseAreas?: (route: DemoRoute) => readonly StreetHouseArea[];
  landmarkFactory?: CityLandmarkFactory;

  // Optional festivals, match days and surprises along the route, chosen in the conditions panel.
  createEvents?: (context: CityEventsContext) => CityEvents;
};
