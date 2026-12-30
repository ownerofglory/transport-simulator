import * as THREE from 'three';
import { loadGltfModel } from '../../engine/assets/gltfModel';
import { pick } from './trafficMeshUtils';

/**
 * Modular people: heads, hair, clothes and bags from the kit are merged into one
 * skinned mesh per look, so a detailed person costs a single draw call. A look
 * is shared by every rig wearing it; only the joints belong to one person.
 */

export type Sex = 'm' | 'f';
export type PersonLook = {
  sex: Sex;
  /** Kit part names without sex and level. */
  parts: string[];
  /** Colour per recolourable slot. */
  colors: Record<string, number>;
  /** 0 slim to 1 full. */
  build: number;
  phone: boolean;
  glossyShell: boolean;
};

/** Joint positions of one body in metres, measured from the +X side. */
export type BodyFrame = {
  hipM: number;
  shoulderM: number;
  thighM: number;
  shinM: number;
  upperArmM: number;
  forearmM: number;
  ankleM: number;
  /** Height of the hip joint above a cushion someone sits on. */
  cushionM: number;
  /** Thickness of the leg a resting hand lies on. */
  thighPadM: number;
};

export type KitJoints = {
  frame: BodyFrame;
  body: THREE.Bone;
  head: THREE.Bone;
  arms: [THREE.Bone, THREE.Bone];
  elbows: [THREE.Bone, THREE.Bone];
  hands: [THREE.Bone, THREE.Bone];
  legs: [THREE.Bone, THREE.Bone];
  shins: [THREE.Bone, THREE.Bone];
  feet: [THREE.Bone, THREE.Bone];
  /** Cloth hanging past the knees. */
  drapes: [THREE.Bone, THREE.Bone];
  cane: THREE.Bone | null;
  /** Rest angle that keeps the arms clear of this person's clothes. */
  armOutRad: number;
  look: PersonLook;
  lod: THREE.LOD;
  dispose(): void;
};

type Vec3 = [number, number, number];
type Joints = Record<'hip' | 'knee' | 'ankle' | 'shoulder' | 'elbow' | 'wrist' | 'head', Vec3>;
type KitInfo = { frames: Record<Sex, Joints>; slots: string[]; bones: string[]; offsetRangeM: number };
type Part = {
  position: Float32Array; normal: Float32Array; tint: Float32Array; slot: Uint8Array;
  joints: Uint8Array; weights: Uint8Array; index: ArrayLike<number>;
  heavy?: Float32Array; fit?: Float32Array; tuck?: Float32Array;
};
type Body = { frame: BodyFrame; joints: Joints; armSpreadRad: number; inverses: THREE.Matrix4[] };
type Kit = { parts: Map<string, Part>; bodies: Record<Sex, Body>; info: KitInfo };
type DressedLook = { look: PersonLook; near: THREE.BufferGeometry; far: THREE.BufferGeometry };

const FAR_LOD_M = 20;
const MAX_LOOKS = 48;
// Thick or hooded layers push a strap further out than the kit's plain jacket fit.
const STRAP_EASE = 1.7;
// Boot shafts end inside the trouser leg.
const BOOT_CUT_M = 0.125;
const FIRST_ARM_BONE = 2;
const LAST_HAND_BONE = 7;

let kit: Kit | null = null;
let loading: Promise<void> | null = null;
let looks: DressedLook[] = [];

/** Fetches the kit once; the simple procedural figures stand in until it arrives. */
export function loadPeopleKit(): Promise<void> {
  loading ??= loadGltfModel('/data/vehicles/people-kit.glb.gz', { keepBytes: false })
    .then(installPeopleKit)
    .catch((error: unknown) => {
      loading = null;
      console.warn('People kit unavailable, keeping simple figures', error);
    });
  return loading;
}

export function peopleKitReady(): boolean {
  return kit !== null;
}

export function installPeopleKit(scene: THREE.Object3D | null): void {
  for (const { near, far } of looks) {
    near.dispose();
    far.dispose();
  }
  looks = [];
  kit = scene && readKit(scene);
}

