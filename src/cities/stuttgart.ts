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

// OSM way 1069653678 and the grass bank in front, © OpenStreetMap contributors (ODbL).
const schleyerhalle: MappedSceneryModel = {
  key: 'schleyerhalle', lat: 48.7938000, lon: 9.2275000, file: '/data/scenery/schleyerhalle.json.gz', seenFromCuttings: true,
  footprint: [[48.7946626,9.2251237],[48.7945904,9.2257205],[48.7945433,9.2257705],[48.7945674,9.2257946],[48.7945148,9.2262129],
    [48.7944589,9.2261419],[48.7944305,9.2261823],[48.7945752,9.2264418],[48.7946165,9.2264513],[48.7945652,9.2269037],
    [48.7945263,9.2268945],[48.7945560,9.2269351],[48.7944491,9.2271327],[48.7944727,9.2271643],[48.7944568,9.2271924],
    [48.7945258,9.2272764],[48.7945097,9.2274258],[48.7945259,9.2274435],[48.7944776,9.2279000],[48.7944282,9.2279849],
    [48.7942353,9.2277439],[48.7942093,9.2277917],[48.7941257,9.2276867],[48.7940118,9.2278961],[48.7939310,9.2278252],
    [48.7931852,9.2291935],[48.7926431,9.2285099],[48.7926670,9.2284657],[48.7926025,9.2283852],[48.7931023,9.2274614],
    [48.7931669,9.2275419],[48.7933832,9.2271421],[48.7933169,9.2270361],[48.7934558,9.2267638],[48.7934867,9.2268004],
    [48.7934925,9.2267444],[48.7938639,9.2260738],[48.7938458,9.2259899],[48.7939106,9.2259551],[48.7941535,9.2253883],
    [48.7942252,9.2254591],[48.7944534,9.2249150]]
};

// OSM way 307501138, © OpenStreetMap contributors (ODbL).
const kursaal: MappedSceneryModel = {
  key: 'kursaal', lat: 48.8084942, lon: 9.2234454, file: '/data/scenery/kursaal.json.gz', seenFromCuttings: true,
  footprint: [[48.8085721,9.2233378],[48.8085786,9.2232938],[48.8086123,9.2232520],[48.8086557,9.2232610],[48.8086767,9.2232928],
    [48.8087018,9.2232821],[48.8087081,9.2233161],[48.8089307,9.2232191],[48.8089711,9.2234322],[48.8089541,9.2234390],
    [48.8089639,9.2234908],[48.8088997,9.2235488],[48.8089034,9.2235695],[48.8087736,9.2236266],[48.8087618,9.2235636],
    [48.8086841,9.2235960],[48.8085990,9.2236335],[48.8086107,9.2236964],[48.8081780,9.2238829],[48.8081618,9.2237969],
    [48.8080631,9.2238392],[48.8080289,9.2236606],[48.8077989,9.2237602],[48.8077407,9.2234509],[48.8080066,9.2233349],
    [48.8079976,9.2232871],[48.8081762,9.2232104],[48.8082322,9.2235207],[48.8085564,9.2233812],[48.8085501,9.2233469]]
};

// OSM ways 9720623, 135904973 and 1392633972, © OpenStreetMap contributors (ODbL).
const liederhalle: MappedSceneryModel = {
  key: 'liederhalle', lat: 48.7792300, lon: 9.1695000, file: '/data/scenery/liederhalle.json.gz', seenFromCuttings: true,
  footprint: [[48.7791965,9.1687021],[48.7793933,9.1685593],[48.7794931,9.1688978],[48.7794017,9.1689699],[48.7795197,9.1689708],
    [48.7795215,9.1692146],[48.7795650,9.1693493],[48.7794993,9.1694182],[48.7795336,9.1695477],[48.7794772,9.1696441],
    [48.7793935,9.1698621],[48.7794264,9.1698966],[48.7795540,9.1696576],[48.7796414,9.1695756],[48.7796689,9.1696613],
    [48.7795931,9.1697214],[48.7795472,9.1698152],[48.7795934,9.1698696],[48.7796042,9.1701607],[48.7796208,9.1702044],
    [48.7795553,9.1702336],[48.7794950,9.1700230],[48.7794894,9.1699597],[48.7791997,9.1701980],[48.7792172,9.1702806],
    [48.7791237,9.1703240],[48.7790745,9.1700821],[48.7791340,9.1700320],[48.7790792,9.1698734],[48.7790233,9.1699079],
    [48.7790002,9.1698310],[48.7789841,9.1698458],[48.7788984,9.1695852],[48.7789171,9.1695723],[48.7788001,9.1692317],
    [48.7787116,9.1692141],[48.7786772,9.1688861],[48.7788647,9.1687251],[48.7789937,9.1689115],[48.7791232,9.1686427]]
};

