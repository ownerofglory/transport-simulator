import { StuttgartEvents } from '../world/events/StuttgartEvents';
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
    stopKit: { modelUrl: '/data/stations/bus-stop-kit.glb.gz', stopsUrl: '/data/bus-stops.json' },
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

// OSM ways 28778794, 308537708 and neighbours, © OpenStreetMap contributors (ODbL). The site falls by 9 m, so each part has its own ground height.
const siCentrum: MappedSceneryModel[] = [
  { key: 'siSlab', lat: 48.7225622, lon: 9.1613651 },
  { key: 'siCasino', lat: 48.722661, lon: 9.1603574 },
  { key: 'siTheatre', lat: 48.7224634, lon: 9.1631217 },
  { key: 'siPalladium', lat: 48.7238288, lon: 9.1629038 },
  { key: 'siCinema', lat: 48.7237749, lon: 9.1632579 },
  { key: 'siSuites', lat: 48.7243319, lon: 9.1621277 },
  { key: 'siColonnade', lat: 48.7240534, lon: 9.163217 }
].map(part => ({
  ...part,
  file: '/data/scenery/si-centrum.json.gz',
  seenFromCuttings: true,
  footprint: [[48.7223286,9.1600715],[48.7222747,9.1605617],[48.7220412,9.1611336],[48.7222208,9.1613106],[48.722113,9.1618281],
    [48.7217986,9.1622774],[48.7216459,9.1622911],[48.7214213,9.1628494],[48.7217897,9.1631626],
    [48.7218615,9.1630672],[48.7221759,9.1633804],[48.7223915,9.1634757],[48.722661,9.1634349],[48.7235414,9.1636255],
    [48.723739,9.1637209],[48.7240264,9.1636936],[48.7251943,9.1643336],[48.725302,9.1641294],[48.7242061,9.1633804],
    [48.724278,9.1631626],[48.7242151,9.1630536],[48.7244217,9.1625089],[48.7247361,9.1624817],[48.7247092,9.162223],
    [48.7241253,9.1616783],[48.7233347,9.1611745],[48.7229125,9.1606298],[48.7229754,9.1604528],
    [48.7227329,9.1604119],[48.722643,9.1600579]]
}));

// OSM relation 9207449, © OpenStreetMap contributors (ODbL).
const mhpArena: MappedSceneryModel = {
  key: 'mhpArena', lat: 48.7923, lon: 9.232, file: '/data/scenery/mhparena.json.gz', seenFromCuttings: true,
  footprint: [[48.7933905,9.2310846],[48.7934691,9.2316506],[48.7934025,9.2322195],[48.7932267,9.2327307],[48.7929954,9.23319],
    [48.7927206,9.2335916],[48.792394,9.2338978],[48.7920137,9.2340074],[48.7916473,9.2338908],[48.7913281,9.2335664],
    [48.7911106,9.2330818],[48.7910329,9.2325172],[48.7911023,9.2319414],[48.791279,9.2314329],[48.7915076,9.2309793],
    [48.7917824,9.230579],[48.792109,9.2302658],[48.792481,9.2301633],[48.7928594,9.2302855],[48.7931795,9.2306099]]
};

// OSM relation 14292942, © OpenStreetMap contributors (ODbL).
const mercedesMuseum: MappedSceneryModel = {
  key: 'mercedesMuseum', lat: 48.7881, lon: 9.234, file: '/data/scenery/mercedes-museum.json.gz', seenFromCuttings: true,
  footprint: [[48.7878435,9.2340051],[48.7879793,9.2344543],[48.7880724,9.234575],[48.7881908,9.2345765],
    [48.7883848,9.2343217],[48.7885837,9.2338947],[48.7886002,9.2337386],[48.7885469,9.2335855],
    [48.7883664,9.2334721],[48.7879715,9.2333984],[48.7878483,9.2334706],[48.787794,9.2336193],
    [48.7878415,9.2339963]]
};

