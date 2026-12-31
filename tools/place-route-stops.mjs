/**
 * Measures the stops of full-detail routes along the curve that the app draws.
 *
 *   node tools/place-route-stops.mjs public/data/routes-bus.json
 *
 * Run it last: terrain changes the length of the curve.
 */
import { readFileSync, writeFileSync } from 'node:fs';
import { createRouteCurve } from '../src/route-curve.ts';

const path = process.argv[2];
const feed = JSON.parse(readFileSync(path, 'utf8'));
const STEP_M = 4;
// A road used in both directions passes a stop twice. The bus stands where the pole is on its right.
const WRONG_SIDE_M = 15;
const EARTH_M_PER_DEG_LAT = 111_320;
const offsets = [];

for (const route of feed.routes) {
  if (route.shapeDetail !== 'full') continue;
  const curve = createRouteCurve(route);
  const length = curve.getLength();
  const count = Math.ceil(length / STEP_M);
  const samples = curve.getSpacedPoints(count);
  const [lat0, lon0] = route.geoPoints[0];
  const lonScale = Math.cos((lat0 * Math.PI) / 180) * EARTH_M_PER_DEG_LAT;
  const poles = route.stations.map(({ lat, lon }) => ({ x: -(lon - lon0) * lonScale, z: (lat - lat0) * EARTH_M_PER_DEG_LAT }));

  // Cheapest assignment that keeps the stops in order: best[i] is the total for all stops so far, the last at or before i.
  let best = new Float64Array(count + 1);
  const choices = poles.map((pole) => {
    const next = new Float64Array(count + 1);
    const choice = new Int32Array(count + 1);
    for (let i = 0; i <= count; i++) {
      const a = samples[Math.max(0, i - 1)], b = samples[Math.min(count, i + 1)], p = samples[i];
      const dx = pole.x - p.x, dz = pole.z - p.z;
      const onLeft = dx * (b.z - a.z) - dz * (b.x - a.x) > 0;
      const total = best[i] + Math.hypot(dx, dz) + (onLeft ? WRONG_SIDE_M : 0);
      const better = i === 0 || total < next[i - 1];
      next[i] = better ? total : next[i - 1];
      choice[i] = better ? i : choice[i - 1];
    }
    best = next;
    return choice;
  });
  for (let stop = poles.length - 1, limit = count; stop >= 0; stop--) {
    limit = choices[stop][limit];
    route.stations[stop].distanceM = Math.round((limit / count) * length * 10) / 10;
    offsets.push(Math.hypot(samples[limit].x - poles[stop].x, samples[limit].z - poles[stop].z));
  }
  route.routeLengthM = Math.round(length * 10) / 10;
}
offsets.sort((a, b) => a - b);
const at = (part) => Math.round(offsets[Math.floor(part * (offsets.length - 1))]);
console.log(`${offsets.length} stops, metres from the pole: median ${at(0.5)}, 90% ${at(0.9)}, 99% ${at(0.99)}, most ${at(1)}`);
writeFileSync(path, `${JSON.stringify(feed)}\n`);