// OSM ways 25342665 and 135904974, the congress centre beside the Liederhalle, © OpenStreetMap contributors (ODbL).
const hegelsaal: MappedSceneryModel = {
  key: 'hegelsaal', lat: 48.7799037, lon: 9.1688866, file: '/data/scenery/liederhalle.json.gz', seenFromCuttings: true,
  footprint: [[48.7800265,9.1683756],[48.7800472,9.1683922],[48.7800901,9.1683005],[48.7802412,9.1684078],[48.7802553,9.1686537],
    [48.7802778,9.1686959],[48.7802476,9.1687406],[48.7803072,9.1688371],[48.7800482,9.1691778],[48.7800212,9.1692659],
    [48.7800440,9.1692877],[48.7800332,9.1693209],[48.7800671,9.1693485],[48.7800031,9.1695269],[48.7799683,9.1695005],
    [48.7799607,9.1696161],[48.7797671,9.1695678],[48.7797714,9.1694577],[48.7797183,9.1694431],[48.7797038,9.1693310],
    [48.7795726,9.1688853],[48.7796243,9.1688493],[48.7796806,9.1686681],[48.7798411,9.1685477],[48.7798895,9.1684836],
    [48.7799663,9.1685701]]
};

// OSM way 109928073, © OpenStreetMap contributors (ODbL).
const lutherkirche: MappedSceneryModel = {
  key: 'lutherkirche', lat: 48.8042600, lon: 9.2239600, file: '/data/scenery/lutherkirche.json.gz', seenFromCuttings: true,
  footprint: [[48.8043498,9.2237118],[48.8043939,9.2237289],[48.8044476,9.2240852],[48.8040421,9.2242628],[48.8040076,9.2242345],
    [48.8039993,9.2240862],[48.8040559,9.2240601],[48.8040272,9.2239171],[48.8040542,9.2239006],[48.8040454,9.2238567]]
};

// OSM way 241569843, © OpenStreetMap contributors (ODbL).
const gaisburgerKirche: MappedSceneryModel = {
  key: 'gaisburgerKirche', lat: 48.7860300, lon: 9.2180000, file: '/data/scenery/gaisburger-kirche.json.gz', seenFromCuttings: true,
  footprint: [[48.7859783,9.2176706],[48.7861905,9.2179264],[48.7861850,9.2179386],[48.7862184,9.2179806],[48.7861704,9.2180710],
    [48.7861889,9.2180846],[48.7861537,9.2182104],[48.7860759,9.2183417],[48.7860415,9.2183250],[48.7860197,9.2182551],
    [48.7860376,9.2182295],[48.7858310,9.2179367],[48.7859392,9.2177096],[48.7859484,9.2177214]]
};

// OSM ways 25871783, 333633153 and 333667272, © OpenStreetMap contributors (ODbL).
const stGeorg: MappedSceneryModel = {
  key: 'stGeorg', lat: 48.7968800, lon: 9.1819200, file: '/data/scenery/st-georg.json.gz', seenFromCuttings: true,
  footprint: [[48.7967567,9.1816430],[48.7967854,9.1816026],[48.7968222,9.1815884],[48.7968430,9.1815984],[48.7968631,9.1816421],
    [48.7968602,9.1816968],[48.7970232,9.1817203],[48.7970235,9.1817051],[48.7970749,9.1817090],[48.7971175,9.1817154],
    [48.7971160,9.1817342],[48.7971475,9.1817384],[48.7971303,9.1820046],[48.7972291,9.1820162],[48.7972200,9.1821950],
    [48.7970073,9.1821632],[48.7970013,9.1820065],[48.7967468,9.1819755],[48.7967325,9.1822431],[48.7966098,9.1822280],
    [48.7966286,9.1818743],[48.7966638,9.1818787],[48.7966712,9.1817543],[48.7966371,9.1817498],[48.7966441,9.1816281]]
};

// OSM way 27122060, © OpenStreetMap contributors (ODbL).
const schwabenlandhalle: MappedSceneryModel = {
  key: 'schwabenlandhalle', lat: 48.8083600, lon: 9.2724000, file: '/data/scenery/schwabenlandhalle.json.gz', seenFromCuttings: true,
  footprint: [[48.8080778,9.2719037],[48.8081984,9.2717266],[48.8086607,9.2720173],[48.8086518,9.2721654],[48.8087170,9.2722084],
    [48.8087499,9.2726729],[48.8086856,9.2727413],[48.8087034,9.2729216],[48.8086660,9.2729840],[48.8086566,9.2729686],
    [48.8086009,9.2730779],[48.8085670,9.2730784],[48.8085204,9.2730145],[48.8084909,9.2730162],[48.8083998,9.2729055],
    [48.8081422,9.2728646],[48.8080670,9.2729683],[48.8080138,9.2729262],[48.8079795,9.2723780],[48.8080343,9.2723745],
    [48.8081191,9.2722859]]
};

