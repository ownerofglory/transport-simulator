import * as THREE from 'three';
import { makeLabelTexture } from '../labels';
import { defaultBusBlueprint } from './blueprint/bus/defaultBusBlueprint';
import { isBusLineArticulated } from './blueprint/bus/buildBusFromBlueprint';
import { registerInteriorFloor, registerSeatAnchors, type InteriorSeatAnchor } from './interiorSeating';
import { addCabinLight, addExteriorLightThrow, makeExteriorLightRig, makeSetExteriorLightsOn } from './parts';
import { projectFabricUvs } from './surfaceTextures';
import { disposeVehicleParts, type VehicleModelAsset } from './vehicleModelAsset';

const sourceHalfLength = 9.0625;
const floorY = 0.365;

function makeSeatFabric(): THREE.DataTexture {
  const size = 32;
  const pixels = new Uint8Array(size * size * 4);
  const yarn = [[22, 38, 65], [31, 70, 127], [54, 117, 179], [168, 111, 34]];
  let seed = 7571;
  for (let i = 0; i < pixels.length; i += 4) {
    seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0;
    const shade = seed >>> 24;
    const [red, green, blue] = yarn[shade < 73 ? 0 : shade < 164 ? 1 : shade < 242 ? 2 : 3];
    pixels[i] = red;
    pixels[i + 1] = green;
    pixels[i + 2] = blue;
    pixels[i + 3] = 255;
  }
  const texture = new THREE.DataTexture(pixels, size, size);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.wrapS = texture.wrapT = THREE.RepeatWrapping;
  texture.magFilter = THREE.NearestFilter;
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.needsUpdate = true;
  return texture;
}

