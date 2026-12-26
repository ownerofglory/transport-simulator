/** One spoken sentence: recorded clips in order, plus the full text for speech synthesis. */
export type AnnouncementSentence = {
  lang: 'de' | 'en';
  clips: string[];
  text: string;
};

/** Extra sentences at a stop, optionally only when a given transfer is announced there. */
export type StationMessage = {
  stationId: string;
  withTransferTo?: string;
  sentences: AnnouncementSentence[];
};

/** A city's recorded voice and the local rules its stop announcements follow. */
export type AnnouncementProfile = {
  manifestUrl: string;
  /** Clip namespace of line names, as in `line.<lineClipMode>.u7.de`. */
  lineClipMode: string;
  stationId: (stationName: string) => string;
  /** English stop names by station id. Only these stops are also announced in English. */
  englishNames: Readonly<Record<string, string>>;
  /** Undefined where the exit side needs no announcement. */
  exitSide: (stationName: string, line: string) => 'left' | 'both' | undefined;
  /** Lines without a regular service, never offered as a transfer. */
  eventLines: readonly string[];
  stationMessages: readonly StationMessage[];
};
