import * as THREE from 'three';
import { expect, it, vi } from 'vitest';
import { loadGltfModel } from '../../engine/assets/gltfModel';
import { loadStationModel } from './StationModelGeometry';

vi.mock('../../engine/assets/gltfModel', () => ({ loadGltfModel: vi.fn() }));

it('replaces refracting glass with plain transparency and leaves other materials alone', async () => {
  const glass = new THREE.MeshPhysicalMaterial({ transmission: 0.93 });
  const painted = new THREE.MeshPhysicalMaterial();
  const pane = new THREE.Mesh(new THREE.PlaneGeometry(), glass);
  const wall = new THREE.Mesh(new THREE.PlaneGeometry(), painted);
  vi.mocked(loadGltfModel).mockResolvedValue(new THREE.Group().add(pane, wall));

  await loadStationModel('station.glb.gz', 'Station');

  expect(glass).toMatchObject({ transmission: 0, transparent: true, depthWrite: false });
  expect(glass.opacity).toBeLessThan(1);
  expect(painted).toMatchObject({ transparent: false, opacity: 1, depthWrite: true });
});
