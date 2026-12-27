import * as THREE from 'three';
import type { CameraMode } from '../../world/CameraController';
import type { CameraPose, CameraRig, CameraRigContext } from './CameraRig';

/**
 * Exterior chase camera, with a lower/closer variant while underground so the
 * camera stays inside tunnel headroom. Chase gets a gentler side-look and
 * smoother follow than interior views.
 */
export class ChaseCameraRig implements CameraRig {
  readonly id: CameraMode = 'chase';
  readonly positionSmoothing = 0.12;
  readonly lookYawFactor = 0.18;
  readonly lookYawAmount = Math.PI * 0.18;

  pose(input: CameraRigContext): CameraPose {
    const up = new THREE.Vector3(0, 1, 0);
    if (input.underground || input.chaseInTunnel) {
      // Follow the alignment rather than the tangent: a straight line back from
      // the train leaves the curve on bends and puts the camera through the
      // tunnel wall. Sampling the route keeps it in the middle of the bore.
      const behindM = input.trainHalfLengthM + 16; // closer chase camera in tunnels.
      const position = input.routePointAtDistance(input.routeDistanceM - behindM, input.activeLaneOffsetM);
      if (input.daylight) {
        // At a line's first stop the route starts under the train. Without this the camera ends up inside it.
        const missingM = behindM - Math.hypot(position.x - input.position.x, position.z - input.position.z);
        if (missingM > 5) position.addScaledVector(input.tangent, -missingM); // Bends shorten the distance by less.
      }
      return {
        position: position.add(new THREE.Vector3(0, 3.1, 0)), // under the ~5.6 m bore crown, clear of the roof and catenary.
        target: input.routePointAtDistance(input.routeDistanceM + 12, input.activeLaneOffsetM) // look slightly ahead of train.
          .add(new THREE.Vector3(0, 1.8, 0)), // target near vehicle body height.
        up
      };
    }
    const weight = input.detailWeight ?? 0;
    const position = input.position.clone().addScaledVector(input.tangent, -(input.trainHalfLengthM + (input.phonePortrait ? 26 : 14)));
    if (weight) {
      const behind = input.routeDistanceM - input.trainHalfLengthM - 20;
      // Keep the contact wire clear of the train's destination display.
      position.lerp(input.routePointAtDistance(behind, 0), weight);
    }
    // A phone's controls cover the lower part of the view, so step back until the near end clears them.
    position.y += (input.phonePortrait ? 20 : 16) - weight * (input.phonePortrait ? 11.5 : 7.5);
    return {
      position,
      target: input.position.clone().add(new THREE.Vector3(0, 2, 0)), // target near vehicle center mass.
      up
    };
  }
}
