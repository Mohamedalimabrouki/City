// Small pictures of .glb files, drawn from the files themselves (so a picture also proves that its file opens):
//   node tools/shared_pictures.mjs LIST.json      LIST: {"size": 240, "files": ["a.glb", ...], "eyes": [[32, 17], ...]}
// eyes (optional, one per file): degrees round the piece from its front (-z; 90 = from +x) and degrees above it.
// To stdout, per file in order: 4 bytes (1 = drawn, 0 = the file could not be read), then size x size x 3 bytes RGB.
// A plain drawing program of its own: no browser, no graphics card. Colors per vertex and per material, no textures.
import {readFileSync} from 'node:fs';
const {size, files, eyes = []} = JSON.parse(readFileSync(process.argv[2], 'utf8'));
const KIND = {5120: Int8Array, 5121: Uint8Array, 5122: Int16Array, 5123: Uint16Array, 5125: Uint32Array, 5126: Float32Array};
const FULL = {5120: 127, 5121: 255, 5122: 32767, 5123: 65535}, WIDE = {SCALAR: 1, VEC2: 2, VEC3: 3, VEC4: 4};

// The triangles of a file: corners P (9 per triangle), normals N (same, or 0 where flat), colors C (4 per corner).
function load(path) {
  const file = readFileSync(path), jsonSize = file.readUInt32LE(12), g = JSON.parse(file.toString('utf8', 20, 20 + jsonSize));
  const start = 20 + jsonSize + 8;
  const read = index => {
    const a = g.accessors[index], view = g.bufferViews[a.bufferView], T = KIND[a.componentType], w = WIDE[a.type], one = T.BYTES_PER_ELEMENT;
    const step = view.byteStride || w * one, from = start + (view.byteOffset || 0) + (a.byteOffset || 0), out = new Float64Array(a.count * w), k = a.normalized ? 1 / FULL[a.componentType] : 1;
    const raw = new DataView(file.buffer, file.byteOffset + from, (a.count - 1) * step + w * one);
    const get = {5120: 'getInt8', 5121: 'getUint8', 5122: 'getInt16', 5123: 'getUint16', 5125: 'getUint32', 5126: 'getFloat32'}[a.componentType];
    for (let i = 0; i < a.count; i++) for (let e = 0; e < w; e++) out[i * w + e] = Math.max(-1e9, raw[get](i * step + e * one, true) * k);
    return {out, w};
  };
  const P = [], N = [], C = [];
  const visit = (index, move, scale) => {
    const node = g.nodes[index], t = node.translation || [0, 0, 0], s = node.scale || [1, 1, 1];
    const at = [0, 1, 2].map(e => move[e] + scale[e] * t[e]), by = [0, 1, 2].map(e => scale[e] * s[e]);
    if (node.mesh !== undefined) for (const prim of g.meshes[node.mesh].primitives) {
      const p = read(prim.attributes.POSITION).out, n = prim.attributes.NORMAL !== undefined ? read(prim.attributes.NORMAL).out : null;
      const c = prim.attributes.COLOR_0 !== undefined ? read(prim.attributes.COLOR_0) : null, base = g.materials?.[prim.material]?.pbrMetallicRoughness?.baseColorFactor || [1, 1, 1, 1];
      const ix = prim.indices !== undefined ? read(prim.indices).out : Float64Array.from({length: p.length / 3}, (_, i) => i);
      for (const j of ix) {
        for (let e = 0; e < 3; e++) P.push(p[j * 3 + e] * by[e] + at[e]);
        for (let e = 0; e < 3; e++) N.push(n ? n[j * 3 + e] : 0);
        for (let e = 0; e < 4; e++) C.push(base[e] * (c && e < c.w ? c.out[j * c.w + e] : 1));
      }
    }
    for (const child of node.children || []) visit(child, at, by);
  };
  for (const root of g.scenes[g.scene || 0].nodes) visit(root, [0, 0, 0], [1, 1, 1]);
  return {P: Float64Array.from(P), N: Float64Array.from(N), C: Float64Array.from(C)};
}

const unit = v => { const l = Math.hypot(...v) || 1; return v.map(x => x / l) };
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];