// OSM way 159038667, © OpenStreetMap contributors (ODbL).
const matthaeuskirche: MappedSceneryModel = {
  key: 'matthaeuskirche', lat: 48.7620400, lon: 9.1607000, file: '/data/scenery/matthaeuskirche.json.gz', seenFromCuttings: true,
  footprint: [[48.7619679,9.1603268],[48.7619741,9.1603471],[48.7619928,9.1603396],[48.7620079,9.1603887],[48.7620424,9.1603642],
    [48.7620518,9.1603790],[48.7620606,9.1603736],[48.7621032,9.1605226],[48.7621306,9.1605041],[48.7621348,9.1605174],
    [48.7621428,9.1605118],[48.7621705,9.1605935],[48.7621804,9.1605940],[48.7622077,9.1606850],[48.7622020,9.1606960],
    [48.7622264,9.1607831],[48.7622157,9.1607905],[48.7622197,9.1608034],[48.7621895,9.1608265],[48.7622044,9.1608467],
    [48.7621893,9.1608832],[48.7622113,9.1608811],[48.7622134,9.1609288],[48.7621516,9.1610638],[48.7620959,9.1610710],
    [48.7620707,9.1610473],[48.7620365,9.1610530],[48.7620102,9.1610201],[48.7620092,9.1609878],[48.7619797,9.1609698],
    [48.7619680,9.1609780],[48.7619642,9.1609657],[48.7619528,9.1609737],[48.7618900,9.1607955],[48.7618953,9.1607848],
    [48.7618709,9.1607001],[48.7618807,9.1606932],[48.7618765,9.1606795],[48.7619028,9.1606610],[48.7618572,9.1605118],
    [48.7618678,9.1604982],[48.7618643,9.1604867],[48.7618978,9.1604633],[48.7618832,9.1604152],[48.7618997,9.1603978],
    [48.7618937,9.1603787]]
};

// OSM way 14614902, © OpenStreetMap contributors (ODbL).
const mineralbadCannstatt: MappedSceneryModel = {
  key: 'mineralbadCannstatt', lat: 48.8095600, lon: 9.2229300, file: '/data/scenery/mineralbad-cannstatt.json.gz', seenFromCuttings: true,
  footprint: [[48.8095065,9.2225348],[48.8095385,9.2225396],[48.8095567,9.2225783],[48.8096283,9.2226397],[48.8096637,9.2226475],
    [48.8096790,9.2226829],[48.8097503,9.2227441],[48.8097823,9.2227497],[48.8098012,9.2227883],[48.8098724,9.2228487],
    [48.8099025,9.2228519],[48.8099227,9.2228923],[48.8100841,9.2230307],[48.8100721,9.2230629],[48.8101127,9.2230979],
    [48.8101004,9.2231310],[48.8101619,9.2231812],[48.8100715,9.2234222],[48.8099638,9.2233282],[48.8099846,9.2232721],
    [48.8099301,9.2232254],[48.8099004,9.2233048],[48.8098688,9.2232853],[48.8098585,9.2233124],[48.8097635,9.2232966],
    [48.8097711,9.2232043],[48.8097417,9.2231793],[48.8097134,9.2232543],[48.8095864,9.2232360],[48.8095906,9.2231727],
    [48.8095271,9.2231643],[48.8095237,9.2232230],[48.8094368,9.2232093],[48.8094168,9.2231710],[48.8093882,9.2231600],
    [48.8093705,9.2231385],[48.8093577,9.2231016],[48.8093565,9.2230567],[48.8093170,9.2229803],[48.8091413,9.2230546],
    [48.8091530,9.2232891],[48.8090793,9.2233186],[48.8089667,9.2227025],[48.8090847,9.2226535],[48.8090592,9.2225007],
    [48.8091908,9.2226097],[48.8093720,9.2225333],[48.8094040,9.2224476]]
};

// OSM ways 13865445 and 1310716155, © OpenStreetMap contributors (ODbL).
const museumLoewentor: MappedSceneryModel = {
  key: 'museumLoewentor', lat: 48.8053700, lon: 9.1901700, file: '/data/scenery/museum-loewentor.json.gz', seenFromCuttings: true,
  footprint: [[48.8052536,9.1897421],[48.8052528,9.1897577],[48.8055569,9.1897187],[48.8058252,9.1900617],[48.8057266,9.1902387],
    [48.8055938,9.1902052],[48.8055914,9.1901611],[48.8055439,9.1901669],[48.8054572,9.1903233],[48.8054718,9.1905662],
    [48.8052433,9.1905929],[48.8052442,9.1906164],[48.8051870,9.1906213],[48.8050596,9.1904523],[48.8049959,9.1904131],
    [48.8050019,9.1901677],[48.8049071,9.1900464],[48.8050877,9.1897212]]
};

