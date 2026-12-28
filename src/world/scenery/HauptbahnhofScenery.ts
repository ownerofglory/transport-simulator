import * as THREE from 'three';
import { disposeStationModel, loadStationModel } from '../stations/StationModelGeometry';
import { HAUPTBAHNHOF_SITE, fromSite, siteGroundM, siteRail } from './hauptbahnhofSite';

const MODEL_URL = '/data/stations/hauptbahnhof-terminus.glb.gz';
const EDGE_STEP_M = 12;
const EDGE_FOOT_M = 2;
// The drawn terrain lies a little below its sampled height.
const EDGE_TOP_M = 0.5;
// The app sets vehicles and its own rails this far above the ground.
const RAIL_ABOVE_GROUND_M = 0.3;

type Options = {
  projectGeo(lat: number, lon: number): THREE.Vector3;
  groundHeight(lat: number, lon: number): Promise<number>;
  /** Height of the street in front of the station, given the terrain there. Undefined leaves the station out. */
  streetHeight?(terrainM: number): number | undefined;
  loadWithinM: number;
  /** Frees the model again beyond this distance. */
  unloadBeyondM?: number;
};

const areaTest = HAUPTBAHNHOF_SITE.areas.map(([x0, x1, y0, y1]) =>
  `(p.x > ${x0.toFixed(2)} && p.x < ${x1.toFixed(2)} && p.y > ${y0.toFixed(2)} && p.y < ${y1.toFixed(2)})`).join(' || ');

/**
 * The terminus with the Bonatzbau and its building site. It stands level on the app's rough terrain, so once it is
 * loaded, terrain and map scenery are cut away inside the site and a retaining edge closes the step around it.
 */
export class HauptbahnhofScenery {
  readonly root = new THREE.Group();
  private readonly center: THREE.Vector3;
  private readonly sin: number;
  private readonly cos: number;
  private readonly cut = { value: 0 };
  private readonly frame: { value: THREE.Vector4 };
  private model?: THREE.Group;
  private edge?: THREE.Mesh;
  private streetM = 0;
  private daylight = 1;
  /** Counts requests, so that one superseded by unloading is dropped. */
  private request = 0;
  private wanted = false;
  private disposed = false;

  constructor(private readonly options: Options) {
    const { center } = HAUPTBAHNHOF_SITE;
    this.center = options.projectGeo(center.lat, center.lon);
    const ahead = fromSite({ x: 0, y: 100 });
    const forward = options.projectGeo(ahead.lat, ahead.lon).sub(this.center).setY(0).normalize();
    this.sin = forward.x;
    this.cos = forward.z;
    this.frame = { value: new THREE.Vector4(this.center.x, this.center.z, this.sin, this.cos) };
    this.root.name = 'Stuttgart Hauptbahnhof terminus';
    this.root.position.set(this.center.x, 0, this.center.z);
    this.root.rotation.y = Math.atan2(this.sin, this.cos);
  }

  get ready(): boolean { return !!this.model; }

  update(x: number, z: number): void {
    const away = Math.hypot(x - this.center.x, z - this.center.z);
    if (!this.wanted && away < this.options.loadWithinM) {
      this.wanted = true;
      void this.load(++this.request);
    } else if (this.wanted && away > (this.options.unloadBeyondM ?? Infinity)) {
      this.wanted = false;
      this.request++;
      this.unload();
    }
  }

  /** Ground below trains at the platforms, in place of the terrain. */
  trackGround(x: number, z: number, terrainM: number): number {
    if (!this.model) return terrainM;
    const dx = x - this.center.x, dz = z - this.center.z;
    const rail = siteRail({ x: dz * this.sin - dx * this.cos, y: dx * this.sin + dz * this.cos });
    return rail ? THREE.MathUtils.lerp(terrainM, this.streetM + rail.heightM - RAIL_ABOVE_GROUND_M, rail.weight) : terrainM;
  }

  /** Hides map scenery below `object` inside the site while the model stands there. Placed models, like the LBBW tower, stay. */
  cutOut(object: THREE.Object3D): void {
    object.traverse(child => {
      if (!(child instanceof THREE.Mesh) || child.userData.placedModel) return;
      for (const material of Array.isArray(child.material) ? child.material : [child.material]) this.cutMaterial(material);
    });
  }

  /** Hides the station, and with it the cut, while the camera is underground. */
  setVisible(visible: boolean): void {
    this.root.visible = visible;
    this.cut.value = Number(visible && this.ready);
  }

