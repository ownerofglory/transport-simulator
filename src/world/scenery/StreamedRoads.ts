import * as THREE from 'three';

type RoadProperties = Record<string, string | number | boolean | undefined>;
type SurfaceHeight = (lat: number, lon: number) => Promise<number>;

// Two-way widths. Mapped one-way carriageways carry only their own lanes.
const ROAD_WIDTH_M: Record<string, number> = {
  motorway: 15, trunk: 13, primary: 11, secondary: 9, tertiary: 7.5, minor: 6, service: 4.2, track: 3.4, path: 2.1
};
const ONE_WAY_WIDTH_M: Record<string, number> = { motorway: 11, trunk: 7.5, primary: 7, secondary: 6.5, tertiary: 5.5, minor: 5 };
const RAMP_WIDTH_M = 5;
const STEP_M = 12;
const HEIGHT_CELL_M = 20;
const LAT_M = 111_320;
const MAX_MITRE = 2;
const CAP_FACES = 6;

export function roadWidth(properties: RoadProperties): number {
  const roadClass = String(properties.class ?? '');
  const oneWay = ONE_WAY_WIDTH_M[roadClass];
  if (oneWay && isSet(properties.ramp)) return RAMP_WIDTH_M;
  if (oneWay && isOneWay(properties)) return oneWay;
  return ROAD_WIDTH_M[roadClass] ?? 0;
}

/** One line down the middle only makes sense where both directions share the road. */
export function hasCentreLine(properties: RoadProperties): boolean {
  return !isOneWay(properties) && !isSet(properties.ramp) && roadWidth(properties) >= 7;
}

export function isOneWay(properties: RoadProperties): boolean {
  return isSet(properties.oneway);
}

function isSet(value: string | number | boolean | undefined): boolean {
  return value === true || Number(value) === 1;
}

/** Adds points so that no piece is longer than `stepM`; coordinates are [lon, lat]. */
export function subdivideLine(line: number[][], stepM = STEP_M): number[][] {
  const result = line.slice(0, 1);
  for (let i = 1; i < line.length; i++) {
    const [lon0, lat0] = line[i - 1], [lon1, lat1] = line[i];
    const length = Math.hypot((lon1 - lon0) * LAT_M * Math.cos(lat0 * Math.PI / 180), (lat1 - lat0) * LAT_M);
    // Repeated points have no direction and would twist the strip.
    if (length < 0.05) continue;
    const pieces = Math.ceil(length / stepM);
    for (let j = 1; j <= pieces; j++) result.push([lon0 + (lon1 - lon0) * j / pieces, lat0 + (lat1 - lat0) * j / pieces]);
  }
  return result;
}

/**
 * Terrain samples jump from one 12 m pixel to the next, which would make steps in a road.
 * Blending a fixed grid removes them and still gives crossing roads the same height.
 * `smoothing` (0 to 1) can keep the exact height where a road has to meet the tracks.
 */
export function smoothedSurfaceHeight(surfaceHeight: SurfaceHeight, smoothing: (lat: number, lon: number) => number = () => 1): SurfaceHeight {
  const nodes = new Map<string, Promise<number>>();
  const cellLat = HEIGHT_CELL_M / LAT_M;
  return async (lat, lon) => {
    const share = smoothing(lat, lon);
    if (share <= 0) return surfaceHeight(lat, lon);
    // Whole-degree bands keep the grid identical in neighbouring tiles.
    const cellLon = cellLat / Math.cos(Math.floor(lat) * Math.PI / 180);
    const x = lon / cellLon, y = lat / cellLat;
    const ix = Math.floor(x), iy = Math.floor(y), u = x - ix, v = y - iy;
    const node = (nx: number, ny: number) => {
      const key = `${nx}/${ny}`;
      let height = nodes.get(key);
      if (!height) nodes.set(key, height = surfaceHeight(ny * cellLat, nx * cellLon));
      return height;
    };
    const [a, b, c, d] = await Promise.all([node(ix, iy), node(ix + 1, iy), node(ix, iy + 1), node(ix + 1, iy + 1)]);
    const smooth = (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v;
    return share >= 1 ? smooth : THREE.MathUtils.lerp(await surfaceHeight(lat, lon), smooth, share);
  };
}

/** A strip with an even width around bends and round ends that close the gaps between pieces. */
export function roadStrip(points: THREE.Vector3[], widthM: number, heightM: number): THREE.BufferGeometry {
  const vertices: number[] = [];
  const indices: number[] = [];
  const half = widthM / 2;
  const directions = points.slice(1).map((point, i) => {
    const dx = point.x - points[i].x, dz = point.z - points[i].z, length = Math.hypot(dx, dz) || 1;
    return { x: dx / length, z: dz / length };
  });
  points.forEach((point, i) => {
    const before = directions[Math.max(0, i - 1)], after = directions[Math.min(directions.length - 1, i)];
    let x = before.x + after.x, z = before.z + after.z;
    const length = Math.hypot(x, z);
    if (length < 1e-3) ({ x, z } = after);
    else { x /= length; z /= length; }
    const reach = half * Math.min(MAX_MITRE, 1 / Math.max(1e-3, x * after.x + z * after.z));
    vertices.push(point.x - z * reach, point.y + heightM, point.z + x * reach, point.x + z * reach, point.y + heightM, point.z - x * reach);
    if (i < points.length - 1) indices.push(i * 2, i * 2 + 2, i * 2 + 1, i * 2 + 1, i * 2 + 2, i * 2 + 3);
  });
  const cap = (point: THREE.Vector3, x: number, z: number) => {
    const first = vertices.length / 3;
    vertices.push(point.x, point.y + heightM, point.z);
    for (let i = 0; i <= CAP_FACES; i++) {
      const angle = Math.PI * i / CAP_FACES, along = Math.sin(angle) * half, across = Math.cos(angle) * half;
      vertices.push(point.x + x * along + z * across, point.y + heightM, point.z + z * along - x * across);
      if (i) indices.push(first, first + i + 1, first + i);
    }
  };
  if (directions.length) {
    cap(points[0], -directions[0].x, -directions[0].z);
    cap(points.at(-1)!, directions.at(-1)!.x, directions.at(-1)!.z);
  }
  // Roads are close to level, so one upward normal is enough and keeps joins free of shading seams.
  const normals = new Float32Array(vertices.length);
  for (let i = 1; i < normals.length; i += 3) normals[i] = 1;
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(vertices, 3));
  geometry.setAttribute('normal', new THREE.BufferAttribute(normals, 3));
  geometry.setIndex(indices);
  return geometry;
}
