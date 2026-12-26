import type { DemoRoute } from '../../route';
import { transferLines, type LineGraph } from './transfers';
import type { AnnouncementProfile, AnnouncementSentence } from './types';

type Lang = AnnouncementSentence['lang'];

const TRANSFER = {
  de: { one: 'Zur Linie', many: 'Zu den Linien', and: 'und', suffix: 'bitte umsteigen.' },
  en: { one: 'For line', many: 'For lines', and: 'and', suffix: 'please change here.' }
} as const;

const EXIT = {
  de: { left: 'Bitte links aussteigen.', both: 'Ausstieg auf beiden Seiten möglich.' },
  en: { left: 'Exit left.', both: 'Exit on both sides.' }
} as const;

/** A sentence recorded as a single clip. */
export function phrase(id: string, lang: Lang, text: string): AnnouncementSentence {
  return { lang, clips: [`phrase.${id}.${lang}`], text };
}

function transferSentence(lines: string[], lang: Lang, clipMode: string): AnnouncementSentence {
  const words = TRANSFER[lang];
  const clips = lines.map((line) => `line.${clipMode}.${line.toLowerCase()}.${lang}`);
  if (lines.length > 1) clips.splice(-1, 0, `phrase.and.${lang}`);
  const list = lines.length > 1 ? `${lines.slice(0, -1).join(', ')} ${words.and} ${lines.at(-1)}` : lines[0];
  return {
    lang,
    clips: [
      `phrase.transfer-${lines.length > 1 ? 'plural' : 'singular'}-prefix.${lang}`,
      ...clips,
      `phrase.transfer-suffix.${lang}`
    ],
    text: `${lines.length > 1 ? words.many : words.one} ${list}${lang === 'en' ? ',' : ''} ${words.suffix}`
  };
}

/** Everything said on the approach to one stop, in speaking order. */
export function composeStopAnnouncement(
  route: DemoRoute, stopIndex: number, startIndex: number, graph: LineGraph, profile: AnnouncementProfile
): AnnouncementSentence[] {
  const { name } = route.stations[stopIndex];
  const id = profile.stationId(name);
  const englishName = profile.englishNames[id];
  const terminal = stopIndex === route.stations.length - 1;
  const lines = transferLines(route, stopIndex, startIndex, graph, profile.eventLines);
  const exit = profile.exitSide(name, route.line);

  const sentences: AnnouncementSentence[] = [];
  if (terminal) sentences.push(phrase('terminal', 'de', 'Endhaltestelle.'));
  sentences.push({ lang: 'de', clips: [`station.${id}.de`], text: name });
  if (englishName) sentences.push({ lang: 'en', clips: [`station.${id}.en`], text: englishName });
  if (lines.length) {
    sentences.push(transferSentence(lines, 'de', profile.lineClipMode));
    if (englishName) sentences.push(transferSentence(lines, 'en', profile.lineClipMode));
  }
  for (const message of profile.stationMessages) {
    if (message.stationId !== id) continue;
    if (message.withTransferTo && !lines.includes(message.withTransferTo)) continue;
    sentences.push(...message.sentences);
  }
  if (exit) {
    sentences.push(phrase(`exit-${exit}`, 'de', EXIT.de[exit]));
    if (englishName) sentences.push(phrase(`exit-${exit}`, 'en', EXIT.en[exit]));
  }
  if (terminal) sentences.push(phrase('terminal-alight', 'de', 'Bitte alle aussteigen.'));
  return sentences;
}
