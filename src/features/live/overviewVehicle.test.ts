import { describe, expect, it } from 'vitest';
import * as THREE from 'three';
import { mergeOverviewVehicle, prepareOverviewVehicle } from './LiveVehicleModels';

describe('prepareOverviewVehicle', () => {
  it('removes real lights while preserving emissive vehicle meshes', () => {
    const root = new THREE.Group();
    const body = new THREE.Mesh(
      new THREE.BoxGeometry(),
      new THREE.MeshStandardMaterial({ emissive: 0xffaa22 })
    );
    body.castShadow = true;
    body.add(new THREE.SpotLight(), new THREE.PointLight());
    root.add(body);

    prepareOverviewVehicle(root);

    const lights: THREE.Light[] = [];
    root.traverse((object) => {
      if (object instanceof THREE.Light) lights.push(object);
    });
    expect(lights).toHaveLength(0);
    expect(body.parent).toBe(root);
    expect(body.castShadow).toBe(false);
    expect((body.material as THREE.MeshStandardMaterial).emissive.getHex()).toBe(0xffaa22);
  });

  it('hides follow-only close-up details on pooled overview models', () => {
    const root = new THREE.Group();
    const exterior = new THREE.Mesh(new THREE.BoxGeometry(), new THREE.MeshBasicMaterial());
    const closeUp = new THREE.Mesh(new THREE.BoxGeometry(), new THREE.MeshBasicMaterial());
    closeUp.userData.liveOverviewOmit = true;
    root.add(exterior, closeUp);

    prepareOverviewVehicle(root);

    expect(exterior.parent).toBe(root);
    expect(closeUp.parent).toBe(root);
    expect(closeUp.visible).toBe(false);
  });
});

describe('mergeOverviewVehicle', () => {
  function meshCount(root: THREE.Object3D): number {
    let n = 0;
    root.traverse((o) => { if (o instanceof THREE.Mesh) n++; });
    return n;
  }

  it('collapses each car into one mesh per material without moving geometry', () => {
    const paint = new THREE.MeshStandardMaterial();
    const glass = new THREE.MeshStandardMaterial({ transparent: true });
    const root = new THREE.Group();
    const car = new THREE.Group();
    car.position.set(0, 0, 10);
    for (let i = 0; i < 6; i++) {
      const part = new THREE.Mesh(new THREE.BoxGeometry(1, 1, 1), i % 2 ? glass : paint);
      part.position.set(i, 1, 0);
      const holder = new THREE.Group();
      holder.add(part);
      car.add(holder);
    }
    root.add(car);
    root.updateMatrixWorld(true);
    const before = new THREE.Box3().setFromObject(root);

    mergeOverviewVehicle(root, [car]);

    expect(meshCount(root)).toBe(2);
    expect(car.parent).toBe(root);
    root.updateMatrixWorld(true);
    const after = new THREE.Box3().setFromObject(root);
    expect(after.min.distanceTo(before.min)).toBeLessThan(1e-6);
    expect(after.max.distanceTo(before.max)).toBeLessThan(1e-6);
  });

  it('keeps cars separate so they can still articulate', () => {
    const material = new THREE.MeshBasicMaterial();
    const root = new THREE.Group();
    const cars = [new THREE.Group(), new THREE.Group()];
    for (const car of cars) {
      car.add(new THREE.Mesh(new THREE.BoxGeometry(), material), new THREE.Mesh(new THREE.BoxGeometry(), material));
      root.add(car);
    }

    mergeOverviewVehicle(root, cars);

    for (const car of cars) expect(meshCount(car)).toBe(1);
  });

  it('leaves hidden and instanced meshes untouched', () => {
    const material = new THREE.MeshBasicMaterial();
    const root = new THREE.Group();
    const hidden = new THREE.Mesh(new THREE.BoxGeometry(), material);
    hidden.visible = false;
    const seats = new THREE.InstancedMesh(new THREE.BoxGeometry(), material, 4);
    root.add(hidden, seats, new THREE.Mesh(new THREE.BoxGeometry(), material), new THREE.Mesh(new THREE.BoxGeometry(), material));

    mergeOverviewVehicle(root, []);

    expect(hidden.parent).toBe(root);
    expect(seats.parent).toBe(root);
    expect(meshCount(root)).toBe(3);
  });
});