// ---------------------------------------------------------------------------
// Reading the kit.
// ---------------------------------------------------------------------------

function readKit(scene: THREE.Object3D): Kit {
  const info = scene.getObjectByName('people-kit')?.userData as KitInfo | undefined;
  if (!info?.frames) throw new Error('People kit has no body frames');
  const parts = new Map<string, Part>();
  scene.traverse(object => {
    if (!(object instanceof THREE.Mesh)) return;
    const geometry = object.geometry as THREE.BufferGeometry;
    const tint = read(geometry, 'color', 4, 1)!;
    const count = tint.length / 4;
    const colors = new Float32Array(count * 3);
    const slot = new Uint8Array(count);
    for (let i = 0; i < count; i++) {
      for (let c = 0; c < 3; c++) colors[i * 3 + c] = tint[i * 4 + c];
      slot[i] = Math.round(tint[i * 4 + 3] * 255);
    }
    parts.set(object.name, {
      position: read(geometry, 'position', 3, object.scale.x)!,
      normal: read(geometry, 'normal', 3, 1)!,
      tint: colors,
      slot,
      joints: Uint8Array.from(read(geometry, 'skinIndex', 4, 1)!),
      weights: Uint8Array.from(read(geometry, 'skinWeight', 4, 255)!, Math.round),
      index: geometry.index!.array,
      heavy: read(geometry, '_heavy', 3, info.offsetRangeM),
      fit: read(geometry, '_fit', 3, info.offsetRangeM),
      tuck: read(geometry, '_tuck', 3, info.offsetRangeM)
    });
  });
  return { parts, info, bodies: { m: readBody(info, 'm'), f: readBody(info, 'f') } };
}

function read(geometry: THREE.BufferGeometry, name: string, width: number, scale: number): Float32Array | undefined {
  const attribute = geometry.getAttribute(name);
  if (!attribute) return undefined;
  const values = new Float32Array(attribute.count * width);
  for (let i = 0; i < attribute.count; i++) {
    for (let c = 0; c < width; c++) values[i * width + c] = attribute.getComponent(i, c) * scale;
  }
  return values;
}

function readBody(info: KitInfo, sex: Sex): Body {
  const joints = info.frames[sex];
  const { hip, knee, ankle, shoulder, elbow, wrist } = joints;
  // The kit is modelled with its arms held out; the poses expect them hanging.
  const armSpreadRad = Math.atan2(wrist[0] - shoulder[0], shoulder[1] - wrist[1]);
  const frame: BodyFrame = {
    hipM: hip[1],
    shoulderM: shoulder[1],
    thighM: hip[1] - knee[1],
    shinM: knee[1] - ankle[1],
    upperArmM: Math.hypot(elbow[0] - shoulder[0], elbow[1] - shoulder[1]),
    forearmM: Math.hypot(wrist[0] - elbow[0], wrist[1] - elbow[1]),
    ankleM: ankle[1],
    cushionM: 0.085,
    thighPadM: 0.09
  };
  const inverses = info.bones.map(bone => {
    const side = bone.endsWith('R') ? -1 : 1;
    const joint = bone.replace(/[LR]$/, '');
    const at = { head: joints.head, arm: shoulder, elbow, hand: wrist, cane: wrist, thigh: hip, shin: knee, drape: knee, foot: ankle }[joint];
    const matrix = new THREE.Matrix4();
    if (joint === 'arm' || joint === 'elbow' || joint === 'hand') matrix.makeRotationZ(side * armSpreadRad);
    if (at) matrix.setPosition(side * at[0], at[1], at[2]);
    return matrix.invert();
  });
  return { frame, joints, armSpreadRad, inverses };
}

// ---------------------------------------------------------------------------
// Looks.
// ---------------------------------------------------------------------------

