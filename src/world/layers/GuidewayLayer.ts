import type { StationSpan } from '../stations/styles/vvs/cuttingStations';
import { vvsStationHallExtents } from '../stations/styles/vvs/vvsStationHallExtents';
import { buildOverheadLines } from '../scenery/OverheadLines';
import { buildStreetSection } from '../scenery/StreetSection';
import { layFlat, RoadTextures } from '../scenery/roadTextures';
import { APPROACH_M, type DetailSection } from '../scenery/detailSection';
import * as THREE from 'three';
import type { GuidewayKind } from '../../domain/transport';
import { BuilderRegistry } from '../../engine/builders/BuilderRegistry';
import { undergroundHallHalfLengthM } from '../stations/hallExtent';
import { buildTunnelBore, createTunnelMaterials, type TunnelMaterials } from '../tunnels/tunnelSection';
import type { WorldLayerContext } from './WorldLayerContext';

/** Builds the running way (rails, bus street, ferry channel, guideway) and tunnels. */
export class GuidewayLayer {
  /** All meshes go under this group; the world adds it to the scene. */
  readonly root = new THREE.Group();
  // Per-guideway track builders; unmapped kinds fall back to rail track.
  private readonly trackBuilders = new BuilderRegistry<GuidewayKind, () => void>()
    .register('bus', () => this.buildBusRouteStreet())
    .register('ferry', () => this.buildFerryRoutePath())
    .register('schwebebahn', () => this.buildSchwebebahnGuideway())
    .register('zacke', () => this.buildMountainRailwayTrack())
    .register('seilbahn', () => this.buildMountainRailwayTrack());

  // Shared across every bore on the route so the concrete texture is built
  // once; TransitWorld disposes it with the rest of the scene graph.
  private readonly tunnelRoot = new THREE.Group();
  private readonly replacementSpans = new Map<number, StationSpan>();
  private tunnelMaterials: TunnelMaterials | null = null;
  // Lazily built arc-length parameter per control point.
  private controlPointArcT: number[] | null = null;

  constructor(private readonly ctx: WorldLayerContext, private readonly section?: DetailSection) {}

  build(): void {
    this.buildTrack();
    this.root.add(this.tunnelRoot);
    this.buildTunnels();
    if (this.section) buildStreetSection(this.ctx, this.section, this.root);
    if (this.ctx.overheadLines) buildOverheadLines(this.ctx, this.root, this.section);
  }

  replaceTunnelSpan(centerM: number, span: StationSpan): void {
    const current = this.replacementSpans.get(centerM);
    if (current?.startM === span.startM && current.endM === span.endM) return;
    this.replacementSpans.set(centerM, span);
    this.tunnelRoot.traverse(object => {
      if (object instanceof THREE.Mesh) object.geometry.dispose();
    });
    this.tunnelRoot.clear();
    this.buildTunnels();
  }

  private buildTrack(): void {
    (this.trackBuilders.resolveOptional(this.ctx.guidewayKind) ?? (() => this.buildRailTrack()))();
  }

