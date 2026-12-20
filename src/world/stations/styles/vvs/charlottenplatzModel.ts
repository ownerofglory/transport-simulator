import * as THREE from 'three';
import type { WorldLayerContext } from '../../../layers/WorldLayerContext';
import { alignStationModelToRoute, loadStationModel } from '../../StationModelGeometry';
import type { StationPlacement } from '../../types';
import {
  CHARLOTTENPLATZ_LEVELS, CHARLOTTENPLATZ_LOWER_YAW, CHARLOTTENPLATZ_LOWER_Z,
  CHARLOTTENPLATZ_TRACK_HALF_SPACING_M, charlottenplatzDirection, charlottenplatzLevel,
  charlottenplatzTrackX, charlottenplatzUpperLateralAt,
  type CharlottenplatzLevel, type CharlottenplatzTrack
} from './charlottenplatzLayout';

export async function loadCharlottenplatzModel(level: CharlottenplatzLevel): Promise<THREE.Group> {
  const model = await loadStationModel('/data/stations/charlottenplatz-stadtbahn.glb.gz', 'Charlottenplatz · Stadtbahn');
  const alignment = CHARLOTTENPLATZ_LEVELS[level];
  const frame = new THREE.Matrix4().makeTranslation(0, 0, -alignment.originM);
  if (level === 'lower') {
    frame.multiply(new THREE.Matrix4().makeRotationY(-CHARLOTTENPLATZ_LOWER_YAW));
    frame.multiply(new THREE.Matrix4().makeTranslation(0, alignment.depthOffsetM, -CHARLOTTENPLATZ_LOWER_Z));
  }
  // Bake the change of frame before the Explore spline deformation.
  model.traverse(object => {
    if (object instanceof THREE.Mesh) object.geometry.applyMatrix4(frame);
  });
  return model;
}

export function conformCharlottenplatzToRoute(
  model: THREE.Group, ctx: WorldLayerContext, placement: StationPlacement, track: CharlottenplatzTrack
): void {
  const level = charlottenplatzLevel(track);
  const direction = charlottenplatzDirection(track);
  const spacingScale = (ctx.oppositeLaneOffsetM - ctx.activeLaneOffsetM) / (2 * CHARLOTTENPLATZ_TRACK_HALF_SPACING_M);
  const runningWay = model.getObjectByName(level === 'upper' ? 'UpperRunningWay' : 'LowerRunningWay');
  if (runningWay) runningWay.visible = false;
  if (level === 'upper') {
    const historicShift = ctx.railGaugeM / 2 - 1 + .2825 * spacingScale;
    for (const [name, side] of [['MeterRail3', 1], ['MeterRail4', -1]] as const) {
      const meterRail = model.getObjectByName(name);
      if (!meterRail) continue;
      meterRail.visible = ctx.railGaugeM !== 1;
      meterRail.traverse(object => {
        if (object instanceof THREE.Mesh) object.geometry.translate(side * historicShift / spacingScale, .03, 0);
      });
    }
    model.traverse(object => {
      if (!(object instanceof THREE.Mesh)) return;
      const positions = object.geometry.getAttribute('position');
      for (let i = 0; i < positions.count; i++) {
        positions.setX(i, positions.getX(i) - charlottenplatzUpperLateralAt(positions.getZ(i)));
      }
    });
  }
  alignStationModelToRoute(model, ctx, placement.station.distanceM, 1, direction,
    x => ctx.activeLaneOffsetM + (x - charlottenplatzTrackX(track)) * spacingScale * direction, 0);
}
