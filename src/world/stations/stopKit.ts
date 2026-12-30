import * as THREE from 'three';
import type { StationConfig } from '../../simulator/simulator-types';
import type { WorldLayerContext } from '../layers/WorldLayerContext';
import { loadGltfModel } from '../../engine/assets/gltfModel';

/** Where a mode finds its reusable stop parts and the list of which stop has which of them. */
export type StopKitSource = { modelUrl: string; stopsUrl: string };

/** Equipment of one stop, written by tools/assign-bus-stop-parts.py. */
export type StopDesign = {
  shelter?: 'glass' | 'arch' | 'timber' | 'solid';
  bench?: boolean;
  bin?: boolean;
  display?: boolean;
  raised?: boolean; // boarding kerb instead of an ordinary one
  tactile?: boolean;
  lamp?: boolean;
  advert?: boolean;
  roomM?: number; // free depth behind the kerb where houses stand close
};

export type StopDesigns = { attribution: string; designs: StopDesign[]; stops: Record<string, number>; room: Record<string, number> };

/** `x` is metres from the kerb away from the road, `along` is metres ahead of the middle of the bus. */
export type StopPart = { name: string; x: number; along: number; ground?: boolean };

// Clear of the bus body, whose lane centre is 1.65 m and side 2.9 m from the middle of the road.
const KERB_OFFSET_M = 3.1;
const PLATFORM_HALF_M = 10;
const KERB_TOP_M = 0.18; // of the kerb part itself
const RAISED_BASE_M = 0.2; // the road surface of the bus corridor
const PLAIN_BASE_M = 0.09; // leaves the paving just above the corridor's sidewalk
const MAST = { name: 'mast', x: 1.3, along: 8.4 };
const DISPLAY = { name: 'display', x: 1.6, along: 6.2 };
const BACK_M = 3.75; // line of the shelter's back wall
const SHELTER_ALONG_M = 2.5;
const WALL_GAP_M = 0.35;
// Below this a shelter would leave no way past to the bus doors.
const MIN_SHELTER_BACK_M = 2.6;
const MIN_BENCH_BACK_M = 1.6;
const SHELTER_HALF_M = { glass: 2.13, arch: 1.5, timber: 1.6, solid: 1.86 };

const UP = new THREE.Vector3(0, 1, 0);

export function stopDesignFor(data: StopDesigns, station: StationConfig): StopDesign | undefined {
  if (station.lat === undefined || station.lon === undefined) return undefined;
  const key = `${station.lat.toFixed(5)},${station.lon.toFixed(5)}`;
  const design: StopDesign | undefined = data.designs[data.stops[key]];
  return design && key in data.room ? { ...design, roomM: data.room[key] } : design;
}

export function stopParts(design: StopDesign): StopPart[] {
  const back = Math.min(BACK_M, (design.roomM ?? Infinity) - WALL_GAP_M);
  const shelter = back >= MIN_SHELTER_BACK_M ? design.shelter : undefined;
  const half = shelter ? SHELTER_HALF_M[shelter] : 1.2;
  const parts: StopPart[] = [mastOf(design)];
  for (let along = -PLATFORM_HALF_M + 0.5; along < PLATFORM_HALF_M; along++) {
    parts.push({ name: 'kerb', x: 0, along, ground: true });
    if (design.tactile) parts.push({ name: 'tactile-line', x: 0, along, ground: true });
  }
  parts.push({ name: 'kerb-start', x: 0, along: -PLATFORM_HALF_M - 0.5, ground: true });
  parts.push({ name: 'kerb-end', x: 0, along: PLATFORM_HALF_M + 0.5, ground: true });
  // Leads from the back of the pavement to the front door.
  if (design.tactile) parts.push({ name: 'tactile-field', x: 0, along: 7.3, ground: true });
  if (shelter) parts.push({ name: `shelter-${shelter}`, x: back, along: SHELTER_ALONG_M });
  if (design.bench && back >= MIN_BENCH_BACK_M) parts.push({ name: 'bench', x: back - 0.1, along: SHELTER_ALONG_M - 0.4 });
  if (design.bin) parts.push({ name: 'bin', x: Math.max(back - 0.2, 0.7), along: SHELTER_ALONG_M + half + 0.6 });
  if (design.advert && shelter) parts.push({ name: 'advert', x: back, along: SHELTER_ALONG_M - half - 0.4 });
  if (hasDisplay(design)) parts.push(DISPLAY);
  if (design.lamp && back >= MIN_BENCH_BACK_M) parts.push({ name: 'lamp', x: back, along: -5 });
  return parts;
}

