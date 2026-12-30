import * as THREE from 'three';
import type { DemoRoute } from './route';

// Import tools run this file directly in Node, so that they place stops on the very curve the app draws.
const CORNER_M = 8;
const MIN_CORNER_RAD = 0.05;

// Detects when generated local X coordinates need mirroring to match lon direction.
function inferredMirrorX(route: DemoRoute): boolean {
  const firstControl = route.controlPoints[0];
  const lastControl = route.controlPoints.at(-1);
  const firstGeo = route.geoPoints?.[0];
  const lastGeo = route.geoPoints?.at(-1);

  if (!firstControl || !lastControl || !firstGeo || !lastGeo) return false;

  const controlDx = lastControl[0] - firstControl[0];
  const geoDx = lastGeo[1] - firstGeo[1];

  // Ignore nearly vertical/noisy deltas that would make the sign check unstable.
  if (Math.abs(controlDx) < 1e-6 || Math.abs(geoDx) < 1e-9) return false;

  return Math.sign(controlDx) === Math.sign(geoDx);
}

/**
 * Keeps the shape and only turns its corners into bends. Averaging neighbours, as for thinned shapes, would drag
 * a corner tens of metres off the road where the next point is far away.
 */
function roundCorners(points: THREE.Vector3[]): THREE.Vector3[] {
  return points.flatMap((point, index) => {
    const before = points[index - 1], after = points[index + 1];
    if (!before || !after) return [point];
    const back = before.clone().sub(point), ahead = after.clone().sub(point);
    if (Math.PI - back.angleTo(ahead) < MIN_CORNER_RAD) return [point];
    const entry = point.clone().addScaledVector(back, Math.min(CORNER_M / back.length(), 1 / 3));
    const exit = point.clone().addScaledVector(ahead, Math.min(CORNER_M / ahead.length(), 1 / 3));
    return [entry, entry.clone().add(exit).multiplyScalar(0.25).addScaledVector(point, 0.5), exit];
  });
}

// Builds the smoothed Three.js curve used by vehicles, tracks, stations, and route geometry.
export function createRouteCurve(route: DemoRoute, options?: { mirrorX?: boolean }): THREE.CatmullRomCurve3 {
  const mirrorX = (options?.mirrorX ?? inferredMirrorX(route)) ? -1 : 1;
  let points = route.controlPoints.map(([x, y, z]) => new THREE.Vector3(x * mirrorX, y, z));

  if (route.shapeDetail === 'full') {
    points = roundCorners(points);
  } else {
    // Two light smoothing passes reduce jagged GTFS-derived XZ shapes without changing endpoints.
    // Y is excluded: elevation is already correctly set by terrain enrichment and must match surfaceHeightsM.
    for (let pass = 0; pass < 2; pass++) {
      points = points.map((point, index, source) => {
        if (index === 0 || index === source.length - 1) return point.clone();
        const blendedX = source[index - 1].x * 0.2 + point.x * 0.6 + source[index + 1].x * 0.2;
        const blendedZ = source[index - 1].z * 0.2 + point.z * 0.6 + source[index + 1].z * 0.2;
        return new THREE.Vector3(blendedX, point.y, blendedZ);
      });
    }
  }

  // Centripetal curves reduce loops/overshoot on tight route bends.
  const curve = new THREE.CatmullRomCurve3(points, false, 'centripetal');

  // Minimum 1200 divisions keeps distance mapping smooth on short routes; 12 per point scales with long routes.
  curve.arcLengthDivisions = Math.max(1200, points.length * 12);
  curve.updateArcLengths();

  return curve;
}
