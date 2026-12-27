import { memo } from 'react';
import { Icon } from './icons';

const codeSize = (line: string) => (line.length > 5 ? 'xs' : line.length > 3 ? 'sm' : 'md');
const destinationSize = (name: string) => (name.length > 17 ? 'sm' : name.length > 12 ? 'md' : 'lg');

/** The vehicle's destination display; it is also the control for changing the ride. */
export const DestinationSign = memo(function DestinationSign({ line, destination, hint, open, canStep, onToggle, onStep }: {
  line: string;
  destination: string;
  hint: string;
  open: boolean;
  canStep: boolean;
  onToggle: () => void;
  onStep: (step: 1 | -1) => void;
}) {
  return (
    <div className="xp-sign">
      {canStep && <button className="xp-round" aria-label="Previous line" title="Previous line" onClick={() => onStep(-1)}><Icon name="previous" /></button>}
      <button className="xp-sign-face" aria-expanded={open} onClick={onToggle}>
        <span className="xp-sign-line" data-size={codeSize(line)}>{line}</span>
        <span className="xp-sign-text">
          <span className="xp-sign-destination" data-size={destinationSize(destination)}>{destination}</span>
          <span className="xp-sign-hint">{hint}</span>
        </span>
      </button>
      {canStep && <button className="xp-round" aria-label="Next line" title="Next line" onClick={() => onStep(1)}><Icon name="next" /></button>}
    </div>
  );
});
