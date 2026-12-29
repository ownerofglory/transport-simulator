#!/usr/bin/env node
// Moves tunnel mouths beside modelled stops to their surveyed position.
//
// Tunnel runs in the feed start wherever a sparse GTFS shape point happens to
// match a tunnel tile, so the mouth between Olgaeck and Charlottenplatz sat
// anywhere from 90 to 240 m from the stop, depending on line and direction, and
// the descent only began behind it. The real track goes down an open ramp first.
//
// configs/surface-stations.json holds the surveyed mouths and the depth of the
// rails below the street, negative on bridges and where the coarse terrain of the feed
// lies too low. This writes both into the feed for every route.
// `mouthM` is a mouth beyond the model. The bore starts at the route point before it, so it needs one nearby.
//
// Cuttings that stay open at both ends have no mouth. For them only the depth is written.
// Cuttings between two tunnels have a mouth at either end. `mouthM` is the far mouth of the southern one,
// and the depth reaches from there to the far end of the northern one.
//
// The heritage trams run on the same tracks but call at few stops, so their feed is matched by position instead.
// Where its tunnels or bridges at a stop differ from the regular line, it takes over the profile of that line. Run
// it for the regular feed first.
//
// Usage:
//   node tools/fix-tunnel-portals.mjs [public/data/routes-stadtbahn.json] [--stop=Silberwald] [--dry-run]
//   node tools/fix-tunnel-portals.mjs public/data/routes-oldtimer.json
//
// Run it after fix-tunnel-station-depth.mjs, which rebuilds the depths. It can
// be repeated safely.

import { existsSync, readFileSync, writeFileSync } from 'node:fs';
import { join, relative } from 'node:path';

const args = process.argv.slice(2);
const dryRun = args.includes('--dry-run');
const inputPath = args.find(arg => !arg.startsWith('--')) ?? 'public/data/routes-stadtbahn.json';
const onlyStop = args.find(arg => arg.startsWith('--stop='))?.slice('--stop='.length);
const layouts = JSON.parse(readFileSync('src/world/stations/styles/vvs/configs/surface-stations.json', 'utf8'));
// An existing point this close to a needed one is used instead.
const POINT_EPSILON_M = 5;
// The ramp length fix-tunnel-station-depth.mjs uses, behind which a run is at full depth.
const JOIN_M = 140;

const feed = JSON.parse(readFileSync(inputPath, 'utf8'));
if (feed.routes.some(isHeritage)) {
  const regular = JSON.parse(readFileSync('public/data/routes-stadtbahn.json', 'utf8')).routes;
  for (const [name, layout] of Object.entries(layouts)) {
    if (layout.depth || layout.ramp || (onlyStop && name !== onlyStop)) continue;
    for (const route of feed.routes.filter(isHeritage)) {
      for (const pass of passes(route, layout)) followRegularLine(route, name, layout, pass, regular);
    }
  }
}
for (const [name, layout] of Object.entries(layouts)) {
  const depth = layout.ramp?.depth ?? layout.depth;
  if (!depth || (onlyStop && name !== onlyStop)) continue;
  if (isOpenCutting(layout) || isBetweenTunnels(layout)) {
    for (const route of feed.routes) {
      for (const visit of visits(route, name, layout)) lowerCutting(route, name, layout, visit);
    }
    continue;
  }
  const mouthM = layout.ramp?.mouthM ?? layout.mouthM ?? layout.tunnelEndM ?? cuttingMouth(layout);
  for (const [route, { distanceM, direction }] of feed.routes.flatMap(route => visits(route, name, layout).map(visit => [route, visit]))) {
    // The tunnel lies ahead (1) or behind (-1) the train at this stop.
    const side = Math.sign(mouthM) * direction;
    const outward = depth.map(([along, m]) => [Math.abs(along) * Math.sign(along * mouthM), m]).sort((a, b) => a[0] - b[0]);
    const mouth = Math.abs(mouthM);

    // Midpoints keep the spline on the straight gradients between the knots.
    const knots = outward.flatMap(([out], i) => i ? [(outward[i - 1][0] + out) / 2, out] : [out]);
    for (const out of [mouth, ...knots]) insertPoint(route, distanceM + side * out);
    // New depths change the track length a little, which moves the points. Repeat until it settles.
    for (let pass = 0; pass < 5; pass++) {

      const distances = pointDistances(route);
      const outAt = distances.map(d => (d - distanceM) * side);
      const last = outward.at(-1)[0];
      route.controlPoints.forEach((point, i) => {
        const out = outAt[i];
        if (out < outward[0][0] - 1 || out > last + 1) return;
        point[1] = round(route.surfaceHeightsM[i] - interpolate(outward, out));
        route.tunnelMask[i] = out > mouth - 3;
      });
      // Join the mouth to the run behind it, which may start later and still be shallow there.
      const order = distances.map((_, i) => i).sort((a, b) => outAt[a] - outAt[b]);
      let joined = false;
      for (const i of order.filter(i => outAt[i] > last + 1)) {
        joined ||= route.tunnelMask[i];
        const shallow = route.surfaceHeightsM[i] - outward.at(-1)[1] < route.controlPoints[i][1];
        if (joined && (!shallow || outAt[i] > last + JOIN_M)) break;
        route.tunnelMask[i] = true;
        if (shallow) route.controlPoints[i][1] = round(route.surfaceHeightsM[i] - outward.at(-1)[1]);
      }
    }
    route.tunnelRanges = maskRanges(route.tunnelMask, pointDistances(route), route.routeLengthM);
    const range = route.tunnelRanges.find(r => Math.abs(((side > 0 ? r.startM : r.endM) - distanceM) * side - mouth) < 15);
    console.log(`[tunnel-portals] ${route.id} ${name}: mouth ${Math.round(((side > 0 ? range?.startM : range?.endM) - distanceM) * side)} m from the stop`);
  }
}

