import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { unpack, type SurveyModel } from './SurveyModels';

type Model = Omit<SurveyModel, 'placements'>;
/** Part, x, y, z in mm, yaw in mrad, width and height in percent, colour. */
const FIELDS = 8;
/** Height that marks the lower end of a foundation in the file. */
const DEEP_MM = -20_000;
const CELL_M = 110;
const NEAR_M = 90;
const FOG_M = 800;

type HouseData = {
  id: number;
  lat: number;
  lon: number;
  /** Outline corners in mm, west and north of the house's position. */
  ring: number[];
  /** Corners whose ground sets the height of the ground floor. */
  front: number[];
  shell: Model;
  parts: number[];
};
type StreetFile = {
  /** Shared parts. White surfaces take the colour of each copy. */
  parts: Record<string, Model>;
  /** Simple stand-in for each part seen from afar; null when it disappears. */
  far: Record<string, string | null>;
  colours: number[];
  houses: HouseData[];
};
export type StreetHouse = HouseData & { footprint: [lat: number, lon: number][] };
export type StreetHouses = { names: string[]; near: THREE.BufferGeometry[]; far: (THREE.BufferGeometry | undefined)[]; colours: THREE.Color[]; houses: StreetHouse[] };

export async function loadStreetHouses(url: string): Promise<StreetHouses> {
  const response = await fetch(url);
  if (!response.ok) throw new Error(`Missing street houses ${url}`);
  const body = response.headers.get('content-encoding') === 'gzip' ? response.body : response.body?.pipeThrough(new DecompressionStream('gzip'));
  if (!body) throw new Error(`Missing street houses body ${url}`);
  return readStreetHouses(await new Response(body).json());
}

export function readStreetHouses(file: StreetFile): StreetHouses {
  const names = Object.keys(file.parts);
  const near = names.map(name => unpack(file.parts[name]));
  return {
    names, near,
    far: names.map(name => file.far[name] ? near[names.indexOf(file.far[name]!)] : undefined),
    colours: file.colours.map(rgb => new THREE.Color().setRGB((rgb >> 16) / 255, (rgb >> 8 & 255) / 255, (rgb & 255) / 255)),
    houses: file.houses.map(house => ({ ...house, footprint: corners(house).map(([x, z]) =>
      [house.lat + z / 111_320, house.lon - x / (111_320 * Math.cos(house.lat * Math.PI / 180))]) }))
  };
}

const corners = ({ ring }: HouseData) => Array.from({ length: ring.length / 2 }, (_, i) => [ring[i * 2] / 1000, ring[i * 2 + 1] / 1000]);

/** A point inside a GeoJSON ring without its closing point, also for L- and U-shaped outlines. */
export function interiorPoint(ring: readonly number[][]): [lon: number, lat: number] {
  const [lon0, lat0] = ring[0];
  const points = ring.map(([lon, lat]) => new THREE.Vector2(lon - lon0, lat - lat0));
  let best = 0, centre: [number, number] = [lon0, lat0];
  for (const [i, j, k] of THREE.ShapeUtils.triangulateShape(points, [])) {
    const [a, b, c] = [points[i], points[j], points[k]];
    const area = Math.abs((b.x - a.x) * (c.y - a.y) - (c.x - a.x) * (b.y - a.y));
    if (area > best) [best, centre] = [area, [lon0 + (a.x + b.x + c.x) / 3, lat0 + (a.y + b.y + c.y) / 3]];
  }
  return centre;
}

/** Copies of one part share a mesh. Only its white surfaces take the instance colour, so glass and sashes keep theirs. */
function partMaterial() {
  const material = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.8, side: THREE.DoubleSide });
  material.onBeforeCompile = shader => {
    shader.vertexShader = shader.vertexShader.replace('#include <color_vertex>', `#include <color_vertex>
      #ifdef USE_INSTANCING_COLOR
        if (min(color.r, min(color.g, color.b)) < 0.999) vColor.rgb = color.rgb;
      #endif`);
  };
  material.customProgramCacheKey = () => 'street-house-part';
  return material;
}

const up = new THREE.Vector3(0, 1, 0);
type Copy = { matrix: THREE.Matrix4; colour: THREE.Color };

function bake(geometry: THREE.BufferGeometry, { matrix, colour }: Copy) {
  const result = geometry.clone().applyMatrix4(matrix);
  const colours = result.getAttribute('color');
  for (let i = 0; i < colours.count; i++) {
    if (Math.min(colours.getX(i), colours.getY(i), colours.getZ(i)) === 1) colours.setXYZ(i, colour.r, colour.g, colour.b);
  }
  return result;
}

