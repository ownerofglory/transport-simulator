import { charlottenplatzProfile } from '../world/stations/styles/vvs/charlottenplatzProfile';
import { prepareOldtimerStations } from '../world/stations/styles/vvs/oldtimerStations';
import { betweenStops } from '../world/scenery/detailSection';
import { createStuttgartLandmarks } from '../landmarks';
import { routePackages, type RouteFeedManifest } from '../route';
import type { TransportModeDefinition } from '../domain/transport';
import { STUTTGART_OLDTIMER_WIRE_HEIGHT_M } from '../domain/heritage';
import type { CityDefinition, MappedSceneryModel } from './types';
import { SSB_GT4_DESIGN_ID } from '../vehicles/VehicleDefinition';
import { stuttgartStadtbahnAnnouncements } from './stuttgartAnnouncements';

const stuttgartTransportModes: TransportModeDefinition[] = [
  {
    id: 'stadtbahn',
    label: 'Stadtbahn',
    available: true,
    vehicleFamily: 'SSB DT8 / Stadler Tango',
    vehicleKind: 'stadtbahn',
    guidewayKind: 'stadtbahn',
    interiorCameraProfile: 'rail',
    passengerOffsetM: 4.2,
    lineAccentColor: '#ffd800',
    stationStyleId: 'vvs-stadtbahn'
  },
  {
    id: 'bus',
    label: 'Bus',
    available: true,
    vehicleFamily: 'Mercedes-Benz city bus',
    vehicleKind: 'bus',
    guidewayKind: 'bus',
    interiorCameraProfile: 'bus',
    lineAccentColor: '#ffd800'
  },
  {
    id: 's-bahn',
    label: 'S-Bahn',
    available: true,
    vehicleFamily: 'DB class 430',
    vehicleKind: 's-bahn',
    guidewayKind: 's-bahn',
    stationStyleId: 'db-sbahn',
    interiorCameraProfile: 's-bahn',
    lineAccentColor: '#e0202b'
  },
  {
    id: 'zacke',
    label: 'Zacke',
    available: true,
    vehicleFamily: 'SSB S-ZT 4.2',
    vehicleKind: 'zacke',
    guidewayKind: 'zacke',
    interiorCameraProfile: 'rail',
    lineAccentColor: '#ffd800'
  },
  {
    id: 'seilbahn',
    label: 'Seilbahn',
    available: true,
    vehicleFamily: 'Historic Stuttgart funicular car',
    vehicleKind: 'seilbahn',
    guidewayKind: 'seilbahn',
    simulatedOpposingTraffic: false,
    // Anchored interior view (like tram/bus) so the seated camera follows the
    // steeply tilted, stepped funicular body instead of floating outside it.
    interiorCameraProfile: 'tram',
    lineAccentColor: '#ffd800'
  },
  {
    id: 'oldtimer',
    label: 'Oldtimer',
    available: true,
    vehicleFamily: 'SSB GT4',
    vehicleKind: 'stadtbahn',
    vehicleDesignId: SSB_GT4_DESIGN_ID,
    guidewayKind: 'stadtbahn',
    railGaugeM: 1,
    overheadContactHeightM: STUTTGART_OLDTIMER_WIRE_HEIGHT_M,
    stationStyleId: 'vvs-stadtbahn',
    interiorCameraProfile: 'tram',
    lineAccentColor: '#f6b906'
  }
];

const fallbackManifest: RouteFeedManifest = {
  generatedAt: new Date(0).toISOString(),
  sourceUrl: 'demo',
  license: 'internal',
  attribution: 'Demo route fallback. Real VVS GTFS route packages could not be loaded.',
  modes: [
    {
      mode: 'stadtbahn',
      file: '/data/demo-route.json',
      routeCount: routePackages.length,
      lines: [...new Set(routePackages.map((route) => route.line))]
    }
  ]
};

// OSM relation 3898761, © OpenStreetMap contributors (ODbL). The site slopes, so each block takes the ground height at its own point.
const milaneoBlocks: MappedSceneryModel[] = [
  { key: 'milaneoEast', lat: 48.7910933, lon: 9.1846182 },
  { key: 'milaneoCentre', lat: 48.7912730, lon: 9.1833910 },
  { key: 'milaneoWest', lat: 48.7912730, lon: 9.1821638 }
].map(block => ({
  ...block,
  file: '/data/scenery/milaneo.json.gz',
  seenFromCuttings: true,
  footprint: [[48.7906808,9.1815188],[48.7906236,9.1825834],[48.7905512,9.1848186],[48.7910510,9.1852593],
    [48.7916151,9.1843985],[48.7917376,9.1841137],[48.7919343,9.1829146],[48.7919863,9.1816375]]
}));