const SKIN = [0xdeb39b, 0xd3a589, 0xd3a589, 0xc59b7c, 0xb18567, 0x8e664c, 0x634535];
const DARK_HAIR = [0x1d1919, 0x1d1919, 0x3c2b1f];
const FAIR_HAIR = [0x1d1919, 0x3c2b1f, 0x3c2b1f, 0x5f422f, 0x5f422f, 0xad8b5d, 0x864d2c];
const SENIOR_HAIR = [0x8e8d8b, 0x8e8d8b, 0xcecdca, 0xcecdca, 0x5f422f];
const DARK_IRIS = [0x4d3522];
const FAIR_IRIS = [0x59819e, 0x4d3522, 0x4d3522, 0x5d7350, 0x7c868e];

const WHITE = 0xdddbd7, CREAM = 0xcec2ad, SAND = 0xb19b7e, CAMEL = 0xa27c55, NAVY = 0x24304d, DENIM = 0x3f5779;
const WASHED = 0x738ba4, BLACK = 0x222224, CHARCOAL = 0x3f4044, GREY = 0x818486, SAGE = 0x7c8973, FOREST = 0x294b3a;
const BURGUNDY = 0x65222f, RUST = 0xa25730, MUSTARD = 0xbf9335, SKY = 0x8eadc8, ROSE = 0xc58989, TEAL = 0x276f73;
const LILAC = 0xa293b6, YELLOW = 0xddb527, BROWN = 0x523a29, OLIVE = 0x59593a, RED = 0xad2c2c;

const TOP_COLORS = [WHITE, WHITE, CREAM, SAGE, SKY, ROSE, MUSTARD, BURGUNDY, TEAL, FOREST, NAVY, GREY, CHARCOAL, RUST, LILAC, RED];
const FORMAL_COLORS = [WHITE, WHITE, SKY, CREAM, ROSE];
const CLOTH_COLORS: Record<string, number[]> = {
  jeans: [DENIM, DENIM, WASHED, NAVY, BLACK, CHARCOAL], chinos: [SAND, NAVY, OLIVE, CHARCOAL, CAMEL, BLACK],
  'wide-trousers': [BLACK, SAND, NAVY, CREAM], shorts: [SAND, NAVY, OLIVE, DENIM], leggings: [BLACK, BLACK, CHARCOAL, NAVY],
  'pleated-skirt': [TEAL, BURGUNDY, NAVY, CAMEL, BLACK], 'pencil-skirt': [GREY, BLACK, NAVY],
  blazer: [NAVY, CHARCOAL, GREY, SAND, BLACK], 'wool-coat': [CAMEL, CHARCOAL, NAVY, BLACK, GREY],
  'puffer-jacket': [BLACK, NAVY, BURGUNDY, FOREST, OLIVE, RUST], 'bomber-jacket': [OLIVE, BLACK, NAVY, BURGUNDY],
  'rain-jacket': [YELLOW, NAVY, TEAL, RED, OLIVE], 'denim-jacket': [DENIM, DENIM, WASHED, BLACK]
};
const SHOE_COLORS: Record<string, number[]> = {
  sneakers: [WHITE, WHITE, GREY, NAVY, BLACK, RED, ROSE], 'leather-shoes': [BLACK, BROWN, BROWN],
  'ankle-boots': [BLACK, BROWN, CAMEL], ballerinas: [BLACK, CAMEL, BURGUNDY, NAVY]
};
const SMART = new Set(['blazer', 'wool-coat', 'pencil-skirt']);
const BARE_LEGGED = new Set(['shorts', 'pleated-skirt', 'pencil-skirt']);
const SHORT_SLEEVED = new Set(['t-shirt', 'polo', 'dress']);

const chance = (share: number) => Math.random() < share;