/** Stands each house on the ground at its street front and ends its foundation just below the ground at every corner. */
export async function mountStreetHouses(street: StreetHouses, houses: readonly StreetHouse[],
  projectGeo: (lat: number, lon: number) => THREE.Vector3, surfaceHeight: (lat: number, lon: number) => Promise<number>): Promise<THREE.Group> {
  const group = new THREE.Group();
  group.name = 'Street houses';
  const cells = new Map<string, { shells: THREE.BufferGeometry[]; copies: Map<number, Copy[]> }>();
  const placed = await Promise.all(houses.map(async house => ({
    house, ground: await Promise.all(house.footprint.map(([lat, lon]) => surfaceHeight(lat, lon)))
  })));
  for (const { house, ground } of placed) {
    const origin = projectGeo(house.lat, house.lon);
    origin.y = house.front.reduce((sum, i) => sum + ground[i], 0) / house.front.length;
    const key = Math.floor(origin.x / CELL_M) + '/' + Math.floor(origin.z / CELL_M);
    if (!cells.has(key)) cells.set(key, { shells: [], copies: new Map() });
    const cell = cells.get(key)!;

    const bottom = new Map(ground.map((height, i) => [house.ring[i * 2] + '/' + house.ring[i * 2 + 1], Math.min(height - origin.y - 0.6, -0.3)]));
    const mm = house.shell.mm.slice();
    for (let i = 0; i < mm.length; i += 3) {
      if (mm[i + 1] === DEEP_MM) mm[i + 1] = Math.round((bottom.get(mm[i] + '/' + mm[i + 2]) ?? -0.6) * 1000);
    }
    cell.shells.push(unpack({ ...house.shell, mm }).translate(origin.x, origin.y, origin.z));

    for (let i = 0; i < house.parts.length; i += FIELDS) {
      const [part, x, y, z, yaw, width, height, colour] = house.parts.slice(i, i + FIELDS);
      if (!cell.copies.has(part)) cell.copies.set(part, []);
      cell.copies.get(part)!.push({
        matrix: new THREE.Matrix4().compose(new THREE.Vector3(x, y, z).divideScalar(1000).add(origin),
          new THREE.Quaternion().setFromAxisAngle(up, yaw / 1000), new THREE.Vector3(width / 100, height / 100, 1)),
        colour: street.colours[colour]
      });
    }
  }

  // Shadows from the back faces keep the lit walls free of stripes.
  const solid = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.88, side: THREE.DoubleSide, shadowSide: THREE.BackSide });
  const material = partMaterial();
  for (const { shells, copies } of cells.values()) {
    const shell = new THREE.Mesh(mergeGeometries(shells)!, solid);
    for (const geometry of shells) geometry.dispose();
    shell.name = 'Street houses · walls and roofs';
    shell.castShadow = shell.receiveShadow = true;
    group.add(shell);

    const near = new THREE.Group(), baked: THREE.BufferGeometry[] = [];
    for (const [part, list] of copies) {
      const mesh = new THREE.InstancedMesh(street.near[part], material, list.length);
      mesh.name = 'Street houses · ' + street.names[part];
      list.forEach(({ matrix, colour }, i) => {
        mesh.setMatrixAt(i, matrix);
        mesh.setColorAt(i, colour);
      });
      mesh.computeBoundingSphere();
      mesh.receiveShadow = true;
      near.add(mesh);
      const simple = street.far[part];
      if (simple) for (const copy of list) baked.push(bake(simple, copy));
    }
    shell.geometry.computeBoundingSphere();
    const { center, radius } = shell.geometry.boundingSphere!;
    const lod = new THREE.LOD();
    lod.name = 'Street houses · details';
    lod.position.copy(center);
    near.position.copy(center).negate();
    lod.addLevel(near, 0);
    if (baked.length) {
      const far = new THREE.Mesh(mergeGeometries(baked)!, solid);
      for (const geometry of baked) geometry.dispose();
      far.name = 'Street houses · distant details';
      far.position.copy(near.position);
      far.receiveShadow = true;
      lod.addLevel(far, NEAR_M + radius, 0.1);
    }
    lod.addLevel(new THREE.Group(), FOG_M + radius);
    group.add(lod);
  }
  return group;
}
