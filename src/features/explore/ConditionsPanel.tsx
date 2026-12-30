import type { ReactNode } from 'react';
import { useAppState } from '../../app/useAppState';
import type { EventChoice, TrafficDensity } from '../../app/types';
import { Icon } from './icons';

const TRAFFIC: { value: TrafficDensity; label: string }[] = [
  { value: 'few', label: 'Quiet' }, { value: 'medium', label: 'Normal' }, { value: 'many', label: 'Busy' }
];
const EVENTS: { value: EventChoice; label: string }[] = [
  { value: 'auto', label: 'By date' }, { value: 'spring', label: 'Spring fair' }, { value: 'volksfest', label: 'Volksfest' },
  { value: 'match', label: 'Match day' }, { value: 'surprises', label: 'Surprises' }, { value: 'none', label: 'Off' }
];

export function formatClock(hour: number): string {
  const minutes = Math.round(hour * 60) % (24 * 60);
  return `${String(Math.floor(minutes / 60)).padStart(2, '0')}:${String(minutes % 60).padStart(2, '0')}`;
}

export function localHour(): number {
  const now = new Date();
  return now.getHours() + now.getMinutes() / 60;
}

function Segments<T extends string>({ label, options, selected, onSelect, wrap }: {
  label: string;
  options: { value: T; label: string }[];
  selected: T;
  onSelect: (value: T) => void;
  /** Three to a row, for more options than fit side by side. */
  wrap?: boolean;
}) {
  return (
    <section>
      <h3>{label}</h3>
      <div className={wrap ? 'xp-segments xp-segments-wrap' : 'xp-segments'} role="group" aria-label={label}>
        {options.map((option) => (
          <button key={option.value} aria-pressed={option.value === selected} onClick={() => onSelect(option.value)}>{option.label}</button>
        ))}
      </div>
    </section>
  );
}

/** Time of day and street traffic; `children` adds weather and debug tools. */
export function ConditionsPanel({ events = false, onClose, onTitleTap, children }: {
  /** Whether this city has festivals and surprises to choose from. */
  events?: boolean;
  onClose: () => void;
  onTitleTap: () => void;
  children?: ReactNode;
}) {
  const { state, dispatch } = useAppState();
  const hour = state.selectedTime === 'auto' ? localHour() : state.selectedTime;
  return (
    <div className="xp-panel xp-conditions" role="dialog" aria-label="Time and traffic">
      <div className="xp-panel-head">
        <h2 onClick={onTitleTap}>Time and traffic{state.debugMode && <span className="debug-badge">debug</span>}</h2>
        <button className="xp-round" aria-label="Close" title="Close" onClick={onClose}><Icon name="close" /></button>
      </div>
      <section>
        <div className="xp-clock">
          <label htmlFor="xp-hour">Time of day</label>
          <button className="xp-outline" aria-pressed={state.selectedTime === 'auto'} onClick={() => dispatch({ type: 'time-selected', time: 'auto' })}>Now</button>
          <output htmlFor="xp-hour">{formatClock(hour)}</output>
        </div>
        <input id="xp-hour" className="xp-sun" type="range" min={0} max={23.5} step={0.5} value={hour} aria-valuetext={formatClock(hour)}
          onChange={(event) => dispatch({ type: 'time-selected', time: Number(event.target.value) })} />
      </section>
      <Segments label="Street traffic" options={TRAFFIC} selected={state.selectedTrafficDensity} onSelect={(density) => dispatch({ type: 'traffic-density-selected', density })} />
      {events && <Segments label="City events" wrap options={EVENTS} selected={state.selectedEvents} onSelect={(choice) => dispatch({ type: 'events-selected', events: choice })} />}
      {children}
    </div>
  );
}
