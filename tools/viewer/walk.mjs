// Walking in the viewer (key G): what stands in the way stops the walker, who slides along it; curbs and stairs lift
// them, an edge or deep water holds them back. It reads only what a tile draws, so every city built so far can be walked
// through, and of three.js it knows no more than the numbers in its meshes.
//
// A tile is sorted once: its merged triangles into a grid of CELL m (the steep ones are walls, the others ground), its
// pieces (cars, trees, people: every instance) into a grid of PIECE_CELL m. The walker is a disc of RADIUS m. What
// stands between their knee and the top of their head (LOW to HIGH above the feet) is drawn on the ground as lines,
// again every few steps, and the disc is pushed out of the nearest line until it is free. People are round (BODY), so
// one slips past them, and give way where a lane would be shut. Axes as in the scene: x east, y up, z south, in meters.

const CELL = 2, PIECE_CELL = 8;
export const RADIUS = 0.3;
const NARROW = 0.18;                        // the disc between two things that leave no room for more: a shoulder first
const LOW = 0.45, HIGH = 1.65;              // above the feet: lower things are stepped over, higher ones passed under
const RISE = 0.55, WADE = 0.4;              // the highest step, up or down (nobody goes where they cannot come back), the deepest water
const HEADROOM = 1.9;                       // m of air over a street
const PRESSED = 0.6, PASS = 1.5;            // m somebody pushes in vain before they are asked if they are shut in; m they then
                                            // go through things at least, until they are out (never through walls)
const STEEP = 0.64;                         // the upward part of a triangle's normal at 50 degrees
const STRIDE = 0.1;                         // m: a move is made of steps no longer than this
const AHEAD = 0.7;                          // m the walker may go before the lines round them are drawn again
const BODY = 0.2;                           // m: half of somebody else
export const PEOPLE = /^(person_|tounes[45])/;     // three.js takes the slash out of tounes4/father
const FOUNTAIN = /fountain|sabil/;
const SOFT = /^(urban_ground|earth|beach|grass|garden|desert|steppe|forest|river_bed|salt_crust)$/;   // what gives under a foot

// ---------------------------------------------------------------- a tile, sorted by place
class Grid {
  constructor(x0, z0, x1, z1, size) {
    Object.assign(this, { x0, z0, size });
    this.nx = Math.max(1, Math.ceil((x1 - x0) / size));
    this.nz = Math.max(1, Math.ceil((z1 - z0) / size));
    this.head = new Int32Array(this.nx * this.nz);      // the last entry of each cell, 0 for none
    this.item = new Int32Array(4096);
    this.next = new Int32Array(4096);
    this.used = 1;
  }

  column(x) { return Math.min(Math.max(Math.floor((x - this.x0) / this.size), 0), this.nx - 1); }
  row(z) { return Math.min(Math.max(Math.floor((z - this.z0) / this.size), 0), this.nz - 1); }

  put(cell, item) {
    if (this.used === this.item.length) {
      for (const name of ['item', 'next']) {
        const larger = new Int32Array(this[name].length * 2);
        larger.set(this[name]);
        this[name] = larger;
      }
    }
    this.item[this.used] = item;
    this.next[this.used] = this.head[cell];
    this.head[cell] = this.used++;
  }

  // Every item in the cells round a square; one that lies in several cells comes several times.
  within(x0, z0, x1, z1, use) {
    for (let j = this.row(z0); j <= this.row(z1); j++) {
      for (let i = this.column(x0); i <= this.column(x1); i++) {
        for (let k = this.head[j * this.nx + i]; k; k = this.next[k]) use(this.item[k]);
      }
    }
  }
}

// Triangle t (nine numbers from `corners[t * 9]`) goes into each cell that its shadow on the ground touches.
function putTriangle(grid, corners, t) {
  const k = t * 9, x = [corners[k], corners[k + 3], corners[k + 6]], z = [corners[k + 2], corners[k + 5], corners[k + 8]];
  const turn = (x[1] - x[0]) * (z[2] - z[0]) - (z[1] - z[0]) * (x[2] - x[0]) < 0 ? -1 : 1;
  const half = grid.size / 2;
  for (let j = grid.row(Math.min(...z)); j <= grid.row(Math.max(...z)); j++) {
    for (let i = grid.column(Math.min(...x)); i <= grid.column(Math.max(...x)); i++) {
      const cx = grid.x0 + i * grid.size + half, cz = grid.z0 + j * grid.size + half;
      let touches = true;
      for (let e = 0; e < 3 && touches; e++) {        // outside one of the three edges by more than half a cell: no
        const dx = (x[(e + 1) % 3] - x[e]) * turn, dz = (z[(e + 1) % 3] - z[e]) * turn;
        touches = dx * (cz - z[e]) - dz * (cx - x[e]) + (half + 0.01) * (Math.abs(dx) + Math.abs(dz)) >= 0;
      }
      if (touches) grid.put(j * grid.nx + i, t);
    }
  }
}

