#!/usr/bin/env node
// Puts the track onto the modelled bridges.
//
// The feed follows coarse terrain through sparse GTFS shape points, so a bridge deck lies metres too low and beside
// its real line. src/world/scenery/bridge-decks.json holds the surveyed axis of each bridge with its ramps as
// [lat, lon, rail height, ground height] above sea level. This replaces the feed's points along that axis.
//
// Usage:
//   node tools/fix-bridge-decks.mjs [public/data/routes-stadtbahn.json] [--dry-run]
//
// Run it after enrich-route-terrain.mjs and the fix-tunnel tools. It can be repeated safely.

import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join, relative } from 'node:path';

const args = process.argv.slice(2);
const dryRun = args.includes('--dry-run');
const inputPath = args.find(arg => !arg.startsWith('--')) ?? 'public/data/routes-stadtbahn.json';
const bridges = JSON.parse(readFileSync('src/world/scenery/bridge-decks.json', 'utf8'));
const M_PER_DEG_LAT = 111_320;
// Shape points this close to the axis belong to the bridge or its ramps.
const REACH_M = 25;

const feed = JSON.parse(readFileSync(inputPath, 'utf8'));
for (const bridge of bridges) {
  for (const route of feed.routes) {
    if (bridge.lines.includes(route.line)) placeOnDeck(route, bridge);
  }
}

if (dryRun) console.log('[bridge-decks] dry run, nothing written');
else {
  writeFileSync(inputPath, `${JSON.stringify(feed)}\n`);
  const mirror = join('data/generated', relative('public/data', inputPath));
  if (existsSync(mirror)) writeFileSync(mirror, `${JSON.stringify(feed, null, 2)}\n`);
  console.log(`[bridge-decks] wrote ${inputPath}`);
}

function placeOnDeck(route, { name, axis, deck }) {
  const lonScale = Math.cos(axis[0][0] * Math.PI / 180) * M_PER_DEG_LAT;
  const local = ([lat, lon]) => [(lon - axis[0][1]) * lonScale, (lat - axis[0][0]) * M_PER_DEG_LAT];
  const line = axis.map(local);
  const along = route.geoPoints.map(point => project(local(point), line));
  const covered = along.flatMap((hit, i) => hit ? [i] : []);
  const first = covered[0], last = covered.at(-1);
  if (first === undefined || last - first + 1 !== covered.length) {
    console.warn(`[bridge-decks] ${route.id}: no single run of points along ${name}, left as it is`);
    return;
  }
  const forward = distance(local(route.geoPoints[first - 1]), line[0]) < distance(local(route.geoPoints[first - 1]), line.at(-1));
  const rows = axis.map((row, i) => ({ row, onDeck: i > deck[0] && i < deck[1] }));
  if (!forward) rows.reverse();

  const before = pathLength(route);
  const crossingM = pathLength({ controlPoints: route.controlPoints.slice(0, first + 1) });
  const [originLat, originLon] = route.geoPoints[0];
  // The same projection as the app's scenery, so that the track meets the placed model.
  const originScale = Math.cos(originLat * Math.PI / 180) * M_PER_DEG_LAT;
  const count = last - first + 1;
  const datum = route.elevationDatumM;
  route.controlPoints.splice(first, count, ...rows.map(({ row: [lat, lon, railM] }) =>
    [-(lon - originLon) * originScale, round(railM - datum), (lat - originLat) * M_PER_DEG_LAT]));
  route.geoPoints.splice(first, count, ...rows.map(({ row: [lat, lon] }) => [lat, lon]));
  route.surfaceHeightsM.splice(first, count, ...rows.map(({ row }) => round(row[3] - datum)));
  route.tunnelMask.splice(first, count, ...rows.map(() => false));
  route.bridgeMask.splice(first, count, ...rows.map(({ onDeck }) => onDeck));
  // The line is a little longer or shorter than the old points. Everything behind the bridge keeps its place on the ground.
  const change = pathLength(route) - before;
  const shift = distanceM => distanceM > crossingM ? distanceM + change : distanceM;
  for (const station of [...route.stations, ...route.sceneryStations ?? []]) station.distanceM = shift(station.distanceM);
  route.tunnelRanges = route.tunnelRanges.map(({ startM, endM }) => ({ startM: shift(startM), endM: shift(endM) }));
  route.routeLengthM += change;
  console.log(`[bridge-decks] ${route.id} ${name}: ${count} points became ${rows.length}, route changed by ${change.toFixed(1)} m`);
}

/** Whether a point lies beside the line, not beyond its ends. */
function project(point, line) {
  return line.some((b, i) => {
    if (!i) return false;
    const a = line[i - 1];
    const v = [b[0] - a[0], b[1] - a[1]];
    const t = ((point[0] - a[0]) * v[0] + (point[1] - a[1]) * v[1]) / (v[0] ** 2 + v[1] ** 2);
    const beyond = i === 1 && t < 0 || i === line.length - 1 && t > 1;
    const nearest = Math.max(0, Math.min(1, t));
    return !beyond && distance(point, [a[0] + v[0] * nearest, a[1] + v[1] * nearest]) < REACH_M;
  });
}

function distance(a, b) {
  return Math.hypot(a[0] - b[0], a[1] - b[1]);
}

function pathLength({ controlPoints }) {
  return controlPoints.reduce((sum, p, i) => i ? sum + Math.hypot(...p.map((v, axis) => v - controlPoints[i - 1][axis])) : 0, 0);
}

function round(value) {
  return Math.round(value * 100) / 100;
}
