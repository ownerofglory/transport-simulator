import * as THREE from 'three';
import type { WorldLayerContext } from '../layers/WorldLayerContext';
import { enbwCityRouteSpan } from '../stations/styles/vvs/enbwCityLayout';
import { openStationOverheadSpans } from '../stations/styles/db/openStations';
import { surfaceStationOverheadSpans } from '../stations/styles/vvs/surfaceStations';
import { zackeStationOverheadSpans } from '../stations/styles/vvs/zackeStations';
import { bridgeDeckSpans } from './bridgeDecks';
import { APPROACH_M, type DetailSection } from './detailSection';

const SPAN_M = 27;
const SAMPLE_M = 4.5;
const CELL_M = 300;
const CONTACT_HEIGHT_M = 5.65;

// Keep the outdoor masts and conductors out of tunnel and hand-modelled sections.
export function overheadSpans(length: number, underground: (t: number) => boolean, section?: DetailSection, spanM = SPAN_M) {
  const count = Math.ceil(length / SAMPLE_M);
  const visible = (d: number) => d >= 0 && d <= length && !underground(d / length)
    && !(section && d >= section.startM - APPROACH_M && d <= section.endM + APPROACH_M);
  const spans: [number, number][] = [];
  let start: number | undefined;
  for (let i = 0; i <= count; i++) {
    const d = Math.min(length, i * SAMPLE_M);
    if (!visible(d)) {
      if (start !== undefined && d - SAMPLE_M - start >= SAMPLE_M) spans.push([start, d - SAMPLE_M]);
      start = undefined;
    } else if (start === undefined) start = d;
    else if (d - start >= spanM || i === count) {
      spans.push([start, d]);
      start = d;
    }
  }
  return spans;
}

export function buildOverheadLines(ctx: WorldLayerContext, root: THREE.Group, section?: DetailSection) {
  const length = ctx.route.routeLengthM;
  if (!(length > 0)) return;
  const contactHeight = ctx.overheadContactHeightM ?? CONTACT_HEIGHT_M;
  const cells = new Map<string, THREE.Matrix4[]>();
  const forward = new THREE.Vector3(0, 0, 1);
  const point = (d: number, lateral: number, height: number) => {
    const t = d / length;
    const p = ctx.curve.getPointAt(t).addScaledVector(ctx.normalAt(t), lateral);
    p.y += height;
    return p;
  };
  const beam = (a: THREE.Vector3, b: THREE.Vector3, thickness: number) => {
    const direction = b.clone().sub(a), midpoint = a.clone().add(b).multiplyScalar(0.5);
    const id = Math.floor(midpoint.x / CELL_M) + '/' + Math.floor(midpoint.z / CELL_M);
    if (!cells.has(id)) cells.set(id, []);
    cells.get(id)!.push(new THREE.Matrix4().compose(midpoint,
      new THREE.Quaternion().setFromUnitVectors(forward, direction.clone().normalize()),
      new THREE.Vector3(thickness, thickness, direction.length())));
  };
  // The feed keeps this sunken stop at grade. Its model brings its own contact line.
  const cutting = enbwCityRouteSpan(ctx.route, ctx.stationStyleId);
  const modelled = [...(cutting ? [cutting] : []), ...surfaceStationOverheadSpans(ctx.route, ctx.stationStyleId),
    ...openStationOverheadSpans(ctx.route, ctx.stationStyleId),
    ...(ctx.guidewayKind === 'zacke' ? zackeStationOverheadSpans(ctx.route) : [])];
  const enclosed = (t: number) => ctx.stationIsUnderground(t)
    || modelled.some(span => t * length >= span.startM && t * length <= span.endM);
  const spans = overheadSpans(length, enclosed, section, ctx.guidewayKind === 's-bahn' ? 45 : SPAN_M);
  const singleTrack = ctx.guidewayKind === 'zacke';
  const lanes = singleTrack ? [0] : [ctx.activeLaneOffsetM, ctx.oppositeLaneOffsetM];
  const masts = new Set<number>();
  const decks = bridgeDeckSpans(ctx.route);
  for (const [start, end] of spans) {
    for (const d of [start, end]) {
      if (masts.has(d)) continue;
      masts.add(d);
      const atStation = ctx.route.stations.some(s => Math.abs(s.distanceM - d) < 43);
      const spread = Math.max(0, ctx.laneOffsetAtT(d / length, ctx.oppositeLaneOffsetM) - ctx.oppositeLaneOffsetM);
      const offset = singleTrack ? (atStation ? 5.5 : 4.5) : (atStation ? 12.6 : 8.25) + spread;
      if (singleTrack) {
        beam(point(d, offset, -0.5), point(d, offset, 7.45), 0.16);
        beam(point(d, offset, 6.85), point(d, 0, 6.6), 0.09);
      } else if (decks.some(deck => d >= deck.startM && d <= deck.endM)) {
        // A bridge has no ground beside it, so its masts stand between the tracks.
        beam(point(d, 0, -0.3), point(d, 0, 7.45), 0.2);
        beam(point(d, ctx.activeLaneOffsetM, 6.6), point(d, ctx.oppositeLaneOffsetM, 6.6), 0.09);
      } else {
        for (const side of [-1, 1]) {
          beam(point(d, side * offset, -0.5), point(d, side * offset, 7.45), 0.16);
          beam(point(d, side * offset, 6.85), point(d, side * 5.8, 7.4), 0.09);
        }
        beam(point(d, -offset, 6.6), point(d, offset, 6.6), 0.055);
      }
      for (const lane of lanes) {
        const x = ctx.laneOffsetAtT(d / length, lane);
        beam(point(d, x, contactHeight), point(d, x, 6.6), 0.055);
      }
    }
    for (const lane of lanes) {
      const at = (d: number, h: number) => point(d, ctx.laneOffsetAtT(d / length, lane), h);
      const parts = Math.max(1, Math.ceil((end - start) / SAMPLE_M));
      for (let i = 0; i < parts; i++) {
        const a = THREE.MathUtils.lerp(start, end, i / parts), b = THREE.MathUtils.lerp(start, end, (i + 1) / parts);
        const sag = (j: number) => 6.6 - 0.54 * Math.sin(Math.PI * j / parts);
        beam(at(a, contactHeight), at(b, contactHeight), 0.045);
        beam(at(a, sag(i)), at(b, sag(i + 1)), 0.035);
        if (i === Math.floor(parts / 2)) beam(at(a, contactHeight), at(a, sag(i)), 0.035);
      }
    }
  }
  if (!cells.size) return;
  const geometry = new THREE.BoxGeometry(), material = new THREE.MeshStandardMaterial({ color: 0x4a5050, roughness: 0.8, metalness: 0.25 });
  for (const transforms of cells.values()) {
    const mesh = new THREE.InstancedMesh(geometry, material, transforms.length);
    transforms.forEach((transform, i) => mesh.setMatrixAt(i, transform));
    mesh.name = 'Stuttgart overhead lines';
    mesh.computeBoundingSphere();
    const lod = new THREE.LOD();
    lod.position.copy(mesh.boundingSphere!.center);
    mesh.position.copy(lod.position).negate();
    lod.addLevel(mesh, 0);
    lod.addLevel(new THREE.Group(), 800 + mesh.boundingSphere!.radius);
    root.add(lod);
  }
}
