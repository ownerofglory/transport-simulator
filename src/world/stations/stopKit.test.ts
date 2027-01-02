import { readFileSync } from 'node:fs';
import { gunzipSync } from 'node:zlib';
import * as THREE from 'three';
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { DemoRoute } from '../../route';
import { StationLayer } from '../layers/StationLayer';
import type { WorldLayerContext } from '../layers/WorldLayerContext';
import { loadGltfModel } from '../../engine/assets/gltfModel';
import { stopDesignFor, stopParts, type StopDesign, type StopDesigns } from './stopKit';

vi.mock('../../labels', () => ({ makeLabelTexture: () => new THREE.Texture() }));
vi.mock('../../engine/assets/gltfModel', () => ({ loadGltfModel: vi.fn() }));

const stops = JSON.parse(readFileSync('public/data/bus-stops.json', 'utf8')) as StopDesigns;
const routes = (JSON.parse(readFileSync('public/data/routes-bus.json', 'utf8')) as { routes: DemoRoute[] }).routes;
const trial = [['42', 'Erwin-Schoettle-Platz'], ['42', 'Schlossplatz'], ['384', 'Backnang ZOB']]
  .map(([line, end]) => routes.find(route => route.line === line && route.stations.at(-1)!.name === end)!);
const names = (design: StopDesign) => stopParts(design).map(part => part.name);

function kitPartNames(): string[] {
  const glb = gunzipSync(readFileSync('public/data/stations/bus-stop-kit.glb.gz'));
  const gltf = JSON.parse(glb.subarray(20, 20 + glb.readUInt32LE(12)).toString()) as { nodes: { name: string }[] };
  return gltf.nodes.map(node => node.name);
}

describe('Bus stop kit data', () => {
  it('covers every stop of the trial lines and credits OpenStreetMap', () => {
    for (const route of trial) for (const station of route.stations) expect(stopDesignFor(stops, station), station.name).toBeDefined();
    expect(stops.attribution).toContain('OpenStreetMap');
  });

  it('only asks for parts that the exported kit has', () => {
    const kit = new Set(kitPartNames());
    for (const design of stops.designs) for (const name of names(design)) expect(kit).toContain(name);
  });
});

describe('Bus stop layout', () => {
  const full: StopDesign = { shelter: 'glass', bench: true, bin: true, display: true, tactile: true, lamp: true, advert: true };

  it('leaves out what a stop does not have', () => {
    expect(new Set(names({}))).toEqual(new Set(['mast', 'kerb', 'kerb-start', 'kerb-end']));
    expect(names(full)).toEqual(expect.arrayContaining(['shelter-glass', 'bench', 'bin', 'display', 'tactile-field', 'lamp', 'advert']));
  });

  it('moves the shelter up to the wall and drops it where nobody could pass', () => {
    const shelterAt = (roomM?: number) => stopParts({ ...full, roomM }).find(part => part.name === 'shelter-glass')?.x;
    expect(shelterAt()).toBe(3.75);
    expect(shelterAt(3.4)).toBeCloseTo(3.05);
    expect(shelterAt(2)).toBeUndefined();
    expect(names({ ...full, roomM: 2 })).not.toContain('advert');
    expect(names({ ...full, roomM: 0 })).toContain('mast');
  });
});

describe('Bus stops in the world', () => {
  const route = trial[0];
  const kitOf = () => {
    const kit = new THREE.Group();
    for (const name of kitPartNames()) {
      const mesh = new THREE.Mesh(new THREE.BufferGeometry(), new THREE.MeshStandardMaterial());
      mesh.name = name;
      kit.add(mesh);
    }
    return kit;
  };
  const build = async (list: StopDesigns | undefined, withKit = true) => {
    vi.stubGlobal('fetch', async () => ({ ok: Boolean(list), json: async () => list }));
    const pen = { fillRect() {}, fillText() {} };
    vi.stubGlobal('document', { createElement: () => ({ getContext: () => pen }) });
    vi.mocked(loadGltfModel).mockResolvedValue(kitOf());
    const layer = new StationLayer({
      route, guidewayKind: 'bus', stationMarkers: [], normalAt: () => new THREE.Vector3(1, 0, 0),
      stopKit: withKit ? { modelUrl: 'kit', stopsUrl: 'stops' } : undefined,
      curve: new THREE.CatmullRomCurve3([new THREE.Vector3(), new THREE.Vector3(0, 0, route.routeLengthM)])
    } as unknown as WorldLayerContext);
    layer.build();
    await new Promise(resolve => setTimeout(resolve));
    return layer;
  };
  const generic = (layer: StationLayer) => layer.root.children.filter(child => child.name.startsWith('Bus stop ')).length;
  afterEach(() => { vi.unstubAllGlobals(); vi.restoreAllMocks(); });

  it('draws the whole line with one mesh per part, on the right-hand side of the road', async () => {
    const layer = await build(stops);
    expect(generic(layer)).toBe(0);
    const kit = layer.root.getObjectByName('Kit stops')!;
    expect(kit.children.length).toBeLessThan(20);
    const masts = kit.getObjectByName('Stop mast') as THREE.InstancedMesh;
    expect(masts.count).toBe(route.stations.length);
    const matrix = new THREE.Matrix4();
    masts.getMatrixAt(3, matrix);
    const position = new THREE.Vector3().setFromMatrixPosition(matrix);
    expect(position.x).toBeLessThan(-3.1);
    expect(position.z).toBeCloseTo(route.stations[3].distanceM + 8.4, 1);
    expect(matrix.determinant()).toBeCloseTo(1);
  });

  it('keeps the generic stop for stops, lines and cities without data', async () => {
    const [first, ...rest] = Object.entries(stops.stops);
    expect(rest.length).toBeGreaterThan(0);
    const some = await build({ ...stops, stops: Object.fromEntries([first, ...rest].filter((_, i) => i % 2)) });
    const masts = some.root.getObjectByName('Stop mast') as THREE.InstancedMesh;
    expect(generic(some)).toBeGreaterThan(0);
    expect(generic(some) + masts.count).toBe(route.stations.length);
    expect(generic(await build(stops, false))).toBe(route.stations.length);
  });

  it('falls back to the generic stops when the kit cannot be loaded', async () => {
    vi.spyOn(console, 'warn').mockImplementation(() => {});
    expect(generic(await build(undefined))).toBe(route.stations.length);
  });
});
