import * as THREE from 'three';
import { mergeGeometries, mergeVertices } from 'three/addons/utils/BufferGeometryUtils.js';

type Station = readonly [z: number, halfWidth: number, shoulderY: number];
type Greenhouse = readonly [z: number, halfWidth: number, roofY: number];
type CarProfile = {
  name: string;
  body: readonly Station[];
  cabin: readonly Greenhouse[];
  axles: readonly [rear: number, front: number];
  wheelRadiusM: number;
  wheelWidthM: number;
  doors: 2 | 4;
  grilleWidth: number;
  grilleStyle: 'slats' | 'vertical' | 'split';
};

const carProfiles: CarProfile[] = [
  {
    name: 'sport saloon',
    body: [[-2.47,.73,.84],[-2.25,.88,.90],[-1.42,.97,1.00],[-.65,.96,.96],[.67,.95,.93],[1.45,.975,.86],[2.15,.89,.76],[2.45,.72,.69]],
    cabin: [[-1.58,.81,1.013],[-1.05,.72,1.34],[-.59,.70,1.462],[.31,.69,1.456],[.63,.69,1.38],[1.14,.80,.951]],
    axles: [-1.45,1.48], wheelRadiusM: .347, wheelWidthM: .245, doors: 4, grilleWidth: .74, grilleStyle: 'split',
  },
  {
    name: 'executive saloon',
    body: [[-2.48,.69,.78],[-2.19,.87,.90],[-1.46,.95,.96],[-.56,.94,.95],[.61,.94,.91],[1.53,.953,.868],[2.19,.87,.765],[2.46,.74,.72]],
    cabin: [[-1.68,.78,.987],[-1.12,.70,1.307],[-.64,.69,1.456],[.26,.68,1.45],[.51,.68,1.40],[1.11,.79,.927]],
    axles: [-1.46,1.51], wheelRadiusM: .334, wheelWidthM: .225, doors: 4, grilleWidth: .87, grilleStyle: 'vertical',
  },
  {
    name: 'compact sports coupe',
    body: [[-2.10,.66,.72],[-1.91,.86,.81],[-1.29,.94,.886],[-.60,.91,.89],[.49,.91,.84],[1.18,.928,.819],[1.82,.85,.695],[2.08,.67,.637]],
    cabin: [[-1.70,.79,.891],[-1.22,.72,1.142],[-.57,.685,1.337],[.12,.674,1.35],[.44,.68,1.288],[.91,.78,.872]],
    axles: [-1.24,1.27], wheelRadiusM: .324, wheelWidthM: .225, doors: 2, grilleWidth: .91, grilleStyle: 'slats',
  },
  {
    name: 'fastback estate',
    body: [[-2.29,.74,.95],[-2.08,.89,1.02],[-1.33,.931,1.03],[-.53,.92,1.02],[.64,.92,.96],[1.36,.939,.92],[2.01,.85,.80],[2.28,.68,.728]],
    cabin: [[-2.03,.82,1.071],[-1.72,.72,1.408],[-1.37,.717,1.485],[.15,.704,1.493],[.49,.699,1.438],[1.03,.80,.981]],
    axles: [-1.38,1.38], wheelRadiusM: .327, wheelWidthM: .218, doors: 4, grilleWidth: .79, grilleStyle: 'slats',
  },
  {
    name: 'urban crossover',
    body: [[-2.17,.73,.94],[-1.96,.89,1.07],[-1.27,.949,1.142],[-.54,.935,1.124],[.56,.934,1.075],[1.28,.954,1.054],[1.97,.88,.92],[2.19,.74,.846]],
    cabin: [[-1.93,.84,1.108],[-1.65,.73,1.464],[-1.23,.719,1.614],[.25,.715,1.60],[.52,.715,1.545],[.96,.821,1.096]],
    axles: [-1.31,1.31], wheelRadiusM: .363, wheelWidthM: .23, doors: 4, grilleWidth: .82, grilleStyle: 'vertical',
  },
];

type Point = [number, number, number];
type MeshParts = {
  paint: THREE.BufferGeometry[];
  glass: THREE.BufferGeometry[];
  trim: THREE.BufferGeometry[];
  metal: THREE.BufferGeometry[];
  plate: THREE.BufferGeometry[];
  headlamps: THREE.BufferGeometry[];
  taillamps: THREE.BufferGeometry[];
};

export type RoadCarGeometry = {
  name: string;
  wheelRadiusM: number;
  wheelWidthM: number;
  wheelPositions: [number, number][];
} & { [K in keyof MeshParts]: THREE.BufferGeometry };

