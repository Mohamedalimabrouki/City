// The visit: the page takes a guest by the hand, from a gate of the old town to the Great Mosque, in about three minutes.
// The way comes from the generator (tiles/index.json `visit`, citygen/city/visit.py): a line along the middle of the
// streets. Nobody walks on that line: the same walker that walls, carts and people stop (walk.mjs) goes along it once
// before the picture moves, and the eyes then follow its steps, smoothed. So the camera never cuts through a stall.
//
// This file knows no three.js and no page: `rehearse` finds the steps, `Visit.next(dt)` says where the eyes are.

const GAP = 0.1;                          // m between two steps that are kept
const AHEAD = 1.3;                        // m along the line the walker aims at: it cuts corners softly
const WIDE = 0.7, CALM = 2.2;             // m: how far steps, and the way they lead, are smoothed
const LOOK = 5.0;                         // m ahead that the eyes rest on
const PACE = 1.5, SLOW = 0.75;            // m/s on the way, and past a sight
const TURN = 0.55;                        // radians a second at most: faster makes people sick
const START = 0.8;                        // m/s gained or lost in a second
const REST = 2.6;                         // seconds at a resting place

const between = (a, b, k) => a + (b - a) * k;
const soft = (k) => { const t = Math.min(Math.max(k, 0), 1); return t * t * (3 - 2 * t); };
const turnTo = (from, to) => Math.atan2(Math.sin(to - from), Math.cos(to - from));

// Points every `gap` m along a line of [x, z].
export function measured(line, gap) {
  const out = [];
  let left = 0;
  for (let k = 1; k < line.length; k++) {
    const [a, b] = [line[k - 1], line[k]], long = Math.hypot(b[0] - a[0], b[1] - a[1]);
    for (; left < long; left += gap) out.push([between(a[0], b[0], left / long), between(a[1], b[1], left / long)]);
    left -= long;
  }
  out.push([...line[line.length - 1]]);
  return out;
}

// Every number of a list as the mean of those `reach` entries round it, near ones counting more; the ends stay.
export function smoothed(list, reach) {
  const n = list.length, w = Array.from({ length: 2 * reach + 1 }, (_, k) => Math.exp(-2 * ((k - reach) / reach) ** 2));
  return list.map((_, i) => {
    const r = Math.min(reach, i, n - 1 - i);
    let sum = 0, all = 0;
    for (let k = -r; k <= r; k++) { sum += list[i + k] * w[k + reach]; all += w[k + reach]; }
    return sum / all;
  });
}

// A way round something that stands in the middle of the street (a fountain, a tree, a cart): steps from `feet` to the first
// free place of the line beyond it, or null. The nearest places are tried first (A*), on a grid of ROUND m.
const ROUND = 0.4;
function detour(walker, feet, way, at) {
  let goal = null, k = at;
  for (k = at + Math.round(1.2 / GAP); k < Math.min(at + Math.round(14 / GAP), way.length) && !goal; k += 3) goal = walker.land(way[k][0], way[k][1], 0.3);
  if (!goal) return null;
  const left = (p) => Math.hypot(p.x - goal.x, p.z - goal.z), key = (i, j) => i * 1000 + j;
  const best = new Map([[key(0, 0), 0]]), open = [{ i: 0, j: 0, p: { ...feet }, cost: 0, from: null }];
  for (let tries = 0; open.length && tries < 1500; tries++) {
    let n = 0;
    for (let q = 1; q < open.length; q++) if (open[q].cost + left(open[q].p) < open[n].cost + left(open[n].p)) n = q;
    const here = open.splice(n, 1)[0];
    if (left(here.p) < 1.5 * ROUND) {
      const steps = [];
      for (let q = here; q; q = q.from) steps.unshift(q.p);
      return { steps: [...steps, goal], at: k - 3 };
    }
    for (let i = -1; i <= 1; i++) {
      for (let j = -1; j <= 1; j++) {
        const long = Math.hypot(i, j) * ROUND, cost = here.cost + long, id = key(here.i + i, here.j + j);
        if (!long || cost >= (best.get(id) ?? Infinity) || cost > 30) continue;
        const p = { ...here.p }, x = feet.x + (here.i + i) * ROUND, z = feet.z + (here.j + j) * ROUND;
        walker.stroll(p, x - p.x, z - p.z);
        if (Math.hypot(p.x - x, p.z - z) > 0.3 * ROUND) continue;
        best.set(id, cost);
        open.push({ i: here.i + i, j: here.j + j, p, cost, from: here });
      }
    }
  }
  return null;
}