// OSM ways 25937614 and 356651311, © OpenStreetMap contributors (ODbL).
const fontanaHotel: MappedSceneryModel = {
  key: 'fontanaHotel', lat: 48.7263800, lon: 9.1113600, file: '/data/scenery/fontana-hotel.json.gz', seenFromCuttings: true,
  footprint: [[48.7265490,9.1110294],[48.7266711,9.1112269],[48.7265583,9.1113812],[48.7265843,9.1115054],[48.7265733,9.1115206],
    [48.7265920,9.1115493],[48.7265627,9.1115933],[48.7265905,9.1116359],[48.7265447,9.1117044],[48.7265290,9.1116804],
    [48.7265046,9.1117170],[48.7264894,9.1116936],[48.7264654,9.1117296],[48.7264493,9.1117050],[48.7263986,9.1117786],
    [48.7262767,9.1115753],[48.7263045,9.1115372],[48.7260808,9.1111717],[48.7260921,9.1111669],[48.7260942,9.1109558],
    [48.7265756,9.1109913]]
};

// OSM way 146717470, © OpenStreetMap contributors (ODbL).
const dreifaltigkeitRot: MappedSceneryModel = {
  key: 'dreifaltigkeitRot', lat: 48.8324619, lon: 9.1913600, file: '/data/scenery/dreifaltigkeit-rot.json.gz', seenFromCuttings: true,
  footprint: [[48.8325500,9.1908942],[48.8325681,9.1915083],[48.8324688,9.1915151],[48.8324777,9.1918147],[48.8322985,9.1918270],
    [48.8322972,9.1917840],[48.8322622,9.1917864],[48.8322549,9.1915425],[48.8322255,9.1915445],[48.8322207,9.1913821],
    [48.8323402,9.1913738],[48.8323279,9.1909570],[48.8323836,9.1909532],[48.8323822,9.1909056]]
};

// OSM way 30686798, © OpenStreetMap contributors (ODbL).
const zueblinHaus: MappedSceneryModel = {
  key: 'zueblinHaus', lat: 48.7277800, lon: 9.1326862, file: '/data/scenery/zueblin-haus.json.gz', seenFromCuttings: true,
  footprint: [[48.7274873,9.1325241],[48.7273525,9.1325053],[48.7273633,9.1322476],[48.7276756,9.1322813],[48.7276798,9.1321963],
    [48.7276058,9.1321878],[48.7276159,9.1319851],[48.7280016,9.1320292],[48.7279916,9.1322287],[48.7278533,9.1322128],
    [48.7278491,9.1322971],[48.7282384,9.1323417],[48.7282254,9.1326027],[48.7280795,9.1325860],[48.7280681,9.1328219],
    [48.7282136,9.1328379],[48.7282007,9.1331095],[48.7273273,9.1330101],[48.7273391,9.1327410],[48.7274759,9.1327567]]
};

// OSM way 184318933, © OpenStreetMap contributors (ODbL).
const julia: MappedSceneryModel = {
  key: 'julia', lat: 48.8304722, lon: 9.1840992, file: '/data/scenery/romeo-und-julia.json.gz', seenFromCuttings: true,
  footprint: [[48.8306054,9.1836429],[48.8306579,9.1835510],[48.8307092,9.1836646],[48.8307887,9.1836237],[48.8307842,9.1837131],
    [48.8308090,9.1837802],[48.8307564,9.1838672],[48.8307444,9.1841674],[48.8307653,9.1842686],[48.8307423,9.1843713],
    [48.8307230,9.1843657],[48.8307047,9.1844196],[48.8306504,9.1843352],[48.8305886,9.1844396],[48.8305614,9.1843111],
    [48.8304760,9.1843528],[48.8304765,9.1842358],[48.8303962,9.1842094],[48.8304367,9.1840897],[48.8304213,9.1840324],
    [48.8303965,9.1840284],[48.8303958,9.1839734],[48.8303451,9.1838806],[48.8304279,9.1838059],[48.8303961,9.1836935],
    [48.8304941,9.1837049],[48.8305176,9.1835754]]
};

// OSM way 389028446, © OpenStreetMap contributors (ODbL).
const romeo: MappedSceneryModel = {
  key: 'romeo', lat: 48.8307597, lon: 9.1852318, file: '/data/scenery/romeo-und-julia.json.gz', seenFromCuttings: true,
  footprint: [[48.8308714,9.1845051],[48.8310052,9.1845945],[48.8310487,9.1849067],[48.8310207,9.1850062],[48.8309742,9.1849736],
    [48.8309217,9.1851392],[48.8310280,9.1853063],[48.8309563,9.1854180],[48.8308344,9.1853512],[48.8308064,9.1853838],
    [48.8306617,9.1854717],[48.8305998,9.1852178],[48.8306657,9.1851217],[48.8306667,9.1850866],[48.8306782,9.1850829],
    [48.8306812,9.1850557],[48.8307272,9.1850482],[48.8307440,9.1850010],[48.8308123,9.1850006],[48.8307869,9.1846919],
    [48.8308758,9.1845364]]
};