// The corners of a geometry's triangles, moved by the matrix m (16 numbers, column by column).
function cornersOf({ index, attributes: { position: p } }, m, out = [], at = 0) {
  const count = (index || p).count;
  for (let k = 0; k < count; k++) {
    const v = index ? index.getX(k) : k, x = p.getX(v), y = p.getY(v), z = p.getZ(v);
    out[at++] = m[0] * x + m[4] * y + m[8] * z + m[12];
    out[at++] = m[1] * x + m[5] * y + m[9] * z + m[13];
    out[at++] = m[2] * x + m[6] * y + m[10] * z + m[14];
  }
  return out;
}

function product(a, b, at) {       // matrix a times the matrix at b[at]
  const out = new Float64Array(16);
  for (let c = 0; c < 4; c++) {
    for (let r = 0; r < 4; r++) {
      out[c * 4 + r] = a[r] * b[at + c * 4] + a[4 + r] * b[at + c * 4 + 1] + a[8 + r] * b[at + c * 4 + 2]
        + a[12 + r] * b[at + c * 4 + 3];
    }
  }
  return out;
}

export function sortTile(root) {
  const { box, pieces } = root.userData;
  const merged = [];
  root.traverse((o) => { if (o.isMesh && !o.isInstancedMesh) merged.push(o); });
  const total = merged.reduce((sum, { geometry: g }) => sum + (g.index || g.attributes.position).count, 0);
  const corners = new Float32Array(total * 3), wet = new Uint8Array(total / 3), soft = new Uint8Array(total / 3);
  const { min, max } = box;
  const walls = new Grid(min.x, min.z, max.x, max.z, CELL), ground = new Grid(min.x, min.z, max.x, max.z, CELL);
  let t = 0;
  for (const o of merged) {
    cornersOf(o.geometry, o.matrixWorld.elements, corners, t * 9);
    const end = t + (o.geometry.index || o.geometry.attributes.position).count / 3;
    for (; t < end; t++) {
      const k = t * 9;
      const ux = corners[k + 3] - corners[k], uy = corners[k + 4] - corners[k + 1], uz = corners[k + 5] - corners[k + 2];
      const wx = corners[k + 6] - corners[k], wy = corners[k + 7] - corners[k + 1], wz = corners[k + 8] - corners[k + 2];
      const nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx, size = Math.hypot(nx, ny, nz);
      if (!(size > 0)) continue;
      wet[t] = o.material.userData.water ? 1 : 0;
      soft[t] = SOFT.test(o.material.name) ? 1 : 0;
      putTriangle(Math.abs(ny) < STEEP * size && !wet[t] ? walls : ground, corners, t);
    }
  }
  return { corners, wet, soft, walls, ground, ...sortPieces(pieces, box) };
}

// The instances of a tile's pieces: `places` holds six numbers each, the middle and half the size of its box.
function sortPieces(pieces, { min, max }) {
  const grid = new Grid(min.x, min.z, max.x, max.z, PIECE_CELL);
  const owners = [], places = [];
  for (const { mesh, full, places: all = mesh.instanceMatrix.array, count = mesh.count } of pieces) {   // the page may show only some of them
    const { min: a, max: b } = full.boundingBox;
    const named = (kind) => kind.test(mesh.name) || Boolean(mesh.parent && kind.test(mesh.parent.name));
    const people = named(PEOPLE), fountain = named(FOUNTAIN);
    for (let i = 0; i < count; i++) {
      const m = product(mesh.matrixWorld.elements, all, i * 16);
      const at = [0, 1, 2].map((r) => m[r] * (a.x + b.x) / 2 + m[4 + r] * (a.y + b.y) / 2 + m[8 + r] * (a.z + b.z) / 2 + m[12 + r]);
      const half = [0, 1, 2].map((r) => (Math.abs(m[r]) * (b.x - a.x) + Math.abs(m[4 + r]) * (b.y - a.y)
        + Math.abs(m[8 + r]) * (b.z - a.z)) / 2);
      const item = owners.push({ full, m, people, fountain }) - 1;
      places.push(...at, ...half);
      for (let r = grid.row(at[2] - half[2]); r <= grid.row(at[2] + half[2]); r++) {
        for (let c = grid.column(at[0] - half[0]); c <= grid.column(at[0] + half[0]); c++) grid.put(r * grid.nx + c, item);
      }
    }
  }
  return { owners, places: Float32Array.from(places), pieces: grid };
}