  private buildRailTrack(): void {
    const railMaterial = new THREE.MeshPhysicalMaterial({ color: 0x7f858a, metalness: 0.86, roughness: 0.22, clearcoat: 0.12, clearcoatRoughness: 0.08, envMapIntensity: 1.05 });
    const sleeperMaterial = new THREE.MeshStandardMaterial({ color: 0x453429, roughness: 0.85 });
    const ballastMaterial = createBallastMaterial(this.ctx.route.routeLengthM);
    const trackSegments = THREE.MathUtils.clamp(Math.ceil(this.ctx.route.routeLengthM / 10), 480, 5000);

    for (const trackOffset of [this.ctx.activeLaneOffsetM, this.ctx.oppositeLaneOffsetM]) {
      const ballast = new THREE.Mesh(this.ctx.makeTrackStrip(trackOffset, 4.5, trackSegments), ballastMaterial);
      ballast.receiveShadow = true;
      this.root.add(ballast);

      for (const railOffset of [-this.ctx.railGaugeM / 2, this.ctx.railGaugeM / 2]) {
        // Lane-aware so both rails follow the track out around an island stop.
        const points = this.ctx.offsetCurvePointsAt(
          (t) => this.ctx.laneOffsetAtT(t, trackOffset) + railOffset,
          trackSegments,
          0.22
        );
        const railCurve = new THREE.CatmullRomCurve3(points, false, 'centripetal');
        const rail = new THREE.Mesh(new THREE.TubeGeometry(railCurve, trackSegments, 0.08, 8), railMaterial);
        rail.castShadow = true;
        this.root.add(rail);
      }
    }

    const sleeperGeo = new THREE.BoxGeometry(this.ctx.guidewayKind === 's-bahn' ? 2.65 : 3.2, 0.15, 0.55);
    const sleeperCount = THREE.MathUtils.clamp(Math.ceil(this.ctx.route.routeLengthM / 8), 240, 4000);
    for (const trackOffset of [this.ctx.activeLaneOffsetM, this.ctx.oppositeLaneOffsetM]) {
      const sleepers = new THREE.InstancedMesh(sleeperGeo, sleeperMaterial, sleeperCount);
      const matrix = new THREE.Matrix4();
      const rotation = new THREE.Quaternion();
      let count = 0;
      for (let i = 0; i < sleeperCount; i++) {
        const t = i / Math.max(1, sleeperCount - 1);
        const distanceM = t * this.ctx.route.routeLengthM;
        if (this.section && distanceM >= this.section.startM - APPROACH_M && distanceM <= this.section.endM + APPROACH_M) continue;
        const p = this.ctx.curve
          .getPointAt(t)
          .add(this.ctx.normalAt(t).multiplyScalar(this.ctx.laneOffsetAtT(t, trackOffset)));
        const tangent = this.ctx.curve.getTangentAt(t).normalize();
        const yaw = Math.atan2(tangent.x, tangent.z);
        rotation.setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw + Math.PI / 2);
        matrix.compose(p.add(new THREE.Vector3(0, 0.08, 0)), rotation, new THREE.Vector3(1, 1, 1));
        sleepers.setMatrixAt(count++, matrix);
      }
      sleepers.count = count;
      sleepers.instanceMatrix.needsUpdate = true;
      sleepers.receiveShadow = true;
      sleepers.name = 'Curve-aligned sleepers';
      this.root.add(sleepers);
    }
  }

  private buildMountainRailwayTrack(): void {
    const rail = new THREE.MeshStandardMaterial({ color: 0x858b8e, metalness: 0.72, roughness: 0.3 });
    const sleeper = new THREE.MeshStandardMaterial({ color: 0x493a2d, roughness: 0.9 });
    const rack = new THREE.MeshStandardMaterial({ color: 0x555b5e, metalness: 0.65, roughness: 0.4 });
    const ballast = new THREE.Mesh(this.ctx.makeTrackStrip(0, 3.1, 220), new THREE.MeshStandardMaterial({ color: 0x66645f, roughness: 1 }));
    this.root.add(ballast);
    for (const offset of [-0.5, 0.5]) {
      const line = new THREE.CatmullRomCurve3(this.ctx.offsetCurvePoints(offset, 240, 0.22));
      this.root.add(new THREE.Mesh(new THREE.TubeGeometry(line, 240, 0.07, 7), rail));
    }
    const count = Math.max(80, Math.min(520, Math.floor(this.ctx.route.routeLengthM / (this.ctx.guidewayKind === 'zacke' ? 1.4 : 2.5))));
    const bars = new THREE.InstancedMesh(
      new THREE.BoxGeometry(this.ctx.guidewayKind === 'zacke' ? 1.05 : 2.15, 0.12, 0.22),
      this.ctx.guidewayKind === 'zacke' ? rack : sleeper,
      count
    );
    const matrix = new THREE.Matrix4();
    const rotation = new THREE.Quaternion();
    for (let index = 0; index < count; index++) {
      const t = index / Math.max(1, count - 1);
      const point = this.ctx.curve.getPointAt(t).add(new THREE.Vector3(0, 0.13, 0));
      const tangent = this.ctx.curve.getTangentAt(t).normalize();
      rotation.setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.atan2(tangent.x, tangent.z) + Math.PI / 2);
      matrix.compose(point, rotation, new THREE.Vector3(1, 1, 1));
      bars.setMatrixAt(index, matrix);
    }
    bars.name = this.ctx.guidewayKind === 'zacke' ? 'Zacke center rack' : 'Seilbahn sleepers';
    bars.instanceMatrix.needsUpdate = true;
    this.root.add(bars);
    if (this.ctx.guidewayKind === 'seilbahn') {
      const cableCurve = new THREE.CatmullRomCurve3(this.ctx.offsetCurvePoints(0, 240, 0.34));
      const cable = new THREE.Mesh(new THREE.TubeGeometry(cableCurve, 240, 0.035, 5), rack);
      cable.name = 'Funicular haul cable';
      this.root.add(cable);
    }
  }

  private buildSchwebebahnGuideway(): void {
    const steel = new THREE.MeshStandardMaterial({ color: 0x7b858c, roughness: 0.42, metalness: 0.65 });
    const darkSteel = new THREE.MeshStandardMaterial({ color: 0x4c565d, roughness: 0.46, metalness: 0.55 });
    const deck = new THREE.MeshStandardMaterial({ color: 0x9aa1a5, roughness: 0.56, metalness: 0.32 });

    for (const offset of [this.ctx.activeLaneOffsetM, this.ctx.oppositeLaneOffsetM]) {
      const beam = new THREE.Mesh(this.ctx.makeRouteStrip(offset, 0.8, 0, 1, 420, 2.55), steel);
      beam.name = 'Schwebebahn running beam';
      beam.castShadow = true;
      this.root.add(beam);

      const rail = new THREE.Mesh(this.ctx.makeRouteStrip(offset, 0.16, 0, 1, 420, 2.84), darkSteel);
      rail.name = 'Schwebebahn upper guide rail';
      this.root.add(rail);
    }

    const maintenanceWalkway = new THREE.Mesh(this.ctx.makeRouteStrip(0, 4.2, 0, 1, 360, 2.2), deck);
    maintenanceWalkway.name = 'Schwebebahn maintenance deck';
    maintenanceWalkway.receiveShadow = true;
    this.root.add(maintenanceWalkway);

    const supportCount = THREE.MathUtils.clamp(Math.ceil(this.ctx.route.routeLengthM / 18), 32, 1200);
    const columns = new THREE.InstancedMesh(new THREE.BoxGeometry(0.38, 1, 0.38), steel, supportCount * 2);
    const crossheads = new THREE.InstancedMesh(new THREE.BoxGeometry(3.9, 0.28, 0.7), darkSteel, supportCount);
    const matrix = new THREE.Matrix4();
    const rotation = new THREE.Quaternion();
    const identity = new THREE.Vector3(1, 1, 1);
    const columnScale = new THREE.Vector3(1, 1, 1);

    for (let index = 0; index < supportCount; index++) {
      const t = index / Math.max(1, supportCount - 1);
      const center = this.ctx.curve.getPointAt(t);
      const tangent = this.ctx.curve.getTangentAt(t).normalize();
      const yaw = Math.atan2(tangent.x, tangent.z);
      const groundY = this.ctx.surfaceHeightAt(t);
      const columnHeight = Math.max(4.5, center.y - groundY + 2.5);
      rotation.setFromAxisAngle(new THREE.Vector3(0, 1, 0), yaw);

      for (const [columnIndex, offset] of [this.ctx.activeLaneOffsetM, this.ctx.oppositeLaneOffsetM].entries()) {
        const position = center.clone().add(this.ctx.normalAt(t).multiplyScalar(offset));
        position.y = groundY + columnHeight / 2;
        columnScale.set(1, columnHeight, 1);
        matrix.compose(position, rotation, columnScale);
        columns.setMatrixAt(index * 2 + columnIndex, matrix);
      }

      const crossheadPosition = center.clone().add(new THREE.Vector3(0, 2.48, 0));
      matrix.compose(crossheadPosition, rotation, identity);
      crossheads.setMatrixAt(index, matrix);
    }

    columns.instanceMatrix.needsUpdate = true;
    columns.castShadow = true;
    columns.receiveShadow = true;
    columns.name = 'Schwebebahn support columns';
    this.root.add(columns);

    crossheads.instanceMatrix.needsUpdate = true;
    crossheads.castShadow = true;
    crossheads.receiveShadow = true;
    crossheads.name = 'Schwebebahn support crossheads';
    this.root.add(crossheads);
  }

  private buildBusRouteStreet(): void {
    // The same surfaces as the mapped streets that join this one.
    const textures = new RoadTextures();
    const asphaltMaterial = new THREE.MeshStandardMaterial({
      color: 0x6c6d6b,
      map: textures.asphalt,
      roughness: 0.92,
      polygonOffset: true,
      polygonOffsetFactor: -2,
      polygonOffsetUnits: -2
    });
    const sidewalkMaterial = new THREE.MeshStandardMaterial({
      color: 0xb4b3ad,
      map: textures.paving,
      roughness: 0.96,
      polygonOffset: true,
      polygonOffsetFactor: -1
    });
    sidewalkMaterial.addEventListener('dispose', () => textures.dispose());
    const kerbMaterial = new THREE.MeshStandardMaterial({ color: 0xb9b7b0, roughness: 0.9, polygonOffset: true, polygonOffsetFactor: -1 });
    const markingMaterial = new THREE.MeshStandardMaterial({ color: 0xe4e4de, roughness: 0.75, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 });

    // Short enough to follow a street corner on lines of any length.
    const segments = Math.max(420, Math.ceil(this.ctx.route.routeLengthM / 5));
    const street = new THREE.Mesh(layFlat(this.ctx.makeRouteStrip(0, 9.2, 0, 1, segments, 0.2)), asphaltMaterial);
    street.name = `GTFS bus street corridor ${this.ctx.route.line}`;
    street.receiveShadow = true;
    street.renderOrder = 2;
    this.root.add(street);

    for (const side of [-1, 1]) {
      const sidewalk = new THREE.Mesh(layFlat(this.ctx.makeRouteStrip(side * 5.56, 1.98, 0, 1, segments, 0.24)), sidewalkMaterial);
      sidewalk.name = `Bus corridor sidewalk ${side}`;
      sidewalk.receiveShadow = true;
      sidewalk.renderOrder = 1;
      this.root.add(sidewalk);

      const kerb = new THREE.Mesh(this.ctx.makeRouteStrip(side * 4.495, 0.15, 0, 1, segments, 0.24), kerbMaterial);
      kerb.name = `Bus corridor kerb ${side}`;
      kerb.receiveShadow = true;
      kerb.renderOrder = 1;
      this.root.add(kerb);
    }

    // 3 m dashes with 6 m gaps, as on German streets in town.
    const dashCount = THREE.MathUtils.clamp(Math.floor(this.ctx.route.routeLengthM / 9), 24, 4000);
    const markings = new THREE.InstancedMesh(new THREE.BoxGeometry(0.12, 0.012, 3), markingMaterial, dashCount);
    const matrix = new THREE.Matrix4();
    const rotation = new THREE.Quaternion();
    for (let index = 0; index < dashCount; index++) {
      const t = (index + 0.5) / dashCount;
      const position = this.ctx.curve.getPointAt(t).add(new THREE.Vector3(0, 0.21, 0));
      const tangent = this.ctx.curve.getTangentAt(t).normalize();
      rotation.setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.atan2(tangent.x, tangent.z));
      matrix.compose(position, rotation, new THREE.Vector3(1, 1, 1));
      markings.setMatrixAt(index, matrix);
    }
    markings.name = 'GTFS bus corridor center markings';
    markings.instanceMatrix.needsUpdate = true;
    markings.renderOrder = 3;
    this.root.add(markings);
  }

  private buildFerryRoutePath(): void {
    const wakeMaterial = new THREE.MeshStandardMaterial({
      color: 0xd4e8ef,
      roughness: 0.24,
      emissive: 0x5b9cc0,
      emissiveIntensity: 0.25,
      transparent: true,
      opacity: 0.72
    });
    const channelMaterial = new THREE.MeshStandardMaterial({
      color: 0x76b3cd,
      roughness: 0.42,
      transparent: true,
      opacity: 0.28
    });
    const path = new THREE.Mesh(this.ctx.makeRouteStrip(0, 10.5, 0, 1, 320, 0.18), channelMaterial);
    path.name = `Ferry route channel ${this.ctx.route.line}`;
    path.renderOrder = 1;
    this.root.add(path);

    const wakeCount = THREE.MathUtils.clamp(Math.floor(this.ctx.route.routeLengthM / 55), 18, 220);
    const wakes = new THREE.InstancedMesh(new THREE.BoxGeometry(0.18, 0.04, 7.5), wakeMaterial, wakeCount);
    const matrix = new THREE.Matrix4();
    const rotation = new THREE.Quaternion();
    for (let index = 0; index < wakeCount; index++) {
      const t = (index + 0.5) / wakeCount;
      const position = this.ctx.curve.getPointAt(t).add(new THREE.Vector3(0, 0.24, 0));
      const tangent = this.ctx.curve.getTangentAt(t).normalize();
      rotation.setFromAxisAngle(new THREE.Vector3(0, 1, 0), Math.atan2(tangent.x, tangent.z));
      matrix.compose(position, rotation, new THREE.Vector3(1, 1, 1));
      wakes.setMatrixAt(index, matrix);
    }
    wakes.instanceMatrix.needsUpdate = true;
    wakes.renderOrder = 2;
    wakes.name = 'Ferry wake markers';
    this.root.add(wakes);
  }

  private buildTunnels(): void {
    if (this.ctx.guidewayKind === 'bus' || this.ctx.guidewayKind === 'ferry' || this.ctx.guidewayKind === 'schwebebahn') return;
    const mask = this.ctx.route.tunnelMask;
    if (!mask || !mask.some(Boolean)) return;

    this.tunnelMaterials ??= createTunnelMaterials();
    const length = this.ctx.route.routeLengthM;
    const customPortals = new Set<number>();
    for (const [center, span] of this.replacementSpans) {
      customPortals.add((center + span.startM + 3) / length);
      customPortals.add((center + span.endM - 3) / length);
    }

    for (const [start, end] of this.ctx.maskRanges(mask)) {
      if (end - start < 1) continue;
      // Mask indices address control points, so they must be converted to the
      // curve's arc-length parameter before they can be compared with station
      // distances or sampled with getPointAt.
      const from = this.arcTAtControlIndex(start - 1), to = this.arcTAtControlIndex(end + 1);
      const mapped = this.ctx.survey?.tunnels.find(t => t.startM < to * length && t.endM > from * length);
      const rangeStartT = mapped ? mapped.startM / length : from;
      const rangeEndT = mapped ? mapped.endM / length : to;

      // The bore runs between station boxes, not through them: an underground
      // station has its own hall, and a bore driven across it would wall the
      // platforms off behind the lining.
      const spans = this.tunnelSpansBetweenStations(rangeStartT, rangeEndT);
      for (const [startT, endT] of spans) {
        // Sample the actual route spline instead of re-smoothing raw control
        // points: a separately smoothed bore drifts off the track on tight
        // bends, pushing one wall into the train and camera.
        const lengthM = (endT - startT) * this.ctx.route.routeLengthM;
        const sampleCount = THREE.MathUtils.clamp(Math.ceil(lengthM / 9), 12, 400);
        const points: THREE.Vector3[] = [];
        for (let i = 0; i <= sampleCount; i++) {
          points.push(this.ctx.curve.getPointAt(startT + ((endT - startT) * i) / sampleCount));
        }
        this.tunnelRoot.add(
          buildTunnelBore({
            curve: new THREE.CatmullRomCurve3(points, false, 'centripetal'),
            lengthM,
            guidewayKind: this.ctx.guidewayKind,
            materials: this.tunnelMaterials,
            // Real tunnel mouths get a portal headwall; ends cut for a station
            // get a bulkhead unless the station model supplies its own portal.
            portalStart: customPortals.has(startT) ? 'none' : startT === rangeStartT ? 'portal' : 'bulkhead',
            portalEnd: customPortals.has(endT) ? 'none' : endT === rangeEndT ? 'portal' : 'bulkhead'
          })
        );
      }
    }
  }

  /**
   * Arc-length parameter of a control point, so tunnel mask indices, station
   * distances, and curve sampling all share one space. Control points are not
   * evenly spaced by distance, so index/count is not a usable approximation.
   */
  private arcTAtControlIndex(index: number): number {
    if (!this.controlPointArcT) {
      const points = this.ctx.route.controlPoints;
      const cumulative = [0];
      for (let i = 1; i < points.length; i++) {
        const [ax, ay, az] = points[i - 1];
        const [bx, by, bz] = points[i];
        cumulative.push(cumulative[i - 1] + Math.hypot(bx - ax, by - ay, bz - az));
      }
      const total = cumulative[cumulative.length - 1] || 1;
      this.controlPointArcT = cumulative.map((distance) => distance / total);
    }
    const clamped = THREE.MathUtils.clamp(index, 0, this.controlPointArcT.length - 1);
    return this.controlPointArcT[clamped];
  }

  /**
   * Splits a masked tunnel range into the spans between underground stations,
   * leaving a gap the length of the station hall at each stop.
   */
  private tunnelSpansBetweenStations(startT: number, endT: number): Array<[number, number]> {
    const routeLengthM = this.ctx.route.routeLengthM;
    // Hall lengths come from the station builders via the shared extent helper,
    // so the gap always matches the box that fills it. The bore stops just
    // *inside* each hall rather than short of it — ending flush leaves a slot of
    // open sky between the two, and a few metres of overlap reads as the tunnel
    // mouth at the platform end.
    const spans: Array<[number, number]> = [];
    const stops = (this.ctx.route.sceneryStations ?? this.ctx.route.stations)
      .filter(station => !this.replacementSpans.has(station.distanceM))
      .map((station) => {
        const t = station.distanceM / routeLengthM;
        // An island box is longer than a side one, because its tracks are still
        // swinging together past the platform. That only applies where a box is
        // actually built: a stop the route keeps on the surface, even one just
        // outside the bore mouth, takes the plain extent.
        const styleId = this.ctx.stationIsUnderground(t) ? this.ctx.stationStyleId : undefined;
        const extents = vvsStationHallExtents(this.ctx.route, station.name, styleId);
        const halfM = undergroundHallHalfLengthM(this.ctx.guidewayKind, station.name, styleId);
        return {
          startT: t + ((extents?.startM ?? -halfM) + 3) / routeLengthM,
          endT: t + ((extents?.endM ?? halfM) - 3) / routeLengthM
        };
      })
      .concat([...this.replacementSpans.entries()].map(([center, span]) => ({
        startT: (center + span.startM + 3) / routeLengthM,
        endT: (center + span.endM - 3) / routeLengthM
      })))
      .filter(stop => stop.endT > startT && stop.startT < endT)
      .sort((a, b) => a.startT - b.startT);

    let cursor = startT;
    for (const stop of stops) {
      if (stop.startT > cursor) spans.push([cursor, Math.min(stop.startT, endT)]);
      cursor = Math.max(cursor, stop.endT);
    }
    if (cursor < endT) spans.push([cursor, endT]);

    // Drop slivers too short to read as tunnel.
    return spans.filter(([from, to]) => (to - from) * routeLengthM > 12);
  }
}

