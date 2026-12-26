import type { AnnouncementOutput } from './StopAnnouncer';
import type { AnnouncementProfile, AnnouncementSentence } from './types';

const SENTENCE_GAP_S = 0.35;
const CLIP_GAP_S = 0.05;
const SILENCE = 0.01;
const EDGE_S = 0.03;

type Clip = { buffer: AudioBuffer; offsetS: number; durationS: number };

/** The audible part of a clip: recordings carry silence that would break up a sentence. */
export function audibleRange(samples: Float32Array, sampleRate: number): { offsetS: number; durationS: number } {
  let start = 0;
  let end = samples.length;
  while (start < end && Math.abs(samples[start]) < SILENCE) start++;
  while (end > start && Math.abs(samples[end - 1]) < SILENCE) end--;
  const edge = Math.round(EDGE_S * sampleRate);
  start = Math.max(0, start - edge);
  end = Math.min(samples.length, end + edge);
  return { offsetS: start / sampleRate, durationS: (end - start) / sampleRate };
}

/**
 * Plays announcements from recorded clips. A sentence with any clip missing
 * from the manifest is spoken whole by the browser's voice instead, so new
 * recordings take over as soon as the manifest lists them.
 */
export class AnnouncementPlayer implements AnnouncementOutput {
  private context: AudioContext | null = null;
  private readonly manifests = new Map<string, Promise<ReadonlyMap<string, string>>>();
  private readonly clips = new Map<string, Promise<Clip>>();
  private readonly sources = new Set<AudioBufferSourceNode>();
  // Bumped by every play/stop; an older playback sees the change and gives up.
  private generation = 0;
  private enabled = true;
  private paused = false;

  constructor() {
    // Browsers only allow sound after a user gesture.
    window.addEventListener('pointerdown', this.unlock, true);
    window.addEventListener('keydown', this.unlock, true);
  }

  private readonly unlock = (): void => {
    if (!window.AudioContext) return;
    this.context ??= new AudioContext();
    if (!this.paused && this.context.state === 'suspended') void this.context.resume().catch(() => {});
    // Chrome fills the voice list asynchronously after the first request.
    window.speechSynthesis?.getVoices();
  };

  setEnabled(enabled: boolean): void {
    this.enabled = enabled;
    if (!enabled) this.stop();
  }

  setPaused(paused: boolean): void {
    this.paused = paused;
    if (paused) {
      void this.context?.suspend().catch(() => {});
      window.speechSynthesis?.pause();
    } else {
      void this.context?.resume().catch(() => {});
      window.speechSynthesis?.resume();
    }
  }

  prepare(profile: AnnouncementProfile, sentences: AnnouncementSentence[]): void {
    if (!this.enabled || !this.context) return;
    for (const sentence of sentences) void this.loadSentence(profile, sentence);
  }

  play(profile: AnnouncementProfile, sentences: AnnouncementSentence[]): void {
    this.stop();
    if (this.enabled && this.context) void this.run(profile, sentences, this.generation);
  }

  stop(): void {
    this.generation++;
    for (const source of this.sources) source.stop();
    this.sources.clear();
    window.speechSynthesis?.cancel();
  }

  dispose(): void {
    this.stop();
    window.removeEventListener('pointerdown', this.unlock, true);
    window.removeEventListener('keydown', this.unlock, true);
    void this.context?.close().catch(() => {});
    this.context = null;
    this.clips.clear();
  }

  private async run(profile: AnnouncementProfile, sentences: AnnouncementSentence[], generation: number): Promise<void> {
    for (const sentence of sentences) {
      const clips = await this.loadSentence(profile, sentence);
      if (generation !== this.generation) return;
      await (clips ? this.playClips(clips) : this.speak(sentence));
      if (generation !== this.generation) return;
    }
  }

  /** Resolves to null when the sentence cannot be played from recordings. */
  private async loadSentence(profile: AnnouncementProfile, sentence: AnnouncementSentence): Promise<Clip[] | null> {
    try {
      const manifest = await this.loadManifest(profile.manifestUrl);
      const urls = sentence.clips.map((id) => manifest.get(id));
      if (urls.some((url) => !url)) return null;
      return await Promise.all(urls.map((url) => this.loadClip(url!)));
    } catch (error) {
      console.warn('Announcement clips unavailable', error);
      return null;
    }
  }

  private loadManifest(url: string): Promise<ReadonlyMap<string, string>> {
    return cached(this.manifests, url, async () => {
      const response = await fetch(url);
      if (!response.ok) throw new Error(`Could not fetch ${url}: ${response.status}`);
      const { clips } = await response.json() as { clips: { id: string; url: string }[] };
      return new Map(clips.map((clip) => [clip.id, clip.url]));
    });
  }

  private loadClip(url: string): Promise<Clip> {
    return cached(this.clips, url, async () => {
      const response = await fetch(url);
      if (!response.ok) throw new Error(`Could not fetch ${url}: ${response.status}`);
      const data = await response.arrayBuffer();
      if (!this.context) throw new Error('Announcement player is disposed');
      const buffer = await this.context.decodeAudioData(data);
      return { buffer, ...audibleRange(buffer.getChannelData(0), buffer.sampleRate) };
    });
  }

  private playClips(clips: Clip[]): Promise<void> {
    const context = this.context!;
    let at = context.currentTime + SENTENCE_GAP_S;
    let last!: AudioBufferSourceNode;
    for (const clip of clips) {
      const source = context.createBufferSource();
      source.buffer = clip.buffer;
      source.connect(context.destination);
      source.start(at, clip.offsetS, clip.durationS);
      source.addEventListener('ended', () => this.sources.delete(source));
      this.sources.add(source);
      at += clip.durationS + CLIP_GAP_S;
      last = source;
    }
    return new Promise((resolve) => last.addEventListener('ended', () => resolve()));
  }

  private speak({ lang, text }: AnnouncementSentence): Promise<void> {
    const synthesis = window.speechSynthesis;
    // Without a matching voice the text would be read with foreign pronunciation.
    const voices = synthesis?.getVoices().filter((voice) => voice.lang.toLowerCase().startsWith(lang)) ?? [];
    const voice = voices.find((entry) => entry.localService) ?? voices[0];
    if (!voice) return Promise.resolve();
    return new Promise((resolve) => {
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.voice = voice;
      utterance.lang = voice.lang;
      utterance.onend = () => resolve();
      utterance.onerror = () => resolve();
      synthesis.speak(utterance);
    });
  }
}

/** Shares one load per key; a failed load is dropped so the next stop can retry. */
function cached<T>(cache: Map<string, Promise<T>>, key: string, load: () => Promise<T>): Promise<T> {
  let entry = cache.get(key);
  if (!entry) {
    entry = load();
    cache.set(key, entry);
    entry.catch(() => cache.delete(key));
  }
  return entry;
}
