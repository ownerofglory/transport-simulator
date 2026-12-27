import { useState } from 'react';

/** City picture captured from the simulator by scripts/capture-thumbs.mjs. */
export function Thumb({ city }: { city: string }) {
  const [missing, setMissing] = useState(false);
  // A newly added city works without a picture until one is captured.
  if (missing) return <span className="xp-thumb" />;
  return <img className="xp-thumb" src={`/thumbs/${city}.webp`} alt="" loading="lazy" draggable={false} onError={() => setMissing(true)} />;
}
