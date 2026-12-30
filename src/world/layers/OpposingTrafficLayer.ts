import * as THREE from 'three';
import { fallbackTransportModeDefinition } from '../../domain/transport';
import { resolveRouteVehicleDefinition } from '../../vehicles/VehicleDefinition';
import { vehicleVisualFactory, type VehicleBuildCompat } from '../../vehicles/VehicleVisualFactory';
import type { VehicleVisualController } from '../../vehicles/VehicleVisualController';
import { disposeVehicleParts } from '../../vehicles/vehicleModelAsset';
import type { WeatherKind } from '../weather';
import type { WorldLayerContext } from './WorldLayerContext';

// A full train either way, so both have left the shared track before they meet.
const MEETING_CLEARANCE_M = 300;
const PHASE_STEP_M = 200;

/**
 * An oncoming service meets the player at the same two points on every run. Shifts its start until
 * neither lies where both directions share one track.
 */
export function clearMeetingPhase(phaseM: number, routeLengthM: number, isShared: (distanceM: number) => boolean): number {
  const sharedNear = (meetingM: number) => {
    for (let offset = -MEETING_CLEARANCE_M; offset <= MEETING_CLEARANCE_M; offset += 50) {
      if (isShared(meetingM + offset)) return true;
    }
    return false;
  };
  for (let shifted = phaseM; shifted < phaseM + routeLengthM; shifted += PHASE_STEP_M) {
    const meetingM = (shifted % routeLengthM) / 2;
    if (!sharedNear(meetingM) && !sharedNear(meetingM + routeLengthM / 2)) return shifted;
  }
  return phaseM;
}

/** Oncoming services use the route's vehicle design and run on the opposite lane. */
export class OpposingTrafficLayer {
  private readonly trains: { visual: VehicleVisualController; phaseM: number }[] = [];
  private closed: { startM: number; endM: number } | null = null;
  readonly root = new THREE.Group();

  constructor(
    private readonly ctx: Pick<WorldLayerContext, 'route' | 'guidewayKind' | 'wrapDistance' | 'updateArticulatedVehicle' | 'oppositeLaneOffsetM' | 'laneOffsetAtT'>,
    private readonly compat: Omit<VehicleBuildCompat, 'route'>
  ) {}

  build(): void {
    const { route, guidewayKind } = this.ctx;
    const { city, modeDefinition } = this.compat;
    if (modeDefinition?.simulatedOpposingTraffic === false) return;
    const definition = resolveRouteVehicleDefinition(route, city, modeDefinition ?? fallbackTransportModeDefinition);
    const { oppositeLaneOffsetM: laneM } = this.ctx;
    const isShared = (distanceM: number) =>
      Math.abs(this.ctx.laneOffsetAtT(distanceM / route.routeLengthM, laneM)) < Math.abs(laneM);
    const trainCount = guidewayKind === 'seilbahn' ? 1 : route.routeLengthM > 5000 ? 3 : 2;
    for (let index = 0; index < trainCount; index++) {
      const visual = vehicleVisualFactory.create(definition, { route, ...this.compat }, { sceneLights: false });
      visual.root.name = `Opposing service ${index + 1}`;
      // The counterweight runs in reverse but the stepped body still faces uphill.
      if (guidewayKind === 'seilbahn') {
        const shell = visual.root.getObjectByName('Funicular step body');
        if (shell) shell.rotation.y += Math.PI;
      }
      this.trains.push({ visual, phaseM: clearMeetingPhase(((index + 1) / (trainCount + 1)) * route.routeLengthM, route.routeLengthM, isShared) });
      this.root.add(visual.root);
    }
  }

  update(distanceM: number): void {
    const reverseDistance = this.ctx.route.routeLengthM - distanceM;
    for (const { visual, phaseM } of this.trains) {
      const opposingDistance = this.ctx.guidewayKind === 'seilbahn'
        ? reverseDistance
        : this.ctx.wrapDistance(reverseDistance + phaseM);
      visual.root.visible = !this.closed || opposingDistance < this.closed.startM || opposingDistance > this.closed.endM;
      this.ctx.updateArticulatedVehicle(visual.root, visual.cars, opposingDistance, -1, this.ctx.oppositeLaneOffsetM);
      visual.updateConnections();
    }
  }

  /** Keeps services out of sight on a stretch where something blocks their track. */
  setClosedStretch(range: { startM: number; endM: number } | null): void {
    this.closed = range;
  }

  updateExteriorLights(daylight: number): void {
    for (const { visual } of this.trains) visual.updateExteriorLights(daylight);
  }

  setWeather(kind: WeatherKind): void {
    for (const { visual } of this.trains) visual.setWeather(kind);
  }

  dispose(): void {
    for (const { visual } of this.trains) visual.dispose();
    disposeVehicleParts([this.root]);
    this.root.clear();
    this.root.removeFromParent();
    this.trains.length = 0;
  }
}