if (dryRun) console.log('[tunnel-portals] dry run, nothing written');
else {
  writeFileSync(inputPath, `${JSON.stringify(feed)}\n`);
  const mirror = join('data/generated', relative('public/data', inputPath));
  if (existsSync(mirror)) writeFileSync(mirror, `${JSON.stringify(feed, null, 2)}\n`);
  console.log(`[tunnel-portals] wrote ${inputPath}`);
}

/** The end where the hall reaches into the tunnel behind the open part. */
function cuttingMouth({ cutting, hall }) {
  return cutting && (cutting.startM > hall.startM ? cutting.startM : cutting.endM);
}

function isOpenCutting({ cutting, hall }) {
  return cutting && cutting.startM === hall.startM && cutting.endM === hall.endM;
}

function isBetweenTunnels({ cutting, hall }) {
  return cutting && cutting.startM > hall.startM && cutting.endM < hall.endM;
}

/** Where the route runs through this stop, and whether northbound (1) or southbound (-1). */
function visits(route, name, layout) {
  if (isHeritage(route)) return passes(route, layout);
  const index = route.stations.findIndex(stop => stop.name === (layout.stop ?? name));
  if (index < 0 || !layout.lines.includes(route.line)) return [];
  const north = layout.north.includes(route.stations[index + 1]?.name) || layout.south.includes(route.stations[index - 1]?.name);
  return [{ distanceM: route.stations[index].distanceM, direction: north ? 1 : -1 }];
}

/** The same match as in oldtimerStations.ts: on the track itself, once per direction. */
function passes(route, { center, headingRad }) {
  const distances = pointDistances(route);
  const found = [];
  for (let i = 1; i < route.geoPoints.length; i++) {
    const [a, b] = [route.geoPoints[i - 1], route.geoPoints[i]];
    const [x, z] = [(a[1] - center.lon) * 73_367, (a[0] - center.lat) * 111_320];
    const [dx, dz] = [(b[1] - a[1]) * 73_367, (b[0] - a[0]) * 111_320];
    const t = Math.max(0, Math.min(1, -(x * dx + z * dz) / (dx * dx + dz * dz || 1)));
    const offM = Math.hypot(x + t * dx, z + t * dz);
    if (offM < 8) found.push({
      offM, distanceM: distances[i - 1] + t * (distances[i] - distances[i - 1]),
      direction: dz * Math.cos(headingRad) > dx * Math.sin(headingRad) ? 1 : -1
    });
  }
  return found.sort((a, b) => a.offM - b.offM)
    .filter((pass, i, all) => all.findIndex(other => Math.abs(other.distanceM - pass.distanceM) < 200) === i);
}

function isHeritage(route) {
  return route.transportMode === 'oldtimer';
}

/** Takes over the regular line's tunnels and depths around a stop where the map tiles gave the two different ones. */
function followRegularLine(route, name, layout, pass, regular) {
  const line = regular.find(candidate => visits(candidate, name, layout).length);
  const [visit] = visits(line, name, layout);
  const alongs = (of, { distanceM, direction }) => pointDistances(of).map(d => (d - distanceM) * direction);
  const structures = (of, at) => {
    const near = alongs(of, at).map((along, i) => along > layout.hall.startM - 60 && along < layout.hall.endM + 60 ? i : -1).filter(i => i >= 0);
    return [of.tunnelMask, of.bridgeMask].map(mask => near.some(i => mask[i])).join();
  };
  if (structures(route, pass) === structures(line, visit)) return;

  const at = alongs(line, visit);
  const order = at.map((_, i) => i).sort((a, b) => at[a] - at[b]);
  const depth = order.map(i => [at[i], line.surfaceHeightsM[i] - line.controlPoints[i][1]]);
  // Long enough to reach full depth in a tunnel beyond the stop.
  const reachM = 430;
  const knots = depth.map(([along]) => along).filter(along => Math.abs(along) < reachM);
  for (const along of knots) insertPoint(route, pass.distanceM + pass.direction * along);
  const inTunnel = along => maskRanges(order.map(i => line.tunnelMask[i]), order.map(i => at[i]), Infinity)
    .some(range => along >= range.startM - 1 && along <= range.endM + 1);
  // New depths change the track length a little, which moves the points. Repeat until it settles.
  for (let i = 0; i < 5; i++) {
    alongs(route, pass).forEach((along, i) => {
      if (Math.abs(along) > reachM || !onTrack(route.geoPoints[i], line)) return;
      route.controlPoints[i][1] = round(route.surfaceHeightsM[i] - interpolate(depth, along));
      route.tunnelMask[i] = inTunnel(along);
      route.bridgeMask[i] = false;
    });
  }
  route.tunnelRanges = maskRanges(route.tunnelMask, pointDistances(route), route.routeLengthM);
  console.log(`[tunnel-portals] ${route.id} ${name}: profile of the ${line.line}`);
}

