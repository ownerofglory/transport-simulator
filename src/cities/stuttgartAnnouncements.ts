import { phrase } from '../features/announcements/stopAnnouncement';
import type { AnnouncementProfile } from '../features/announcements/types';
import { catalogFor } from '../world/stations/catalogs';
import { isIslandLayout } from '../world/stations/trackLayout';

const STATION_IDS: Readonly<Record<string, string>> = { 'Hauptbf (A.-Klett-Pl.)': 'hauptbahnhof' };

/** Same ids as tools/build-stuttgart-audio-catalog.mjs gives the recordings. */
function stationId(name: string): string {
  return STATION_IDS[name] ?? name.toLowerCase()
    .replaceAll('ä', 'ae').replaceAll('ö', 'oe').replaceAll('ü', 'ue').replaceAll('ß', 'ss')
    .replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
}

/** Trains keep right, so an island platform between the tracks is always on the left. */
function exitSide(name: string, line: string): 'left' | 'both' | undefined {
  if (name === 'Pragsattel') return 'both';
  const station = catalogFor('vvs-stadtbahn')?.get(name);
  return isIslandLayout(station?.platform, station?.archetype) && !station?.platform?.sideLines?.includes(line)
    ? 'left' : undefined;
}

export const stuttgartStadtbahnAnnouncements: AnnouncementProfile = {
  manifestUrl: '/audio/stuttgart/stadtbahn/manifest.json',
  lineClipMode: 'stadtbahn',
  stationId,
  englishNames: { hauptbahnhof: 'Main station', 'flughafen-messe': 'Airport, Fair' },
  exitSide,
  // In the GTFS feed the U11 only has single-day trips, for events at NeckarPark.
  eventLines: ['U11'],
  stationMessages: [
    {
      stationId: 'hauptbahnhof',
      sentences: [phrase('main-station-interchange', 'de', 'Zu den Fernzügen, zur Regional- und S-Bahn, bitte umsteigen.')]
    },
    {
      stationId: 'bopser',
      withTransferTo: 'U6',
      sentences: [
        phrase('airport-transfer-u6', 'de', 'Zum Flughafen Messe bitte hier zur Linie U6 umsteigen.'),
        phrase('airport-transfer-u6', 'en', 'To the airport and the fair, please change here to line U6.')
      ]
    }
  ]
};