// OSM way 408910664, © OpenStreetMap contributors (ODbL).
const strassenbahnmuseum: MappedSceneryModel = {
  key: 'strassenbahnmuseum', lat: 48.7993100, lon: 9.2184609, file: '/data/scenery/strassenbahnmuseum.json.gz', seenFromCuttings: true,
  footprint: [[48.7989256,9.2174281],[48.7990656,9.2174314],[48.7991135,9.2175355],[48.7997761,9.2183981],[48.7996916,9.2192315],
    [48.7991232,9.2193429],[48.7991281,9.2194039],[48.7990190,9.2194241],[48.7988609,9.2175157],[48.7989342,9.2175019]]
};

// OSM way 47449412, © OpenStreetMap contributors (ODbL).
const lutherkircheFellbach: MappedSceneryModel = {
  key: 'lutherkircheFellbach', lat: 48.8087400, lon: 9.2762800, file: '/data/scenery/lutherkirche-fellbach.json.gz', seenFromCuttings: true,
  footprint: [[48.8088191,9.2763717],[48.8088405,9.2763720],[48.8088385,9.2765339],[48.8088003,9.2765334],[48.8087957,9.2765760],
    [48.8087743,9.2765693],[48.8087806,9.2765958],[48.8087417,9.2766192],[48.8086822,9.2765959],[48.8086641,9.2765306],
    [48.8086653,9.2764307],[48.8086442,9.2764318],[48.8086494,9.2760478],[48.8086903,9.2760453],[48.8086898,9.2759556],
    [48.8087847,9.2759581],[48.8087847,9.2760474],[48.8088259,9.2760473]]
};

// OSM way 45817055, © OpenStreetMap contributors (ODbL).
const svVersicherung: MappedSceneryModel = {
  key: 'svVersicherung', lat: 48.8099998, lon: 9.1918828, file: '/data/scenery/sv-versicherung.json.gz', seenFromCuttings: true,
  footprint: [[48.8102223,9.1917406],[48.8103025,9.1920781],[48.8104740,9.1921367],[48.8105430,9.1924096],[48.8104492,9.1923891],
    [48.8104775,9.1925144],[48.8104149,9.1925176],[48.8104757,9.1928062],[48.8103452,9.1928660],[48.8103500,9.1929104],
    [48.8101908,9.1929876],[48.8100531,9.1923515],[48.8098199,9.1927476],[48.8097756,9.1925399],[48.8100063,9.1920664],
    [48.8099122,9.1916663],[48.8097797,9.1916346],[48.8096902,9.1918193],[48.8096139,9.1917782],[48.8094711,9.1911792],
    [48.8093146,9.1911271],[48.8092892,9.1910205],[48.8095808,9.1905345],[48.8095282,9.1903073],[48.8095795,9.1902386],
    [48.8099646,9.1903506],[48.8100096,9.1905437],[48.8098442,9.1908146],[48.8099564,9.1908506],[48.8100678,9.1906764],
    [48.8101562,9.1910713],[48.8101700,9.1911625],[48.8101635,9.1911886],[48.8102819,9.1917702]]
};

// OSM way 105249887, © OpenStreetMap contributors (ODbL).
const bergerKirche: MappedSceneryModel = {
  key: 'bergerKirche', lat: 48.7966200, lon: 9.2106900, file: '/data/scenery/berger-kirche.json.gz', seenFromCuttings: true,
  footprint: [[48.7965928,9.2110619],[48.7965248,9.2109975],[48.7964718,9.2108872],[48.7964422,9.2107510],[48.7964394,9.2106064],
    [48.7964645,9.2104777],[48.7965145,9.2103804],[48.7965815,9.2103324],[48.7966553,9.2103426],[48.7967233,9.2104085],
    [48.7967754,9.2105187],[48.7968050,9.2106549],[48.7968078,9.2107981],[48.7967827,9.2109281],[48.7967336,9.2110255],
    [48.7966665,9.2110721]]
};

// OSM way 9837954, © OpenStreetMap contributors (ODbL).
const stadtpalais: MappedSceneryModel = {
  key: 'stadtpalais', lat: 48.7760800, lon: 9.1841000, file: '/data/scenery/stadtpalais.json.gz', seenFromCuttings: true,
  footprint: [[48.7760367,9.1838553],[48.7760964,9.1837635],[48.7762699,9.1838878],[48.7762536,9.1840073],[48.7763409,9.1840682],
    [48.7762648,9.1843195],[48.7761792,9.1842598],[48.7761152,9.1844711],[48.7758383,9.1842779],[48.7759020,9.1840678],
    [48.7758176,9.1840090],[48.7758943,9.1837559]]
};

