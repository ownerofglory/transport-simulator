import * as THREE from 'three';
import { fallbackTransportModeDefinition } from '../../domain/transport';
import { resolveRouteVehicleDefinition } from '../../vehicles/VehicleDefinition';
import { vehicleVisualFactory, type VehicleBuildCompat } from '../../vehicles/VehicleVisualFactory';
import type { VehicleVisualController } from '../../vehicles/VehicleVisualController';
import { disposeVehicleParts } from '../../vehicles/vehicleModelAsset';
import type { WeatherKind } from '../weather';
import type { WorldLayerContext } from './WorldLayerContext';

/** Oncoming services use the route's vehicle design and run on the opposite lane. */
export class OpposingTrafficLayer {
  private readonly trains: { visual: VehicleVisualController; phaseM: number }[] = [];
  readonly root = new THREE.Group();

  constructor(
    private readonly ctx: Pick<WorldLayerContext, 'route' | 'guidewayKind' | 'wrapDistance' | 'updateArticulatedVehicle' | 'oppositeLaneOffsetM'>,
    private readonly compat: Omit<VehicleBuildCompat, 'route'>
  ) {}

  build(): void {
    const { route, guidewayKind } = this.ctx;
    const { city, modeDefinition } = this.compat;
    if (modeDefinition?.simulatedOpposingTraffic === false) return;
    const definition = resolveRouteVehicleDefinition(route, city, modeDefinition ?? fallbackTransportModeDefinition);
    const trainCount = guidewayKind === 'seilbahn' ? 1 : route.routeLengthM > 5000 ? 3 : 2;
    for (let index = 0; index < trainCount; index++) {
      const visual = vehicleVisualFactory.create(definition, { route, ...this.compat }, { sceneLights: false });
      visual.root.name = `Opposing service ${index + 1}`;
      // The counterweight runs in reverse but the stepped body still faces uphill.
      if (guidewayKind === 'seilbahn') {
        const shell = visual.root.getObjectByName('Funicular step body');
        if (shell) shell.rotation.y += Math.PI;
      }
      this.trains.push({ visual, phaseM: ((index + 1) / (trainCount + 1)) * route.routeLengthM });
      this.root.add(visual.root);
    }
  }

  update(distanceM: number): void {
    const reverseDistance = this.ctx.route.routeLengthM - distanceM;
    for (const { visual, phaseM } of this.trains) {
      const opposingDistance = this.ctx.guidewayKind === 'seilbahn'
        ? reverseDistance
        : this.ctx.wrapDistance(reverseDistance + phaseM);
      this.ctx.updateArticulatedVehicle(visual.root, visual.cars, opposingDistance, -1, this.ctx.oppositeLaneOffsetM);
      visual.updateConnections();
    }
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
