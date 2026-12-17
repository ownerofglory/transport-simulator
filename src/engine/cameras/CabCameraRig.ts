import * as THREE from 'three';
import type { CameraMode } from '../../world/CameraController';
import type { CameraPose, CameraRig, CameraRigContext } from './CameraRig';

/** Driver cab view: just behind the vehicle nose looking far forward. */
export class CabCameraRig implements CameraRig {
  readonly id: CameraMode = 'cab';
  readonly positionSmoothing = 0.32;
  readonly lookYawFactor = 0.12;
  readonly lookYawAmount = Math.PI * 0.34;

  pose(input: CameraRigContext): CameraPose {
    const lead = input.trainCars.reduce<THREE.Group | undefined>((best, car) =>
      !best || car.userData.centerOffsetM > best.userData.centerOffsetM ? car : best, undefined);
    const anchor = lead?.userData.cabCameraLocal as [number, number, number] | undefined;
    if (lead && anchor) {
      const lookAt = lead.userData.cabLookAtLocal as [number, number, number] | undefined;
      return {
        position: lead.localToWorld(new THREE.Vector3(...anchor)),
        target: lead.localToWorld(new THREE.Vector3(...(lookAt ?? [anchor[0], 1.6, anchor[2] + 65]))),
        up: new THREE.Vector3(0, 1, 0)
      };
    }
    const weight = input.detailWeight ?? 0;
    const pose = {
      position: input.position.clone()
        .add(input.tangent.clone().multiplyScalar(input.trainHalfLengthM - 1.75)) // just behind the vehicle nose.
        .add(new THREE.Vector3(0, 2.65, 0)), // cab eye height.
      target: input.position.clone()
        .add(input.tangent.clone().multiplyScalar(120)) // long forward target for driving view.
        .add(new THREE.Vector3(0, 2.2, 0)), // slightly lower than cab eye height.
      up: new THREE.Vector3(0, 1, 0)
    };
    if (weight && lead) {
      // The leading car turns before the centre of an articulated train.
      const nose = input.trainHalfLengthM - (lead.userData.centerOffsetM ?? 0);
      pose.position.lerp(lead.localToWorld(new THREE.Vector3(0, 2.45, nose - 1.75)), weight);
      pose.target.lerp(lead.localToWorld(new THREE.Vector3(0, 1.6, nose + 65)), weight);
    }
    return pose;
  }
}
