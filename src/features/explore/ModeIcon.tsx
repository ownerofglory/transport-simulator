import { useId } from 'react';
import type { TransportMode } from '../../domain/transport';

// Monochrome pictograms on a 24-unit grid, filled with holes for the windows.
const BUS = 'M6 4h12a2 2 0 0 1 2 2v2h1.5v5H20v5h-1.5v2.5h-3V18h-7v2.5h-3V18H4v-5H2.5V8H4V6a2 2 0 0 1 2-2zM6 7v5.5h12V7zM7.3 14a1.2 1.2 0 1 0 0 2.4 1.2 1.2 0 0 0 0-2.4zM16.7 14a1.2 1.2 0 1 0 0 2.4 1.2 1.2 0 0 0 0-2.4z';
const RAILS = 'M8.3 19h2l-1.6 3.5h-2.2zM13.7 19h2l1.8 3.5h-2.2z';
const PICTOGRAMS: Record<string, string> = {
  bus: BUS,
  trolleybus: `M8 .5h1.6l1.4 3H9.4zM13 .5h1.6l1.4 3h-1.6z${BUS}`,
  // Slim front, one tall windscreen, pantograph.
  tram: `M8 1h8v1.5h-3.2V4H16a2.5 2.5 0 0 1 2.5 2.5V16a2 2 0 0 1-2 2h-9a2 2 0 0 1-2-2V6.5A2.5 2.5 0 0 1 8 4h3.2V2.5H8zM7.5 7v5.5h9V7zM11 14.2v1.6h2v-1.6z${RAILS}`,
  // Square front with a split windscreen and two headlights.
  rail: `M7 2h10a3 3 0 0 1 3 3v10.5a2.5 2.5 0 0 1-2.5 2.5h-11A2.5 2.5 0 0 1 4 15.5V5a3 3 0 0 1 3-3zM6 6v5.5h5.2V6zM12.8 6v5.5H18V6zM7.5 13.3a1.3 1.3 0 1 0 0 2.6 1.3 1.3 0 0 0 0-2.6zM16.5 13.3a1.3 1.3 0 1 0 0 2.6 1.3 1.3 0 0 0 0-2.6z${RAILS}`,
  // Domed roof, three small windows, one big headlight.
  oldtimer: `M7.5 2h9l1 1.5h2.5V6h-1.5v10a2 2 0 0 1-2 2h-9a2 2 0 0 1-2-2V6H4V3.5h2.5zM7.3 6.5V11h2.2V6.5zM10.9 6.5V11h2.2V6.5zM14.5 6.5V11h2.2V6.5zM12 12.5a1.9 1.9 0 1 0 0 3.8 1.9 1.9 0 0 0 0-3.8z${RAILS}`,
  // The rack between the rails.
  zacke: 'M8 1h8a2.5 2.5 0 0 1 2.5 2.5V13a2 2 0 0 1-2 2h-9a2 2 0 0 1-2-2V3.5A2.5 2.5 0 0 1 8 1zM7.5 4v5h9V4zM11 11v1.6h2V11zM2 22.5V19h2l1-2h2l1 2h2l1-2h2l1 2h2l1-2h2l1 2h2v3.5z',
  // A stepped car on its slope.
  funicular: 'M1.5 20.2L22.5 10.7V13.4L1.5 22.9zM3 9.3L9 6.6V4.5L15 1.8V3.9L21 1.2V9.3L3 17.4zM5 10.6V14.3L8 12.95V9.25zM10.5 8.1V11.8L13.5 10.45V6.75zM16 5.6V9.3L19 7.95V4.25z',
  cablebus: 'M1.5 4.7L22.5 1.5V3.5L13 4.95V8H16.5A3.5 3.5 0 0 1 20 11.5V18a4 4 0 0 1-4 4H8a4 4 0 0 1-4-4V11.5A3.5 3.5 0 0 1 7.5 8H11V5.25L1.5 6.7zM6 10.5V16h5.2V10.5zM12.8 10.5V16H18V10.5z',
  schwebebahn: 'M2 1.5h20V4H13.2V7H17a3 3 0 0 1 3 3v8.5a3.5 3.5 0 0 1-3.5 3.5h-9A3.5 3.5 0 0 1 4 18.5V10a3 3 0 0 1 3-3h3.8V4H2zM6 10v5.5h12V10zM7.5 17.3a1.2 1.2 0 1 0 0 2.4 1.2 1.2 0 0 0 0-2.4zM16.5 17.3a1.2 1.2 0 1 0 0 2.4 1.2 1.2 0 0 0 0-2.4z',
  // Runs on an elevated guideway.
  skytrain: 'M8 1h8a3 3 0 0 1 3 3v8.5a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V4a3 3 0 0 1 3-3zM7 4v5h10V4zM7.5 10.8v1.6h2.5v-1.6zM14 10.8v1.6h2.5v-1.6zM2 16h20v2.5h-7.5V23h-5v-4.5H2z',
  ferry: 'M10.5 2h3v3H17v5l4.5 1.7L19 18.5H5L2.5 11.7 7 10V5h3.5zM9 7v2.2l3-1.1 3 1.1V7zM2 20h20v2.2H2z'
};

// Modes known by a letter on the street rather than by a vehicle.
const LETTERS: Record<string, 'U' | 'S' | 'M'> = {
  stadtbahn: 'U', 's-bahn': 'S', metro: 'M',
  // Karlsruhe numbers its Stadtbahn S1, S2 and so on.
  'karlsruhe/stadtbahn': 'S'
};
const LETTER_PATHS = {
  U: 'M8 6.5v7a4 4 0 0 0 8 0v-7',
  S: 'M15.6 8.3C14.9 7 13.6 6.3 12 6.3c-2.1 0-3.6 1.1-3.6 2.8 0 3.9 7.4 1.9 7.4 5.8 0 1.7-1.6 2.8-3.8 2.8-1.8 0-3.2-.8-3.9-2.2',
  M: 'M7 17.3V7l5 7 5-7v10.3'
};
const ALIASES: Record<string, string> = { seilbahn: 'funicular' };

export function ModeIcon({ city, mode, size = 26 }: { city: string; mode: TransportMode; size?: number }) {
  const maskId = useId();
  const letter = LETTERS[`${city}/${mode}`] ?? LETTERS[mode];
  return (
    <svg className="xp-icon" width={size} height={size} viewBox="0 0 24 24" fill="currentColor" aria-hidden="true">
      {letter ? (
        <>
          <mask id={maskId}>
            <rect width="24" height="24" fill="#fff" />
            <path d={LETTER_PATHS[letter]} fill="none" stroke="#000" strokeWidth="2.8" />
          </mask>
          {letter === 'S' ? <circle cx="12" cy="12" r="11" mask={`url(#${maskId})`} />
            : <rect x="1.5" y="1.5" width="21" height="21" rx="3.5" mask={`url(#${maskId})`} />}
        </>
      ) : <path fillRule="evenodd" d={PICTOGRAMS[ALIASES[mode] ?? mode] ?? PICTOGRAMS.tram} />}
    </svg>
  );
}