// ---------------------------------------------------------------- lines on the ground
// A line is five numbers: x1, z1, x2, z2 and half its thickness.
// The part of a triangle between heights lo and hi, seen from above, as lines added to `out` when they come within
// `reach` m of (x, z): a wall gives one line, a slope or a table top its outline.
export function outline(c, k, lo, hi, x, z, reach, out) {
  if (Math.max(c[k + 1], c[k + 4], c[k + 7]) <= lo || Math.min(c[k + 1], c[k + 4], c[k + 7]) >= hi) return;
  const cut = [];
  for (let e = 0; e < 3; e++) {
    const p = k + e * 3, q = k + ((e + 1) % 3) * 3, rise = c[q + 1] - c[p + 1];
    let from = 0, to = 1;
    if (Math.abs(rise) > 1e-9) {
      const a = (lo - c[p + 1]) / rise, b = (hi - c[p + 1]) / rise;
      from = Math.max(from, Math.min(a, b));
      to = Math.min(to, Math.max(a, b));
    } else if (c[p + 1] < lo || c[p + 1] > hi) continue;
    if (from > to) continue;
    for (const s of [from, to]) cut.push(c[p] + s * (c[q] - c[p]), c[p + 2] + s * (c[q + 2] - c[p + 2]));
  }
  if (cut.length < 4) return;
  let area = 0, first = 0, last = 0;
  const wide = Math.max(...cut.filter((_, i) => i % 2 === 0)) - Math.min(...cut.filter((_, i) => i % 2 === 0));
  const deep = Math.max(...cut.filter((_, i) => i % 2)) - Math.min(...cut.filter((_, i) => i % 2));
  const axis = wide >= deep ? 0 : 1;
  for (let i = 0; i < cut.length; i += 2) {
    const j = (i + 2) % cut.length;
    area += cut[i] * cut[j + 1] - cut[j] * cut[i + 1];
    if (cut[i + axis] < cut[first + axis]) first = i;
    if (cut[i + axis] > cut[last + axis]) last = i;
  }
  const add = (i, j) => {
    const near = nearest(x, z, cut[i], cut[i + 1], cut[j], cut[j + 1]);
    if (near.d <= reach) out.push(cut[i], cut[i + 1], cut[j], cut[j + 1], 0);
  };
  if (Math.abs(area) < 0.002 * Math.max(wide, deep)) add(first, last);      // upright: thinner than 2 mm from above
  else for (let i = 0; i < cut.length; i += 2) add(i, (i + 2) % cut.length);
}

function nearest(x, z, x1, z1, x2, z2) {
  const dx = x2 - x1, dz = z2 - z1;
  const s = Math.min(Math.max(((x - x1) * dx + (z - z1) * dz) / (dx * dx + dz * dz || 1), 0), 1);
  const qx = x1 + s * dx, qz = z1 + s * dz;
  return { x: qx, z: qz, d: Math.hypot(x - qx, z - qz) };
}

// Push a disc out of the lines, the nearest first; null where there is no room for it.
export function pushOut(x, z, lines, radius) {
  for (let turn = 0; turn < 12; turn++) {
    let best = null, room = radius - 0.001, thick = 0;
    for (let k = 0; k < lines.length; k += 5) {
      const near = nearest(x, z, lines[k], lines[k + 1], lines[k + 2], lines[k + 3]);
      if (near.d - lines[k + 4] < room) [best, room, thick] = [near, near.d - lines[k + 4], lines[k + 4]];
    }
    if (!best) return { x, z };
    if (best.d < 1e-6) return null;
    x = best.x + (x - best.x) * (radius + thick) / best.d;
    z = best.z + (z - best.z) * (radius + thick) / best.d;
  }
  return null;
}