// Every pixel a triangle covers, with its two weights and its depth (toward the eye).
function fill(q, n, w, h, hit, only) {
  for (let t = 0; t < n; t++) {
    if (only && !only(t)) continue;
    const k = t * 9, ax = q[k], ay = q[k + 1], az = q[k + 2], bx = q[k + 3], by = q[k + 4], bz = q[k + 5], cx = q[k + 6], cy = q[k + 7], cz = q[k + 8];
    const det = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax);
    if (Math.abs(det) < 1e-12) continue;
    const x0 = Math.max(0, Math.ceil(Math.min(ax, bx, cx) - .5)), x1 = Math.min(w - 1, Math.floor(Math.max(ax, bx, cx) - .5));
    const y0 = Math.max(0, Math.ceil(Math.min(ay, by, cy) - .5)), y1 = Math.min(h - 1, Math.floor(Math.max(ay, by, cy) - .5));
    const ux = (cy - ay) / det, uy = -(cx - ax) / det, vx = -(by - ay) / det, vy = (bx - ax) / det;
    for (let y = y0; y <= y1; y++) for (let x = x0; x <= x1; x++) {
      const dx = x + .5 - ax, dy = y + .5 - ay, u = dx * ux + dy * uy, v = dx * vx + dy * vy;
      if (u >= -1e-9 && v >= -1e-9 && u + v <= 1 + 1e-9) hit(y * w + x, az + u * (bz - az) + v * (cz - az), t, u, v);
    }
  }
}

