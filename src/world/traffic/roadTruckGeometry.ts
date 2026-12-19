import * as THREE from 'three';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { axleCylinder } from './trafficMeshUtils';

type Point = [number, number, number];

export const TRUCK_WHEEL_RADIUS_M = .465;
const axles = [2.46, -1.32, -2.40];
export const truckWheelPositions: [number, number][] = axles.flatMap(z => [[1.035, z], [-1.035, z]]);

// Cab profile from sill to air deflector. Front and side surfaces share the same
// rounded section, including the rake of the windscreen and the curved visor.
const cabProfile = [
  [.94,1.115,3.54,1.18,.21], [1.12,1.188,3.645,1.15,.22],
  [1.44,1.215,3.672,1.15,.245], [1.80,1.225,3.617,1.15,.25],
  [2.19,1.22,3.588,1.15,.26], [2.59,1.215,3.474,1.15,.24],
  [3.04,1.205,3.30,1.14,.245], [3.24,1.187,3.224,1.145,.24],
  [3.41,1.152,3.15,1.16,.22], [3.56,1.088,3.02,1.175,.19],
  [3.68,.972,2.77,1.205,.15], [3.76,.740,2.49,1.26,.105],
] as const;

function rows(from: number, to: number, steps: number): number[] {
  return Array.from({ length: steps + 1 }, (_, i) => THREE.MathUtils.lerp(from, to, i / steps));
}

function cabAt(y: number, column: 1 | 2 | 3 | 4): number {
  const high = cabProfile.findIndex(row => row[0] >= y);
  if (high <= 0) return cabProfile[high === 0 ? 0 : cabProfile.length - 1][column];
  const a = cabProfile[high - 1], b = cabProfile[high];
  return THREE.MathUtils.lerp(a[column], b[column], (y - a[0]) / (b[0] - a[0]));
}

function face(u: number, y: number, offset = 0): Point {
  const angle = Math.max(0, Math.abs(u) - .78) / .22 * Math.PI / 2;
  const edge = Math.abs(u) <= .78 ? Math.abs(u) : .78 + .22 * Math.sin(angle);
  const x = Math.sign(u) * cabAt(y, 1) * edge;
  const z = cabAt(y, 2) - .052 * u * u - cabAt(y, 4) * (1 - Math.cos(angle));
  return [x, y, z + offset];
}

function side(sign: number, t: number, y: number, offset = 0): Point {
  const [x, , z] = face(sign, y);
  return [x + sign * (offset + .024 * Math.sin(t * Math.PI)), y, THREE.MathUtils.lerp(z, cabAt(y, 3), t)];
}