/** Puts together one adult who looks dressed on purpose rather than at random. */
export function randomLook(sex: Sex = chance(0.5) ? 'f' : 'm'): PersonLook {
  const female = sex === 'f';
  const age = pick(['young', 'young', 'adult', 'adult', 'adult2', 'adult2', 'senior']);
  const senior = age === 'senior';
  const skin = pick(SKIN);
  const fair = SKIN.indexOf(skin) < 3;
  const parts = [`head-${sex}-${age}`, `brows-${sex}-${age}`, 'eyes'];

  const outer = chance(0.55)
    ? pick(['blazer', 'wool-coat', 'puffer-jacket', 'bomber-jacket', 'rain-jacket', 'denim-jacket'])
    : null;
  const smart = outer !== null && SMART.has(outer);
  let top = pick(outer
    ? (smart ? ['shirt', 'shirt', 'roll-neck', 'knit-sweater'] : ['t-shirt', 't-shirt', 'knit-sweater', 'roll-neck'])
    : ['t-shirt', 't-shirt', 'polo', 'shirt', 'knit-sweater', 'roll-neck', 'hoodie']);
  let bottom: string | null = female
    ? pick(smart ? ['pencil-skirt', 'wide-trousers', 'chinos', 'jeans'] : ['jeans', 'jeans', 'chinos', 'wide-trousers', 'leggings', 'pleated-skirt', 'pleated-skirt'])
    : pick(smart ? ['chinos', 'chinos', 'jeans'] : ['jeans', 'jeans', 'chinos']);
  if (!outer && SHORT_SLEEVED.has(top) && chance(0.3)) bottom = 'shorts';
  if (female && !outer && chance(0.2)) [top, bottom] = ['dress', null];
  const shoes = bottom === 'shorts' ? 'sneakers'
    : pick(female
      ? (smart || !bottom || BARE_LEGGED.has(bottom) ? ['ballerinas', 'ankle-boots'] : ['sneakers', 'sneakers', 'ankle-boots', 'ballerinas'])
      : (smart ? ['leather-shoes'] : ['sneakers', 'sneakers', 'ankle-boots']));
  parts.push(top, shoes);
  if (outer) parts.push(outer);
  if (bottom) parts.push(bottom);
  if (!bottom || BARE_LEGGED.has(bottom)) parts.push('bare-legs');
  parts.push(!outer && SHORT_SLEEVED.has(top) ? 'bare-arms' : 'hands');

  // Hats are modelled for a head without hair under them.
  const hat = female ? (chance(0.08) ? 'headscarf' : null) : chance(0.16) ? pick(['beanie', 'cap']) : null;
  if (hat) parts.push(hat);
  else parts.push(`hair-${pick(female
    ? (senior ? ['pixie', 'bob', 'curly', 'bun'] : ['long', 'long', 'wavy', 'wavy', 'bob', 'pixie', 'ponytail', 'ponytail', 'bun', ...(fair ? [] : ['afro', 'afro', 'curly'])])
    : (senior ? ['receding', 'receding', 'side-part', 'crop'] : ['crop', 'crop', 'side-part', 'quiff', 'buzz', 'curly']))}`);
  if (!female && age !== 'young' && chance(0.45)) parts.push(`beard-${pick(['full', 'full', 'goatee', 'moustache'])}`);
  if (chance(senior ? 0.6 : 0.2)) parts.push('glasses');
  if (!senior && !hat && chance(0.14)) parts.push('headphones');
  if (hat !== 'headscarf' && !['hoodie', 'roll-neck'].includes(top) && chance(smart ? 0.25 : 0.08)) parts.push('scarf');
  const cane = senior && !female && chance(0.3);
  if (cane) parts.push('walking-stick');
  else if (!parts.includes('scarf') && chance(0.4)) parts.push(pick(smart || female ? ['shoulder-bag', 'shoulder-bag', 'backpack'] : ['backpack', 'backpack', 'shoulder-bag']));
  const phone = !cane && chance(senior ? 0.05 : 0.25);
  if (phone) parts.push('phone');

  const colors: Record<string, number> = {
    Skin: skin,
    Hair: pick(senior ? SENIOR_HAIR : fair ? FAIR_HAIR : DARK_HAIR),
    'Eye white': 0xccc8c5, Iris: pick(fair ? FAIR_IRIS : DARK_IRIS), Pupil: 0x0d0d0d,
    Top: pick(top === 'shirt' ? FORMAL_COLORS : TOP_COLORS),
    Outer: outer ? pick(CLOTH_COLORS[outer]) : GREY,
    Bottom: bottom ? pick(CLOTH_COLORS[bottom]) : GREY,
    Shoe: pick(SHOE_COLORS[shoes]), Sole: WHITE, 'Dark sole': BLACK, Cord: WHITE,
    Belt: BROWN, Stitching: CAMEL, Buttons: CREAM, Zip: CHARCOAL, Frame: CHARCOAL,
    Bag: cane ? BROWN : pick([CHARCOAL, BLACK, NAVY, OLIVE, BROWN, MUSTARD, BURGUNDY]),
    Scarf: pick([MUSTARD, SKY, BURGUNDY, GREY, CREAM]), Headwear: pick([NAVY, CHARCOAL, RUST, FOREST, ROSE, GREY])
  };
  return { sex, parts, colors, build: Math.random() ** 2 * (senior ? 1 : 0.8), phone, glossyShell: outer === 'puffer-jacket' && chance(0.5) };
}

