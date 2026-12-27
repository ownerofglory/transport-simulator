import { memo } from 'react';
import type { CameraMode } from '../../world/CameraController';

const VIEWS: { view: CameraMode; label: string; path: string }[] = [
  // A vehicle seen whole, from the side.
  { view: 'chase', label: 'Outside', path: 'M4.500 5h15A3.500 3.500 0 0 1 23 8.500V16a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2V8.500A3.500 3.500 0 0 1 4.500 5zM3.500 8v4H8V8zM10 8v8h4V8zM16 8v4h4.500V8zM1 20h22v2H1z' },
  // A passenger sitting.
  { view: 'passenger', label: 'Seat', path: 'M10 1.500a2.600 2.600 0 1 0 0 5.200 2.600 2.600 0 0 0 0-5.200zM8.500 8h3a1.500 1.500 0 0 1 1.500 1.500V13h3.500a2 2 0 0 1 2 2v7H16v-6H9.500A2.500 2.500 0 0 1 7 13.500v-4A1.500 1.500 0 0 1 8.500 8zM3 7h2.300v9.500a1.500 1.500 0 0 0 1.500 1.500H14v2.300H6.500A3.500 3.500 0 0 1 3 16.800z' },
  // The track ahead through the windscreen, above the desk.
  { view: 'cab', label: 'Cab', path: 'M5 2h14a2 2 0 0 1 2 1.700L23 15v5a2 2 0 0 1-2 2H3a2 2 0 0 1-2-2v-5L3 3.700A2 2 0 0 1 5 2zM5.200 4.500L3.600 13.500H8.300L11 4.500zM13 4.500L15.700 13.500H20.400L18.800 4.500zM11.600 6.500L9.500 13.500H14.500L12.400 6.500zM5 16.500v2.500h5v-2.500zM17 16a1.800 1.800 0 1 0 0 3.600 1.800 1.800 0 0 0 0-3.600z' }
];

export const ViewPicker = memo(function ViewPicker({ selected, onSelect }: {
  selected: CameraMode;
  onSelect: (view: CameraMode) => void;
}) {
  return (
    <div className="xp-views" role="group" aria-label="View">
      {VIEWS.map(({ view, label, path }) => (
        <button key={view} className="xp-tile" aria-pressed={selected === view} onClick={() => onSelect(view)}>
          <svg className="xp-icon" width="24" height="24" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path fillRule="evenodd" d={path} /></svg>
          <span>{label}</span>
        </button>
      ))}
    </div>
  );
});
