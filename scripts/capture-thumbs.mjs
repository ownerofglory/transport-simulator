#!/usr/bin/env node
// Captures the pictures used by the Explore UI (vehicle, view and city choices)
// from the running simulator into public/thumbs/<city>/<mode>-<view>.webp.
// Run it after adding a city or mode, or after a visible vehicle change.
//
//   npm run thumbs                                   # everything still missing
//   ONLY=stuttgart/bus,ulm npm run thumbs            # recapture these
//   ONLY=stuttgart/bus STATION=6 npm run thumbs     # ...at a stop with a clear view
//   BASE_URL=http://localhost:5173 npm run thumbs    # use a running dev server

import { spawn } from 'node:child_process';
import { access, mkdir, readFile } from 'node:fs/promises';
import path from 'node:path';
import process from 'node:process';
import { setTimeout as sleep } from 'node:timers/promises';
import puppeteer from 'puppeteer';

const PORT = 5181;
const BASE_URL = process.env.BASE_URL ?? `http://127.0.0.1:${PORT}`;
const ONLY = process.env.ONLY?.split(',');
const STATION = process.env.STATION;
const WORKERS = Number(process.env.WORKERS ?? 3);
const SETTLE_MS = Number(process.env.SETTLE_MS ?? 7000); // terrain and building tiles
const OUT = path.resolve('public/thumbs');
const VIEWS = { chase: 'Outside', passenger: 'Seat', cab: 'Cab' };

const json = async (file) => JSON.parse(await readFile(path.join('public', file), 'utf8'));

/** A stop in daylight, a little way into the route so there is track behind the vehicle. */
function openAirStop(route) {
  const open = route.stations.slice(0, -1).map((station, index) => ({ index, at: station.distanceM }))
    .filter(({ at }) => !(route.tunnelRanges ?? []).some((range) => at > range.startM - 250 && at < range.endM + 250));
  // On an all-tunnel line a stop further along at least shows the bore.
  return (open.find(({ index }) => index >= 3) ?? open.find(({ index }) => index > 0) ?? { index: Math.min(3, route.stations.length - 2) }).index;
}

async function capture(page, { city, mode, file }) {
  const query = `city=${city}&transport=${mode}&season=summer&time=13&traffic=few&camera=chase`;
  await page.goto(`${BASE_URL}/?${query}`, { waitUntil: 'domcontentloaded' });
  // The app writes the line it settled on back into the address bar.
  await page.waitForFunction(() => new URLSearchParams(location.search).get('route'), { timeout: 60000 });
  const params = new URLSearchParams(new URL(page.url()).search);
  if (params.get('transport') !== mode) throw new Error(`opened ${params.get('transport')} instead`);
  const route = (await json(file)).routes.find((entry) => entry.id === params.get('route'));
  await page.goto('about:blank');
  await page.goto(`${BASE_URL}/?${query}&route=${encodeURIComponent(route.id)}&station=${STATION ?? openAirStop(route)}`, { waitUntil: 'domcontentloaded' });
  await page.waitForSelector('.xp-views', { timeout: 60000 });
  await page.addStyleTag({ content: 'body *{visibility:hidden!important}.simulator-viewport canvas{visibility:visible!important}' });
  await sleep(SETTLE_MS);
  for (const [view, label] of Object.entries(VIEWS)) {
    await page.evaluate((text) => [...document.querySelectorAll('.xp-views button')].find((button) => button.textContent === text).click(), label);
    await sleep(1500);
    await page.screenshot({ path: path.join(OUT, city, `${mode}-${view}.webp`), type: 'webp', quality: 72, clip: { x: 0, y: 0, width: 800, height: 500, scale: 0.5 } });
  }
}

const jobs = [];
for (const { id: city, manifestFile } of (await json('data/cities.json')).cities) {
  await mkdir(path.join(OUT, city), { recursive: true });
  for (const { mode, file } of (await json(manifestFile)).modes) {
    const wanted = ONLY ? ONLY.some((entry) => entry === city || entry === `${city}/${mode}`)
      : await access(path.join(OUT, city, `${mode}-cab.webp`)).then(() => false, () => true);
    if (wanted) jobs.push({ city, mode, file });
  }
}

const server = process.env.BASE_URL ? null
  : spawn('npx', ['vite', '--port', String(PORT), '--strictPort', '--host', '127.0.0.1'], { stdio: 'ignore' });
let failed = 0;
try {
  for (let tries = 0; !(await fetch(BASE_URL).then((r) => r.ok, () => false)); tries++) {
    if (tries > 60) throw new Error(`${BASE_URL} did not start`);
    await sleep(500);
  }
  // One browser each: a tab in the background stops rendering.
  await Promise.all(Array.from({ length: Math.min(WORKERS, jobs.length) }, async () => {
    const browser = await puppeteer.launch({ headless: true, defaultViewport: { width: 800, height: 500 }, args: ['--use-gl=angle', '--ignore-gpu-blocklist'] });
    try {
      const page = await browser.newPage();
      // Without a forecast the world falls back to clear weather, whatever today is like.
      await page.setRequestInterception(true);
      page.on('request', (request) => (request.url().includes('open-meteo') ? request.abort() : request.continue()));
      for (let job = jobs.shift(); job; job = jobs.shift()) {
        await capture(page, job).then(
          () => console.log(`${job.city}/${job.mode}`),
          (error) => { failed++; console.error(`${job.city}/${job.mode} failed: ${error.message}`); }
        );
      }
    } finally {
      await browser.close();
    }
  }));
} finally {
  server?.kill('SIGTERM');
}
if (failed) process.exitCode = 1;
