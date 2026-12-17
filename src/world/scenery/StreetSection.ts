import * as THREE from 'three';
import type { WorldLayerContext } from '../layers/WorldLayerContext';
import { APPROACH_M, type DetailSection } from './detailSection';

class Batch {
  private transforms: THREE.Matrix4[] = [];
  private colors: THREE.Color[] = [];

  add(point: THREE.Vector3, size: THREE.Vector3, color: number, rotation = new THREE.Quaternion()) {
    this.transforms.push(new THREE.Matrix4().compose(point, rotation, size));
    this.colors.push(new THREE.Color(color));
  }

  beam(a: THREE.Vector3, b: THREE.Vector3, width: number, color: number) {
    const direction = b.clone().sub(a);
    this.add(a.clone().lerp(b, 0.5), new THREE.Vector3(width, width, direction.length()), color,
      new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, 1), direction.normalize()));
  }

  mount(root: THREE.Group, geometry: THREE.BufferGeometry, name: string) {
    // Keep the entire hillside out of a single draw and shadow pass.
    const cells = new Map<string, number[]>();
    this.transforms.forEach(({ elements }, i) => {
      const key = Math.floor(elements[12] / 200) + '/' + Math.floor(elements[14] / 200);
      if (!cells.has(key)) cells.set(key, []);
      cells.get(key)!.push(i);
    });
    const material = new THREE.MeshStandardMaterial({ roughness: 0.88, vertexColors: geometry.hasAttribute('color') });
    for (const indices of cells.values()) {
      const mesh = new THREE.InstancedMesh(geometry, material, indices.length);
      indices.forEach((index, i) => {
        mesh.setMatrixAt(i, this.transforms[index]);
        mesh.setColorAt(i, this.colors[index]);
      });
      mesh.name = name;
      mesh.castShadow = mesh.receiveShadow = true;
      mesh.computeBoundingSphere();
      const lod = new THREE.LOD();
      lod.position.copy(mesh.boundingSphere!.center);
      mesh.position.copy(lod.position).negate();
      lod.addLevel(mesh, 0);
      lod.addLevel(new THREE.Group(), 800 + mesh.boundingSphere!.radius);
      root.add(lod);
    }
  }
}

function foliage() {
  const shape = new THREE.IcosahedronGeometry(1, 2);
  const position = shape.getAttribute('position');
  const colors = [];
  for (let i = 0; i < position.count; i++) {
    const x = position.getX(i), y = position.getY(i), z = position.getZ(i);
    const noise = Math.sin(47 * x + 23 * y + 71 * z);
    const radius = 1 + noise * 0.21;
    position.setXYZ(i, x * radius, y * radius, z * radius);
    const light = 0.78 + y * 0.22 + noise * 0.18;
    colors.push(light, light, light);
  }
  shape.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  return shape;
}

function paving() {
  const canvas = document.createElement('canvas');
  canvas.width = canvas.height = 512;
  const ctx = canvas.getContext('2d')!;
  ctx.fillStyle = '#655f57';
  ctx.fillRect(0, 0, 512, 512);
  for (let row = 0; row < 32; row++) {
    for (let col = -1; col < 16; col++) {
      const l = 119 + Math.round(14 * Math.sin(row * 34 + col * 89));
      ctx.fillStyle = `rgb(${l + 6},${l + 4},${l})`;
      ctx.fillRect(col * 32 + row % 2 * 16, row * 16, 31, 15);
    }
  }
  const map = new THREE.CanvasTexture(canvas);
  map.wrapS = map.wrapT = THREE.RepeatWrapping;
  map.colorSpace = THREE.SRGBColorSpace;
  map.anisotropy = 4;
  return map;
}