const ROUGHNESS: Record<string, number> = { Skin: 0.55, Hair: 0.6, 'Eye white': 0.25, Iris: 0.2, Pupil: 0.15, Shoe: 0.5, Belt: 0.5, Bag: 0.6, Frame: 0.35, Zip: 0.4 };
const CLOTH_ROUGHNESS = 0.88;

/** Merges a look's parts into its near and far geometry. */
export function dress(look: PersonLook): DressedLook {
  return { look, near: merge(look, 'near'), far: merge(look, 'far') };
}

function merge(look: PersonLook, level: 'near' | 'far'): THREE.BufferGeometry {
  if (!kit) throw new Error('People kit not installed');
  const outerwear = look.colors.Outer !== undefined && look.parts.some(name => name in CLOTH_COLORS && /jacket|blazer|coat/.test(name));
  const layered = outerwear || look.parts.includes('hoodie');
  const covered = look.parts.some(name => name === 'jeans' || name === 'chinos' || name === 'wide-trousers');
  const tucked = look.parts.some(name => name === 'pleated-skirt' || name === 'pencil-skirt');
  const chosen: { part: Part; sleeveHidden: boolean; cutAtM: number }[] = [];
  let vertices = 0;
  let corners = 0;
  for (const name of look.parts) {
    const part = kit.parts.get(`${name}-${look.sex}-${level}`);
    if (!part) {
      if (level === 'near') throw new Error(`People kit part missing: ${name}-${look.sex}`);
      continue; // Small parts have no far version.
    }
    // A sleeve inside a jacket sleeve is never seen, but would poke through at a bent elbow.
    chosen.push({ part, sleeveHidden: outerwear && part.tuck !== undefined, cutAtM: covered && name === 'ankle-boots' ? BOOT_CUT_M : Infinity });
    vertices += part.slot.length;
    corners += part.index.length;
  }
  const position = new Float32Array(vertices * 3);
  const normal = new Int8Array(vertices * 4);
  const color = new Uint16Array(vertices * 4);
  const joints = new Uint8Array(vertices * 4);
  const weights = new Uint8Array(vertices * 4);
  const index = new Uint16Array(corners);
  const palette = kit.info.slots.map(slot => {
    const { r, g, b } = new THREE.Color(look.colors[slot] ?? GREY);
    const roughness = slot === 'Outer' && look.glossyShell ? 0.42 : ROUGHNESS[slot] ?? CLOTH_ROUGHNESS;
    return [r, g, b, roughness];
  });
  let at = 0;
  let corner = 0;
  for (const { part, sleeveHidden, cutAtM } of chosen) {
    const count = part.slot.length;
    // Bags carry a shape for going over a jacket, tops one for going under it.
    const fit = part.fit && (part.tuck ? outerwear : layered) ? part.fit : undefined;
    const ease = part.tuck ? 1 : STRAP_EASE;
    const tuck = tucked ? part.tuck : undefined;
    for (let i = 0; i < count; i++) {
      const paint = palette[part.slot[i]];
      for (let c = 0; c < 3; c++) {
        const from = i * 3 + c;
        position[(at + i) * 3 + c] = part.position[from] + (part.heavy ? part.heavy[from] * look.build : 0) + (fit ? fit[from] * ease : 0) + (tuck ? tuck[from] : 0);
        normal[(at + i) * 4 + c] = Math.round(part.normal[from] * 127);
        color[(at + i) * 4 + c] = Math.round(part.tint[from] * paint[c] * 65535);
      }
      color[(at + i) * 4 + 3] = Math.round(paint[3] * 65535);
    }
    joints.set(part.joints, at * 4);
    weights.set(part.weights, at * 4);
    for (let t = 0; t < part.index.length; t += 3) {
      const a = part.index[t], b = part.index[t + 1], c = part.index[t + 2];
      if (sleeveHidden && onArm(part, a) && onArm(part, b) && onArm(part, c)) continue;
      if (Math.min(part.position[a * 3 + 1], part.position[b * 3 + 1], part.position[c * 3 + 1]) > cutAtM) continue;
      index[corner++] = at + a;
      index[corner++] = at + b;
      index[corner++] = at + c;
    }
    at += count;
  }
  const geometry = new THREE.BufferGeometry();
  geometry.name = `Person (${level})`;
  geometry.setAttribute('position', new THREE.BufferAttribute(position, 3));
  // Padded to four components; the shader reads the first three.
  geometry.setAttribute('normal', new THREE.BufferAttribute(normal, 4, true));
  geometry.setAttribute('color', new THREE.BufferAttribute(color, 4, true));
  geometry.setAttribute('skinIndex', new THREE.BufferAttribute(joints, 4));
  geometry.setAttribute('skinWeight', new THREE.BufferAttribute(weights, 4, true));
  geometry.setIndex(new THREE.BufferAttribute(index.slice(0, corner), 1));
  return geometry;
}

