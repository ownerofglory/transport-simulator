import * as THREE from 'three';
import { makeLabelTexture } from '../labels';
import { registerInteriorFloor, registerSeatAnchors, type InteriorSeatAnchor } from './interiorSeating';
import { addCabinLight, addExteriorLightThrow, makeExteriorLightRig, makeSetExteriorLightsOn } from './parts';
import { SSB_GT4_DESIGN_ID } from './VehicleDefinition';
import { disposeVehicleParts, type VehicleModelAsset } from './vehicleModelAsset';

const RAIL_HEAD_OFFSET_M = .10;
const HALF_LENGTH_M = 9.4;

function rollsign(text: string, width: number, height: number, textureWidth: number): THREE.Mesh {
  const sign = new THREE.Mesh(new THREE.PlaneGeometry(width, height), new THREE.MeshBasicMaterial({
    map: makeLabelTexture(text, { width: textureWidth, height: 128, bg: '#181c20', fg: '#f7eed1' }),
    toneMapped: false,
  }));
  sign.name = 'GT4 rollsign';
  return sign;
}

export const gt4Asset: VehicleModelAsset = {
  path: '/data/vehicles/ssb-gt4-401.glb.gz',
  matches: definition => definition.vehicleDesignId === SSB_GT4_DESIGN_ID,
  install(vehicle, model, definition, display, previousParts) {
    const rear = model.getObjectByName('rear');
    const front = model.getObjectByName('front');
    if (!rear || !front) return false;
    const sections = [rear, front];
    const doorNodes = sections.flatMap(section => section.children.filter(child => child.name.startsWith('door')));
    if (sections.some(section => !Number.isFinite(section.userData.centerOffsetM)) ||
      doorNodes.length !== 8 || doorNodes.some(door => !Number.isFinite(door.userData.swingRadians))) return false;

    const rig = makeExteriorLightRig();
    const cabShells: THREE.Mesh[] = [];
    const paint = new Set<THREE.MeshStandardMaterial>();
    const diffusers = new Set<THREE.MeshStandardMaterial>();
    const replaced = new Set<THREE.Material>();
    model.traverse(object => {
      if (!(object instanceof THREE.Mesh) || !(object.material instanceof THREE.MeshStandardMaterial)) return;
      const material = object.material;
      if (material.transparent && vehicle.glassMaterial) {
        replaced.add(material);
        object.material = vehicle.glassMaterial;
      }
      if (object.material.transparent) object.material.depthWrite = false;
      object.castShadow = object.receiveShadow = !object.material.transparent;
      if (object.name.startsWith('cabShell') || object.parent?.name.startsWith('cabShell')) cabShells.push(object);
      if (material.name.startsWith('01 ·') || material.name.startsWith('02 ·')) paint.add(material);
      if (material.name.includes('Fluted headlamp')) rig.headLampMaterials.push(material);
      if (material.name.includes('Ruby signal')) {
        material.emissive.copy(material.color);
        rig.tailLampMaterials.push(material);
      }
      if (material.name.includes('Warm white fluorescent')) diffusers.add(material);
    });
    for (const material of replaced) material.dispose();

    const signs = sections.map((section, index) => {
      const sign = rollsign(definition.line, .415, .399, 128);
      sign.position.set(0, 3.396, index ? 3.836 : -3.745);
      if (!index) sign.rotation.y = Math.PI;
      section.add(sign);
      return sign;
    });
    const destination = rollsign(definition.destination, .883, .132, 768);
    destination.position.set(0, 2.780, 3.935);
    front.add(destination);
    signs.push(destination);

    for (const part of previousParts) part.removeFromParent();
    for (const car of vehicle.cars) car.removeFromParent();
    const cars = sections.map(section => {
      const car = new THREE.Group();
      car.userData.centerOffsetM = section.userData.centerOffsetM;
      car.position.z = car.userData.centerOffsetM;
      section.position.y = RAIL_HEAD_OFFSET_M;
      car.add(section);
      vehicle.root.add(car);
      registerInteriorFloor(car, .842 + RAIL_HEAD_OFFSET_M);
      const seats = (section.userData.seatAnchors as InteriorSeatAnchor[] | undefined) ?? [];
      registerSeatAnchors(car, seats.map(seat => ({
        ...seat, y: seat.y + RAIL_HEAD_OFFSET_M,
        floorY: (seat.floorY ?? .842) + RAIL_HEAD_OFFSET_M
      })));
      car.userData.passengerCameraLocal = [.045, 2.35, -4.43];
      car.userData.passengerLookAtLocal = [0, 2.08, 1.5];
      addCabinLight(rig, section, 2.97);
      return car;
    });
    cars[1].userData.cabCameraLocal = [-.02, 2.30, 2.75];
    cars[1].userData.cabLookAtLocal = [-.02, 1.68, 52];
    addExteriorLightThrow(cars[1], rig, HALF_LENGTH_M - 5, 1.39);
    for (const glow of rig.tailGlows) {
      cars[0].add(glow);
      glow.position.set(0, 1.25, -4.75);
    }

    vehicle.cars.splice(0, vehicle.cars.length, ...cars);
    vehicle.trainHalfLengthM = HALF_LENGTH_M;
    vehicle.doors.splice(0, vehicle.doors.length, ...doorNodes.map(group => ({
      group, closedYaw: group.rotation.y, swingRadians: group.userData.swingRadians,
    })));
    vehicle.cabDisplays.splice(0, vehicle.cabDisplays.length, ...signs);
    vehicle.cabShells.splice(0, vehicle.cabShells.length, ...cabShells);
    // Window apertures and interior liners are part of the exported geometry.
    vehicle.passengerShells.length = 0;
    vehicle.windowBands.length = 0;
    vehicle.exteriorPaintMaterials = [...paint];
    vehicle.updateConnections = undefined;
    const setLamps = makeSetExteriorLightsOn(rig);
    vehicle.setExteriorLightsOn = on => {
      setLamps?.(on);
      for (const diffuser of diffusers) diffuser.emissiveIntensity = on ? 2 : .65;
    };
    vehicle.dispose = () => {
      disposeVehicleParts(cars, [display]);
      for (const car of cars) car.removeFromParent();
    };
    return true;
  },
};
