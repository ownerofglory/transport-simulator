import { useState } from 'react';
import type { CameraMode } from '../../world/CameraController';

/** Picture captured from the simulator by scripts/capture-thumbs.mjs. */
export function Thumb({ city, mode, view }: { city: string; mode: string; view: CameraMode }) {
  const src = `/thumbs/${city}/${mode}-${view}.webp`;
  const [missing, setMissing] = useState<string | null>(null);
  // A newly added city or mode works without pictures until they are captured.
  if (missing === src) return <span className="xp-thumb" />;
  return <img className="xp-thumb" src={src} alt="" loading="lazy" draggable={false} onError={() => setMissing(src)} />;
}