function onArm(part: Part, vertex: number): boolean {
  let share = 0;
  for (let k = vertex * 4; k < vertex * 4 + 4; k++) {
    if (part.joints[k] >= FIRST_ARM_BONE && part.joints[k] <= LAST_HAND_BONE) share += part.weights[k];
  }
  return share > 70;
}

// ---------------------------------------------------------------------------
// People.
// ---------------------------------------------------------------------------

// Vertex alpha carries the roughness, which keeps cloth, leather and eyes in one material.
const material = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1 });
material.name = 'People';
material.onBeforeCompile = shader => {
  shader.fragmentShader = shader.fragmentShader.replace(
    '#include <roughnessmap_fragment>',
    '#include <roughnessmap_fragment>\nroughnessFactor *= vColor.a;'
  );
};
material.customProgramCacheKey = () => 'people-kit';

// Riders sit against a seat back and hold a rail, which leaves no room for these.
const AWKWARD_ON_BOARD = ['backpack', 'walking-stick'];

function chooseLook(rider: boolean): DressedLook {
  const suits = (look: PersonLook) => !rider || !AWKWARD_ON_BOARD.some(part => look.parts.includes(part));
  const usable = looks.length < MAX_LOOKS ? [] : looks.filter(({ look }) => suits(look));
  if (usable.length) return pick(usable);
  const look = randomLook();
  look.parts = look.parts.filter(part => !rider || !AWKWARD_ON_BOARD.includes(part));
  const dressed = dress(look);
  looks.push(dressed);
  return dressed;
}

