import { memo } from 'react';
import type { CameraMode } from '../../world/CameraController';
import { Thumb } from './Thumb';

const VIEWS: { view: CameraMode; label: string }[] = [
  { view: 'chase', label: 'Outside' },
  { view: 'passenger', label: 'Seat' },
  { view: 'cab', label: 'Cab' }
];

export const ViewPicker = memo(function ViewPicker({ cityId, mode, selected, onSelect }: {
  cityId: string;
  mode: string;
  selected: CameraMode;
  onSelect: (view: CameraMode) => void;
}) {
  return (
    <div className="xp-views" role="group" aria-label="View">
      {VIEWS.map(({ view, label }) => (
        <button key={view} className="xp-tile" aria-pressed={selected === view} onClick={() => onSelect(view)}>
          <Thumb city={cityId} mode={mode} view={view} />
          <span>{label}</span>
        </button>
      ))}
    </div>
  );
});
