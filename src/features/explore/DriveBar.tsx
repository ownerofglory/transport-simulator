import type { SimulatorUiSnapshot } from '../simulation/SimulatorSnapshotStore';
import { DriverControls } from '../simulation/DriverControls';

/** Shown only while driving: the two hold controls and how the trip is going. */
export function DriveBar({ snapshot, onStop }: { snapshot: SimulatorUiSnapshot; onStop: () => void }) {
  const delta = Math.round(snapshot.timetableDeltaS);
  return (
    <section className="xp-drive" aria-label="Driving">
      <dl>
        <div><dt>Speed</dt><dd>{snapshot.speedKph} km/h</dd></div>
        <div><dt>Schedule</dt><dd>{delta === 0 ? 'On time' : `${Math.abs(delta)} s ${delta > 0 ? 'late' : 'early'}`}</dd></div>
        <div><dt>Score</dt><dd>{snapshot.driverScore}</dd></div>
      </dl>
      <DriverControls />
      <button className="xp-pill" onClick={onStop}>Stop driving</button>
    </section>
  );
}
