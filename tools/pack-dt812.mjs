// Pass the Blender-exported GLB as the first argument and the gzip path as the second.
import { readFileSync, writeFileSync } from 'node:fs';
import { gzipSync } from 'node:zlib';
import { MeshoptSimplifier } from 'meshoptimizer';

const input = readFileSync(process.argv[2]);
const jsonLength = input.readUInt32LE(12);
const doc = JSON.parse(input.toString('utf8', 20, 20 + jsonLength));
const bin = input.subarray(28 + jsonLength);
const oldAccessors = doc.accessors;
const oldViews = doc.bufferViews;
doc.accessors = [];
doc.bufferViews = [];
const chunks = [];
let length = 0;
function read(index, Type) {
  const accessor = oldAccessors[index];
  const view = oldViews[accessor.bufferView];
  return new Type(bin.buffer, bin.byteOffset + (view.byteOffset ?? 0), accessor.count * (accessor.type === 'VEC3' ? 3 : 1));
}
function append(data, old, measure) {
  const bytes = Buffer.from(data.buffer, data.byteOffset, data.byteLength);
  const bufferView = doc.bufferViews.length;
  doc.bufferViews.push({ buffer: 0, byteLength: bytes.length, byteOffset: length });
  length += bytes.length;
  chunks.push(bytes);
  const accessor = { ...old, bufferView, count: data.length / (old.type === 'VEC3' ? 3 : 1) };
  if (measure) {
    accessor.min = [Infinity, Infinity, Infinity];
    accessor.max = [-Infinity, -Infinity, -Infinity];
    for (let i = 0; i < data.length; i++) {
      accessor.min[i % 3] = Math.min(accessor.min[i % 3], data[i]);
      accessor.max[i % 3] = Math.max(accessor.max[i % 3], data[i]);
    }
  }
  doc.accessors.push(accessor);
  return doc.accessors.length - 1;
}

await MeshoptSimplifier.ready;
let triangles = 0;
for (const mesh of doc.meshes) for (const primitive of mesh.primitives) {
  const attributes = primitive.attributes;
  const pos = read(attributes.POSITION, Float32Array);
  const normal = read(attributes.NORMAL, Float32Array);
  const indices = read(primitive.indices, Uint32Array);
  const [simplified] = MeshoptSimplifier.simplifyWithAttributes(indices, pos, 3, normal, 3,
    [.04, .04, .04], null, Math.max(12, Math.floor(indices.length / 15) * 3), .006,
    ['ErrorAbsolute', 'Permissive']);
  const [remap, count] = MeshoptSimplifier.compactMesh(simplified);
  const positions = new Float32Array(count * 3);
  const normals = new Float32Array(count * 3);
  for (let v = 0; v < remap.length; v++) {
    if (remap[v] === 0xffffffff) continue;
    const i = remap[v] * 3;
    for (let axis = 0; axis < 3; axis++) {
      positions[i + axis] = Math.round(pos[v * 3 + axis] * 4000) / 4000;
      normals[i + axis] = normal[v * 3 + axis];
    }
  }
  attributes.POSITION = append(positions, oldAccessors[attributes.POSITION], true);
  attributes.NORMAL = append(normals, oldAccessors[attributes.NORMAL], false);
  primitive.indices = append(simplified, oldAccessors[primitive.indices], false);
  triangles += simplified.length / 3;
}
doc.buffers[0].byteLength = length;
const json = Buffer.from(JSON.stringify(doc));
const padded = Buffer.concat([json, Buffer.alloc((4 - json.length % 4) % 4, 32)]);
const header = Buffer.alloc(20);
header.write('glTF');
header.writeUInt32LE(2, 4);
header.writeUInt32LE(28 + padded.length + length, 8);
header.writeUInt32LE(padded.length, 12);
header.write('JSON', 16);
const binaryHeader = Buffer.alloc(8);
binaryHeader.writeUInt32LE(length);
binaryHeader.write('BIN', 4);
const output = gzipSync(Buffer.concat([header, padded, binaryHeader, ...chunks]), { level: 9 });
writeFileSync(process.argv[3], output);
console.log(triangles, 'triangles;', output.length, 'compressed bytes');
