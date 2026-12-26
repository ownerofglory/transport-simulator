import { readFileSync } from 'node:fs';
import { describe, expect, it, vi } from 'vitest';
import { stuttgartStadtbahnAnnouncements as profile } from '../../cities/stuttgartAnnouncements';
import type { DemoRoute } from '../../route';
import { audibleRange } from './AnnouncementPlayer';
import { composeStopAnnouncement } from './stopAnnouncement';
import { StopAnnouncer } from './StopAnnouncer';
import { buildLineGraph, transferLines } from './transfers';

const json = (path: string) => JSON.parse(readFileSync(path, 'utf8'));
const { routes } = json('public/data/routes-stadtbahn.json') as { routes: DemoRoute[] };
const graph = buildLineGraph(routes);

const trip = (line: string, destination: string) =>
  routes.find((route) => route.line === line && route.destination === destination)!;
const stop = (route: DemoRoute, name: string) => route.stations.findIndex((station) => station.name === name);
const transfers = (route: DemoRoute, from: string) => Object.fromEntries(route.stations.slice(stop(route, from) + 1)
  .map(({ name }): [string, string[]] =>
    [name, transferLines(route, stop(route, name), stop(route, from), graph, profile.eventLines)])
  .filter(([, lines]) => lines.length));
const spoken = (route: DemoRoute, name: string, start = 0) =>
  composeStopAnnouncement(route, stop(route, name), start, graph, profile).map((sentence) => sentence.text);

describe('transfer selection', () => {
  it('announces each shared stretch once on the U7 from Schemppstraße', () => {
    expect(transfers(trip('U7', 'Mönchfeld'), 'Schemppstraße')).toEqual({
      'Ruhbank (Fernsehturm)': ['U15'],
      Waldau: ['U8'],
      Bopser: ['U5', 'U6', 'U12'],
      Olgaeck: ['U15'],
      Charlottenplatz: ['U2', 'U4', 'U14'],
      'Hauptbf (A.-Klett-Pl.)': ['U1', 'U9'],
      Pragsattel: ['U13', 'U16']
    });
  });

  it('still offers a line before it turns away when boarding after it joined', () => {
    const route = trip('U7', 'Mönchfeld');
    expect(transfers(route, 'Dobelstraße')['Hauptbf (A.-Klett-Pl.)']).toEqual(['U1', 'U9', 'U12']);
  });

  it('never offers the event line or the line being ridden', () => {
    for (const route of routes) {
      route.stations.forEach((_, i) => {
        if (i) expect(transferLines(route, i, 0, graph, profile.eventLines)).not.toContain('U11');
        if (i) expect(transferLines(route, i, 0, graph)).not.toContain(route.line);
      });
    }
  });
});

describe('stop announcements', () => {
  it('speaks the Bopser announcement with the airport transfer', () => {
    expect(spoken(trip('U7', 'Mönchfeld'), 'Bopser')).toEqual([
      'Bopser',
      'Zu den Linien U5, U6 und U12 bitte umsteigen.',
      'Zum Flughafen Messe bitte hier zur Linie U6 umsteigen.',
      'To the airport and the fair, please change here to line U6.'
    ]);
    expect(spoken(trip('U7', 'Mönchfeld'), 'Dobelstraße')).toEqual(['Dobelstraße']);
  });

  it('frames a terminal stop', () => {
    expect(spoken(trip('U12', 'Neckargröningen Remseck'), 'Neckargröningen Remseck')).toEqual([
      'Endhaltestelle.', 'Neckargröningen Remseck', 'Bitte links aussteigen.', 'Bitte alle aussteigen.'
    ]);
  });

  it('adds English only where the stop has an English name', () => {
    expect(spoken(trip('U7', 'Mönchfeld'), 'Hauptbf (A.-Klett-Pl.)')).toContain('For lines U1 and U9, please change here.');
    expect(spoken(trip('U7', 'Mönchfeld'), 'Pragsattel')).toEqual([
      'Pragsattel', 'Zu den Linien U13 und U16 bitte umsteigen.', 'Ausstieg auf beiden Seiten möglich.'
    ]);
  });

  it('has a recording for every stop and line name, and a script for every phrase', () => {
    const recorded = new Set(json('public/audio/stuttgart/stadtbahn/manifest.json').clips.map((c: { id: string }) => c.id));
    const scripted = new Set(json('docs/audio/stuttgart-clip-catalog.json').clips.map((c: { id: string }) => c.id));
    for (const route of routes) {
      for (let i = 1; i < route.stations.length; i++) {
        for (const clip of composeStopAnnouncement(route, i, 0, graph, profile).flatMap((s) => s.clips)) {
          expect((clip.startsWith('phrase.') ? scripted : recorded).has(clip), clip).toBe(true);
        }
      }
    }
  });
});

describe('StopAnnouncer', () => {
  const setup = (route: DemoRoute, startIndex = 0) => {
    const output = { prepare: vi.fn(), play: vi.fn(), stop: vi.fn() };
    const announcer = new StopAnnouncer(output);
    announcer.start(route, routes, startIndex, profile);
    const at = (stationIndex: number, share: number, dwelling = false) => {
      const [from, to] = [route.stations[stationIndex], route.stations[stationIndex + 1]];
      announcer.update({ stationIndex, dwelling, tripComplete: false,
        distanceM: from.distanceM + (to.distanceM - from.distanceM) * share });
    };
    return { output, announcer, at };
  };

  it('plays once at 75% of the way to each stop', () => {
    const { output, at } = setup(trip('U7', 'Mönchfeld'));
    at(0, 0, true);
    expect(output.prepare).not.toHaveBeenCalled();
    at(0, 0.1);
    at(0, 0.74);
    expect(output.prepare).toHaveBeenCalledTimes(1);
    expect(output.play).not.toHaveBeenCalled();
    at(0, 0.76);
    at(0, 0.9);
    expect(output.play).toHaveBeenCalledTimes(1);
    at(1, 0.8);
    expect(output.play).toHaveBeenCalledTimes(2);
  });

  it('stays silent on realtime legs, which have no scheduled trip', () => {
    const { output, at } = setup({ ...trip('U7', 'Mönchfeld'), tripId: undefined });
    at(0, 0.9);
    expect(output.play).not.toHaveBeenCalled();
  });
});

it('trims the silence around a clip', () => {
  const samples = new Float32Array(1000);
  samples.fill(0.5, 400, 600);
  const { offsetS, durationS } = audibleRange(samples, 1000);
  expect(offsetS).toBeCloseTo(0.37);
  expect(durationS).toBeCloseTo(0.26);
});
