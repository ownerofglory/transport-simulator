import * as THREE from 'three';
import type { InteriorCameraProfile } from '../../domain/transport';
import type { CameraMode } from '../../world/CameraController';
import type { VehicleDefinition } from '../../vehicles/VehicleDefinition';
import type { VehicleVisualController } from '../../vehicles/VehicleVisualController';
import type { WeatherKind } from '../../world/weather';
import { vehicleVisualFactory } from '../../vehicles/VehicleVisualFactory';

// The fully-detailed model for the vehicle the user is following. It owns only
// live along-track placement; doors, the interior display, per-view visibility and
// lamps are delegated to the shared VehicleVisualController, so it behaves exactly
// like the simulator's active vehicle. Built once per followed run with the run's
// real line + destination.

const DEG = Math.PI / 180;

export type FollowOffsetPose = (offsetM: number) => { x: number; z: number; bearing: number } | null;

export type FollowUpdate = {
  x: number;
  z: number;
  bearing: number;
  centerY: number; // world Y the caller placed the body at (shared with the camera)
  offsetPose: FollowOffsetPose;
  mode: CameraMode;
  doorsOpen: boolean;
  nextStop: string;
  daylightFactor: number;
  dt: number;
};

export class LiveFollowVehicle {
  readonly root: THREE.Group;
  readonly cars: THREE.Group[];
  readonly trainHalfLengthM: number;
  readonly profile: InteriorCameraProfile;

  private readonly visual: VehicleVisualController;
  private readonly carDefaults = new Map<THREE.Group, { pos: THREE.Vector3; quat: THREE.Quaternion }>();
  private readonly funicularPitch: number;

  // Scratch reused each frame (no per-frame allocations).
  private readonly _v = new THREE.Vector3();
  private readonly _q = new THREE.Quaternion();
  private readonly _up = new THREE.Vector3(0, 1, 0);

  constructor(
    private readonly scene: THREE.Scene,
    definition: VehicleDefinition
  ) {
    this.profile = definition.interiorCameraProfile;
    this.funicularPitch = definition.cityId === 'stuttgart' && definition.vehicleKind === 'seilbahn'
      ? Math.atan(.282) * (definition.funicularFacesBackward ? 1 : -1)
      : 0;
    // Build the complete presentation through the shared factory (same one the
    // simulator uses); only the along-track placement below is live-specific.
    this.visual = vehicleVisualFactory.create(definition);
    this.root = this.visual.root;
    this.cars = this.visual.cars;
    this.trainHalfLengthM = this.visual.trainHalfLengthM;
    for (const car of this.cars) this.carDefaults.set(car, { pos: car.position.clone(), quat: car.quaternion.clone() });
    scene.add(this.root);
  }

  update(p: FollowUpdate): void {
    // ---- Live along-track placement (the only live-specific part) ----
    this.root.position.set(p.x, p.centerY, p.z);
    this.root.rotation.set(this.funicularPitch, -p.bearing * DEG, 0, 'YXZ');

    // Articulate the cars along the track (procedural Stadtbahn); blueprint sections
    // have no per-body offset and stay at their built local transform.
    const invRoot = this._q.copy(this.root.quaternion).invert();
    this.cars.forEach(car => {
      let def = this.carDefaults.get(car);
      if (!def) {
        def = { pos: car.position.clone(), quat: car.quaternion.clone() };
        this.carDefaults.set(car, def);
      }
      const offsetRaw = car.userData.centerOffsetM;
      const pose = offsetRaw === undefined ? null : p.offsetPose(Number(offsetRaw));
      if (!pose) {
        car.position.copy(def.pos);
        if (typeof offsetRaw === 'number' && Number.isFinite(offsetRaw)) car.position.z = offsetRaw;
        car.quaternion.copy(def.quat);
        return;
      }
      this._v.set(pose.x - p.x, 0, pose.z - p.z).applyQuaternion(invRoot);
      car.position.set(this._v.x, def.pos.y, this._v.z);
      if (this.funicularPitch) {
        car.quaternion.copy(def.quat);
      } else {
        car.quaternion.setFromAxisAngle(this._up, -pose.bearing * DEG).premultiply(invRoot);
      }
    });

    this.visual.updateConnections();

    // ---- Shared presentation ----
    this.visual.update({
      doorsOpen: p.doorsOpen,
      nextStop: p.nextStop,
      cameraMode: p.mode,
      cinematicActive: false,
      daylightFactor: p.daylightFactor,
      deltaSeconds: p.dt
    });
  }

  setWeather(kind: WeatherKind): void {
    this.visual.setWeather(kind);
  }

  dispose(): void {
    this.scene.remove(this.root);
    this.visual.dispose(); // disposes the instance + interior display
    // Free this instance's own geometries/materials (freshly built, unshared).
    this.root.traverse((o) => {
      const m = o as Partial<THREE.Mesh> & { material?: THREE.Material | THREE.Material[] };
      m.geometry?.dispose?.();
      const mat = m.material;
      if (Array.isArray(mat)) mat.forEach((x) => x.dispose());
      else mat?.dispose?.();
    });
  }
}
