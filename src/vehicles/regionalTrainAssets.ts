import * as THREE from 'three';
import { makeLabelTexture } from '../labels';
import { BW_MIREO_DESIGN_ID } from './VehicleDefinition';
import { registerInteriorFloor, registerSeatAnchors, type InteriorSeatAnchor } from './interiorSeating';
import { addCabinLight, addExteriorLightThrow, makeExteriorLightRig, makeSetExteriorLightsOn } from './parts';
import { disposeVehicleParts, type VehicleModelAsset } from './vehicleModelAsset';
import type { VehicleInstance } from './types';

type RegionalTrainAsset = Pick<VehicleModelAsset, 'path' | 'matches'> & {
  title: string;
  halfLength: number;
  floorY: number;
  doorsPerCar: [number, number, number];
  passengerCamera: [number, number, number];
  cabCamera: [number, number, number];
  lampHeight: number;
};

function makeRegionalTrainAsset(config: RegionalTrainAsset): VehicleModelAsset {
  return {
    path: config.path,
    matches: config.matches,
    install(vehicle, model, definition, display, previousParts) {
      const bodies = vehicle.cars.map((_, i) => model.getObjectByName(`car${i}`));
      const joints = [model.getObjectByName('gangway0'), model.getObjectByName('gangway1')];
      const doors = bodies.map(body => body?.children.filter(child => child.name.startsWith('door')) ?? []);
      if (bodies.length !== 3 || !bodies.every(body => body && Number.isFinite(body.userData.centerOffsetM)) ||
          !joints.every(joint => joint && Number.isFinite(joint.userData.centerOffsetM)) ||
          doors.some((leaves, i) => leaves.length !== config.doorsPerCar[i] || leaves.some(leaf =>
            ![-1, 1].includes(leaf.userData.direction) || !Number.isFinite(leaf.userData.slideOutM)))) return false;

      const glass = vehicle.glassMaterial;
      const paint = new Set<THREE.MeshStandardMaterial>();
      const diffusers = new Set<THREE.MeshStandardMaterial>();
      const replaced = new Set<THREE.Material>();
      const rig = makeExteriorLightRig();
      const rearLamp = new THREE.MeshStandardMaterial({ color: 0x8c1f24, emissive: 0xcf2133, roughness: .28 });
      const dynamicRearLamps = config.title === 'Mireo';
      model.traverse(object => {
        if (!(object instanceof THREE.Mesh) || !(object.material instanceof THREE.MeshStandardMaterial)) return;
        const material = object.material;
        const name = material.name;
        if (material.transparent && glass) {
          object.material = glass;
          replaced.add(material);
        }
        if (object.material.transparent) object.material.depthWrite = false;
        object.castShadow = object.receiveShadow = !object.material.transparent;
        if (/enamel coachwork|continuous lower skirt|Pearl white body|bwegt traffic yellow/i.test(name)) paint.add(material);
        if (/neutral LED diffusers|Warm white light strip/i.test(name)) diffusers.add(material);
        if (/White LED optic|Headlight optics/i.test(name)) {
          let parent: THREE.Object3D | null = object;
          while (parent && parent !== bodies[0]) parent = parent.parent;
          if (dynamicRearLamps && parent) object.material = rearLamp;
          else if (!rig.headLampMaterials.includes(material)) rig.headLampMaterials.push(material);
        }
        if (name.includes('Ruby tail lamp optic') && !rig.tailLampMaterials.includes(material)) rig.tailLampMaterials.push(material);
      });
      if (dynamicRearLamps) rig.tailLampMaterials.push(rearLamp);
      else rearLamp.dispose();
      for (const material of replaced) material.dispose();

      const destination = new THREE.MeshBasicMaterial({
        map: makeLabelTexture(`${definition.line} ${definition.destination}`, {
          width: 768, height: 128, bg: '#10151a', fg: '#ffbf56',
        }),
        toneMapped: false,
      });
      const runtimeDoors: VehicleInstance['doors'] = [];
      const cabDisplays: THREE.Mesh[] = [];
      for (const part of previousParts) part.removeFromParent();

      const centers = bodies.map((source, i) => {
        const body = source!;
        const car = vehicle.cars[i];
        const center = body.userData.centerOffsetM as number;
        car.translateZ(center - Number(car.userData.centerOffsetM ?? 0));
        car.userData.centerOffsetM = center;
        car.scale.z = 1;
        car.add(body);
        car.userData.interiorSeating = undefined;
        registerInteriorFloor(car, config.floorY);
        registerSeatAnchors(car, (body.userData.seatAnchors as InteriorSeatAnchor[] | undefined) ?? []);

        for (const leaf of doors[i]) {
          const pivot = new THREE.Group();
          pivot.name = config.title + ' sliding door pivot';
          pivot.position.z = leaf.position.z;
          leaf.position.z = 0;
          pivot.add(leaf);
          body.add(pivot);
          runtimeDoors.push({
            group: pivot, closedZ: pivot.position.z, direction: leaf.userData.direction, slideOutM: leaf.userData.slideOutM,
          });
        }
        for (const marker of [...body.children]) {
          const cabSign = marker.name.startsWith('cabSign');
          if (!cabSign && !marker.name.startsWith('screen')) continue;
          const { width, height, facing, tilt } = marker.userData;
          const board = new THREE.Mesh(new THREE.PlaneGeometry(width, height), cabSign ? destination : display);
          board.name = config.title + (cabSign ? ' destination display' : ' next-stop display');
          board.position.copy(marker.position);
          board.rotation.set(tilt, facing < 0 ? Math.PI : 0, 0, 'YXZ');
          body.add(board);
          if (cabSign) cabDisplays.push(board);
        }
        addCabinLight(rig, car, config.floorY + 2.19, 3.2);
        addCabinLight(rig, car, config.floorY + 2.19, -3.2);
        return center;
      });

      // The passenger rig selects the third car in a three-section formation.
      const leadCar = vehicle.cars[2];
      const local = ([x, y, z]: [number, number, number]) => [x, y, z - centers[2]];
      leadCar.userData.passengerCameraLocal = local(config.passengerCamera);
      leadCar.userData.passengerLookAtLocal = local([0, config.passengerCamera[1] - .07, 0]);
      leadCar.userData.cabCameraLocal = local(config.cabCamera);
      leadCar.userData.cabLookAtLocal = local([config.cabCamera[0], config.cabCamera[1] - .25, config.halfLength + 52]);
      for (const joint of joints) vehicle.root.add(joint!);

      const a = new THREE.Vector3(), b = new THREE.Vector3();
      vehicle.updateConnections = () => {
        for (const [i, source] of joints.entries()) {
          const joint = source!;
          const offset = joint.userData.centerOffsetM as number;
          const left = vehicle.cars[i], right = vehicle.cars[i + 1];
          a.set(0, 0, offset - centers[i]).applyQuaternion(left.quaternion).add(left.position);
          b.set(0, 0, offset - centers[i + 1]).applyQuaternion(right.quaternion).add(right.position);
          joint.position.copy(a).lerp(b, .5);
          joint.quaternion.copy(left.quaternion).slerp(right.quaternion, .5);
        }
      };
      vehicle.updateConnections();
      vehicle.trainHalfLengthM = config.halfLength;
      vehicle.doors.splice(0, vehicle.doors.length, ...runtimeDoors);
      vehicle.cabDisplays.splice(0, vehicle.cabDisplays.length, ...cabDisplays);
      // The exported body has modeled window and door apertures with separate interior trim.
      vehicle.cabShells.length = 0;
      vehicle.passengerShells.length = 0;
      vehicle.windowBands.length = 0;
      vehicle.exteriorPaintMaterials = [...paint];
      addExteriorLightThrow(vehicle.root, rig, config.halfLength, config.lampHeight);
      const setLights = makeSetExteriorLightsOn(rig);
      vehicle.setExteriorLightsOn = on => {
        setLights?.(on);
        for (const material of diffusers) material.emissiveIntensity = on ? 2 : .8;
      };
      const installed = [...bodies, ...joints, ...rig.cabinLights, ...rig.tailGlows,
        ...rig.headlightBeams.flatMap(beam => [beam, beam.target])].filter(part => part !== undefined);
      vehicle.dispose = () => {
        disposeVehicleParts(installed, [display]);
        for (const part of installed) part.removeFromParent();
      };
      return true;
    },
  };
}

export const citylinkAsset = makeRegionalTrainAsset({
  title: 'CITYLINK',
  path: '/data/vehicles/avg-citylink-tt2s.glb.gz',
  matches: def => def.vehicleDesignId === 'karlsruhe-avg-citylink',
  halfLength: 18.6,
  floorY: .55,
  doorsPerCar: [8, 0, 8],
  passengerCamera: [-.13, 1.99, 13.28],
  cabCamera: [.14, 2.24, 16.44],
  lampHeight: 1.34,
});

export const mireoAsset = makeRegionalTrainAsset({
  title: 'Mireo',
  path: '/data/vehicles/bwegt-mireo-br463.glb.gz',
  matches: def => def.vehicleDesignId === BW_MIREO_DESIGN_ID,
  halfLength: 34.9,
  floorY: 1.08,
  doorsPerCar: [8, 8, 8],
  passengerCamera: [-.14, 2.46, 17.31],
  cabCamera: [-.43, 2.64, 32.39],
  lampHeight: 2.12,
});