// The steps of somebody who walks the line: [{ x, y, z, d }], d the meters along the line, or null where nobody can stand.
// `rest` lets pictures through between two pieces of the way.
export async function rehearse(walker, line, rest = async () => {}) {
  const way = measured(line, GAP), start = walker.land(way[0][0], way[0][1], 5);
  if (!start) return null;
  const feet = { ...start }, steps = [{ ...feet, d: 0 }], ahead = Math.round(AHEAD / GAP);
  let at = 0, tried = 0;                                       // the point of the line beside the feet; steps without progress
  while (at < way.length - 1) {
    const goal = way[Math.min(at + ahead, way.length - 1)], dx = goal[0] - feet.x, dz = goal[1] - feet.z, far = Math.hypot(dx, dz);
    if (far < GAP) break;
    walker.go(feet, dx / far * GAP, dz / far * GAP);
    let next = at;
    for (let k = at; k < Math.min(at + 40, way.length); k++) {
      if (Math.hypot(way[k][0] - feet.x, way[k][1] - feet.z) <= Math.hypot(way[next][0] - feet.x, way[next][1] - feet.z)) next = k;
    }
    tried = next > at ? 0 : tried + 1;
    at = next;
    const last = steps[steps.length - 1];
    if (tried > 8) {                                           // something stands in the way: round it
      const found = detour(walker, feet, way, at);
      if (!found) return at * GAP > 60 ? steps : null;         // the visit ends here
      const from = at, long = measured(found.steps.map((p) => [p.x, p.z]), GAP);
      for (const [k, [x, z]] of long.entries()) {
        const near = found.steps.reduce((a, b) => (Math.hypot(b.x - x, b.z - z) < Math.hypot(a.x - x, a.z - z) ? b : a));
        steps.push({ x, z, y: near.y, d: between(from, found.at, k / long.length) * GAP });
      }
      Object.assign(feet, found.steps[found.steps.length - 1]);
      [at, tried] = [found.at, 0];
      await rest();
      continue;
    }
    if (Math.hypot(feet.x - last.x, feet.z - last.z) > 0.6 * GAP) steps.push({ ...feet, d: at * GAP });
    if (steps.length % 150 === 0) await rest();
  }
  return steps;
}

export class Visit {
  // `sights`: [{ d, slow, up, rest }], meters along the line: pass slowly within `slow` m, look `up` by some radians, stand.
  constructor(steps, { eye = 1.62, sights = [] } = {}) {
    const wide = Math.round(WIDE / GAP), x = smoothed(steps.map((s) => s.x), wide), z = smoothed(steps.map((s) => s.z), wide);
    const y = smoothed(steps.map((s) => s.y), Math.round(0.4 / GAP));
    const s = [0];
    for (let k = 1; k < x.length; k++) s.push(s[k - 1] + Math.hypot(x[k] - x[k - 1], z[k] - z[k - 1]));
    const far = Math.round(LOOK / GAP), n = x.length, yaw = [];
    for (let k = 0; k < n; k++) {
      const to = Math.min(k + far, n - 1), from = to - k < far / 3 ? Math.max(0, to - far) : k;      // at the end: as you came
      const way = Math.atan2(x[to] - x[from], z[to] - z[from]);
      yaw.push(k ? yaw[k - 1] + turnTo(yaw[k - 1], way) : way);
    }
    const eyes = smoothed(yaw, Math.round(CALM / GAP));
    const most = s.map((at, k) => {                            // the pace each spot allows: slow where the eyes turn ...
      const [a, b] = [Math.max(k - 3, 0), Math.min(k + 3, n - 1)];
      return Math.min(PACE, TURN * (s[b] - s[a]) / Math.max(Math.abs(eyes[b] - eyes[a]), 1e-6));
    });
    for (let k = n - 2; k >= 0; k--) most[k] = Math.min(most[k], Math.sqrt(most[k + 1] ** 2 + 2 * START * (s[k + 1] - s[k])));   // ... and before
    Object.assign(this, { x, y, z, s, most, d: steps.map((p) => p.d), yaw: eyes, eye, sights: sights.map((v) => ({ ...v })) });
    this.length = s[n - 1];
    this.at = 0;                                               // meters walked
    this.pace = 0;
    this.standing = 0;
    this.k = 0;
  }

  get done() { return this.at >= this.length - 0.05; }

  // How far along the line of the generator (roofs and sights are counted there).
  get along() { return this.d[this.k]; }

  // Where the eyes are `dt` seconds later: { x, y, z, yaw, pitch }; yaw as atan2(x, z) of the way they look.
  next(dt) {
    const { x, y, z, s, yaw } = this;
    const near = this.sights.reduce((most, v) => Math.max(most, v.slow ? soft(1.6 - Math.abs(this.along - v.d) / v.slow) : 0), 0);
    let want = Math.min(between(PACE, SLOW, near), this.most[this.k]);
    want = Math.min(want, Math.sqrt(2 * START * Math.max(this.length - this.at, 0)) + 0.05);           // it ends softly
    for (const v of this.sights) {
      if (!v.rest || v.rested) continue;
      const left = v.d - this.along;
      if (left < 0.15) [v.rested, this.standing] = [true, REST];
      else want = Math.min(want, Math.sqrt(2 * START * left) + 0.05);
    }
    if (this.standing > 0) [want, this.standing] = [0, this.standing - dt];
    this.pace += Math.min(Math.max(want - this.pace, -2.5 * START * dt), START * dt);
    this.at = Math.min(this.at + Math.max(this.pace, 0) * dt, this.length);
    while (this.k < s.length - 2 && s[this.k + 1] < this.at) this.k++;
    const k = this.k, f = Math.min((this.at - s[k]) / Math.max(s[k + 1] - s[k], 1e-6), 1);
    const up = this.sights.reduce((sum, v) => sum + (v.up || 0) * soft(1.3 - Math.abs(this.along - v.d) / (v.reach || 12)), 0);
    return { x: between(x[k], x[k + 1], f), y: between(y[k], y[k + 1], f) + this.eye, z: between(z[k], z[k + 1], f),
             yaw: between(yaw[k], yaw[k + 1], f), pitch: 0.02 + up };
  }
}
