import { readFileSync, writeFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';

const root = new URL('../', import.meta.url);
const feed = mode => JSON.parse(readFileSync(new URL(`public/data/routes-${mode}.json`, root), 'utf8'));
const stadtbahn = feed('stadtbahn');
const bus = feed('bus');
const sBahn = feed('s-bahn');
const collator = new Intl.Collator('de', { numeric: true });
const sorted = values => [...new Set(values)].sort(collator.compare);
const slug = text => text.toLowerCase().replaceAll('ä', 'ae').replaceAll('ö', 'oe').replaceAll('ü', 'ue')
  .replaceAll('ß', 'ss').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

function numberText(value) {
  const units = ['null', 'eins', 'zwei', 'drei', 'vier', 'fünf', 'sechs', 'sieben', 'acht', 'neun',
    'zehn', 'elf', 'zwölf', 'dreizehn', 'vierzehn', 'fünfzehn', 'sechzehn', 'siebzehn', 'achtzehn', 'neunzehn'];
  if (value < 20) return units[value];
  if (value < 100) {
    const tens = ['', '', 'zwanzig', 'dreißig', 'vierzig', 'fünfzig', 'sechzig', 'siebzig', 'achtzig', 'neunzig'];
    const rest = value % 10;
    return (rest ? `${rest === 1 ? 'ein' : units[rest]}und` : '') + tens[Math.floor(value / 10)];
  }
  if (value < 1000) {
    return (value < 200 ? 'ein' : units[Math.floor(value / 100)]) + 'hundert' + (value % 100 ? numberText(value % 100) : '');
  }
  return String(value).split('').map(digit => units[Number(digit)]).join(' ');
}

function spokenLine(line) {
  return line.replace(/\d+/g, value => numberText(Number(value))).replace(/\./g, ' Punkt ')
    .replace(/([A-Z]+)([a-zäöüß])/g, '$1 $2').replace(/([a-zäöüß])([A-Z]+)/g, '$1 $2').trim();
}

const stationOverrides = {
  'Hauptbf (A.-Klett-Pl.)': { id: 'hauptbahnhof', spokenDe: 'Hauptbahnhof, Arnulf-Klett-Platz', spokenEn: 'Main station' },
  'Flughafen/Messe': { id: 'flughafen-messe', spokenDe: 'Flughafen, Messe', spokenEn: 'Airport, Fair' },
  'Mühlhausen (Stgt.)': { spokenDe: 'Mühlhausen' },
  'Leinf. Unteraichen': { spokenDe: 'Leinfelden Unteraichen' },
  'Echterdingen Stadionstr.': { spokenDe: 'Echterdingen Stadionstraße' }
};

const clips = [];
function clip(id, category, language, text, extra = {}) {
  const item = { id, category, language, text, status: 'script', ...extra };
  clips.push(item);
  return id;
}
const stations = sorted(stadtbahn.routes.flatMap(route => route.stations.map(stop => stop.name))).map(name => {
  const override = stationOverrides[name] ?? {};
  const id = override.id ?? slug(name);
  const spoken = override.spokenDe ?? name.replace(/\bBf\b/g, 'Bahnhof').replace(/[()/]/g, ' ').replace(/\s+/g, ' ').trim();
  const result = {
    id,
    sourceNames: [name],
    displayName: override.spokenDe ?? name,
    servedBy: sorted(stadtbahn.routes.filter(route => route.stations.some(stop => stop.name === name)).map(route => route.line)),
    nameClip: clip(`station.${id}.de`, 'station', 'de', spoken, { review: 'pronunciation' })
  };
  if (override.spokenEn) result.englishNameClip = clip(`station.${id}.en`, 'station', 'en', override.spokenEn);
  return result;
});

const lineGroups = {};
for (const [mode, routes] of [['stadtbahn', stadtbahn.routes], ['bus', bus.routes], ['s-bahn', sBahn.routes],
  ['zacke', feed('zacke').routes], ['seilbahn', feed('seilbahn').routes]]) {
  lineGroups[mode] = sorted(routes.map(route => route.line)).map(line => ({
    line,
    clip: clip(`line.${mode}.${slug(line)}.de`, 'line', 'de', spokenLine(line),
      { review: /^\d{1,3}$|^U\d+$|^S\d+$/.test(line) ? 'delivery' : 'pronunciation' })
  }));
}

for (const [id, text] of Object.entries({
  's-bahn': 'S-Bahn', regional: 'Regional-', bahn: 'Bahn', 'regionalbahn': 'Regionalbahn',
  'regional-und-s-bahn': 'Regional- und S-Bahn', zahnradbahn: 'Zahnradbahn', seilbahn: 'Seilbahn',
  fernzuege: 'Fernzüge', stadtbahn: 'Stadtbahn', bus: 'Bus', flughafen: 'Flughafen', messe: 'Messe'
})) clip(`term.${id}.de`, 'term', 'de', text);
for (const [id, text] of Object.entries({
  'transfer-singular-prefix': 'Zur Linie', 'transfer-plural-prefix': 'Zu den Linien',
  'transfer-suffix': 'bitte umsteigen.', and: 'und',
  'exit-left': 'Bitte links aussteigen.', 'exit-both': 'Ausstieg auf beiden Seiten möglich.',
  terminal: 'Endhaltestelle.', 'terminal-alight': 'Bitte alle aussteigen.',
  'main-station-interchange': 'Zu den Fernzügen, zur Regional- und S-Bahn, bitte umsteigen.',
  'airport-transfer-u6': 'Zum Flughafen Messe bitte hier zur Linie U6 umsteigen.'
})) clip(`phrase.${id}.de`, 'phrase', 'de', text);
for (const [id, text] of Object.entries({
  'transfer-singular-prefix': 'For line', 'transfer-plural-prefix': 'For lines',
  'transfer-suffix': 'please change here.', and: 'and', 'exit-left': 'Exit left.',
  'exit-both': 'Exit on both sides.', 'airport-transfer-u6': 'To the airport and the fair, please change here to line U6.'
})) clip(`phrase.${id}.en`, 'phrase', 'en', text);
// English line readings have independent clips, even when the displayed route label is the same.
for (const line of lineGroups.stadtbahn) clip(`${line.clip.slice(0, -3)}.en`, 'line', 'en', line.line);

const ids = clips.map(item => item.id);
if (new Set(ids).size !== ids.length) throw new Error('Duplicate audio clip ID');
const catalog = {
  schemaVersion: 1,
  scope: { city: 'stuttgart', stationMode: 'stadtbahn', busScope: 'all bundled VVS bus lines; operator is unavailable in the route package' },
  sources: ['stadtbahn', 'bus', 's-bahn', 'zacke', 'seilbahn'].map(mode => {
    const data = feed(mode);
    return { file: `public/data/routes-${mode}.json`, generatedAt: data.generatedAt,
      sourceUrl: data.sourceUrl, license: data.license, attribution: data.attribution };
  }),
  voice: { profile: 'Saved female Standard German announcement voice, with brief English passages', approval: 'User approved the Hauptbahnhof sample', voiceId: null },
  rules: {
    englishStationIds: ['hauptbahnhof', 'flughafen-messe'],
    englishSpecialMessages: ['phrase.airport-transfer-u6.en'],
    exitDefault: 'omit',
    leftExit: ['phrase.exit-left.de'],
    bothSidesExit: ['phrase.exit-both.de'],
    bothSidesStationIds: ['pragsattel'],
    terminalBeforeName: ['phrase.terminal.de'],
    terminalAfterName: ['phrase.terminal-alight.de'],
    transferSelection: 'GTFS candidates with route/direction-specific announcement anchors and shared-corridor suppression'
  },
  stations, lines: lineGroups, clips
};
const output = new URL('docs/audio/stuttgart-clip-catalog.json', root);
writeFileSync(output, JSON.stringify(catalog, null, 2) + '\n');
console.log(JSON.stringify({ file: fileURLToPath(output), stations: stations.length,
  stadtbahnLines: lineGroups.stadtbahn.length, busLines: lineGroups.bus.length,
  numericBusLines: lineGroups.bus.filter(item => /^\d+$/.test(item.line)).length,
  sBahnLines: lineGroups['s-bahn'].length, clips: clips.length }));