// OSM way 111828152, © OpenStreetMap contributors (ODbL).
const mineralbadLeuze: MappedSceneryModel = {
  key: 'mineralbadLeuze', lat: 48.7983805, lon: 9.2106000, file: '/data/scenery/mineralbad-leuze.json.gz', seenFromCuttings: true,
  footprint: [[48.7986523,9.2101645],[48.7986812,9.2102524],[48.7987761,9.2102684],[48.7987733,9.2103103],[48.7988591,9.2104811],
    [48.7990092,9.2103161],[48.7990328,9.2103691],[48.7990550,9.2103462],[48.7991085,9.2104604],[48.7989424,9.2106400],
    [48.7990868,9.2109325],[48.7989735,9.2110732],[48.7988261,9.2107809],[48.7987615,9.2108557],[48.7987377,9.2108541],
    [48.7987170,9.2108122],[48.7986486,9.2108937],[48.7986961,9.2109911],[48.7987083,9.2109745],[48.7988726,9.2112455],
    [48.7985974,9.2116462],[48.7985091,9.2115064],[48.7984986,9.2117298],[48.7983238,9.2118330],[48.7981626,9.2115739],
    [48.7981817,9.2113274],[48.7982896,9.2112082],[48.7983510,9.2112548],[48.7983862,9.2113083],[48.7984564,9.2113402],
    [48.7985160,9.2112534],[48.7985161,9.2112154],[48.7985552,9.2111238],[48.7985498,9.2110914],[48.7985653,9.2110668],
    [48.7985672,9.2110441],[48.7985579,9.2109400],[48.7985372,9.2108771],[48.7985064,9.2108246],[48.7984675,9.2107862],
    [48.7984234,9.2107645],[48.7983773,9.2107610],[48.7983321,9.2107760],[48.7982636,9.2108416],[48.7980702,9.2104300],
    [48.7983436,9.2101918],[48.7984283,9.2102126],[48.7984301,9.2101854],[48.7984823,9.2101974],[48.7985035,9.2101748],
    [48.7984772,9.2100415],[48.7984975,9.2099029],[48.7986143,9.2098868]]
};

// OSM way 139554091, © OpenStreetMap contributors (ODbL).
const floraFauna: MappedSceneryModel = {
  key: 'floraFauna', lat: 48.7968500, lon: 9.2051100, file: '/data/scenery/flora-fauna.json.gz', seenFromCuttings: true,
  footprint: [[48.7967506,9.2049687],[48.7967382,9.2049027],[48.7967506,9.2048366],[48.7967836,9.2047897],[48.7968275,9.2047726],
    [48.7968716,9.2047898],[48.7969045,9.2048381],[48.7969169,9.2049027],[48.7969045,9.2049688],[48.7968851,9.2049965],
    [48.7969637,9.2051503],[48.7969491,9.2053288],[48.7968666,9.2054254],[48.7967084,9.2051478],[48.7967194,9.2051067],
    [48.7967814,9.2050139]]
};

// OSM way 165936226, © OpenStreetMap contributors (ODbL).
const steigkirche: MappedSceneryModel = {
  key: 'steigkirche', lat: 48.8137000, lon: 9.2042800, file: '/data/scenery/steigkirche.json.gz', seenFromCuttings: true,
  footprint: [[48.8138326,9.2042792],[48.8138469,9.2042591],[48.8139072,9.2043579],[48.8138420,9.2044495],[48.8138941,9.2045359],
    [48.8138411,9.2046099],[48.8137591,9.2046144],[48.8136661,9.2044616],[48.8136333,9.2045077],[48.8135888,9.2044347],
    [48.8135772,9.2044507],[48.8135014,9.2043241],[48.8135318,9.2042819],[48.8135085,9.2042435],[48.8136438,9.2040534],
    [48.8137408,9.2042125],[48.8137683,9.2041738]]
};

// OSM ways 100682671 and 1446033094, © OpenStreetMap contributors (ODbL).
const mineralbadBerg: MappedSceneryModel = {
  key: 'mineralbadBerg', lat: 48.7960995, lon: 9.2061900, file: '/data/scenery/mineralbad-berg.json.gz', seenFromCuttings: true,
  footprint: [[48.7960997,9.2055701],[48.7961183,9.2055523],[48.7960742,9.2054245],[48.7962021,9.2053256],[48.7962404,9.2054385],
    [48.7962679,9.2054202],[48.7964701,9.2060124],[48.7964422,9.2060312],[48.7965424,9.2063256],[48.7958945,9.2070174],
    [48.7957730,9.2067750],[48.7959825,9.2065487],[48.7959198,9.2064172],[48.7957685,9.2060275],[48.7957989,9.2059201],
    [48.7959334,9.2057800],[48.7958888,9.2057748],[48.7958356,9.2056595],[48.7960391,9.2054462]]
};

