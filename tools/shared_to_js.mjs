// One shared piece as a small JavaScript module, for a page that carries its models as code (Tounes Rush):
//   node to-javascript.mjs "From the City/doors/door-blue.glb" [nameInCode] > door-blue.js
// The module exports `nameInCode`: numbers packed as text, and `unpack(piece, BufferGeometry, BufferAttribute)`, which
// makes a three.js geometry with `position` and `color` (linear, 0 to 1), meters, +y up, front to -z, standing on 0.
// Flat faces: call computeVertexNormals() on the result (three corners of its own per triangle), or use flatShading.
import {readFileSync} from 'node:fs';
import {basename} from 'node:path';
const [file, given] = process.argv.slice(2);
if (!file) { console.error('node to-javascript.mjs PIECE.glb [nameInCode]'); process.exit(1) }
const name = given || basename(file, '.glb').replace(/[^a-z0-9]+(.)?/gi, (_, c) => (c || '').toUpperCase()).replace(/^(\d)/, 'p$1');
const data = readFileSync(file), jsonSize = data.readUInt32LE(12), g = JSON.parse(data.toString('utf8', 20, 20 + jsonSize)), start = 28 + jsonSize;
const READ = {5120: ['getInt8', 1, 127], 5121: ['getUint8', 1, 255], 5122: ['getInt16', 2, 32767], 5123: ['getUint16', 2, 65535], 5125: ['getUint32', 4, 1], 5126: ['getFloat32', 4, 1]}, WIDE = {SCALAR: 1, VEC3: 3, VEC4: 4};
const read = i => {
  const a = g.accessors[i], view = g.bufferViews[a.bufferView], [get, one, full] = READ[a.componentType], w = WIDE[a.type], step = view.byteStride || w * one;
  const from = data.byteOffset + start + (view.byteOffset || 0) + (a.byteOffset || 0), raw = new DataView(data.buffer, from, (a.count - 1) * step + w * one);
  return Array.from({length: a.count}, (_, k) => Array.from({length: w}, (_, e) => raw[get](k * step + e * one, true) / (a.normalized ? full : 1)));
};
const pos = [], col = [];
for (const node of g.nodes) if (node.mesh !== undefined) for (const prim of g.meshes[node.mesh].primitives) {
  const p = read(prim.attributes.POSITION), c = read(prim.attributes.COLOR_0), s = node.scale || [1, 1, 1], t = node.translation || [0, 0, 0];
  for (const [i] of read(prim.indices)) { pos.push(p[i].map((v, e) => v * s[e] + t[e])); col.push(c[i].slice(0, 3)) }
}
const lo = [0, 1, 2].map(e => pos.reduce((m, p) => Math.min(m, p[e]), 1e9)), hi = [0, 1, 2].map(e => pos.reduce((m, p) => Math.max(m, p[e]), -1e9)), step = Math.max(...hi.map((v, e) => v - lo[e])) / 65535;
const seen = new Map, P = [], C = [], I = [];               // equal corners once: 16-bit places, 8-bit colors
pos.forEach((p, k) => {
  const q = p.map((v, e) => Math.round((v - lo[e]) / step)), c = col[k].map(v => Math.round(v * 255)), key = q.join() + ',' + c.join();
  if (!seen.has(key)) { seen.set(key, seen.size); P.push(...q); C.push(...c) }
  I.push(seen.get(key));
});
const pack = a => Buffer.from(a.buffer, a.byteOffset, a.byteLength).toString('base64');
console.log(`// ${basename(file)} from Ali's shared folder: ${I.length / 3} triangles, ${hi.map((v, e) => (v - lo[e]).toFixed(2)).join(' x ')} m
export const ${name}={at:${JSON.stringify(lo.map(v => +v.toFixed(5)))},step:${step},wide:${seen.size > 65535},p:'${pack(Uint16Array.from(P))}',c:'${pack(Uint8Array.from(C))}',i:'${pack(seen.size > 65535 ? Uint32Array.from(I) : Uint16Array.from(I))}'};
export function unpack(m,BufferGeometry,BufferAttribute){const b=s=>Uint8Array.from(atob(s),x=>x.charCodeAt(0)).buffer,p=new Uint16Array(b(m.p)),c=new Uint8Array(b(m.c)),i=new (m.wide?Uint32Array:Uint16Array)(b(m.i)),P=new Float32Array(i.length*3),C=new Float32Array(i.length*3);
 for(let k=0;k<i.length;k++)for(let e=0;e<3;e++){P[k*3+e]=m.at[e]+p[i[k]*3+e]*m.step;C[k*3+e]=c[i[k]*3+e]/255}
 const g=new BufferGeometry;g.setAttribute('position',new BufferAttribute(P,3));g.setAttribute('color',new BufferAttribute(C,3));return g}`);