export const stuttgartCity: CityDefinition = {
  id: 'stuttgart',
  name: 'Stuttgart',
  title: 'Stuttgart Transit Simulator',
  shortLabel: 'Stuttgart',
  menuTitle: 'Stuttgart Transit Simulator',
  description: 'Free, non-commercial simulator for Stuttgart public transport.',
  manifestFile: '/data/route-manifest.json',
  defaultTransportMode: 'stadtbahn',
  noticeNetworkName: 'VVS / SSB',
  freeRideNotice: 'Free non-commercial simulator.',
  liveTraffic: { network: 'vvs' },
  passengerTransit: { network: 'vvs' },
  transportModes: stuttgartTransportModes,
  announcements: { stadtbahn: stuttgartStadtbahnAnnouncements },
  routeManifestFallback: fallbackManifest,
  demoRoutesFallback: routePackages,
  defaultLineByMode: {
    stadtbahn: 'U12',
    bus: '43',
    's-bahn': 'S1',
    zacke: '10',
    seilbahn: '20',
    oldtimer: '23'
  },
  corridorAsset: route => ({
    url: route.line === 'U7' ? '/data/scenery/u7.json.gz' : '/data/scenery/u15.json.gz',
    attribution: 'DGM1 / LoD2 bearbeitet. Datenquelle: LGL, www.lgl-bw.de, dl-de/by-2-0. Gleise und Straßen © OpenStreetMap contributors (ODbL).'
  }),
  routeProfile: charlottenplatzProfile,
  prepareRoute: prepareOldtimerStations,
  detailSection: route => {
    if (route.line === 'U15') return betweenStops(route, 'Olgaeck', 'Stelle');
    if (route.line === 'U7') {
      const section = betweenStops(route, 'Heumaden', 'Ruhbank (Fernsehturm)');
      return section && { ...section, streetRunning: false };
    }
  },
  // OSM relation 21173554, © OpenStreetMap contributors (ODbL).
  mappedSceneryModels: route => route.transportMode === 'stadtbahn' ? ([{
    // The simulator's platform needs a small offset from the mapped footprint.
    key: 'budapesterHotel', lat: 48.7907714, lon: 9.185493, seenFromCuttings: true,
    footprint: [[48.7905528,9.1850222],[48.7907786,9.1852358],[48.7909261,9.1853669],
      [48.7908737,9.1854468],[48.7906921,9.1857308],[48.7905445,9.1859638]]
  }, {
    key: 'lbbwTower', lat: 48.7854434, lon: 9.1805877,
    footprint: [[48.78528,9.18025],[48.78528,9.18093],[48.78561,9.18093],[48.78561,9.18025]]
  }, {
    // User-requested position; this differs from the Adina point in the OSM data.
    key: 'adinaHotel', lat: 48.7906423, lon: 9.1799692,
    footprint: [[48.79050,9.17950],[48.79050,9.18044],[48.79078,9.18044],[48.79078,9.17950]]
  }, {
    // OSM way 107760990, © OpenStreetMap contributors (ODbL).
    key: 'stuttgartLibrary', glowKey: 'stuttgartLibraryGlass', lat: 48.79016645, lon: 9.183106,
    yaw: -0.035,
    footprint: [[48.7903567,9.1834231],[48.7903755,9.1828172],
      [48.7899762,9.1827889],[48.7899574,9.1833948]]
  }, ...milaneoBlocks] satisfies MappedSceneryModel[]).filter(model => route.line === 'U12' || model.key !== 'budapesterHotel') : [],
  sceneryBuildingModels: (route, lat, lon, height = 0) => {
    if (route.transportMode !== 'stadtbahn' && route.transportMode !== 's-bahn'
      && route.transportMode !== 'zacke' && route.transportMode !== 'bus' && route.transportMode !== 'oldtimer') return;
    const distanceTo = (aLat: number, aLon: number, bLat: number, bLon: number) => {
      const x = (lon - aLon) * 73360, y = (lat - aLat) * 111320;
      const dx = (bLon - aLon) * 73360, dy = (bLat - aLat) * 111320;
      const t = Math.max(0, Math.min(1, (x * dx + y * dy) / (dx * dx + dy * dy)));
      return Math.hypot(x - t * dx, y - t * dy);
    };
    const historic = ['dobelNarrow', 'dobelBrick', 'dobelLimestone', 'dobelBroad'];
    if (['U5', 'U6', 'U7', 'U12', 'U15'].includes(route.line)) {
      const olgaeck = Math.hypot((lat - 48.77404) * 111320, (lon - 9.18610) * 73360);
      if (olgaeck < 85) return ['olgaeckRibbon', 'olgaeckGrid'];
      const bopser = Math.hypot((lat - 48.76795) * 111320, (lon - 9.18371) * 73360);
      if (bopser < 130 && lon < 9.18371) return ['u12Row'];
      if (distanceTo(48.76974, 9.18599, 48.76795, 9.18371) < 100) return historic;
      if (distanceTo(48.77404, 9.18610, 48.76974, 9.18599) < 100) {
        const variation = Math.abs(Math.sin(lat * 78123.1 + lon * 39191.7));
        return variation < 0.45 ? ['u12Row', 'u12Office'] : historic;
      }
    }
    const styles: Record<string, readonly string[]> = {
      'Sonnenberg': ['u12House'], 'Riedsee': ['u12House'], 'Vaihinger Straße': ['u12House'],
      'Möhringen Bf': ['u12Apartment', 'u12Row'], 'Bopser': ['u12Row'],
      'Degerloch Albstraße': ['u12Office'], 'Lapp Kabel': ['u12Office'], 'Löwentor': ['u12Office']
    };
    let distance = 220, models: readonly string[] | undefined;
    for (const station of route.line === 'U12' ? route.stations : []) {
      const candidates = styles[station.name];
      if (!candidates || station.lat == null || station.lon == null) continue;
      const metres = Math.hypot((lat - station.lat) * 111320, (lon - station.lon) * 111320 * Math.cos(lat * Math.PI / 180));
      if (metres < distance) { distance = metres; models = candidates; }
    }
    if (models) return models;
    if (height >= 20) return ['northSlab', 'northTower', 'northModern'];
    // Broad neighbourhood heuristics, not an assertion about individual buildings.
    const centre = Math.hypot((lat - 48.7775) * 111320, (lon - 9.1800) * 73360);
    if (centre < 2100 && height >= 11) return historic;
    return ['sillenbuch', 'heumaden', 'silberwald', 'u12House', 'terrace', 'rowHouse'];
  },
  landmarkFactory: createStuttgartLandmarks
};