// Around OSM ways 5646686, 5646691, 8038824, 47205583 and 157028807, © OpenStreetMap contributors (ODbL).
const airportTerminals: MappedSceneryModel = {
  key: 'airportTerminals', lat: 48.6896816, lon: 9.1934567, file: '/data/scenery/flughafen-terminals.json.gz', seenFromCuttings: true,
  footprint: [[48.6891315,9.1912741],[48.6886045,9.1915015],[48.6895028,9.1962785],[48.6900298,9.1960510],[48.6901136,9.1962979],
    [48.6904040,9.1978422],[48.6906718,9.1977267],[48.6907742,9.1977249],[48.6913444,9.1974789],[48.6911155,9.1962617],
    [48.6905712,9.1964966],[48.6904408,9.1958029],[48.6910628,9.1955345],[48.6904131,9.1920794],[48.6900546,9.1922341],
    [48.6898946,9.1913834],[48.6895447,9.1915344],[48.6894685,9.1911287]]
};

// Outline around OSM way 1011337846, © OpenStreetMap contributors (ODbL). Its rails are set in bridge-decks.json.
const a8Arch: MappedSceneryModel = {
  key: 'a8Arch', lat: 48.7052725, lon: 9.1704373, file: '/data/scenery/stadtbahnbruecke-a8.json.gz',
  footprint: [[48.7048098,9.1698417],[48.7049576,9.1700128],[48.7051426,9.1702010],[48.7053044,9.1703615],
    [48.7054803,9.1705282],[48.7056578,9.1706797],[48.7058277,9.1708107],[48.7057741,9.1709710],
    [48.7056026,9.1708387],[48.7054202,9.1706831],[48.7052406,9.1705129],[48.7050768,9.1703505],
    [48.7048890,9.1701593],[48.7047370,9.1699836]]
};

// OSM way 13865439, © OpenStreetMap contributors (ODbL).
const schlossRosenstein: MappedSceneryModel = {
  key: 'schlossRosenstein', lat: 48.8005296, lon: 9.2060093, file: '/data/scenery/schloss-rosenstein.json.gz', seenFromCuttings: true,
  footprint: [[48.8009921,9.2058717],[48.8004335,9.2066964],[48.8000666,9.2061242],[48.8006258,9.2053003]]
};