export function buildStreetSection(ctx: WorldLayerContext, section: DetailSection, root: THREE.Group) {
  const { routeLengthM } = ctx.route;
  const start = Math.max(0, section.startM - APPROACH_M);
  const end = Math.min(routeLengthM, section.endM + APPROACH_M);
  const length = end - start;
  const stops = ctx.route.stations.map(s => s.distanceM).filter(d => d >= start && d <= end);
  const atPlatform = (d: number) => stops.some(stop => Math.abs(d - stop) < 43);
  const crossings = stops.flatMap(d => [d - 45, d + 45]).filter(d => d > section.startM && d < section.endM);
  const metal = new Batch(), crowns = new Batch(), trunks = new Batch();
  const spread = (d: number) => ctx.laneOffsetAtT(d / routeLengthM, ctx.oppositeLaneOffsetM) - ctx.oppositeLaneOffsetM;
  const point = (d: number, x: number, y: number) => {
    const t = d / routeLengthM;
    const p = ctx.curve.getPointAt(t).addScaledVector(ctx.normalAt(t), x);
    p.y += y;
    return p;
  };
  const strip = (offset: number, width: number, height: number, color: number, textured = false) => {
    const map = textured ? paving() : null;
    map?.repeat.set(width / 4, length / 4);
    const segments = Math.ceil(length);
    const geometry = ctx.makeRouteStrip(offset, width, start / routeLengthM, end / routeLengthM, segments, height);
    // Widen the centre paving and translate both verges around island platforms.
    const positions = geometry.getAttribute('position');
    for (let i = 0; i <= segments; i++) {
      const d = start + length * i / segments;
      const extra = spread(d);
      if (!extra) continue;
      const normal = ctx.normalAt(d / routeLengthM);
      for (const edge of [0, 1]) {
        const index = i * 2 + edge;
        const shift = Math.sign(offset || edge - 0.5) * extra;
        positions.setXYZ(index, positions.getX(index) + normal.x * shift, positions.getY(index), positions.getZ(index) + normal.z * shift);
      }
    }
    geometry.computeVertexNormals();
    if (width > 1) ctx.streetSurface?.add(geometry);
    const mesh = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({ color, map, roughness: 0.94 }));
    mesh.receiveShadow = true;
    root.add(mesh);
  };

  const onRoad = (d: number, x: number) => {
    if (!ctx.survey) return false;
    const p = point(d, x, 0);
    return ctx.streetSurface?.deckHeight(p.x, p.z) !== undefined;
  };
  strip(0, 8.6, 0.182, 0xe4ded4, true);
  for (const side of [-1, 1]) {
    if (!ctx.survey) {
      strip(side * 6.05, 3.5, 0.16, 0x53555a);
      strip(side * 7.7, 0.14, 0.18, 0xd8d4c4);
      strip(side * 9.18, 2.76, 0.24, 0xffffff, true);
      strip(side * 7.9, 0.2, 0.25, 0xc3bdb0);
    }
    // Retaining wall and pedestrian rail close the exposed edge on the slope.
    for (let d = start; d < end; d += 2.5) {
      if (atPlatform(d) || crossings.some(c => Math.abs(c - d - 1.25) < 3)) continue;
      const next = Math.min(end, d + 2.5);
      const x = side * (10.48 + spread(d));
      if (onRoad(d + 1.25, x)) continue;
      const nextX = side * (10.48 + spread(next));
      const a = point(d, x, 0.24), b = point(next, nextX, 0.24);
      const yaw = Math.atan2(b.x - a.x, b.z - a.z);
      if (Math.sin(d / 14 + side) > -0.5) {
        const shrub = point(d, x + side * 0.35, 0.48);
        crowns.add(shrub, new THREE.Vector3(0.78, 0.85 + 0.25 * Math.sin(d), 1.9),
          Math.sin(d) > 0 ? 0x426031 : 0x587539, new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw));
      }
      metal.add(a.clone().lerp(b, 0.5).add(new THREE.Vector3(0, -0.62, 0)), new THREE.Vector3(0.34, 1.15, a.distanceTo(b) + 0.06),
        0x928579, new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw));
      metal.beam(a, point(d, x, 1.26), 0.065, 0x475354);
      for (const y of [0.72, 1.26]) metal.beam(point(d, x, y), point(next, nextX, y), 0.065, 0x475354);
    }
    if (!ctx.survey) for (const crossing of crossings) {
      for (let i = 0; i < 5; i++) {
        const x = side * (4.62 + 0.69 * i + spread(crossing));
        const a = point(crossing - 1.6, x, 0.177), b = point(crossing + 1.6, x, 0.177);
        metal.add(a.clone().lerp(b, 0.5), new THREE.Vector3(0.38, 0.018, a.distanceTo(b)), 0xe9e5d7,
          new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().lookAt(b, a, new THREE.Vector3(0, 1, 0))));
      }
    }
    if (ctx.survey?.data.models?.streetTree) continue;
    for (let d = start + 6; d < end; d += 13) {
      const seed = Math.sin(d * 7.3 + side * 1.4);
      if (seed < -0.75 || atPlatform(d) || crossings.some(c => Math.abs(c - d) < 4)) continue;
      const x = side * (9.5 + spread(d) + seed * 0.45);
      if (onRoad(d, x)) continue;
      trunks.add(point(d, x, 1.94), new THREE.Vector3(0.19, 4.1, 0.19), 0x554638);
      for (let j = 0; j < 15; j++) {
        const a = j * 2.4 + seed;
        const radius = 1.65 * (1 - j / 18);
        const p = point(d, x + Math.cos(a) * radius, 4.4 + j * 0.21 + seed * 0.85);
        p.addScaledVector(ctx.curve.getTangentAt(d / routeLengthM), Math.sin(a) * radius);
        const size = 1.28 + Math.sin(j * 33 + d) * 0.5 + seed * 0.22;
        crowns.add(p, new THREE.Vector3(size, size * 1.24, size), [0x345233, 0x43643b, 0x52713f, 0x608045, 0x75914c][Math.floor(j / 3)]);
      }
    }
  }

  const bays = Math.ceil(length / 27);
  const steel = 0x41494b;
  for (let i = 0; i <= bays; i++) {
    const d = start + length * i / bays;
    const poleOffset = atPlatform(d) ? 12.6 : 8.25 + spread(d);
    const supports = [-1, 1].map(side => {
      let x = poleOffset;
      while (x < 15 && onRoad(d, side * x)) x += 0.5;
      return side * x;
    });
    for (const x of supports) {
      const side = Math.sign(x);
      metal.beam(point(d, x, -0.75), point(d, x, 7.45), 0.16, steel);
      metal.beam(point(d, x, 6.85), point(d, side * 6.5, 7.4), 0.09, steel);
      metal.beam(point(d, side * 6.5, 7.4), point(d, side * 5.55, 7.4), 0.23, 0xaaa99e);
    }
    metal.beam(point(d, supports[0], 6.6), point(d, supports[1], 6.6), 0.055, steel);
    for (const lane of [ctx.activeLaneOffsetM, ctx.oppositeLaneOffsetM]) {
      const contact = (s: number, y: number) => point(s, ctx.laneOffsetAtT(s / routeLengthM, lane), y);
      metal.beam(contact(d, 5.65), contact(d, 6.6), 0.055, steel);
      if (i === bays) continue;
      for (let j = 0; j < 6; j++) {
        const a = start + length * (i + j / 6) / bays;
        const b = start + length * (i + (j + 1) / 6) / bays;
        const sag = (k: number) => 6.6 - 0.54 * Math.sin(Math.PI * k / 6);
        metal.beam(contact(a, 5.65), contact(b, 5.65), 0.045, 0x342f2b);
        metal.beam(contact(a, sag(j)), contact(b, sag(j+1)), 0.035, steel);
        if (j === 3) metal.beam(contact(a, 5.65), contact(a, sag(j)), 0.035, steel);
      }
    }
  }
  metal.mount(root, new THREE.BoxGeometry(), 'Street lighting and overhead lines');
  if (!ctx.survey?.data.models?.streetTree) {
    trunks.mount(root, new THREE.CylinderGeometry(0.7, 1, 1, 8), 'Avenue trunks');
  }
  crowns.mount(root, foliage(), 'Avenue foliage');
}