/** Hangs a look on its own set of joints, all at rest with arms and legs straight down. */
export function buildKitPerson(root: THREE.Object3D, rider = false, dressed = chooseLook(rider)): KitJoints {
  if (!kit) throw new Error('People kit not installed');
  const { look } = dressed;
  const { frame, joints, inverses } = kit.bodies[look.sex];
  const bones = kit.info.bones.map(name => {
    const bone = new THREE.Bone();
    bone.name = name;
    return bone;
  });
  const pair = (name: string) => [bones[kit!.info.bones.indexOf(`${name}L`)], bones[kit!.info.bones.indexOf(`${name}R`)]] as [THREE.Bone, THREE.Bone];
  const [body, head] = bones;
  const [arms, elbows, hands, legs, shins, feet, drapes] = ['arm', 'elbow', 'hand', 'thigh', 'shin', 'foot', 'drape'].map(pair);
  const cane = bones[bones.length - 1];
  head.position.fromArray(joints.head);
  body.add(head, ...arms, ...legs);
  for (let side = 0; side < 2; side++) {
    const mirror = side === 0 ? 1 : -1;
    arms[side].position.set(mirror * joints.shoulder[0], joints.shoulder[1], joints.shoulder[2]);
    elbows[side].position.y = -frame.upperArmM;
    // Lets a bent forearm turn in across the body.
    elbows[side].rotation.order = 'YXZ';
    hands[side].position.y = -frame.forearmM;
    legs[side].position.set(mirror * joints.hip[0], joints.hip[1], joints.hip[2]);
    shins[side].position.y = drapes[side].position.y = -frame.thighM;
    feet[side].position.y = -frame.shinM;
    arms[side].add(elbows[side]);
    elbows[side].add(hands[side]);
    legs[side].add(shins[side], drapes[side]);
    shins[side].add(feet[side]);
  }
  hands[0].add(cane);
  root.add(body);

  const skeleton = new THREE.Skeleton(bones, inverses);
  const lod = new THREE.LOD();
  for (const [geometry, distanceM] of [[dressed.near, 0], [dressed.far, FAR_LOD_M]] as const) {
    const mesh = new THREE.SkinnedMesh(geometry, material);
    mesh.name = 'Person';
    mesh.castShadow = true;
    mesh.bind(skeleton, new THREE.Matrix4());
    // A fixed sphere spares the per-vertex bounds three.js would work out on the CPU.
    mesh.boundingSphere = new THREE.Sphere(new THREE.Vector3(0, 0.95, 0), 1.25);
    lod.addLevel(mesh, distanceM, 0.1);
  }
  root.add(lod);
  const outerwear = look.parts.some(name => /jacket|blazer|coat/.test(name));
  return {
    frame, body, head, arms, elbows, hands, legs, shins, feet, drapes,
    cane: look.parts.includes('walking-stick') ? cane : null,
    armOutRad: 0.1 + 0.05 * look.build + (outerwear ? 0.04 : 0),
    look, lod,
    dispose: () => skeleton.dispose()
  };
}

// ---------------------------------------------------------------------------
// Walking.
// ---------------------------------------------------------------------------

const LEG_SWING_RAD = 0.42;
const HEEL_M = -0.075;
const TOE_M = 0.15;
const armTurn = new THREE.Quaternion();

/** Keeps a walking stick upright whatever the arm above it does. */
export function steadyCane(joints: KitJoints): void {
  if (!joints.cane) return;
  armTurn.copy(joints.arms[0].quaternion).multiply(joints.elbows[0].quaternion).multiply(joints.hands[0].quaternion);
  joints.cane.quaternion.copy(armTurn).invert();
}

/** Legs, feet and body height for one point of the stride; the lower foot always meets the ground. */
export function stepLegs(joints: KitJoints, phase: number): void {
  const { frame } = joints;
  let lowest = Infinity;
  for (let side = 0; side < 2; side++) {
    const legPhase = side === 0 ? phase : phase + Math.PI;
    const hip = Math.sin(legPhase) * LEG_SWING_RAD;
    // The knee folds from toe-off until the foot has swung past the other leg.
    const knee = Math.max(0, Math.sin(legPhase - Math.PI / 4)) * 0.72;
    const shin = hip + knee;
    const ankle = shin * (shin < 0 ? -0.45 : -0.4);
    joints.legs[side].rotation.x = hip;
    joints.shins[side].rotation.x = knee;
    joints.feet[side].rotation.x = ankle;
    // A long skirt gives way to the calf swinging up behind it.
    joints.drapes[side].rotation.x = knee * 0.6;
    const sole = shin + ankle;
    const ankleY = -frame.thighM * Math.cos(hip) - frame.shinM * Math.cos(shin);
    lowest = Math.min(lowest, ankleY - frame.ankleM * Math.cos(sole) - Math.max(HEEL_M * Math.sin(sole), TOE_M * Math.sin(sole)));
  }
  joints.body.position.y = -frame.hipM - lowest;
}