const mastOf = (design: StopDesign): StopPart => ({ ...MAST, x: Math.min(MAST.x, Math.max(0.5, (design.roomM ?? Infinity) - 0.4)) });

const hasDisplay = (design: StopDesign) => Boolean(design.display) && (design.roomM ?? Infinity) >= DISPLAY.x + 0.2;

export async function loadStopKit(source: StopKitSource): Promise<{ data: StopDesigns; kit: THREE.Group }> {
  const [data, kit] = await Promise.all([
    fetch(source.stopsUrl).then(response => {
      if (!response.ok) throw new Error(`Stop list unavailable: ${source.stopsUrl}`);
      return response.json() as Promise<StopDesigns>;
    }),
    loadGltfModel(source.modelUrl)
  ]);
  return { data, kit };
}

/** Draws all given stops with one instanced mesh per part, however many stops there are. */
export function buildKitStops(
  ctx: WorldLayerContext, kit: THREE.Group, stops: { station: StationConfig; design: StopDesign }[]
): THREE.Group {
  const root = new THREE.Group();
  root.name = 'Kit stops';
  const placed = new Map<string, THREE.Matrix4[]>();
  const signs = new StopSigns(ctx.route.line, ctx.route.destination, stops.map(({ station }) => station.name));
  stops.forEach(({ station, design }, index) => {
    const baseM = design.raised ? RAISED_BASE_M : PLAIN_BASE_M;
    const place = (part: StopPart) => partMatrix(ctx, station.distanceM, part, part.name.startsWith('kerb') ? baseM : baseM + KERB_TOP_M);
    for (const part of stopParts(design)) {
      const matrices = placed.get(part.name) ?? [];
      matrices.push(place(part));
      placed.set(part.name, matrices);
    }
    signs.addName(index, place(mastOf(design)));
    if (hasDisplay(design)) signs.addDisplay(place(DISPLAY));
  });

  kit.updateMatrixWorld(true);
  for (const part of kit.children) {
    const matrices = placed.get(part.name);
    if (!matrices) continue;
    part.traverse(object => {
      if (!(object instanceof THREE.Mesh)) return;
      const mesh = new THREE.InstancedMesh(object.geometry, object.material, matrices.length);
      matrices.forEach((matrix, i) => mesh.setMatrixAt(i, matrix.clone().multiply(object.matrixWorld)));
      mesh.name = `Stop ${object.name}`;
      mesh.receiveShadow = true;
      mesh.castShadow = !/^(kerb|tactile)/.test(part.name) && !(object.material as THREE.Material).transparent;
      root.add(mesh);
    });
  }
  root.add(signs.build());
  return root;
}

function partMatrix(ctx: WorldLayerContext, centerM: number, part: StopPart, heightM: number): THREE.Matrix4 {
  const length = ctx.route.routeLengthM;
  const distance = centerM + part.along;
  const t = THREE.MathUtils.clamp(distance / length, 0, 1);
  const tangent = ctx.curve.getTangentAt(t).normalize();
  // A terminus platform reaches past the end of the line.
  const position = ctx.curve.getPointAt(t).addScaledVector(tangent, distance - t * length)
    .addScaledVector(ctx.normalAt(t), -(KERB_OFFSET_M + part.x));
  position.y += heightM;
  const left = new THREE.Vector3().crossVectors(UP, tangent).normalize();
  // Paving follows the slope of the road, furniture stands upright on it.
  const forward = part.ground ? tangent : new THREE.Vector3().crossVectors(left, UP).normalize();
  const up = new THREE.Vector3().crossVectors(forward, left);
  return new THREE.Matrix4().makeBasis(left, up, forward).setPosition(position);
}

