import { memo, useMemo, useState } from 'react';
import type { DemoRoute } from '../../route';
import type { TransportMode, TransportModeDefinition } from '../../domain/transport';
import { Icon } from './icons';
import { Thumb } from './Thumb';
import { formatDistance, lineColors, searchLines, type LineEntry } from './rideNavigation';

/** Vehicle, line and stop. Every tap changes the running ride at once. */
export const RidePicker = memo(function RidePicker({
  cityId, modes, selectedMode, lines, route, opposite, stationIndex, onMode, onRoute, onStop
}: {
  cityId: string;
  modes: TransportModeDefinition[];
  selectedMode: TransportMode;
  lines: LineEntry[];
  route: DemoRoute;
  opposite: DemoRoute | undefined;
  stationIndex: number;
  onMode: (mode: TransportMode) => void;
  onRoute: (route: DemoRoute, stationIndex?: number) => void;
  /** Absent while a realtime journey runs, whose stops are fixed. */
  onStop?: (index: number) => void;
}) {
  const [query, setQuery] = useState('');
  const matches = useMemo(() => searchLines(lines, query), [lines, query]);
  const siblings = lines.find((entry) => entry.line === route.line)?.routes ?? [];
  // Some feeds name lines after their termini instead of numbering them.
  const longest = useMemo(() => Math.max(0, ...lines.map((entry) => entry.line.length)), [lines]);
  const lastIndex = route.stations.length - 1;
  const hereM = route.stations[stationIndex]?.distanceM ?? 0;
  const { background } = lineColors(route.color);

  return (
    <div className="xp-picker">
      {modes.length > 1 && (
        <section>
          <h2>Vehicle</h2>
          <div className="xp-modes">
            {modes.map((mode) => (
              <button key={mode.id} className="xp-tile" aria-pressed={mode.id === selectedMode} onClick={() => { setQuery(''); onMode(mode.id); }}>
                <Thumb city={cityId} mode={mode.id} view="chase" />
                <span>{mode.label}</span>
              </button>
            ))}
          </div>
        </section>
      )}
      <section>
        <div className="xp-picker-head">
          <h2>Line</h2>
          <input type="search" aria-label="Find a line or stop" placeholder="Find a line or stop" autoComplete="off"
            value={query} onChange={(event) => setQuery(event.target.value)} />
        </div>
        {matches.length > 0 ? (
          <div className="xp-lines" data-width={longest > 12 ? 'name' : longest > 4 ? 'wide' : undefined}>
            {matches.map((match) => (
              <button key={match.entry.line} style={lineColors(match.entry.color)} aria-pressed={match.entry.line === route.line}
                onClick={() => onRoute(match.route, match.stationIndex)}>{match.entry.line}</button>
            ))}
          </div>
        ) : <p>No line or stop matches</p>}
      </section>
      <section>
        <div className="xp-picker-head">
          <h2>Stops to {route.destination}</h2>
          {opposite && (
            <button className="xp-outline" onClick={() => onRoute(opposite)}><Icon name="swap" size={18} />Other way</button>
          )}
        </div>
        {siblings.length > 2 && (
          <select aria-label="Route variant" value={route.id}
            onChange={(event) => { const next = siblings.find((entry) => entry.id === event.target.value); if (next) onRoute(next); }}>
            {siblings.map((entry) => (
              <option key={entry.id} value={entry.id}>
                {entry.stations[0]?.name} to {entry.destination}, {entry.stations.length} stops
              </option>
            ))}
          </select>
        )}
        <ol className="xp-stops" style={{ '--line': background } as React.CSSProperties}>
          {route.stations.map((station, index) => (
            <li key={`${index}-${station.name}`} aria-current={index === stationIndex ? 'step' : undefined}>
              {/* A ride cannot start at its last stop. */}
              <button disabled={!onStop || index === lastIndex} onClick={() => onStop?.(index)}>
                <span className="xp-stop-dot" />
                <span className="xp-stop-name">{station.name}</span>
                <span className="xp-stop-note">
                  {index === stationIndex ? 'You are here' : index > stationIndex ? formatDistance(station.distanceM - hereM) : ''}
                </span>
              </button>
            </li>
          ))}
        </ol>
      </section>
    </div>
  );
});