function onTrack([lat, lon], line) {
  return passes(line, { center: { lat, lon }, headingRad: 0 }).length > 0;
}

function lowerCutting(route, name, layout, { distanceM, direction }) {
  const { cutting, depth, mouthM } = layout;
  const mouths = isBetweenTunnels(layout) ? [mouthM, cutting.startM, cutting.endM] : [];
  // Midpoints keep the spline on the straight gradients between the knots.
  const knots = depth.flatMap(([along], i) => i ? [(depth[i - 1][0] + along) / 2, along] : [along]);
  for (const along of [...mouths, ...knots]) insertPoint(route, distanceM + direction * along);
  // New depths change the track length a little, which moves the points. Repeat until it settles.
  for (let pass = 0; pass < 5; pass++) {
    pointDistances(route).forEach((d, i) => {
      const along = (d - distanceM) * direction;
      if (along < depth[0][0] - 1 || along > depth.at(-1)[0] + 1) return;
      route.controlPoints[i][1] = round(route.surfaceHeightsM[i] - interpolate(depth, along));
      if (mouths.length) route.tunnelMask[i] = along > mouths[2] - 4 || along < mouths[1] + 4 && along > mouths[0] - 3;
    });
  }
  if (mouths.length) route.tunnelRanges = maskRanges(route.tunnelMask, pointDistances(route), route.routeLengthM);
  console.log(`[tunnel-portals] ${route.id} ${name}: ${mouths.length ? 'cutting between tunnels' : 'open cutting'}`);
}

function interpolate(knots, x) {
  if (x <= knots[0][0]) return knots[0][1];
  for (let i = 1; i < knots.length; i++) {
    const [x0, y0] = knots[i - 1], [x1, y1] = knots[i];
    if (x <= x1) return y0 + (y1 - y0) * (x - x0) / (x1 - x0);
  }
  return knots.at(-1)[1];
}

/** Splices a control point in and keeps every index-parallel array aligned. */
function insertPoint(route, distanceM) {
  const distances = pointDistances(route);
  const index = distances.findIndex(d => d > distanceM);
  if (index < 1 || distances[index] - distanceM < POINT_EPSILON_M || distanceM - distances[index - 1] < POINT_EPSILON_M) return;
  const t = (distanceM - distances[index - 1]) / (distances[index] - distances[index - 1]);
  const lerp = (a, b) => a + (b - a) * t;
  const between = (values, map = v => v) => values[index - 1].map((v, i) => map(lerp(v, values[index][i])));
  route.controlPoints.splice(index, 0, between(route.controlPoints, round));
  route.geoPoints?.splice(index, 0, between(route.geoPoints));
  route.surfaceHeightsM.splice(index, 0, round(lerp(route.surfaceHeightsM[index - 1], route.surfaceHeightsM[index])));
  for (const mask of [route.tunnelMask, route.bridgeMask]) mask?.splice(index, 0, mask[index - 1] && mask[index]);
}

/** Cumulative distance per control point, scaled onto the route's own length. */
function pointDistances({ controlPoints, routeLengthM }) {
  const cumulative = [0];
  for (let i = 1; i < controlPoints.length; i++) {
    cumulative.push(cumulative[i - 1] + Math.hypot(...controlPoints[i].map((v, axis) => v - controlPoints[i - 1][axis])));
  }
  const total = cumulative.at(-1) || 1;
  return cumulative.map(d => d * (routeLengthM ?? total) / total);
}

function maskRanges(mask, distances, routeLengthM) {
  const ranges = [];
  for (let i = 0; i < mask.length; i++) {
    if (!mask[i]) continue;
    const start = i;
    while (mask[i + 1]) i++;
    ranges.push({
      startM: start === 0 ? 0 : Math.floor(distances[start] * 100) / 100,
      endM: i === mask.length - 1 ? routeLengthM : Math.ceil(distances[i] * 100) / 100
    });
  }
  return ranges;
}

function round(value) {
  return Math.round(value * 100) / 100;
}