  /** Fades the baked fill light, which would make the whole station glow at night. */
  setDaylightFactor(daylight: number): void {
    this.daylight = THREE.MathUtils.clamp(daylight, 0, 1);
    this.model?.traverse(object => {
      if (object instanceof THREE.Mesh && object.material.userData.fillLight) object.material.emissiveIntensity = this.daylight;
    });
  }

  dispose(): void {
    this.disposed = true;
    this.unload();
    this.root.removeFromParent();
  }

  private cutMaterial(material: THREE.Material): void {
    // Only lit materials carry the view position this needs.
    if (!(material instanceof THREE.MeshStandardMaterial || material instanceof THREE.MeshLambertMaterial)
      || material.userData.terminusCut) return;
    material.userData.terminusCut = true;
    const { cut, frame } = this;
    material.onBeforeCompile = shader => {
      shader.uniforms.terminusCut = cut;
      shader.uniforms.terminusFrame = frame;
      shader.fragmentShader = shader.fragmentShader
        .replace('#include <common>', '#include <common>\nuniform float terminusCut;\nuniform vec4 terminusFrame;')
        .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
          if (terminusCut > 0.5) {
            vec2 d = (transpose(mat3(viewMatrix)) * -vViewPosition + cameraPosition).xz - terminusFrame.xy;
            vec2 p = vec2(d.y * terminusFrame.z - d.x * terminusFrame.w, d.x * terminusFrame.z + d.y * terminusFrame.w);
            if (${areaTest}) discard;
          }`);
    };
    material.customProgramCacheKey = () => 'terminus-cut';
    material.needsUpdate = true;
  }

  private async load(request: number): Promise<void> {
    try {
      const reference = fromSite(HAUPTBAHNHOF_SITE.streetReference);
      const terrainM = await this.options.groundHeight(reference.lat, reference.lon);
      const streetM = this.options.streetHeight ? this.options.streetHeight(terrainM) : terrainM;
      if (streetM === undefined || request !== this.request) return;
      const [model, edge] = await Promise.all([loadStationModel(MODEL_URL, 'Hauptbahnhof · Kopfbahnhof'), this.buildEdge(streetM)]);
      if (this.disposed || request !== this.request) {
        disposeStationModel(model);
        disposeEdge(edge);
        return;
      }
      model.traverse(object => { if (object instanceof THREE.Mesh) object.castShadow = true; });
      this.model = model;
      this.setDaylightFactor(this.daylight);
      this.edge = edge;
      this.streetM = streetM;
      this.root.position.y = streetM;
      this.root.add(model, edge);
      this.cut.value = Number(this.root.visible);
    } catch (error) {
      console.warn('Hauptbahnhof model unavailable. Keeping the map buildings.', error);
    }
  }

  private unload(): void {
    this.cut.value = 0;
    if (this.model) disposeStationModel(this.model);
    if (this.edge) disposeEdge(this.edge);
    this.model = this.edge = undefined;
  }

  /** Wall between the level site and the terrain around it, whichever is higher. */
  private async buildEdge(streetM: number): Promise<THREE.Mesh> {
    const { outline } = HAUPTBAHNHOF_SITE;
    const points = outline.flatMap(([x, y], index) => {
      const [nextX, nextY] = outline[(index + 1) % outline.length];
      const steps = Math.ceil(Math.hypot(nextX - x, nextY - y) / EDGE_STEP_M);
      return Array.from({ length: steps }, (_, step) => ({ x: x + (nextX - x) * step / steps, y: y + (nextY - y) * step / steps }));
    });
    const terrain = await Promise.all(points.map(point => {
      const { lat, lon } = fromSite(point);
      return this.options.groundHeight(lat, lon);
    }));
    const positions: number[] = [], indices: number[] = [];
    points.forEach((point, i) => {
      const site = siteGroundM(point), ground = terrain[i] - streetM;
      positions.push(-point.x, Math.min(site, ground) - EDGE_FOOT_M, point.y, -point.x, Math.max(site, ground - EDGE_TOP_M), point.y);
      const a = i * 2, b = (i + 1) % points.length * 2;
      indices.push(a, b, b + 1, a, b + 1, a + 1);
    });
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
    geometry.setIndex(indices);
    geometry.computeVertexNormals();
    const edge = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({ color: 0x8b877d, roughness: 0.95, side: THREE.DoubleSide }));
    edge.name = 'Hauptbahnhof retaining edge';
    edge.receiveShadow = true;
    return edge;
  }
}

function disposeEdge(edge: THREE.Mesh): void {
  edge.removeFromParent();
  edge.geometry.dispose();
  (edge.material as THREE.Material).dispose();
}