const CELL = { width: 512, height: 264, columns: 4 };

/** Stop names and the departure text of a whole line in one texture and one draw call. */
class StopSigns {
  private readonly positions: number[] = [];
  private readonly uvs: number[] = [];
  private readonly rows: number;

  constructor(private readonly line: string, private readonly destination: string, private readonly names: string[]) {
    this.rows = Math.ceil((names.length + 1) / CELL.columns);
  }

  addName(index: number, at: THREE.Matrix4): void {
    this.addFaces(index + 1, at, { x: 0, y: 2.25, width: 0.6, height: 0.3, depth: 0.05 });
  }

  addDisplay(at: THREE.Matrix4): void {
    this.addFaces(0, at, { x: 0.57, y: 2.75, width: 0.8, height: 0.4, depth: 0.075 });
  }

  build(): THREE.Mesh {
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(this.positions, 3));
    geometry.setAttribute('uv', new THREE.Float32BufferAttribute(this.uvs, 2));
    const mesh = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({ map: this.texture() }));
    mesh.name = 'Stop signs';
    return mesh;
  }

  /** One face for each direction of travel. */
  private addFaces(cell: number, at: THREE.Matrix4, face: { x: number; y: number; width: number; height: number; depth: number }): void {
    const column = cell % CELL.columns, row = Math.floor(cell / CELL.columns);
    const corner = new THREE.Vector3();
    for (const side of [1, -1]) {
      for (const [u, v] of [[0, 0], [1, 0], [1, 1], [0, 0], [1, 1], [0, 1]]) {
        corner.set(face.x + side * (u - 0.5) * face.width, face.y + (v - 0.5) * face.height, side * face.depth).applyMatrix4(at);
        this.positions.push(corner.x, corner.y, corner.z);
        this.uvs.push((column + u) / CELL.columns, 1 - (row + 1 - v) / this.rows);
      }
    }
  }

  private texture(): THREE.CanvasTexture {
    const canvas = document.createElement('canvas');
    canvas.width = CELL.width * CELL.columns;
    canvas.height = CELL.height * this.rows;
    const pen = canvas.getContext('2d');
    if (!pen) throw new Error('Canvas 2D context not available');
    pen.textBaseline = 'middle';
    const write = (text: string, x: number, y: number, size: number, width: number) => {
      pen.font = `bold ${size}px Inter, Arial, sans-serif`;
      pen.fillText(text, x, y, width);
    };
    pen.fillStyle = '#07090b';
    pen.fillRect(0, 0, CELL.width, CELL.height);
    pen.fillStyle = '#ffae1a';
    write(this.line, 24, 80, 84, 130);
    write(this.destination, 170, 80, 56, 320);
    this.names.forEach((name, index) => {
      const x = ((index + 1) % CELL.columns) * CELL.width;
      const y = Math.floor((index + 1) / CELL.columns) * CELL.height;
      pen.fillStyle = '#f4f4ef';
      pen.fillRect(x, y, CELL.width, CELL.height);
      pen.fillStyle = '#14181a';
      write(name, x + 24, y + 70, 64, CELL.width - 48);
      pen.fillStyle = '#ffd800';
      pen.fillRect(x + 24, y + 140, 150, 96);
      pen.fillStyle = '#14181a';
      write(this.line, x + 40, y + 190, 72, 118);
    });
    const texture = new THREE.CanvasTexture(canvas);
    texture.colorSpace = THREE.SRGBColorSpace;
    texture.anisotropy = 8;
    return texture;
  }
}
