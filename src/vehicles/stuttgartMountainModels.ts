import * as THREE from 'three';
import { makeLabelTexture } from '../labels';
import { registerInteriorFloor, registerSeatAnchors, type InteriorSeatAnchor } from './interiorSeating';
import { addCabinLight, addExteriorLightThrow, makeExteriorLightRig, makeSetExteriorLightsOn } from './parts';
import { makeSsbSurfaceTexture, makeTeakSurfaceTexture, projectFabricUvs } from './surfaceTextures';
import type { VehicleInstance } from './types';
import { disposeVehicleParts, type VehicleModelAsset } from './vehicleModelAsset';

const FUNICULAR_PITCH = Math.atan(0.282);
const RAIL_HEIGHT_OFFSET = 0.09;

function setUvs(geometry: THREE.BufferGeometry, project: (x: number, y: number, z: number) => [number, number]): void {
  const pos = geometry.getAttribute('position');
  const uv = new Float32Array(pos.count * 2);
  for (let i = 0; i < pos.count; i++) uv.set(project(pos.getX(i), pos.getY(i), pos.getZ(i)), i * 2);
  geometry.setAttribute('uv', new THREE.BufferAttribute(uv, 2));
}

function zackeCogPaint(): THREE.DataTexture {
  const width = 512, height = 128;
  const pixels = new Uint8Array(width * height * 4);
  const cogCenters = [[-3.52, 1.58], [3.38, 1.62]];
  const ivory = [248, 247, 239, 255], yellow = [255, 207, 10, 255];
  for (let row = 0; row < height; row++) {
    for (let column = 0; column < width; column++) {
      const along = (column + .5) / width * 14 - 7;
      const up = (row + .5) / height * 4;
      const cog = cogCenters.some(([cx, cy]) => {
        const dx = along - cx, dy = up - cy;
        const radiusSquared = dx * dx + dy * dy;
        const tooth = Math.cos(11 * Math.atan2(dy, dx)) > .34;
        return radiusSquared > 1.27 && radiusSquared < (tooth ? 2.95 : 2.22);
      });
      pixels.set(cog ? ivory : yellow, (row * width + column) * 4);
    }
  }
  const texture = new THREE.DataTexture(pixels, width, height);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.magFilter = THREE.LinearFilter;
  texture.minFilter = THREE.LinearMipmapLinearFilter;
  texture.generateMipmaps = true;
  texture.needsUpdate = true;
  return texture;
}

type MountainModel = 'zacke' | 'seilbahn';