// ---------------------------------------------------------------- the walker
// `shown()` gives the tiles that are drawn now: three.js groups with `userData.box` and `userData.pieces`.
export class Walker {
  constructor(shown) {
    this.shown = shown;
    this.sorted = new WeakMap();         // a tile that goes takes its lists with it
    this.drawn = null;                   // the lines round the last place they were drawn for
    this.pressed = this.pass = 0;
    this.radii = [RADIUS, NARROW];
  }

  // Somebody of another width in the same streets (visit.mjs: a guest keeps a distance).
  as(...radii) { return Object.assign(Object.create(this), { radii, drawn: null, pressed: 0, pass: 0 }); }

  tilesNear(x, z, reach) {
    return this.shown().filter(({ userData: { box } }) => box && x >= box.min.x - reach && x <= box.max.x + reach
      && z >= box.min.z - reach && z <= box.max.z + reach);
  }

  lists(tile) {
    if (!this.sorted.has(tile)) this.sorted.set(tile, sortTile(tile));
    return this.sorted.get(tile);
  }

  // Each surface over and under (x, z), from the lowest up: { y, wet, soft }.
  surfaces(x, z) {
    const found = [];
    for (const tile of this.tilesNear(x, z, 0.5)) {
      const { corners, wet, soft, ground } = this.lists(tile);
      ground.within(x, z, x, z, (t) => {
        const y = heightIn(corners, t * 9, x, z);
        if (y !== null) found.push({ y, wet: wet[t] === 1, soft: soft[t] === 1 });
      });
    }
    return found.sort((a, b) => a.y - b.y);
  }

  // The highest ground at (x, z) not above `top`, and the water there: { y, water }, null for none.
  ground(x, z, top) {
    let y = null, water = null;
    for (const at of this.surfaces(x, z)) {
      if (at.wet) water = at.y;
      else if (at.y <= top) y = at.y;
    }
    return { y, water };
  }

  // The same for the lowest ground with room above it to stand: the street, not the cloth or the room over it.
  street(x, z) {
    const all = this.surfaces(x, z), dry = all.filter((at) => !at.wet), wet = all.filter((at) => at.wet);
    const at = dry.find(({ y }, k) => k === dry.length - 1 || dry[k + 1].y - y > HEADROOM);
    return { y: at ? at.y : null, water: wet.length ? wet[wet.length - 1].y : null };
  }

  // What stands round (x, z) between knee and head of somebody whose feet are at y: { walls, things, all }, the lines of
  // the walls, of walls and things, and of these and people.
  linesRound(x, y, z) {
    const reach = this.radii[0] + AHEAD + 0.1, tiles = this.tilesNear(x, z, reach), d = this.drawn;
    if (d && Math.hypot(x - d.x, z - d.z) < AHEAD && Math.abs(y - d.y) < 0.1
      && tiles.length === d.tiles.length && tiles.every((t, k) => t === d.tiles[k])) return d;
    const walls = [], things = [], people = [], lo = y + LOW, hi = y + HIGH;
    for (const tile of tiles) {
      const s = this.lists(tile), seen = new Set();
      s.walls.within(x - reach, z - reach, x + reach, z + reach, (t) => {
        if (seen.has(t)) return;
        seen.add(t);
        outline(s.corners, t * 9, lo, hi, x, z, reach, walls);
      });
      const met = new Set();
      s.pieces.within(x - reach, z - reach, x + reach, z + reach, (item) => {
        const [cx, cy, cz, hx, hy, hz] = s.places.subarray(item * 6, item * 6 + 6);
        if (met.has(item) || cy - hy >= hi || cy + hy <= lo || Math.abs(x - cx) > hx + reach || Math.abs(z - cz) > hz + reach) return;
        met.add(item);
        if (2 * hy < RISE && cy - hy < lo) return;        // a bench, a pot: low also where the street falls away under it
        const { full, m, people: alive } = s.owners[item];
        if (alive) {
          people.push(cx, cz, cx, cz, Math.min(BODY, hx, hz));
          return;
        }
        const corners = cornersOf(full, m);
        for (let k = 0; k < corners.length; k += 9) outline(corners, k, lo, hi, x, z, reach, things);
      });
    }
    this.drawn = { x, y, z, tiles, walls: Float64Array.from(walls), things: Float64Array.from([...walls, ...things]),
                   all: Float64Array.from([...walls, ...things, ...people]) };
    return this.drawn;
  }

