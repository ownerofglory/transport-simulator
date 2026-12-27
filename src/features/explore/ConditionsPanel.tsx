import type { ReactNode } from 'react';
import { useAppState } from '../../app/useAppState';
import type { Season, TrafficDensity } from '../../app/types';
import { Icon } from './icons';

const SEASONS: { value: Season; label: string }[] = [
  { value: 'spring', label: 'Spring' }, { value: 'summer', label: 'Summer' },
  { value: 'autumn', label: 'Autumn' }, { value: 'winter', label: 'Winter' }
];
const TRAFFIC: { value: TrafficDensity; label: string }[] = [
  { value: 'few', label: 'Quiet' }, { value: 'medium', label: 'Normal' }, { value: 'many', label: 'Busy' }
];

export function formatClock(hour: number): string {
  const minutes = Math.round(hour * 60) % (24 * 60);
  return `${String(Math.floor(minutes / 60)).padStart(2, '0')}:${String(minutes % 60).padStart(2, '0')}`;
}

export function localHour(): number {
  const now = new Date();
  return now.getHours() + now.getMinutes() / 60;
}

function Segments<T extends string>({ label, options, selected, onSelect }: {
  label: string;
  options: { value: T; label: string }[];
  selected: T;
  onSelect: (value: T) => void;
}) {
  return (
    <section>
      <h3>{label}</h3>
      <div className="xp-segments" role="group" aria-label={label}>
        {options.map((option) => (
          <button key={option.value} aria-pressed={option.value === selected} onClick={() => onSelect(option.value)}>{option.label}</button>
        ))}
      </div>
    </section>
  );
}

/** Time of day, season and street traffic; `children` adds weather and debug tools. */
export function ConditionsPanel({ onClose, onTitleTap, children }: {
  onClose: () => void;
  onTitleTap: () => void;
  children?: ReactNode;
}) {
  const { state, dispatch } = useAppState();
  const hour = state.selectedTime === 'auto' ? localHour() : state.selectedTime;
  return (
    <div className="xp-panel xp-conditions" role="dialog" aria-label="Time and season">
      <div className="xp-panel-head">
        <h2 onClick={onTitleTap}>Time and season{state.debugMode && <span className="debug-badge">debug</span>}</h2>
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
      <Segments label="Season" options={SEASONS} selected={state.selectedSeason} onSelect={(season) => dispatch({ type: 'season-selected', season })} />
      <Segments label="Street traffic" options={TRAFFIC} selected={state.selectedTrafficDensity} onSelect={(density) => dispatch({ type: 'traffic-density-selected', density })} />
      {children}
    </div>
  );
}