// Outlines around OSM ways 13906960, 51164875, 137242511, 51165280, 25309635, 25309263 and 52064861,
// © OpenStreetMap contributors (ODbL).
const wilhelma: MappedSceneryModel[] = [{
  key: 'wilhelmaTheatre', lat: 48.8053536, lon: 9.2093917, file: '/data/scenery/wilhelma.json.gz', seenFromCuttings: true,
  footprint: [[48.8051455,9.2094542],[48.805153,9.2094498],[48.8051661,9.2094683],[48.8052447,9.2093393],
    [48.8052123,9.2092942],[48.8052543,9.2092267],[48.8052348,9.2091988],[48.8052686,9.2091445],
    [48.805288,9.2091723],[48.8053343,9.2090968],[48.805366,9.2091422],[48.8053749,9.2091286],
    [48.805509,9.2093185],[48.8055009,9.2093322],[48.8055297,9.2093733],[48.8054843,9.2094474],
    [48.8055029,9.209474],[48.8054694,9.2095278],[48.8054509,9.209503],[48.8054089,9.2095718],
    [48.8053792,9.2095308],[48.8052995,9.2096604],[48.8053122,9.2096788],[48.8053117,9.2096892],
    [48.8052644,9.2097135],[48.8051381,9.2095327]]
}, {
  key: 'wilhelmaEntrance', lat: 48.8041525, lon: 9.208036, file: '/data/scenery/wilhelma.json.gz', seenFromCuttings: true,
  footprint: [[48.8041525,9.2081614],[48.8040941,9.2081247],[48.8040699,9.208036],[48.8040941,9.2079472],
    [48.8041525,9.2079105],[48.804211,9.2079472],[48.8042352,9.208036],[48.804211,9.2081247]]
}, {
  key: 'wilhelmaWall', lat: 48.8044449, lon: 9.2084097, file: '/data/scenery/wilhelma.json.gz', seenFromCuttings: true,
  footprint: [[48.8048726,9.2090356],[48.8042208,9.2081188],[48.8042354,9.2080947],[48.8048873,9.2090117]]
}, {
  key: 'wilhelmaGreenhouses', lat: 48.8049044, lon: 9.2068276, file: '/data/scenery/wilhelma.json.gz', seenFromCuttings: true,
  footprint: [[48.804629,9.2057008],[48.8049591,9.206173],[48.8052602,9.2057368],[48.8053936,9.2059303],
    [48.8055236,9.2057184],[48.8055891,9.2058119],[48.8053583,9.2061887],[48.8053585,9.2062592],
    [48.8053394,9.2063136],[48.8052614,9.2063469],[48.8050535,9.2066864],[48.8050977,9.2067488],
    [48.8048665,9.2071265],[48.8048213,9.2070628],[48.8046189,9.2073932],[48.8046192,9.2074662],
    [48.8046,9.2075207],[48.8045708,9.2075472],[48.8045203,9.2075541],[48.8043059,9.207904],
    [48.8042474,9.2078205],[48.8042058,9.2078846],[48.8040464,9.2076534],[48.804565,9.2068219],
    [48.8043551,9.2065326],[48.8044894,9.2063212],[48.804357,9.2061386]]
}, {
  key: 'moorishCountryHouse', lat: 48.8065932, lon: 9.2050818, file: '/data/scenery/wilhelma.json.gz', seenFromCuttings: true,
  footprint: [[48.8066054,9.2054152],[48.8064725,9.2053321],[48.8065248,9.2051393],[48.806463,9.2051017],
    [48.8064702,9.2050744],[48.8063286,9.2049877],[48.8063179,9.2050273],[48.8061988,9.2049543],
    [48.8062468,9.2047708],[48.8063676,9.2048451],[48.8063631,9.204863],[48.8063961,9.2048839],
    [48.8064077,9.2048405],[48.8064792,9.2048832],[48.8064675,9.204927],[48.8064994,9.2049468],
    [48.8065416,9.2047886],[48.8067882,9.2049378],[48.8067487,9.2050851],[48.806784,9.2051064],
    [48.8067939,9.2050682],[48.8068854,9.2051234],[48.8068746,9.2051617],[48.8069108,9.2051841],
    [48.8069171,9.2051609],[48.8070334,9.2052325],[48.8069836,9.2054229],[48.8068681,9.2053512],
    [48.8068761,9.2053212],[48.8067087,9.2052196],[48.8067016,9.2052469],[48.8066582,9.2052205]]
}, {
  key: 'damasceneHall', lat: 48.8058297, lon: 9.2080278, file: '/data/scenery/wilhelma.json.gz', seenFromCuttings: true,
  footprint: [[48.8057761,9.2079631],[48.8058704,9.2080118],[48.8058693,9.2080182],[48.8058956,9.2080354],
    [48.8058749,9.2081157],[48.8058524,9.2081533],[48.8058065,9.2081533],[48.8057975,9.208136],
    [48.8057709,9.2081204],[48.8057769,9.2080963],[48.8057526,9.2080495]]
}, {
  key: 'wilhelmaBelvedere', lat: 48.8068573, lon: 9.2041776, file: '/data/scenery/wilhelma.json.gz', seenFromCuttings: true,
  footprint: [[48.8068573,9.2042621],[48.8068295,9.2042508],[48.8068091,9.2042199],[48.8068017,9.2041776],
    [48.8068091,9.2041353],[48.8068295,9.2041044],[48.8068573,9.204093],[48.8068852,9.2041044],
    [48.8069056,9.2041353],[48.806913,9.2041776],[48.8069056,9.2042199],[48.8068852,9.2042508]]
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
  }, ...milaneoBlocks, ...siCentrum, mhpArena, mercedesMuseum, gaisburgGasometer, muensterPowerStation, ...porscheMuseum, schlossRosenstein, ...wilhelma,
    schleyerhalle, kursaal, airportTerminals, liederhalle, hegelsaal, lutherkirche, gaisburgerKirche,
    stGeorg, schwabenlandhalle, matthaeuskirche, mineralbadCannstatt, museumLoewentor, fontanaHotel,
    dreifaltigkeitRot, zueblinHaus, julia, romeo,
    strassenbahnmuseum, lutherkircheFellbach, svVersicherung,
    bergerKirche, stadtpalais, mineralbadLeuze,
    floraFauna, steigkirche, mineralbadBerg, a8Arch] satisfies MappedSceneryModel[])
    .filter(model => (route.line === 'U12' || model.key !== 'budapesterHotel') && (route.line === 'U6' || model.key !== 'a8Arch')) : [],
  // Hohenheimer Straße and Neckarstraße; outlines © OpenStreetMap contributors (ODbL).
  streetHouseAreas: route => route.transportMode === 'stadtbahn' || route.transportMode === 's-bahn' ? [
    { file: '/data/scenery/olgaeck-bopser.json.gz', south: 48.7677, west: 9.183, north: 48.7745, east: 9.1886 },
    { file: '/data/scenery/stoeckach-mineralbaeder.json.gz', south: 48.7884, west: 9.194, north: 48.7952, east: 9.2057 }
  ] : [],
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