function sheet(labelRows: readonly number[], columns: number, point: (row: number, t: number) => Point, reverse = false): THREE.BufferGeometry {
  const positions: number[] = [];
  const indices: number[] = [];
  for (const row of labelRows) for (let j = 0; j <= columns; j++) positions.push(...point(row, j / columns));
  for (let i = 1; i < labelRows.length; i++) {
    for (let j = 0; j < columns; j++) {
      const a = (i - 1) * (columns + 1) + j;
      const b = a + columns + 1;
      indices.push(...(reverse ? [a, b, a + 1, a + 1, b, b + 1] : [a, a + 1, b, a + 1, b + 1, b]));
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

function patch(lo: number, hi: number, bottom: number, top: number, radius: number,
  project: (u: number, y: number) => Point, reverse = false): THREE.BufferGeometry {
  const levels = [...new Set([...rows(bottom, top, 12), ...rows(bottom,bottom+radius,4), ...rows(top-radius,top,4)])].sort((a,b) => a-b);
  return sheet(levels, 18, (y,t) => {
    const corners = Math.min(1, Math.min(y - bottom, top - y) / radius);
    const inset = radius * (1 - Math.sqrt(Math.max(0, 1 - (1 - corners) ** 2)));
    return project(THREE.MathUtils.lerp(lo + inset, hi - inset, t), y);
  }, reverse);
}

function block(size: Point, at: Point, radius = 0): THREE.BufferGeometry {
  const geo = radius ? new RoundedBoxGeometry(...size, 2, radius) : new THREE.BoxGeometry(...size);
  return geo.translate(...at);
}

function pipe(path: Point[], radius: number): THREE.BufferGeometry {
  return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(path.map(p => new THREE.Vector3(...p))),
    Math.max(3, path.length * 2), radius, 6, false);
}

function join(parts: THREE.BufferGeometry[]): THREE.BufferGeometry {
  const prepared = parts.map(geometry => {
    geometry.deleteAttribute('uv');
    if (!geometry.index) return geometry;
    const unindexed = geometry.toNonIndexed();
    geometry.dispose();
    return unindexed;
  });
  const result = mergeGeometries(prepared)!;
  for (const geometry of prepared) geometry.dispose();
  result.computeBoundingSphere();
  return result;
}

const cab: THREE.BufferGeometry[] = [];
const glass: THREE.BufferGeometry[] = [];
const trim: THREE.BufferGeometry[] = [];
const metal: THREE.BufferGeometry[] = [];
const accent: THREE.BufferGeometry[] = [];
const plates: THREE.BufferGeometry[] = [];
const headlamps: THREE.BufferGeometry[] = [];
const taillamps: THREE.BufferGeometry[] = [];

const cabLevels = cabProfile.map(row => row[0]);
cab.push(sheet(cabLevels, 32, (y,t) => face(2*t-1,y)));
for (const sign of [-1,1]) {
  cab.push(sheet(cabLevels, 12, (y,t) => side(sign,t,y), sign<0));
  const sideProject = (offset: number) => (t: number,y: number) => side(sign,t,y,offset);
  trim.push(patch(.084,.652,2.14,3.113,.092,sideProject(.005),sign<0));
  glass.push(patch(.108,.621,2.19,3.065,.085,sideProject(.013),sign<0));

  const doorSeam = [[.106,1.38],[.099,2.12],[.095,2.95],[.144,3.125],[.627,3.125],
    [.662,2.97],[.663,2.14],[.663,1.37],[.548,1.245],[.206,1.26],[.106,1.38]];
  trim.push(pipe(doorSeam.map(([t,y]) => side(sign,t,y,.008)),.009));
  trim.push(block([.046,.075,.19],side(sign,.58,1.91,.023),.022));
  metal.push(block([.046,.024,.113],side(sign,.58,1.918,.045),.009));
  // Mirror housings on swept arms and fenders surrounding the rolling front axle.
  const anchor = side(sign,.12,2.80,.018);
  trim.push(pipe([anchor,[sign*1.35,2.88,3.195],[sign*1.401,2.885,3.064]],.037));
  trim.push(block([.105,.255,.178],[sign*1.405,2.77,3.035],.038));
  metal.push(block([.072,.207,.015],[sign*1.407,2.783,2.944],.006));
  const fender = rows(Math.PI,0,20).map((angle): Point =>
    [sign*1.205,.465+.536*Math.sin(angle),axles[0]+.536*Math.cos(angle)]);
  trim.push(pipe(fender,.05));
  metal.push(block([.196,.044,.38],[sign*1.100,.432,1.60],.016));
  metal.push(block([.184,.044,.34],[sign*1.117,.599,1.62],.016));
  trim.push(block([.221,.355,.39],[sign*1.049,.61,1.60],.065));
  for (const y of rows(2.18,2.80,10)) {
    trim.push(block([.014,.029,.256],side(sign,.857,y,.014),.006));
  }
  accent.push(patch(.02,.96,1.241,1.318,.023,sideProject(.016),sign<0));
}
cab.push(block([1.51,.072,1.23],[0,3.723,1.88],.035));
cab.push(sheet(cabLevels, 8, (y,t) => [cabAt(y,1) * (1-2*t), y, cabAt(y,3)]));

trim.push(patch(-.945,.945,2.137,3.24,.099,(u,y) => face(u,y,.023)));
glass.push(patch(-.902,.902,2.195,3.178,.082,(u,y) => face(u,y,.042)));
trim.push(patch(-.967,.967,3.232,3.405,.076,(u,y) => face(u,y,.048)));
metal.push(patch(-.72,.72,3.32,3.347,.011,(u,y) => face(u,y,.065)));
for (const sign of [-1,1]) {
  trim.push(pipe([face(sign*.60,2.218,.055),face(sign*.33,2.312,.058),face(sign*.06,2.439,.058)],.013));
  trim.push(pipe([face(sign*.43,2.389,.061),face(sign*.15,2.415,.061),face(-sign*.09,2.440,.060)],.012));
}

// An inset wide grille and low running lights give the upright nose its own face.
trim.push(patch(-.879,.879,1.134,2.061,.124,(u,y) => face(u,y,.013)));
for (let i = 0; i < 5; i++) {
  const y = 1.24 + i * .172;
  const w = .715 + .027 * i;
  const swept = (u: number, h: number) => face(u,h+.063*u*u,.033);
  metal.push(patch(-w,w,y,y+.051,.018,swept));
}
accent.push(patch(-.835,.835,1.082,1.136,.020,(u,y) => face(u,y+.046*u*u,.035)));

const bumperFace = (u: number, y: number, offset = 0): Point => {
  const p = face(u,1.12);
  return [p[0] * (.95+.05*(y-.42)/.73), y, p[2] + offset - .114 * (1-y/1.15)];
};
trim.push(patch(-1,1,.415,1.18,.13,bumperFace));
trim.push(block([2.19,.114,.40],[0,.448,3.407],.054));
metal.push(patch(-.684,.684,.438,.484,.018,(u,y) => bumperFace(u,y,.017)));
for (const sign of [-1,1]) {
  const mapped = (u: number,y: number,offset: number) => bumperFace(sign*u,y+.061*u,.017+offset);
  metal.push(patch(.606,.977,.659,1.085,.08,(u,y) => mapped(u,y,0),sign<0));
  trim.push(patch(.648,.959,.685,1.053,.066,(u,y) => mapped(u,y,.011),sign<0));
  headlamps.push(patch(.682,.910,.844,.987,.049,(u,y) => mapped(u,y,.020),sign<0));
  headlamps.push(pipe([mapped(.670,1.022,.025),mapped(.794,1.035,.025),mapped(.933,1.040,.025)],.012));
  headlamps.push(patch(.766,.878,.548,.612,.028,(u,y) => mapped(u,y,.018),sign<0));
}
plates.push(block([.476,.102,.018],bumperFace(0,.554,.04),.009));

// The freight body keeps the compact rigid truck's street footprint. Recessed
// side panels, corner extrusions and locking bars give it a built-up silhouette.
const cargo = block([2.45,2.39,4.64],[0,2.535,-1.47],.105);
const frontCargo = .85;
const rearCargo = -3.79;
const rearDoorZ = rearCargo-.021;
trim.push(block([2.15,.202,7.01],[0,.806,-.15],.056));
trim.push(block([2.303,.515,4.52],[0,1.112,-1.47],.071));
trim.push(block([1.84,.175,3.00],[0,.512,1.065],.057));
trim.push(block([2.162,.132,.224],[0,.542,rearCargo+.026],.044));
metal.push(block([2.175,.060,.094],[0,.543,rearCargo-.087],.019));
for (const sign of [-1,1]) {
  const x = sign*1.224;
  trim.push(block([.028,2.155,4.378],[x,2.531,-1.471],.013));
  accent.push(block([.023,.095,4.38],[x*1.013,1.598,-1.47],.011));
  metal.push(block([.043,.056,4.516],[x,1.379,-1.47],.014));
  metal.push(block([.043,.048,4.515],[x,3.681,-1.47],.013));
  for (const z of [frontCargo-.053,rearCargo+.054]) {
    metal.push(block([.038,2.255,.067],[x*.985,2.535,z],.016));
  }
  // Slim forward side skirts stop ahead of the rear bogie, leaving the tyres visible.
  trim.push(block([.208,.444,1.89],[sign*1.039,.693,.425],.104));
  for (const z of axles.slice(1)) {
    const arch = rows(Math.PI, 0, 20).map((angle): Point =>
      [sign*1.181,.465+.495*Math.sin(angle),z+.495*Math.cos(angle)]);
    trim.push(pipe(arch,.034));
  }
  metal.push(block([.13,.046,1.62],[sign*1.128,.528,.49],.013));
  metal.push(new THREE.CylinderGeometry(.197,.197,.92,14).rotateX(Math.PI/2).translate(sign*.854,.671,.762));
  for (const z of [.398,1.112]) {
    trim.push(new THREE.CylinderGeometry(.201,.201,.040,14).rotateX(Math.PI/2).translate(sign*.854,.671,z));
  }
  for (const z of [-3.02,-.33,.68]) {
    accent.push(block([.025,.064,.148],[sign*1.171,.952,z],.012));
  }

  trim.push(block([1.078,2.126,.042],[sign*.552,2.534,rearDoorZ],.028));
  for (const xBar of [.388,.850]) {
    metal.push(new THREE.CylinderGeometry(.023,.023,2.03,8).translate(sign*xBar,2.528,rearDoorZ-.031));
    metal.push(block([.133,.035,.037],[sign*(xBar-.057),1.969,rearDoorZ-.054],.010));
    for (const y of [1.66,2.24,3.44]) metal.push(block([.085,.049,.043],[sign*xBar,y,rearDoorZ-.025],.009));
  }
  for (const y of [1.67,2.53,3.39]) {
    metal.push(block([.179,.053,.045],[sign*1.08,y,rearDoorZ-.028],.011));
  }
  trim.push(block([.551,.182,.123],[sign*.796,.721,rearCargo-.04],.035));
  taillamps.push(block([.376,.093,.052],[sign*.813,.741,rearCargo-.115],.017));
  taillamps.push(block([.068,.060,.034],[sign*1.098,3.61,rearDoorZ-.022],.012));
}
metal.push(block([2.231,.059,.055],[0,1.427,rearDoorZ-.016],.018));
metal.push(block([2.229,.063,.050],[0,3.649,rearDoorZ-.015],.014));
plates.push(block([.437,.093,.023],[0,.727,rearCargo-.126],.009));

const rim = [axleCylinder(.267,.312,18), axleCylinder(.115,.340,16)];
for (const sideSign of [-1,1]) {
  rim.push(new THREE.TorusGeometry(.191,.021,7,18).rotateY(Math.PI/2).translate(sideSign*.166,0,0));
  for (let i = 0; i < 8; i++) {
    const a = 2*Math.PI*i/8;
    rim.push(axleCylinder(.023,.026,6).translate(sideSign*.178,.144*Math.sin(a),.144*Math.cos(a)));
  }
}

export const roadTruckGeometry = {
  cab: join(cab), cargo, glass: join(glass), trim: join(trim), metal: join(metal), accent: join(accent),
  plates: join(plates), headlamps: join(headlamps), taillamps: join(taillamps),
  tyre: axleCylinder(TRUCK_WHEEL_RADIUS_M,.302,20), rim: join(rim),
};
