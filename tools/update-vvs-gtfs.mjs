#!/usr/bin/env node
// Refreshes the Stuttgart rides from the current VVS timetable.
//
//   node tools/update-vvs-gtfs.mjs [--check] [--force] [--zip=feed.zip] [--report=report.md]
//
// Station models, tunnels and bridges are fitted to the tracks in public/data, so a ride whose stops and course
// are unchanged keeps its track, its stop positions and its id. It only takes over the new times and GTFS ids.
// New rides on known tracks are put together from the current rides. The rest goes through the whole correction chain.
//
// --check   report only, write nothing
// --force   write although nothing needs an update, or although many rides disappeared
// --zip     use this file instead of downloading the feed
//
// With GITHUB_OUTPUT set, `changed` and `version` are handed to the workflow.
// The heritage trams come from another feed and are left alone.

import { spawnSync } from 'node:child_process';
import { appendFileSync, existsSync, mkdirSync, mkdtempSync, readFileSync, rmSync, symlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { compareRides } from './vvs-ride-changes.mjs';

const FEED_URL = 'https://download.vvs.de/gtfs_realtime.zip';
const MODES = ['stadtbahn', 's-bahn', 'zacke', 'seilbahn', 'bus'];
// What import-vvs-gtfs.mjs leaves to do for a new ride. The order matters, see the head of each tool.
const CORRECTIONS = {
  stadtbahn: ['enrich-route-terrain', 'fix-tunnel-station-depth', 'fix-tunnel-portals', 'fix-bridge-decks'],
  's-bahn': ['enrich-route-terrain', 'fix-tunnel-station-depth', 'fix-tunnel-termini'],
  zacke: ['enrich-route-terrain'],
  seilbahn: ['enrich-route-terrain'],
  bus: ['enrich-route-terrain', 'place-route-stops']
};
// A feed that lost more rides than this is taken for broken.
const LEAST_SHARE = 0.75;
// The pole across the street is usually further away.
const SAME_STOP_M = 10;
// Without any change to the rides, new departure times are only fetched when the current timetable runs out this soon.
const RENEW_DAYS = 21;

const option = name => process.argv.find(arg => arg.startsWith(`--${name}=`))?.slice(name.length + 3);
const check = process.argv.includes('--check');
const force = process.argv.includes('--force');
const tools = fileURLToPath(new URL('.', import.meta.url));
const root = resolve(tools, '..');
const read = path => JSON.parse(readFileSync(path, 'utf8'));
const work = mkdtempSync(join(tmpdir(), 'vvs-gtfs-'));

try {
  await update();
} finally {
  rmSync(work, { recursive: true, force: true });
}

async function update() {
  const zip = option('zip') ? resolve(option('zip')) : await download();
  // The tools use paths below the current directory, so they run in a scratch copy of the layout.
  for (const dir of ['public/data', 'data/generated']) mkdirSync(join(work, dir), { recursive: true });
  symlinkSync(join(root, 'src'), join(work, 'src'));
  run('import-vvs-gtfs', zip, 'public/data/all.json', '--shapes=shapes.json');
  const shapes = read(join(work, 'shapes.json'));

  const results = MODES.map(mode => {
    const current = read(join(root, `public/data/routes-${mode}.json`));
    const next = read(join(work, `public/data/routes-${mode}.json`));
    if (next.routes.length < LEAST_SHARE * current.routes.length && !force) {
      throw new Error(`The new timetable has ${next.routes.length} ${mode} rides instead of ${current.routes.length}. Use --force if that is right.`);
    }
    return { mode, current, next, changes: compareRides(current.routes, next.routes, shapes, mode === 'bus') };
  });

  const { timetable } = results[0].next;
  const changed = runsOut(results[0].current.timetable, timetable) || results.some(({ changes }) => changes.joined.length || changes.rebuilt.length || changes.removed.length || changes.newShapes);
  const report = describe(timetable, results, changed);
  console.log(report);
  if (option('report')) writeFileSync(option('report'), report);
  if (process.env.GITHUB_OUTPUT) appendFileSync(process.env.GITHUB_OUTPUT, `changed=${changed || force}\nversion=${timetable.version}\n`);
  if (check || !(changed || force)) return;

  // Nothing is written before every mode has gone through.
  for (const result of results) result.routes = correct(result);
  for (const { mode, current, next, routes } of results) {
    write(`routes-${mode}.json`, { ...next, ...(current.terrain && { terrain: current.terrain }), routes }, mode !== 'bus');
  }
  for (const dir of ['public/data', 'data/generated']) {
    const path = join(root, dir, 'route-manifest.json');
    const manifest = read(path), fresh = read(join(work, 'public/data/route-manifest.json'));
    const modes = [...fresh.modes, ...manifest.modes.filter(entry => !MODES.includes(entry.mode))];
    writeFileSync(path, `${JSON.stringify({ ...fresh, modes }, null, dir === 'public/data' ? 0 : 2)}\n`);
  }
  keepStopDesigns(results.find(({ mode }) => mode === 'bus'));
  console.log(`Wrote the timetable ${timetable.version} to public/data.`);
}

function runsOut(current, next) {
  if (!current) return true;
  const day = value => Date.parse(`${value.slice(0, 4)}-${value.slice(4, 6)}-${value.slice(6)}`);
  return next.validTo > current.validTo && day(current.validTo) - Date.now() < RENEW_DAYS * 86_400_000;
}

function run(tool, ...args) {
  const { status } = spawnSync(process.execPath, [join(tools, `${tool}.mjs`), ...args], { cwd: work, stdio: ['ignore', 'ignore', 'inherit'] });
  if (status !== 0) throw new Error(`${tool} failed`);
}

async function download() {
  const response = await fetch(FEED_URL, { signal: AbortSignal.timeout(300_000) });
  if (!response.ok) throw new Error(`${FEED_URL} answered ${response.status}`);
  const path = join(work, 'feed.zip');
  writeFileSync(path, Buffer.from(await response.arrayBuffer()));
  return path;
}

/** The rides to write: kept ones as they are, the others with terrain, tunnels and bridges. */
function correct({ mode, next, changes }) {
  if (!changes.rebuilt.length) return changes.rides.map(({ ride }) => ride);
  const path = `public/data/routes-${mode}.json`;
  const [terrain, ...rest] = CORRECTIONS[mode];
  writeFileSync(join(work, path), JSON.stringify({ ...next, routes: changes.rebuilt }));
  run(terrain, path);
  // The tunnel tools compare rides with each other, so they need all of them. Their changes to kept rides are dropped.
  const enriched = new Map(read(join(work, path)).routes.map(route => [route.id, route]));
  const all = changes.rides.map(({ ride }) => enriched.get(ride.id) ?? ride);
  writeFileSync(join(work, path), JSON.stringify({ ...next, routes: mode === 'bus' ? changes.rebuilt.map(({ id }) => enriched.get(id)) : all }));
  for (const tool of rest) run(tool, path);
  const corrected = new Map(read(join(work, path)).routes.map(route => [route.id, route]));
  return changes.rides.map(({ ride, kept, joined }) => kept || joined ? ride : corrected.get(ride.id));
}

/** Hands the equipment of a bus stop on when VVS corrects its position, which is the key of public/data/bus-stops.json. */
function keepStopDesigns({ current, routes }) {
  const path = join(root, 'public/data/bus-stops.json');
  const data = read(path);
  const key = ({ lat, lon }) => `${lat.toFixed(5)},${lon.toFixed(5)}`;
  const known = current.routes.flatMap(route => route.stations).filter(stop => data.stops[key(stop)] !== undefined);
  for (const stop of routes.flatMap(route => route.stations)) {
    if (data.stops[key(stop)] !== undefined) continue;
    const away = old => Math.hypot(old.lat - stop.lat, (old.lon - stop.lon) * Math.cos((stop.lat * Math.PI) / 180)) * 111_320;
    const old = known.filter(({ name }) => name === stop.name).sort((a, b) => away(a) - away(b))[0];
    if (!old || away(old) > SAME_STOP_M) continue;
    data.stops[key(stop)] = data.stops[key(old)];
    if (data.room[key(old)] !== undefined) data.room[key(stop)] = data.room[key(old)];
  }
  writeFileSync(path, `${JSON.stringify(data)}\n`);
}

function write(name, feed, mirrored) {
  writeFileSync(join(root, 'public/data', name), `${JSON.stringify(feed)}\n`);
  const mirror = join(root, 'data/generated', name);
  if (mirrored && existsSync(mirror)) writeFileSync(mirror, `${JSON.stringify(feed, null, 2)}\n`);
}

function describe({ version, validFrom, validTo }, results, changed) {
  const day = value => `${value.slice(0, 4)}-${value.slice(4, 6)}-${value.slice(6)}`;
  const ride = route => `${route.line} ${route.stations[0].name} → ${route.stations.at(-1).name}`;
  const list = (title, items) => items.length
    ? [`<details><summary>${title} (${items.length})</summary>`, '', ...[...new Set(items)].map(item => `- ${item}`), '', '</details>', ''] : [];
  const lines = [
    `## VVS timetable ${version}`, '', `Valid from ${day(validFrom)} to ${day(validTo)}.`, '',
    ...(changed ? [] : ['Nothing to update.', '']),
    '| Mode | Rides before | Rides now | Kept track | New on known tracks | New or rerouted | No longer run |', '| --- | --- | --- | --- | --- | --- | --- |',
    ...results.map(({ mode, current, changes }) =>
      `| ${mode} | ${current.routes.length} | ${changes.rides.length} | ${changes.rides.length - changes.joined.length - changes.rebuilt.length} | ${changes.joined.length} | ${changes.rebuilt.length} | ${changes.removed.length} |`), ''
  ];
  for (const { mode, current, changes } of results) {
    const names = routes => new Set(routes.flatMap(route => route.stations.map(stop => stop.name)));
    const before = names(current.routes), now = names(changes.rides.map(({ ride }) => ride));
    lines.push(...list(`${mode}: new on known tracks`, changes.joined.map(ride)), ...list(`${mode}: new or rerouted`, changes.rebuilt.map(ride)), ...list(`${mode}: no longer run`, changes.removed.map(ride)));
    if (mode === 'bus') continue;
    lines.push(
      ...list(`${mode}: stops with a new name or new to the network`, [...now].filter(name => !before.has(name))),
      ...list(`${mode}: stops no longer served, or renamed`, [...before].filter(name => !now.has(name)))
    );
  }
  lines.push(...list('Stadtbahn stops whose model does not know the line yet', unknownLines(results[0].changes.rides.map(({ ride: route }) => route))));
  lines.push(
    'If VVS only renamed a stop, add the name to `tools/vvs-stop-names.json` and run the update again.',
    'Lines new to a modelled stop belong in `surface-stations.json`.', ''
  );
  return lines.join('\n');
}

function unknownLines(routes) {
  const layouts = Object.entries(read(join(root, 'src/world/stations/styles/vvs/configs/surface-stations.json')));
  return routes.flatMap(route => route.stations.flatMap(({ name }) => {
    const models = layouts.filter(([key, layout]) => (layout.stop ?? key) === name);
    return models.length && !models.some(([, layout]) => layout.lines.includes(route.line)) ? [`${name}: ${route.line}`] : [];
  }));
}