function draw({P, N, C}, [around, above] = [32, 17]) {
  const n = P.length / 9, W = size * 2, a = around * Math.PI / 180, e = above * Math.PI / 180;
  // The front looks to -z: the eye stands before it, a little to one side and above.
  const D = [Math.sin(a) * Math.cos(e), Math.sin(e), -Math.cos(a) * Math.cos(e)], X = unit(cross([0, 1, 0], D)), Y = cross(D, X);
  const L = unit([0, 1, 2].map(i => .28 * X[i] + 1.0 * [0, 1, 0][i] + .85 * D[i])), LX = unit(cross([0, 1, 0], L)), LY = cross(L, LX);
  const frame = (axes, room) => {                     // the triangles seen along an axis, fitted into w pixels
    const q = new Float64Array(n * 9), lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9];
    for (let i = 0; i < n * 3; i++) for (let k = 0; k < 3; k++) { const v = P[i * 3] * axes[k][0] + P[i * 3 + 1] * axes[k][1] + P[i * 3 + 2] * axes[k][2]; q[i * 3 + k] = v; if (v < lo[k]) lo[k] = v; if (v > hi[k]) hi[k] = v }
    const s = room / Math.max(hi[0] - lo[0], hi[1] - lo[1], 1e-6), mid = [(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2];
    return {q, s, mid};
  };
  const S = 640, sun = frame([LX, LY, L], S - 8), far = new Float32Array(S * S).fill(-1e9);
  for (let i = 0; i < n * 3; i++) { sun.q[i * 3] = (sun.q[i * 3] - sun.mid[0]) * sun.s + S / 2; sun.q[i * 3 + 1] = (sun.q[i * 3 + 1] - sun.mid[1]) * sun.s + S / 2 }
  fill(sun.q, n, S, S, (i, z) => { if (z > far[i]) far[i] = z });
  const bias = 2.2 / sun.s, [lx, ly, lz] = L, [ax, ay, az] = LX, [bx, by, bz] = LY, sm = sun.mid, ss = sun.s;
  const lit = (x, y, z) => {                          // the share of sunlight at a point: nine looks at the sun's picture
    const sx = (x * ax + y * ay + z * az - sm[0]) * ss + S / 2, sy = (x * bx + y * by + z * bz - sm[1]) * ss + S / 2, d = x * lx + y * ly + z * lz + bias;
    let sum = 0;
    for (let j = -1.5; j <= 1.5; j += 1.5) for (let i = -1.5; i <= 1.5; i += 1.5) { const u = Math.floor(sx + i), v = Math.floor(sy + j); if (u < 0 || v < 0 || u >= S || v >= S || far[v * S + u] <= d) sum++ }
    return sum / 9;
  };
  const eye = frame([X, Y, D], W * .84), low = P.reduce((m, v, i) => i % 3 === 1 && v < m ? v : m, 1e9);
  for (let i = 0; i < n * 3; i++) { eye.q[i * 3] = (eye.q[i * 3] - eye.mid[0]) * eye.s + W / 2; eye.q[i * 3 + 1] = W / 2 - (eye.q[i * 3 + 1] - eye.mid[1]) * eye.s }
  const Z = new Float32Array(W * W).fill(-1e9), ID = new Int32Array(W * W).fill(-1), U = new Float32Array(W * W), V = new Float32Array(W * W);
  const solid = t => C[t * 12 + 3] > .95;
  fill(eye.q, n, W, W, (i, z, t, u, v) => { if (z > Z[i]) { Z[i] = z; ID[i] = t; U[i] = u; V[i] = v } }, solid);
  const [dx, dy, dz] = D, [xx, xy, xz] = X, [yx, yy, yz] = Y, em = eye.mid, es = eye.s, hue = new Float64Array(3);
  const shade = (i, t, u, v, z) => {                  // the color of one pixel's point of triangle t, under the sky and the sun
    const k = t * 9, q = t * 12, w = 1 - u - v, px = (i % W + .5 - W / 2) / es + em[0], py = (W / 2 - Math.floor(i / W) - .5) / es + em[1];
    let nx = w * N[k] + u * N[k + 3] + v * N[k + 6], ny = w * N[k + 1] + u * N[k + 4] + v * N[k + 7], nz = w * N[k + 2] + u * N[k + 5] + v * N[k + 8], l = Math.hypot(nx, ny, nz);
    if (l < .2) {
      const ex = P[k + 3] - P[k], ey = P[k + 4] - P[k + 1], ez = P[k + 5] - P[k + 2], fx = P[k + 6] - P[k], fy = P[k + 7] - P[k + 1], fz = P[k + 8] - P[k + 2];
      nx = ey * fz - ez * fy; ny = ez * fx - ex * fz; nz = ex * fy - ey * fx; l = Math.hypot(nx, ny, nz) || 1;
    }
    if (nx * dx + ny * dy + nz * dz < 0) l = -l;
    nx /= l; ny /= l; nz /= l;
    const s = nx * lx + ny * ly + nz * lz, x = xx * px + yx * py + dx * z + nx * bias, y = xy * px + yy * py + dy * z + ny * bias, zz = xz * px + yz * py + dz * z + nz * bias;
    const light = .4 + .13 * ny + (s > 0 ? .78 * s * lit(x, y, zz) : 0);
    for (let e = 0; e < 3; e++) hue[e] = (w * C[q + e] + u * C[q + 4 + e] + v * C[q + 8 + e]) * light;
  };
  const R = new Float32Array(W * W * 3), floor = [.80, .795, .775];
  for (let i = 0; i < W * W; i++) {
    if (ID[i] >= 0) shade(i, ID[i], U[i], V[i], Z[i]);
    else {                                            // the floor under the piece, with its shadow
      const px = (i % W + .5 - W / 2) / es + em[0], py = (W / 2 - Math.floor(i / W) - .5) / es + em[1], z = (low - yy * py) / dy, s = .72 + .28 * lit(xx * px + yx * py + dx * z, low, xz * px + yz * py + dz * z);
      for (let e = 0; e < 3; e++) hue[e] = floor[e] * s;
    }
    R[i * 3] = hue[0]; R[i * 3 + 1] = hue[1]; R[i * 3 + 2] = hue[2];
  }
  fill(eye.q, n, W, W, (i, z, t, u, v) => {           // glass, water and thin cloth over what is behind them
    if (z <= Z[i]) return;
    shade(i, t, u, v, z);
    const k = C[t * 12 + 3];
    for (let e = 0; e < 3; e++) R[i * 3 + e] = R[i * 3 + e] * (1 - k) + hue[e] * k;
  }, t => !solid(t));
  const out = Buffer.alloc(size * size * 3), curve = x => 255 * Math.min(1, x <= .0031308 ? 12.92 * x : 1.055 * x ** (1 / 2.4) - .055);
  for (let y = 0; y < size; y++) for (let x = 0; x < size; x++) for (let q = 0; q < 3; q++) {
    let sum = 0;
    for (const [i, j] of [[0, 0], [1, 0], [0, 1], [1, 1]]) sum += curve(Math.max(0, R[((y * 2 + j) * W + x * 2 + i) * 3 + q]));
    out[(y * size + x) * 3 + q] = Math.round(sum / 4);
  }
  return out;
}

const send = buf => new Promise(ok => process.stdout.write(buf, ok));
for (const [i, path] of files.entries()) {
  const flag = Buffer.alloc(4);
  let picture = Buffer.alloc(size * size * 3);
  try { const model = load(path); if (model.P.length) { picture = draw(model, eyes[i]); flag.writeUInt32LE(1) } } catch (e) { console.error(path, String(e.message || e)) }
  await send(Buffer.concat([flag, picture]));
}