  // The nearest place to (x, z) with `room` m of air round it, or null.
  aside(x, y, z, room) { return pushOut(x, z, this.linesRound(x, y, z).all, room); }

  // Where somebody at p comes to stand who wants to be at (x, z), or null.
  spot(p, x, z) {
    const { walls, things, all } = this.linesRound(p.x, p.y, p.z), limit = 1.5 * Math.hypot(x - p.x, z - p.z) + 0.03;
    for (const lines of this.pass > 0 ? [walls] : [all, things]) {
      for (const radius of this.radii) {
        const free = pushOut(x, z, lines, radius);
        if (!free || Math.hypot(free.x - p.x, free.z - p.z) > limit) continue;
        const { y, water } = this.ground(free.x, free.z, p.y + RISE);
        if (y !== null && p.y - y <= RISE && !(water !== null && water - y > WADE)) return { x: free.x, y, z: free.z };
      }
    }
    return null;
  }

  // Move somebody whose feet are at p by (dx, dz) as far as things allow, sliding along them; how far they came.
  go(p, dx, dz) {
    const wish = Math.hypot(dx, dz), passing = this.pass > 0, came = this.stroll(p, dx, dz);
    this.pass = Math.max(this.pass - came, 0);
    if (passing && !this.pass && this.inThing(p.x, p.y, p.z)) this.pass = STRIDE;       // not left inside it
    this.pressed = came > 0.2 * wish ? 0 : this.pressed + wish;
    if (this.pressed > PRESSED) {
      this.pressed = 0;
      if (this.shutIn(p)) this.pass = PASS;
    }
    return came;
  }

  stroll(p, dx, dz) {
    const start = { ...p }, steps = Math.ceil(Math.hypot(dx, dz) / STRIDE);
    for (let k = 0; k < steps; k++) {
      const next = this.step(p, dx / steps, dz / steps);
      if (!next) break;
      Object.assign(p, next);
    }
    return Math.hypot(p.x - start.x, p.z - start.z);
  }

  // No way out on any side: they came over something low that is a wall from here, or in between things.
  shutIn(p) {
    for (let k = 0; k < 8; k++) {
      if (this.stroll({ ...p }, 0.6 * Math.cos(k * Math.PI / 4), 0.6 * Math.sin(k * Math.PI / 4)) > 0.3) return false;
    }
    return true;
  }

  step(p, dx, dz) {
    const next = this.spot(p, p.x + dx, p.z + dz) || (dx && this.spot(p, p.x + dx, p.z)) || (dz && this.spot(p, p.x, p.z + dz));
    const gain = (q) => (q ? ((q.x - p.x) * dx + (q.z - p.z) * dz) / (dx * dx + dz * dz) : -1);
    const { things, all } = this.drawn;
    if (gain(next) > 0.3 || all.length === things.length) return next;
    for (const turn of [0.6, -0.6, 1.1, -1.1]) {       // somebody stands right in the way: go round them
      const c = Math.cos(turn), s = Math.sin(turn), aside = this.spot(p, p.x + c * dx - s * dz, p.z + s * dx + c * dz);
      if (gain(aside) > 0 && Math.hypot(aside.x - p.x, aside.z - p.z) > 0.5 * Math.hypot(dx, dz)) return aside;
    }
    return next;
  }

  // Would somebody with feet at y stand inside a car or a stall? Its walls alone do not tell: the middle is far from them.
  inThing(x, y, z) {
    return this.tilesNear(x, z, 0.5).some((tile) => {
      const { places, owners, pieces } = this.lists(tile);
      let inside = false;
      pieces.within(x, z, x, z, (item) => {
        const cy = places[item * 6 + 1], hy = places[item * 6 + 4], { m, full } = owners[item];
        inside = inside || (cy - hy < y + HIGH && cy + hy > y + LOW && inBox(m, full.boundingBox, x, z));
      });
      return inside;
    });
  }

