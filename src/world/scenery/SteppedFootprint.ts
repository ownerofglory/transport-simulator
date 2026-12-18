import * as THREE from 'three';

// The Blender study consists of two wings. Compare both 180° orientations to
// the mapped footprint before substituting it for an irregular building.
export function steppedFootprintOrientation(ring: THREE.Vector3[], center: THREE.Vector3,
  axis: THREE.Vector3, width: number, depth: number): number | undefined {
  const normal = new THREE.Vector3(-axis.z, 0, axis.x);
  let same = 0, reversed = 0;
  for (let x = 0; x < 12; x++) for (let z = 0; z < 12; z++) {
    const u = (x + 0.5) / 12, v = (z + 0.5) / 12;
    const point = center.clone().addScaledVector(axis, (u - 0.5) * width).addScaledVector(normal, (v - 0.5) * depth);
    let inside = false;
    for (let i = 0, j = ring.length - 1; i < ring.length; j = i++) {
      const a = ring[i], b = ring[j];
      if ((a.z > point.z) !== (b.z > point.z) && point.x < (b.x - a.x) * (point.z - a.z) / (b.z - a.z) + a.x) inside = !inside;
    }
    if (inside === !(u < 0.625 && v < 1 / 3)) same++;
    if (inside === !(u > 0.375 && v > 2 / 3)) reversed++;
  }
  if (Math.max(same, reversed) / 144 < 0.9) return;
  return reversed > same ? Math.PI : 0;
}