// OSM way 13866573, © OpenStreetMap contributors (ODbL).
const gaisburgGasometer: MappedSceneryModel = {
  key: 'gaisburgGasometer', lat: 48.788286, lon: 9.2196875, file: '/data/scenery/gaisburg-gasometer.json.gz', seenFromCuttings: true,
  footprint: [[48.788286,9.2201852],[48.7884115,9.2201473],[48.7885178,9.2200394],[48.7885889,9.2198779],
    [48.7886139,9.2196875],[48.7885889,9.2194971],[48.7885178,9.2193356],[48.7884115,9.2192277],
    [48.788286,9.2191898],[48.7881605,9.2192277],[48.7880542,9.2193356],[48.7879831,9.2194971],
    [48.7879581,9.2196875],[48.7879831,9.2198779],[48.7880542,9.2200394],[48.7881605,9.2201473]]
};

// Site around OSM way 144441076 and its neighbours, © OpenStreetMap contributors (ODbL).
const muensterPowerStation: MappedSceneryModel = {
  key: 'muensterPowerStation', lat: 48.8148475, lon: 9.2198185, file: '/data/scenery/muenster-power-station.json.gz', seenFromCuttings: true,
  footprint: [[48.8132718,9.2182813],[48.8134655,9.2180161],[48.8136236,9.2182953],[48.8136645,9.2185294],
    [48.8138013,9.2186345],[48.8142859,9.218229],[48.8144291,9.2182835],[48.8145708,9.2182105],[48.8147358,9.2186494],
    [48.8148708,9.2187488],[48.8151529,9.2185337],[48.8152327,9.2183152],[48.8153742,9.2182085],
    [48.8156324,9.2188512],[48.8152537,9.2191186],[48.8151832,9.219345],[48.8152518,9.2195772],[48.8154137,9.219698],
    [48.8154695,9.2199715],[48.8156554,9.2202478],[48.8158805,9.2203852],[48.8165464,9.2200222],
    [48.8167137,9.2204388],[48.8161049,9.2209974],[48.8159901,9.2212118],[48.8157885,9.2212407],
    [48.8156985,9.2215139],[48.8153503,9.2218201],[48.8149376,9.2207606],[48.814796,9.2206754],[48.814591,9.2207825],
    [48.8144805,9.2205073],[48.8144801,9.2202145],[48.8142155,9.2198169],[48.8140605,9.2197797],
    [48.8138609,9.2199983],[48.8136753,9.2197907],[48.8134481,9.219712],[48.81325,9.2192671],[48.8130584,9.2191952],
    [48.8128001,9.2186228],[48.813025,9.2183513]]
};

// OSM way 30698972 and the sculpture on Porscheplatz, © OpenStreetMap contributors (ODbL).
const porscheMuseum: MappedSceneryModel[] = [{
  key: 'porscheMuseum', lat: 48.8343, lon: 9.1523, file: '/data/scenery/porsche-museum.json.gz', seenFromCuttings: true,
  footprint: [[48.8340341,9.1515931],[48.8345623,9.1519711],[48.8345955,9.1525347],[48.8339667,9.1537589],
    [48.8339011,9.1532976],[48.8340116,9.1526425],[48.8340314,9.1517268]]
}, {
  key: 'porscheSculpture', lat: 48.8348839, lon: 9.1521635, file: '/data/scenery/porsche-museum.json.gz', seenFromCuttings: true,
  footprint: [[48.8348839,9.1523136],[48.8349827,9.1521635],[48.8348839,9.1520134],[48.8347851,9.1521635]]
}];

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
  mappedSceneryModels: route => route.transportMode === 'stadtbahn' || route.transportMode === 's-bahn' ? ([{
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
  }, ...milaneoBlocks, ...siCentrum, mhpArena, mercedesMuseum, gaisburgGasometer, muensterPowerStation, ...porscheMuseum] satisfies MappedSceneryModel[]).filter(model => route.line === 'U12' || model.key !== 'budapesterHotel') : [],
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
  landmarkFactory: createStuttgartLandmarks,
  createEvents: context => new StuttgartEvents(context)
};