  // People who are no longer there (`gone(x, y, z)` of the middle of each): nobody bumps into them or hears them.
  forget(gone) {
    for (const tile of this.shown()) {
      const { places, owners } = this.sorted.get(tile) || { owners: [] };              // the others are sorted without them later
      for (let k = 0; k < owners.length; k++) if (owners[k].people && gone(...places.subarray(k * 6, k * 6 + 3))) places[k * 6 + 1] = 1e9;
    }
    this.drawn = null;
  }

  // What somebody with feet at (x, y, z) has round them, for the ear (sound.mjs): people within `reach` m, meters to the
  // nearest fountain, a roof overhead, walls on most sides, soft ground underfoot.
  around(x, y, z, reach = 20) {
    let people = 0, water = Infinity;
    for (const tile of this.tilesNear(x, z, reach)) {
      const { places, owners, pieces } = this.lists(tile), met = new Set();
      pieces.within(x - reach, z - reach, x + reach, z + reach, (item) => {
        if (met.has(item)) return;
        met.add(item);
        const far = Math.hypot(places[item * 6] - x, places[item * 6 + 1] - y, places[item * 6 + 2] - z);
        if (far < reach && owners[item].people) people++;
        if (owners[item].fountain) water = Math.min(water, far);
      });
    }
    const covered = (dx, dz) => this.surfaces(x + dx, z + dz).some((at) => at.y > y + HEADROOM);
    const roof = [[0, 0], [1.2, 0], [-1.2, 0], [0, 1.2], [0, -1.2]].every(([dx, dz]) => covered(dx, dz));
    let walls = 0;
    for (let k = 0; k < 8; k++) walls += covered(4 * Math.cos(k * Math.PI / 4), 4 * Math.sin(k * Math.PI / 4)) ? 1 : 0;
    const under = this.surfaces(x, z).filter((at) => at.y < y + 0.3 && !at.wet).pop();
    return { people, water, roof, tight: walls > 3, soft: Boolean(under && under.soft) };
  }

  // The free place nearest to (x, z), up to `reach` m away, for somebody who comes from the air: { x, y, z } or null.
  // In the street, or with `top` on the highest thing not above that height (a roof, a hill).
  land(x, z, reach = 6, top = null) {
    for (let r = 0; r <= reach; r += 0.4) {
      const turns = r ? Math.ceil(2 * Math.PI * r / 0.6) : 1;
      for (let k = 0; k < turns; k++) {
        const px = x + r * Math.cos(2 * Math.PI * k / turns), pz = z + r * Math.sin(2 * Math.PI * k / turns);
        const { y, water } = top === null ? this.street(px, pz) : this.ground(px, pz, top);
        if (y === null || (water !== null && water - y > WADE)) continue;
        const free = pushOut(px, pz, this.linesRound(px, y, pz).all, RADIUS);
        if (free && Math.hypot(free.x - px, free.z - pz) < 0.01 && !this.inThing(px, y, pz)) return { x: px, y, z: pz };
      }
    }
    return null;
  }
}

// Is (x, z) inside the box of the piece that the matrix m stands up?
function inBox(m, { min, max }, x, z) {
  const dx = x - m[12], dz = z - m[14], turn = m[0] * m[10] - m[8] * m[2];
  if (Math.abs(turn) < 1e-9) return false;
  const u = (dx * m[10] - dz * m[8]) / turn, v = (dz * m[0] - dx * m[2]) / turn;
  return u > min.x && u < max.x && v > min.z && v < max.z;
}

// The height of a triangle over (x, z), or null beside it (a hair of 1 cm counts as on it: no gap between two of them).
function heightIn(c, k, x, z) {
  const ax = c[k], az = c[k + 2], ux = c[k + 3] - ax, uz = c[k + 5] - az, wx = c[k + 6] - ax, wz = c[k + 8] - az;
  const turn = ux * wz - uz * wx;
  if (Math.abs(turn) < 1e-9) return null;
  const s = ((x - ax) * wz - (z - az) * wx) / turn, t = (ux * (z - az) - uz * (x - ax)) / turn;
  const hair = 0.01 * Math.max(Math.hypot(ux, uz), Math.hypot(wx, wz), Math.hypot(ux - wx, uz - wz)) / Math.abs(turn);
  if (s < -hair || t < -hair || s + t > 1 + hair) return null;
  return c[k + 1] + s * (c[k + 4] - c[k + 1]) + t * (c[k + 7] - c[k + 1]);
}