export const ecitaroAsset: VehicleModelAsset = {
  path: '/data/vehicles/ecitaro-g.glb.gz',
  matches: definition => definition.cityId === 'stuttgart' && definition.vehicleKind === 'bus' &&
    (!definition.vehicleDesignId || definition.vehicleDesignId === defaultBusBlueprint.id) &&
    (definition.formation?.articulated ?? isBusLineArticulated(defaultBusBlueprint, definition.line, definition.cityId)),
  install(vehicle, model, definition, display, previousParts) {
    // The bus blueprint lists the front body first. Export roots are ordered by longitudinal position.
    const front = model.getObjectByName('car1');
    const rear = model.getObjectByName('car0');
    const joint = model.getObjectByName('gangway0');
    if (!front || !rear || !joint || vehicle.cars.length !== 2) return false;
    const bodies = [front, rear];
    const center = bodies.map(body => Number(body.userData.centerOffsetM));
    const jointZ = Number(joint.userData.centerOffsetM);
    const doorNodes = bodies.map(body => body.children.filter(child => child.name.startsWith('door')));
    if (![...center, jointZ].every(Number.isFinite) || doorNodes[0].length !== 4 || doorNodes[1].length !== 2 ||
      doorNodes.flat().some(door => !Number.isFinite(door.userData.swingRadians))) return false;

    const scale = vehicle.trainHalfLengthM / sourceHalfLength;
    const rig = makeExteriorLightRig();
    const diffusers = new Set<THREE.MeshStandardMaterial>();
    const paint = new Set<THREE.MeshStandardMaterial>();
    const replaced = new Set<THREE.Material>();
    const glass = vehicle.glassMaterial;
    let fabric: THREE.DataTexture | undefined;
    model.traverse(object => {
      if (!(object instanceof THREE.Mesh) || !(object.material instanceof THREE.MeshStandardMaterial)) return;
      const material = object.material;
      if (/Tinted saloon glass|Laminated windshield/.test(material.name) && glass) {
        object.material = glass;
        replaced.add(material);
      }
      if (object.material.transparent) {
        object.material.depthWrite = false;
        object.material.side = THREE.DoubleSide;
      }
      object.castShadow = object.receiveShadow = !object.material.transparent;
      if (/yellow lower paint|white roof fairing|black gloss mask/.test(material.name)) paint.add(material);
      if (material.name.includes('White headlamp optics')) rig.headLampMaterials.push(material);
      if (material.name.includes('Red rear lenses')) rig.tailLampMaterials.push(material);
      if (material.name.includes('Continuous warm ceiling LEDs')) diffusers.add(material);
      if (material.name.includes('Upholstery base')) {
        projectFabricUvs(object.geometry);
        fabric ??= makeSeatFabric();
        material.map = fabric;
        material.color.setHex(0xffffff);
      }
    });
    for (const material of replaced) material.dispose();

    const signs = new THREE.MeshBasicMaterial({
      map: makeLabelTexture(`${definition.line} ${definition.destination}`, {
        width: 768, height: 118, bg: '#14181c', fg: '#ffb34a',
      }),
      toneMapped: false,
    });
    const screens: THREE.Mesh[] = [];
    const doors: typeof vehicle.doors = [];
    for (const part of previousParts) part.removeFromParent();

    bodies.forEach((body, i) => {
      const car = vehicle.cars[i];
      const offset = center[i] * scale;
      car.translateZ(offset - Number(car.userData.centerOffsetM ?? 0));
      car.userData.centerOffsetM = offset;
      body.position.set(0, 0, 0);
      body.scale.z = scale;
      car.add(body);
      car.userData.interiorSeating = undefined;
      registerInteriorFloor(car, floorY);
      const seats = (body.userData.seatAnchors as InteriorSeatAnchor[] | undefined) ?? [];
      registerSeatAnchors(car, seats.map(seat => ({ ...seat, z: seat.z * scale })));

      for (const door of doorNodes[i]) {
        doors.push({ group: door, closedYaw: door.rotation.y, swingRadians: door.userData.swingRadians });
      }
      for (const part of [...body.children]) {
        const exterior = part.name.startsWith('cabSign');
        if (!exterior && !part.name.startsWith('screen')) continue;
        const board = new THREE.Mesh(new THREE.PlaneGeometry(part.userData.width, part.userData.height), exterior ? signs : display);
        board.name = exterior ? 'eCitaro destination display' : 'eCitaro next-stop display';
        board.position.copy(part.position);
        board.rotation.y = part.userData.facing < 0 ? Math.PI : 0;
        body.add(board);
        if (exterior) screens.push(board);
      }

      addCabinLight(rig, car, 2.56, -2.6);
      addCabinLight(rig, car, 2.56, 1.8);
    });

    const [frontCar, rearCar] = vehicle.cars;
    frontCar.userData.passengerCameraLocal = [-0.13, 1.983, (5.58 - center[0]) * scale];
    frontCar.userData.passengerLookAtLocal = [0.02, 1.94, (-4.67 - center[0]) * scale];
    frontCar.userData.cabCameraLocal = [0.59, 1.75, (7.61 - center[0]) * scale];
    frontCar.userData.cabLookAtLocal = [0.56, 1.10, (11.52 - center[0]) * scale];
    joint.scale.z = scale;
    vehicle.root.add(joint);
    const a = new THREE.Vector3(), b = new THREE.Vector3();
    vehicle.updateConnections = () => {
      a.set(0, 0, (jointZ - center[0]) * scale).applyQuaternion(frontCar.quaternion).add(frontCar.position);
      b.set(0, 0, (jointZ - center[1]) * scale).applyQuaternion(rearCar.quaternion).add(rearCar.position);
      joint.position.copy(a).lerp(b, 0.5);
      joint.quaternion.copy(frontCar.quaternion).slerp(rearCar.quaternion, 0.5);
    };
    vehicle.updateConnections();
    vehicle.doors.splice(0, vehicle.doors.length, ...doors);
    vehicle.cabDisplays.splice(0, vehicle.cabDisplays.length, ...screens);
    vehicle.cabShells.length = 0;
    vehicle.passengerShells.length = 0;
    vehicle.windowBands.length = 0;
    vehicle.exteriorPaintMaterials = [...paint];

    addExteriorLightThrow(vehicle.root, rig, vehicle.trainHalfLengthM, 0.68);
    const setLamps = makeSetExteriorLightsOn(rig);
    vehicle.setExteriorLightsOn = on => {
      setLamps?.(on);
      for (const material of diffusers) material.emissiveIntensity = on ? 2.1 : 0.70;
    };
    const installed = [front, rear, joint, ...rig.headlightBeams.flatMap(beam => [beam, beam.target]), ...rig.tailGlows, ...rig.cabinLights];
    vehicle.dispose = () => {
      disposeVehicleParts(installed, [display, ...(glass ? [glass] : [])]);
      for (const part of installed) part.removeFromParent();
      glass?.dispose();
    };
    return true;
  },
};
