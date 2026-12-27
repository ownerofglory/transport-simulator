#!/usr/bin/env node
// Keeps routes underground up to a terminus that lies in a tunnel.
//
// The shape ends beside the tunnel tile at Filderstadt, so the feed brings the
// S2 up to the street over its last 100 m. The station is one level below the
// concourse, and the tunnel goes on beyond the end of the route.
//
// Usage:
//   node tools/fix-tunnel-termini.mjs [public/data/routes-s-bahn.json] [--dry-run]
//
// Run it after enrich-route-terrain.mjs. It can be repeated safely.

import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join, relative } from 'node:path';

const TERMINI = ['Filderstadt'];
const DEPTH_M = 10; // matches enrich-route-terrain
// Behind its ramp the run is at full depth by itself.
const RAMP_REACH_M = 400;

const args = process.argv.slice(2);
const dryRun = args.includes('--dry-run');
const inputPath = args.find(arg => !arg.startsWith('--')) ?? 'public/data/routes-s-bahn.json';
const feed = JSON.parse(readFileSync(inputPath, 'utf8'));

for (const route of feed.routes) {
  for (const atStart of [true, false]) {
    if (!TERMINI.includes(route.stations.at(atStart ? 0 : -1).name)) continue;
    const { controlPoints, surfaceHeightsM, tunnelMask, routeLengthM } = route;
    const last = controlPoints.length - 1;
    const order = controlPoints.map((_, i) => atStart ? i : last - i);
    let reachM = 0;
    for (const [step, i] of order.entries()) {
      if (step) reachM += Math.hypot(controlPoints[i][0] - controlPoints[order[step - 1]][0], controlPoints[i][2] - controlPoints[order[step - 1]][2]);
      if (reachM > RAMP_REACH_M) break;
      tunnelMask[i] = true;
      controlPoints[i][1] = Math.min(controlPoints[i][1], Math.round((surfaceHeightsM[i] - DEPTH_M) * 100) / 100);
    }
    const range = atStart ? route.tunnelRanges[0] : route.tunnelRanges.at(-1);
    if (atStart) range.startM = 0;
    else range.endM = Math.ceil(Math.max(routeLengthM, route.stations.at(-1).distanceM) * 100) / 100; // The stop must test as inside.
    console.log(`[tunnel-termini] ${route.id}: underground from ${range.startM} to ${range.endM} m`);
  }
}

if (dryRun) console.log('[tunnel-termini] dry run, nothing written');
else {
  writeFileSync(inputPath, `${JSON.stringify(feed)}\n`);
  const mirror = join('data/generated', relative('public/data', inputPath));
  if (existsSync(mirror)) writeFileSync(mirror, `${JSON.stringify(feed, null, 2)}\n`);
  console.log(`[tunnel-termini] wrote ${inputPath}`);
}