function sample(rows: readonly (readonly number[])[], z: number, column: 1 | 2): number {
  const i = rows.findIndex(row => row[0] >= z);
  if (i === 0) return rows[0][column];
  if (i < 0) return rows[rows.length - 1][column];
  const [a, b] = [rows[i - 1], rows[i]];
  const p = rows[Math.max(0, i - 2)], n = rows[Math.min(rows.length - 1, i + 1)];
  const width = b[0] - a[0];
  const delta = (b[column] - a[column]) / width;
  const tangent = (left: readonly number[], right: readonly number[]) => {
    if (left === right) return delta;
    const slope = (right[column] - left[column]) / (right[0] - left[0]);
    return delta * slope > 0 ? 2 * delta * slope / (delta + slope) : 0;
  };
  const t = (z - a[0]) / width;
  return a[column] * (1 + 2 * t) * (1 - t) ** 2 + b[column] * t ** 2 * (3 - 2 * t)
    + width * t * (1 - t) * (tangent(p, a) * (1 - t) - tangent(b, n) * t);
}

function surface(rows: readonly number[], columns: number, point: (z: number, t: number) => Point, flip = false): THREE.BufferGeometry {
  const positions: number[] = [];
  const indices: number[] = [];
  for (const z of rows) {
    for (let i = 0; i <= columns; i++) positions.push(...point(z, i / columns));
  }
  for (let row = 1; row < rows.length; row++) {
    for (let col = 0; col < columns; col++) {
      const a = (row - 1) * (columns + 1) + col;
      const b = a + columns + 1;
      indices.push(...(flip ? [a, b, a + 1, a + 1, b, b + 1] : [a, a + 1, b, a + 1, b + 1, b]));
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setIndex(indices);
  geometry.computeVertexNormals();
  return geometry;
}

function steps(start: number, end: number, count: number): number[] {
  return Array.from({ length: count + 1 }, (_, i) => THREE.MathUtils.lerp(start, end, i / count));
}

function tube(points: Point[], radius: number): THREE.BufferGeometry {
  const path = new THREE.CatmullRomCurve3(points.map(point => new THREE.Vector3(...point)));
  return new THREE.TubeGeometry(path, Math.max(3, points.length * 2), radius, 5, false);
}

function ellipsoid(position: Point, dimensions: Point): THREE.BufferGeometry {
  return new THREE.SphereGeometry(1, 12, 8).scale(...dimensions).translate(...position);
}

function combine(parts: THREE.BufferGeometry[], smoothSeams = false): THREE.BufferGeometry {
  for (const part of parts) {
    part.deleteAttribute('uv');
    if (smoothSeams) part.deleteAttribute('normal');
  }
  const combined = mergeGeometries(parts)!;
  for (const part of parts) part.dispose();
  if (!smoothSeams) {
    combined.computeBoundingSphere();
    return combined;
  }
  const welded = mergeVertices(combined, .0001);
  combined.dispose();
  welded.computeVertexNormals();
  welded.computeBoundingSphere();
  return welded;
}

function buildCarGeometry(profile: CarProfile): RoadCarGeometry {
  const parts: MeshParts = { paint: [], glass: [], trim: [], metal: [], plate: [], headlamps: [], taillamps: [] };
  const rear = profile.body[0][0];
  const front = profile.body.at(-1)![0];
  const [rearWheel, frontWheel] = profile.axles;
  const wheelY = profile.wheelRadiusM;
  const archRadius = wheelY + .057;
  const sillY = .225;
  const noseRoll = .22;
  const sideFlare = (t: number) => .93 + .093 * Math.sin(t * Math.PI) + .07 * t;

  const width = (z: number) => sample(profile.body, z, 1);
  const shoulder = (z: number) => sample(profile.body, z, 2);
  const edgeZ = (z: number, x: number) => z - noseRoll * x * x *
    (Math.max(0, (z - front + .42) / .42) - Math.max(0, (rear + .41 - z) / .41));
  const top = (z: number, u: number): Point => [u * width(z), shoulder(z) + .061 * (1 - u * u), edgeZ(z, u)];
  const lowerEdge = (z: number) => {
    const d = Math.min(Math.abs(z - rearWheel), Math.abs(z - frontWheel));
    return d < archRadius ? Math.max(sillY, wheelY + Math.sqrt(archRadius ** 2 - d * d)) : sillY;
  };
  const side = (sign: number, z: number, t: number): Point => {
    const y = THREE.MathUtils.lerp(lowerEdge(z), shoulder(z), t);
    return [sign * width(z) * sideFlare(t), y, edgeZ(z, 1)];
  };
  const heightBySide = (sign: number, z: number, y: number, offset = 0): Point => {
    const p = side(sign, z, THREE.MathUtils.clamp((y - lowerEdge(z)) / (shoulder(z) - lowerEdge(z)), 0, 1));
    return [p[0] + sign * offset, p[1], p[2]];
  };
  const longitudinal = [...new Set([
    ...steps(rear, front, 44),
    ...profile.body.map(row => row[0]),
    ...profile.axles.flatMap(z => [-archRadius - .004, ...steps(-archRadius, archRadius, 15), archRadius + .004].map(dx => z + dx)),
  ])].sort((a, b) => a - b);
  parts.paint.push(surface(longitudinal, 14, (z, t) => top(z, 2 * t - 1), true));
  for (const sign of [-1, 1]) {
    parts.paint.push(surface(longitudinal, 6, (z, t) => side(sign, z, t), sign < 0));
    // Close the sill and curved fender edge back into the shadowed wheel well.
    parts.trim.push(surface(longitudinal, 2, (z, t) => {
      const p = side(sign, z, 0);
      return [THREE.MathUtils.lerp(p[0], sign * width(z) * .78, t), p[1] - .015 * t, p[2]];
    }, sign > 0));
    for (const axle of profile.axles) {
      const arch = steps(Math.PI, 0, 18).map(angle => {
        const z = axle + archRadius * Math.cos(angle);
        return heightBySide(sign, z, wheelY + archRadius * Math.sin(angle), .004);
      });
      parts.trim.push(tube(arch, .010));
    }
    const rocker = steps(rearWheel + archRadius + .035, frontWheel - archRadius - .035, 8)
      .map(z => heightBySide(sign, z, sillY + .043, .002));
    parts.trim.push(tube(rocker, .019));
    const belt = profile.cabin.map(row => row[0]);
    const doorCuts = profile.doors === 2 ? [-.87,.69] : [-1.24,-.39,.68];
    for (const z of doorCuts.filter(z => z > belt[0] && z < belt[belt.length - 1])) {
      const points = [
        heightBySide(sign, z - .048, sillY + .054, .003),
        heightBySide(sign, z, .54, .004),
        heightBySide(sign, z + .017, shoulder(z) - .019, .003),
      ];
      parts.trim.push(tube(points, .005));
    }
    for (const z of (profile.doors === 2 ? [-.61] : [-1.00,-.17])) {
      const p = heightBySide(sign, z, shoulder(z) - .092, .019);
      parts.metal.push(ellipsoid(p, [.016,.014,.078]));
    }
  }

  const cabinStart = profile.cabin[0][0], cabinEnd = profile.cabin.at(-1)![0];
  const roofStart = profile.cabin[2][0], roofEnd = profile.cabin[3][0];
  const cabinTop = (z: number, u: number): Point => {
    const deck = shoulder(z) + .015;
    const rise = sample(profile.cabin, z, 2) - deck;
    return [
      sample(profile.cabin, z, 1) * u,
      deck + rise * (1 - .16 * u * u),
      z,
    ];
  };
  for (const [lo, hi, material] of [[cabinStart, roofStart, 'glass'], [roofStart, roofEnd, 'paint'], [roofEnd, cabinEnd, 'glass']] as const) {
    parts[material].push(surface(steps(lo, hi, 12), 12, (z, t) => cabinTop(z, 2 * t - 1), true));
  }

  for (const sign of [-1, 1]) {
    const cabinSide = (z: number, t: number, offset = 0): Point => {
      const upper = cabinTop(z, sign);
      return [
        upper[0] + sign * ((1 - t) * .107 + offset),
        THREE.MathUtils.lerp(shoulder(z) + .018, upper[1], t),
        z,
      ];
    };
    parts.glass.push(surface(steps(cabinStart, cabinEnd, 29), 6, (z, t) => cabinSide(z, t), sign < 0));
    const posts = profile.doors === 2 ? [roofStart - .30,.05,.69] : [roofStart - .40,-.44,.42,.90];
    for (const z of posts.filter(z => z > cabinStart + .12 && z < cabinEnd - .07)) {
      parts.trim.push(surface([z - .033,z + .033], 5, (p, t) => cabinSide(p, t, .004), sign < 0));
    }
    for (const t of [.045,.94]) {
      parts.metal.push(tube(steps(cabinStart + .075,cabinEnd - .04, 17)
        .map(z => cabinSide(z, t, .006)), .0085));
    }
    const mirrorZ = Math.min(.69, cabinEnd - .15);
    const anchor = cabinSide(mirrorZ, .13);
    parts.trim.push(tube([anchor, [sign * (width(mirrorZ) + .044),anchor[1] - .035,mirrorZ + .022]], .031));
    parts.paint.push(ellipsoid([sign * (width(mirrorZ) + .076), anchor[1] - .018, mirrorZ + .041], [.092,.051,.103]));
    parts.metal.push(ellipsoid([sign * (width(mirrorZ) + .078),anchor[1] - .017,mirrorZ - .037], [.063,.034,.024]));
  }

  for (const end of [-1, 1]) {
    const z = end > 0 ? front : rear;
    const cap = (u: number, t: number, offset = 0): Point => {
      const p = top(z, u);
      return [p[0] * sideFlare(t), THREE.MathUtils.lerp(sillY, p[1], t),
        p[2] + end * (offset + .036 * Math.sin(t * Math.PI) * (1 - u * u))];
    };
    parts.paint.push(surface(steps(0, 1, 6), 14, (t, u) => cap(2 * u - 1, t), end < 0));
    const intake = (u: number, t: number, offset: number): Point => {
      const taper = .85 + .15 * Math.sin(t * Math.PI);
      return cap(u * taper, t, offset);
    };
    const intakeRanges: [number, number][] = end < 0 ? [[-.73,.73]]
      : profile.grilleStyle === 'split' ? [[-.59,-.035],[.035,.59]] : [[-profile.grilleWidth, profile.grilleWidth]];
    for (const [lo, hi] of intakeRanges) {
      const lower = end > 0 ? .31 : .09;
      const upper = end > 0 ? .75 : .30;
      parts.trim.push(surface(steps(lower, upper, 6), 14,
        (t, u) => intake(THREE.MathUtils.lerp(lo, hi, u), t, .012), end < 0));
      if (end > 0) {
        for (const i of steps(.16,.84, profile.grilleStyle === 'vertical' ? 10 : 4)) {
          const points = profile.grilleStyle === 'vertical'
            ? steps(lower+.046,upper-.028, 3).map(t => intake(THREE.MathUtils.lerp(lo,hi,i),t,.022))
            : steps(lo+.059,hi-.059, 8).map(u => intake(u, THREE.MathUtils.lerp(lower,upper,i), .022));
          parts.metal.push(tube(points, .0055));
        }
      }
    }
    for (const sign of [-1, 1]) {
      const outline = (u: number, t: number, offset: number) => cap(sign * u, t, offset);
      const lamp = (u: number, t: number, offset: number): Point => {
        const low = (end > 0 ? .74 : .61) + .081 * u;
        const high = (end > 0 ? .907 : .802) + .018 * u;
        return outline(.522 + .454 * u, THREE.MathUtils.lerp(low, high, t), offset);
      };
      parts.trim.push(surface(steps(0, 1, 6), 4, (u, t) => lamp(u, t, .015), end * sign > 0));
      const lights = end > 0 ? parts.headlamps : parts.taillamps;
      lights.push(surface(steps(.048,.96,8), 3, (u,t) => lamp(u,.09+.77*t,.024), end * sign > 0));
      lights.push(tube(steps(.09,.92,7).map(u => lamp(u,.78,.029)), .009));
      if (end > 0) {
        for (const u of [.31,.58,.78]) {
          parts.metal.push(ellipsoid(lamp(u,.40,.029), [.017,.015,.011]));
        }
      } else {
        parts.metal.push(ellipsoid(cap(sign*.63,.15,.035),[.055,.019,.017]));
      }
    }
    const plate = cap(0, end > 0 ? .225 : .504, .042);
    parts.plate.push(new THREE.BoxGeometry(.435,.093,.014).translate(...plate));
  }

  const wheelPositions: [number, number][] = profile.axles.flatMap(z => {
    const x = width(z) - profile.wheelWidthM * .51;
    return [[x,z],[-x,z]] as [number,number][];
  });
  return {
    name: profile.name, wheelPositions, wheelRadiusM: wheelY, wheelWidthM: profile.wheelWidthM,
    paint: combine(parts.paint, true), glass: combine(parts.glass), trim: combine(parts.trim),
    metal: combine(parts.metal), plate: combine(parts.plate),
    headlamps: combine(parts.headlamps), taillamps: combine(parts.taillamps),
  };
}

export const roadCarGeometries = carProfiles.map(buildCarGeometry);