/** Deterministic aggregate texture prevents the route bed from reading as a flat grey ribbon. */
function createBallastMaterial(routeLengthM: number): THREE.MeshStandardMaterial {
  const size = 128;
  const colorCanvas = document.createElement('canvas');
  const roughnessCanvas = document.createElement('canvas');
  colorCanvas.width = roughnessCanvas.width = size;
  colorCanvas.height = roughnessCanvas.height = size;
  const color = colorCanvas.getContext('2d');
  const roughness = roughnessCanvas.getContext('2d');
  if (color && roughness) {
    color.fillStyle = '#65635e';
    color.fillRect(0, 0, size, size);
    roughness.fillStyle = '#efefef';
    roughness.fillRect(0, 0, size, size);
    let seed = 0x61c88647;
    const random = () => {
      seed = Math.imul(seed ^ (seed >>> 16), 0x45d9f3b);
      return ((seed >>> 0) % 10_000) / 10_000;
    };
    for (let index = 0; index < 880; index++) {
      const shade = 65 + Math.floor(random() * 65);
      const x = random() * size;
      const y = random() * size;
      const radius = 0.45 + random() * 1.7;
      color.fillStyle = `rgb(${shade}, ${shade}, ${Math.max(0, shade - 5)})`;
      color.beginPath();
      color.ellipse(x, y, radius * 1.35, radius, random() * Math.PI, 0, Math.PI * 2);
      color.fill();
      const rough = 205 + Math.floor(random() * 45);
      roughness.fillStyle = `rgb(${rough}, ${rough}, ${rough})`;
      roughness.fillRect(Math.floor(x), Math.floor(y), Math.max(1, Math.ceil(radius)), Math.max(1, Math.ceil(radius)));
    }
  }
  const map = new THREE.CanvasTexture(colorCanvas);
  const roughnessMap = new THREE.CanvasTexture(roughnessCanvas);
  for (const texture of [map, roughnessMap]) {
    texture.colorSpace = texture === map ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
    texture.repeat.set(3.2, Math.max(6, routeLengthM / 2.2));
  }
  return new THREE.MeshStandardMaterial({ color: 0x9b9b99, map, roughnessMap, roughness: 0.98 });
}
