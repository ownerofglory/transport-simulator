import * as THREE from 'three';
import { makeLabelTexture } from '../labels';
import { registerInteriorFloor, registerSeatAnchors, type InteriorSeatAnchor } from './interiorSeating';
import { addCabinLight, addExteriorLightThrow, makeExteriorLightRig, makeSetExteriorLightsOn } from './parts';
import { makeSBahnSeatFabricTexture, projectFabricUvs } from './surfaceTextures';
import { disposeVehicleParts, type VehicleModelAsset } from './vehicleModelAsset';

const joints = [-15.96, 0, 15.96];
const endBogieOffset = 29.94;
const endCars = [0, 3];
const displaySize = [1.195, 0.237] as const;

export const br430Asset: VehicleModelAsset = {
  path: '/data/vehicles/br430.glb.gz',
  matches: definition => definition.cityId === 'stuttgart' && definition.vehicleKind === 's-bahn' &&
    (!definition.vehicleDesignId || definition.vehicleDesignId === 'db-br430-sbahn'),
  install(vehicle, model, definition, display, previousParts) {
    const cars = vehicle.cars.map((_, i) => model.getObjectByName(`car${i}`));
    const gangways = joints.map((_, i) => model.getObjectByName(`gangway${i}`));
    const bogies = Array.from({ length: 5 }, (_, i) => model.getObjectByName(`bogie${i}`));
    if (cars.length !== 4 || !cars.every(car => car && Number.isFinite(car.userData.centerOffsetM) &&
      car.children.filter(child => child.name.startsWith('door')).length === 12) ||
      !gangways.every(joint => !!joint) || !bogies.every(bogie => !!bogie)) return false;

    const rig = makeExteriorLightRig();
    const diffusers = new Set<THREE.MeshStandardMaterial>();
    const retain = [display, ...(vehicle.glassMaterial ? [vehicle.glassMaterial] : [])];
    const replaced = new Set<THREE.Material>();
    const exteriorPaint = new Set<THREE.MeshStandardMaterial>();
    let fabric: THREE.DataTexture | undefined;
    model.traverse(object => {
      if (!(object instanceof THREE.Mesh) || !(object.material instanceof THREE.MeshStandardMaterial)) return;
      const material = object.material;
      if (material.name.startsWith('Glazing') && !material.name.includes('partition') && vehicle.glassMaterial) {
        replaced.add(material);
        object.material = vehicle.glassMaterial;
      }
      if (object.material.transparent) {
        object.material.depthWrite = false;
        object.material.side = THREE.DoubleSide;
      }
      object.castShadow = !object.material.transparent;
      object.receiveShadow = !object.material.transparent;
      if (material.name.includes('Pearl white running lamps')) rig.headLampMaterials.push(material);
      if (material.name.includes('Red rear marker optics')) rig.tailLampMaterials.push(material);
      if (/ceiling diffusers|rack lighting/i.test(material.name)) diffusers.add(material);
      if (/enamel|graphite door leaves|anthracite cab mask|first class yellow|multipurpose blue/.test(material.name)) {
        exteriorPaint.add(material);
      }
      if (material.name.includes('moquette')) {
        projectFabricUvs(object.geometry);
        fabric ??= makeSBahnSeatFabricTexture();
        material.map = fabric;
      }
    });
    for (const material of replaced) material.dispose();

    const interiorScreen = new THREE.PlaneGeometry(...displaySize);
    const exteriorScreen = new THREE.PlaneGeometry(1.55, 0.19);
    const routeSign = new THREE.MeshBasicMaterial({
      map: makeLabelTexture(`${definition.line} ${definition.destination}`, {
        width: 768, height: 96, bg: '#182126', fg: '#ffbf56',
      }),
      toneMapped: false,
    });
    const doors: typeof vehicle.doors = [];
    const cabDisplays: THREE.Mesh[] = [];
    const offsets: number[] = [];
    for (const child of previousParts) child.removeFromParent();

    cars.forEach((source, i) => {
      const body = source!;
      const car = vehicle.cars[i];
      const center = body.userData.centerOffsetM as number;
      offsets.push(center);
      car.translateZ(center - Number(car.userData.centerOffsetM ?? 0));
      car.userData.centerOffsetM = center;
      body.position.set(0, 0, 0);
      car.add(body);
      car.userData.passengerCameraLocal = [0.03, 2.44, -4.4];
      car.userData.passengerLookAtLocal = [0, 2.33, 18];
      if (i === 3) car.userData.cabCameraLocal = [0, 2.56, 31.7 - center];
      car.userData.interiorSeating = undefined;
      registerInteriorFloor(car, 1.037);
      registerSeatAnchors(car, (body.userData.seatAnchors as InteriorSeatAnchor[] | undefined) ?? []);
      for (const marker of [...body.children]) {
        if (marker.name.startsWith('door') && (marker.userData.slideDirection === 1 || marker.userData.slideDirection === -1)) {
          const group = new THREE.Group();
          group.add(marker);
          body.add(group);
          doors.push({ group, closedZ: 0, direction: marker.userData.slideDirection, slideOutM: marker.userData.side * 0.145 });
        }
        const exterior = marker.name.startsWith('cabSign');
        if (exterior || marker.name.startsWith('screen')) {
          const screen = new THREE.Mesh(exterior ? exteriorScreen : interiorScreen, exterior ? routeSign : display);
          screen.name = exterior ? 'BR 430 destination display' : 'BR 430 next-stop display';
          screen.position.copy(marker.position);
          screen.rotation.set(exterior ? marker.userData.tilt ?? -0.47 : 0,
            marker.userData.facing < 0 ? Math.PI : 0, 0, 'YXZ');
          body.add(screen);
          if (exterior) cabDisplays.push(screen);
        }
      }
      addCabinLight(rig, car, 3.08, -3.8);
      addCabinLight(rig, car, 3.08, 3.8);
      if (i === 0 || i === 3) addCabinLight(rig, car, 3.19, Math.sign(center) * 6.35);
    });

    const attachments = [...gangways, ...bogies] as THREE.Object3D[];
    vehicle.root.add(...attachments);
    const a = new THREE.Vector3(), b = new THREE.Vector3();
    vehicle.updateConnections = () => {
      joints.forEach((position, i) => {
        const left = vehicle.cars[i], right = vehicle.cars[i + 1];
        const connection = gangways[i]!;
        a.set(0, 0, position - offsets[i]).applyQuaternion(left.quaternion).add(left.position);
        b.set(0, 0, position - offsets[i + 1]).applyQuaternion(right.quaternion).add(right.position);
        connection.position.copy(a).lerp(b, 0.5);
        connection.quaternion.copy(left.quaternion).slerp(right.quaternion, 0.5);
        bogies[i + 1]!.position.copy(connection.position);
        bogies[i + 1]!.quaternion.copy(connection.quaternion);
      });
      for (const i of endCars) {
        const car = vehicle.cars[i], bogie = bogies[i === 0 ? 0 : 4]!;
        const position = i === 0 ? -endBogieOffset : endBogieOffset;
        bogie.position.set(0, 0, position - offsets[i]).applyQuaternion(car.quaternion).add(car.position);
        bogie.quaternion.copy(car.quaternion);
      }
    };
    vehicle.updateConnections();

    vehicle.doors.splice(0, vehicle.doors.length, ...doors);
    vehicle.cabDisplays.splice(0, vehicle.cabDisplays.length, ...cabDisplays);
    // The exported body, windscreen and door apertures already have real openings.
    vehicle.cabShells.length = 0;
    vehicle.passengerShells.length = 0;
    vehicle.windowBands.length = 0;
    vehicle.exteriorPaintMaterials = [...exteriorPaint];
    addExteriorLightThrow(vehicle.root, rig, vehicle.trainHalfLengthM, 1.55);
    const setLamps = makeSetExteriorLightsOn(rig);
    vehicle.setExteriorLightsOn = on => {
      setLamps?.(on);
      for (const diffuser of diffusers) diffuser.emissiveIntensity = on ? 2.3 : 0.65;
    };
    const installed = [...attachments, ...(cars as THREE.Object3D[]),
      ...rig.headlightBeams.flatMap(beam => [beam, beam.target]), ...rig.tailGlows, ...rig.cabinLights];
    vehicle.dispose = () => {
      disposeVehicleParts(installed, retain);
      for (const object of installed) object.removeFromParent();
      vehicle.glassMaterial?.dispose();
    };
    return true;
  },
};