function createAsset(kind: MountainModel): VehicleModelAsset {
  const zacke = kind === 'zacke';
  const designId = zacke ? 'ssb-zt42' : 'ssb-standseilbahn';
  return {
    path: `/data/vehicles/${designId}.glb.gz`,
    matches: definition => definition.cityId === 'stuttgart' && definition.vehicleKind === kind &&
      (!definition.vehicleDesignId || definition.vehicleDesignId === designId),
    install(vehicle, model, definition, display, previousParts) {
      const body = model.getObjectByName(zacke ? 'railcar' : 'funicular');
      const trailer = zacke ? model.getObjectByName('bicycleWagon') : undefined;
      const [car] = vehicle.cars;
      const oldFunicular = vehicle.root.getObjectByName('Funicular step body');
      const reversed = !zacke && (definition.funicularFacesBackward ?? ((oldFunicular?.rotation.y ?? 0) > Math.PI / 2));
      if (!car || !body || (zacke && (!trailer || !Number.isFinite(trailer.userData.centerOffsetM)))) return false;
      const doorNodes = body.children.filter(child => child.name.startsWith('door'));
      if (doorNodes.length !== (zacke ? 8 : 6) || doorNodes.some(({ userData }) =>
        zacke ? ![-1, 1].includes(userData.direction) || !Number.isFinite(userData.slideOutM)
          : !Number.isFinite(userData.swingRadians))) return false;

      const rig = makeExteriorLightRig();
      const cabinDiffusers = new Set<THREE.MeshStandardMaterial>();
      const paint = new Set<THREE.MeshStandardMaterial>();
      const replaced = new Set<THREE.Material>();
      const glass = vehicle.glassMaterial;
      let livery: THREE.Texture | undefined;
      let fabric: THREE.Texture | undefined;
      let teak: THREE.Texture | undefined;
      const cabShells: THREE.Mesh[] = [];
      model.traverse(object => {
        if (!(object instanceof THREE.Mesh) || !(object.material instanceof THREE.MeshStandardMaterial)) return;
        const material = object.material;
        if (material.transparent && glass) {
          object.material = glass;
          replaced.add(material);
        }
        if (object.material.transparent) object.material.depthWrite = false;
        object.castShadow = object.receiveShadow = !object.material.transparent;
        if (object.parent?.name === 'cabShell' || object.name === 'cabShell') cabShells.push(object);
        const name = material.name;
        if (/yellow paint|Exterior •/.test(name)) paint.add(material);
        if (name.includes('ivory cog graphics')) {
          livery ??= zackeCogPaint();
          setUvs(object.geometry, (_x, y, z) => [(7 - z) / 14, y / 4]);
          material.map = livery;
          material.color.setHex(0xffffff);
        } else if (name.startsWith('Blue patterned moquette')) {
          fabric ??= makeSsbSurfaceTexture('fabric');
          projectFabricUvs(object.geometry);
          material.map = fabric;
          material.color.setHex(0xffffff);
        } else if (name.startsWith('Exterior •')) {
          teak ??= makeTeakSurfaceTexture();
          const onEnd = name.includes('end-grain');
          const slope = FUNICULAR_PITCH;
          setUvs(object.geometry, (x, y, z) => {
            const originalX = z * Math.cos(slope) - y * Math.sin(slope);
            const originalZ = y * Math.cos(slope) + z * Math.sin(slope);
            return [originalZ / 2, (onEnd ? x : originalX) * 3.5];
          });
          material.map = teak;
          material.color.setHex(0xffffff);
        }
        if (/headlamp lens|warm white marker light|white lamp|headlamp optic|warm-white lamp/i.test(name)) rig.headLampMaterials.push(material);
        if (/Red marker jewel|Tail lamp|Red lamp|Red position/i.test(name)) rig.tailLampMaterials.push(material);
        if (/Warm-white light diffusers|Warm interior lamp diffuser/.test(name)) cabinDiffusers.add(material);
      });
      for (const material of replaced) material.dispose();

      const doors: VehicleInstance['doors'] = [];
      for (const node of doorNodes) {
        if (zacke) {
          const pivot = new THREE.Group();
          pivot.name = 'Zacke sliding door pivot';
          pivot.position.z = node.position.z;
          node.position.z = 0;
          body.add(pivot);
          pivot.add(node);
          doors.push({ group: pivot, closedZ: pivot.position.z, direction: node.userData.direction,
            slideOutM: node.userData.slideOutM });
        } else {
          const hinge = new THREE.Group();
          hinge.name = 'Seilbahn door hinge';
          hinge.position.copy(node.position);
          hinge.rotation.x = FUNICULAR_PITCH;
          body.add(hinge);
          hinge.add(node);
          node.position.set(0, 0, 0);
          node.rotation.x = -FUNICULAR_PITCH;
          doors.push({ group: hinge, closedYaw: 0, swingRadians: node.userData.swingRadians });
        }
      }

      const signs: THREE.Mesh[] = [];
      if (zacke) {
        const route = new THREE.MeshBasicMaterial({
          map: makeLabelTexture(`${definition.line} ${definition.destination}`, {
            width: 768, height: 128, bg: '#10151a', fg: '#ffbd40',
          }),
          toneMapped: false,
        });
        for (const end of [-1, 1]) {
          const sign = new THREE.Mesh(new THREE.PlaneGeometry(1.37, .213), route);
          sign.name = 'Zacke destination display';
          sign.position.set(0, 2.975, end * 8.88);
          sign.rotation.set(-.38, end < 0 ? Math.PI : 0, 0, 'YXZ');
          body.add(sign);
          signs.push(sign);
        }
        for (const marker of body.children.filter(child => child.name.startsWith('screen'))) {
          const board = new THREE.Mesh(new THREE.PlaneGeometry(marker.userData.width, marker.userData.height), display);
          board.name = 'Zacke next-stop display';
          board.position.copy(marker.position);
          board.rotation.y = marker.userData.facing < 0 ? Math.PI : 0;
          body.add(board);
        }
      }

      for (const part of previousParts) part.removeFromParent();
      body.position.y = RAIL_HEIGHT_OFFSET;
      body.rotation.y = reversed ? Math.PI : 0;
      car.add(body);
      if (trailer) {
        const wagon = new THREE.Group();
        wagon.name = 'Zacke bicycle wagon';
        wagon.userData.centerOffsetM = trailer.userData.centerOffsetM;
        wagon.position.z = trailer.userData.centerOffsetM;
        trailer.position.y = RAIL_HEIGHT_OFFSET;
        wagon.add(trailer);
        vehicle.cars.unshift(wagon);
        vehicle.root.add(wagon);
      }
      car.userData.interiorSeating = undefined;
      registerInteriorFloor(car, (zacke ? .40 : .88) + RAIL_HEIGHT_OFFSET);
      const seats = (body.userData.seatAnchors as InteriorSeatAnchor[] | undefined) ?? [];
      registerSeatAnchors(car, seats.map(seat => ({
        ...seat, x: reversed ? -seat.x : seat.x, z: reversed ? -seat.z : seat.z,
        y: seat.y + RAIL_HEIGHT_OFFSET,
        floorY: seat.floorY === undefined ? undefined : seat.floorY + RAIL_HEIGHT_OFFSET,
        yaw: seat.yaw + (reversed ? Math.PI : 0),
      })));

      car.userData.passengerCameraLocal = zacke ? [.03, 1.97, -3.49] : [.03, 2.43, reversed ? 3.58 : -3.58];
      car.userData.passengerLookAtLocal = zacke ? [0, 1.94, 6.0] : [0, 2.17, reversed ? -3.7 : 3.7];
      car.userData.cabCameraLocal = zacke ? [.29, 2.27, 8.05] : (reversed ? [.12, 2.71, 3.66] : [-.12, 2.16, 5.04]);
      car.userData.cabLookAtLocal = [0, zacke ? 1.55 : 2.0, 32];

      addCabinLight(rig, body, zacke ? 2.78 : 2.89, -2.8);
      addCabinLight(rig, body, zacke ? 2.78 : 2.70, 2.8);
      addExteriorLightThrow(car, rig, zacke ? 9.91 : 4.93, zacke ? 1.04 : .85);
      if (trailer) trailer.add(...rig.tailGlows.map(glow => {
        glow.position.set(0, .87, -5.95);
        return glow;
      }));

      vehicle.doors.splice(0, vehicle.doors.length, ...doors);
      vehicle.cabDisplays.splice(0, vehicle.cabDisplays.length, ...signs);
      vehicle.cabShells.splice(0, vehicle.cabShells.length, ...cabShells);
      // The exported body has real window and door apertures and separate liners.
      vehicle.passengerShells.length = 0;
      vehicle.windowBands.length = 0;
      vehicle.exteriorPaintMaterials = [...paint];
      const setLamps = makeSetExteriorLightsOn(rig);
      vehicle.setExteriorLightsOn = on => {
        setLamps?.(on);
        for (const diffuser of cabinDiffusers) diffuser.emissiveIntensity = on ? 2.0 : .65;
      };
      const installed = [body, ...(trailer ? [trailer] : []),
        ...rig.headlightBeams.flatMap(beam => [beam, beam.target]), ...rig.tailGlows];
      vehicle.dispose = () => {
        disposeVehicleParts(installed, [display]);
        for (const object of installed) object.removeFromParent();
      };
      return true;
    },
  };
}

export const zackeAsset = createAsset('zacke');
export const seilbahnAsset = createAsset('seilbahn');
