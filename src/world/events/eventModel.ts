import * as THREE from 'three';
import { loadGltfModel } from '../../engine/assets/gltfModel';

export type EventModelFile = 'tunnel' | 'horse' | 'fans' | 'fair';

const FIGURE_FAR_M = 22;
const GLOW_NIGHT = 1.5;
const GLOW_DAY = 0.85;

/** One set of materials per loaded file. Colours come from the vertices. */
export type EventMaterials = {
  matt: THREE.MeshStandardMaterial;
  gloss: THREE.MeshStandardMaterial;
  glow: THREE.MeshBasicMaterial;
  flash: THREE.MeshBasicMaterial;
};

function createMaterials(): EventMaterials {
  return {
    matt: new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.82, side: THREE.DoubleSide }),
    gloss: new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.3, metalness: 0.25, side: THREE.DoubleSide }),
    glow: new THREE.MeshBasicMaterial({ vertexColors: true }),
    flash: new THREE.MeshBasicMaterial({ vertexColors: true })
  };
}

/** A loaded file: named templates sharing geometry and materials until `dispose`. */
export class EventModel {
  readonly materials = createMaterials();

  constructor(private readonly scene: THREE.Object3D) {
    scene.traverse(object => {
      if (!(object instanceof THREE.Mesh)) return;
      (object.material as THREE.Material).dispose();
      object.material = this.materials[(object.material as THREE.Material).name as keyof EventMaterials] ?? this.materials.matt;
      object.castShadow = object.material === this.materials.matt || object.material === this.materials.gloss;
    });
  }

  part(name: string): THREE.Object3D {
    const part = this.scene.getObjectByName(name);
    if (!part) throw new Error(`Event model part missing: ${name}`);
    return part;
  }

  /** A person or animal with its near and far version. */
  figure(name: string): THREE.Group {
    const figure = new THREE.Group();
    figure.name = name;
    const lod = new THREE.LOD();
    lod.addLevel(this.part(`${name}-near`).clone(), 0);
    lod.addLevel(this.part(`${name}-far`).clone(), FIGURE_FAR_M, 0.1);
    figure.add(lod);
    return figure;
  }

  names(prefix: string): string[] {
    const names: string[] = [];
    this.scene.traverse(object => { if (object.name.startsWith(prefix) && object.name.endsWith('-near')) names.push(object.name.slice(0, -5)); });
    return names;
  }

  setDaylightFactor(daylight: number): void {
    this.materials.glow.color.setScalar(THREE.MathUtils.lerp(GLOW_NIGHT, GLOW_DAY, daylight));
  }

  dispose(): void {
    this.scene.traverse(object => { if (object instanceof THREE.Mesh) object.geometry.dispose(); });
    for (const material of Object.values(this.materials)) material.dispose();
  }
}

export async function loadEventModel(file: EventModelFile): Promise<EventModel> {
  return new EventModel(await loadGltfModel(`/data/easter-eggs/${file}.glb.gz`, { keepBytes: false }));
}

/** Loads a file at most once at a time and drops it if the owner has lost interest meanwhile. */
export class EventModelSlot {
  model?: EventModel;
  private request = 0;
  private loading = false;

  constructor(private readonly file: EventModelFile, private readonly load = loadEventModel) {}

  want(onReady: (model: EventModel) => void): void {
    if (this.model || this.loading) return;
    this.loading = true;
    const request = ++this.request;
    this.load(this.file).then(model => {
      if (request !== this.request) { model.dispose(); return; }
      this.loading = false;
      this.model = model;
      onReady(model);
    }).catch((error: unknown) => {
      // Stays marked as loading, so a missing file is not asked for every frame.
      if (request === this.request) console.warn(`Event model unavailable: ${this.file}`, error);
    });
  }

  release(): void {
    this.request++;
    this.loading = false;
    this.model?.dispose();
    this.model = undefined;
  }
}
