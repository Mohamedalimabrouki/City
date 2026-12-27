// What the city sounds like: the sea, the wind, birds by day and crickets by night, people talking in the souks, a
// fountain, your own steps. Nothing is loaded: every sound is made here from noise and waves, so there are no files and no
// music. The page says ten times in four seconds where somebody is (`hear`), and calls `step` for each step they take.
//
// Loops of different lengths run side by side, so the mix never comes back; single calls (a bird, a gull) come at random.
// Loudness is written as decibels of the whole scale; what stands near is louder than what you know to be far.

const RATE = 22050;                       // of the sounds made here: enough for all of them, half the work
const FADE = 0.7;                         // seconds a sound takes to follow you to another place
const VOICES = 11, TALK = 11.0;           // people in the murmur of a souk, and its length in seconds
const db = (x) => 10 ** (x / 20);

// A small random generator of its own, so that a sound is the same in every visit.
function dice(seed) {
  let s = seed >>> 0 || 1;
  const next = () => {
    s = (s + 0x6d2b79f5) >>> 0;
    let t = Math.imul(s ^ (s >>> 15), 1 | s);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
  return { next, between: (a, b) => a + (b - a) * next(), pick: (list) => list[Math.floor(next() * list.length)] };
}

// ---------------------------------------------------------------- the sounds themselves, as lists of numbers
const made = (seconds) => new Float32Array(Math.round(seconds * RATE));
const hump = (u) => (u <= 0 || u >= 1 ? 0 : Math.sin(Math.PI * u) ** 2);

function noise(seconds, r, dark = 0) {    // hiss, or with `dark` near 1 the rumble of water
  const out = made(seconds + 0.5), keep = made(seconds), join = out.length - keep.length;
  let last = 0;
  for (let i = 0; i < out.length; i++) out[i] = last = dark * last + (1 - dark) * (r.next() * 2 - 1);
  for (let i = 0; i < keep.length; i++) {           // its end runs over into its beginning
    const k = i < join ? i / join : 1;
    keep[i] = out[i] * Math.sqrt(k) + (i < join ? out[keep.length + i] * Math.sqrt(1 - k) : 0);
  }
  return level(keep, 0.25);
}

function level(a, strength) {             // the same strength (root of the mean square) for every sound
  let sum = 0;
  for (const v of a) sum += v * v;
  const k = strength / Math.sqrt(sum / a.length || 1);
  return a.map((v) => v * k);
}

function crickets(seconds, r, pitch) {    // four short pulses, a rest, again
  const out = made(seconds);
  for (let t = 0.1; t < seconds - 0.3; t += r.between(0.42, 0.62)) {
    for (let p = 0; p < 4; p++) {
      const from = Math.round((t + p * 0.027) * RATE), n = Math.round(0.018 * RATE);
      for (let i = 0; i < n; i++) out[from + i] += (0.6 + 0.13 * p) * hump(i / n) * Math.sin(2 * Math.PI * pitch * i / RATE);
    }
  }
  return level(out, 0.12);
}

function chirp(r) {                       // a sparrow: one quick bend, up or down
  const n = Math.round(r.between(0.07, 0.15) * RATE), out = new Float32Array(n), low = r.between(2700, 3500), high = r.between(4300, 5600);
  const [a, b] = r.next() < 0.6 ? [high, low] : [low, high];
  let phase = 0;
  for (let i = 0; i < n; i++) {
    const u = i / n;
    phase += 2 * Math.PI * (a + (b - a) * u ** 0.7 + 260 * Math.sin(u * 19)) / RATE;
    out[i] = hump(u) * (0.8 * Math.sin(phase) + 0.13 * Math.sin(2 * phase));
  }
  return out;
}

function swift(r) {                       // the thin scream of a swift, falling
  const n = Math.round(r.between(0.5, 0.85) * RATE), out = new Float32Array(n), top = r.between(6000, 6700);
  let phase = 0;
  for (let i = 0; i < n; i++) {
    const u = i / n, t = i / RATE;
    phase += 2 * Math.PI * (top - 1300 * u + 420 * Math.sin(2 * Math.PI * 74 * t)) / RATE;
    out[i] = hump(Math.min(u * 1.6, 0.5 + u * 0.5)) * Math.sin(phase) * (0.75 + 0.25 * Math.sin(2 * Math.PI * 74 * t + 1));
  }
  return out;
}

function gull(r) {                        // a gull's cry: a rough voice that bends up and sinks
  const n = Math.round(r.between(0.32, 0.5) * RATE), out = new Float32Array(n), high = r.between(880, 1040);
  let phase = 0;
  for (let i = 0; i < n; i++) {
    const u = i / n, f = high * (0.78 + 0.3 * Math.sin(Math.PI * Math.min(u * 1.9, 1)) - 0.24 * u);
    phase += 2 * Math.PI * f / RATE;
    let v = 0;
    for (let h = 1; h <= 6; h++) v += [0.5, 1, 0.75, 0.4, 0.22, 0.1][h - 1] * Math.sin(h * phase + 0.4 * h * h);
    out[i] = 0.4 * v * hump(u ** 0.8) * (1 + 0.12 * (r.next() - 0.5));
  }
  return out;
}

function footstep(r, soft) {              // heel, then the ball of the foot; on sand and earth no click, only a crunch
  const out = made(0.26);
  for (const [at, strong] of [[0, 1], [r.between(0.075, 0.1), 0.45]]) {
    const from = Math.round(at * RATE), low = r.between(82, 104), tone = r.between(0.85, 1.15);
    let hiss = 0, before = 0;
    for (let i = 0; i + from < out.length; i++) {
      const t = i / RATE, white = r.next() * 2 - 1;
      hiss += (soft ? 0.16 : 0.42 * tone) * (white - hiss);
      const bright = hiss - before;                      // the click of the sole: what changes quickly
      before = hiss;
      const thump = Math.sin(2 * Math.PI * low * t * (1 - 1.2 * t)) * Math.exp(-t * 38);
      out[from + i] += strong * (soft ? 0.35 * thump + 1.5 * hiss * Math.exp(-t * 24) * Math.min(t * 160, 1)
        : 0.55 * thump + 0.95 * bright * Math.exp(-t * 95) + 0.22 * hiss * Math.exp(-t * 40));
    }
  }
  return out;
}

function trickle(seconds, r) {            // a basin: thousands of small drops, each a rising blip
  const out = made(seconds);
  for (let k = 0; k < seconds * 95; k++) {
    const from = Math.floor(r.next() * out.length), n = Math.round(r.between(0.008, 0.035) * RATE);
    const f = r.between(520, 2600), up = r.between(1.1, 2.2), loud = r.next() ** 3;
    let phase = 0;
    for (let i = 0; i < n; i++) {
      phase += 2 * Math.PI * f * (1 + (up - 1) * i / n) / RATE;
      out[(from + i) % out.length] += loud * Math.exp(-4.5 * i / n) * Math.min(i / 12, 1) * Math.sin(phase);
    }
  }
  return level(out, 0.12);
}

// The murmur of a crowd: voices that say nothing. Each has its own pitch and speaks in short phrases with rests; a buzz
// goes through three resonances (the mouth), which move from vowel to vowel. From some meters off one hears talk, no words.
const VOWELS = [[730, 1190, 2440], [570, 980, 2410], [440, 1120, 2240], [390, 1990, 2550], [300, 870, 2240], [530, 1840, 2480], [660, 1720, 2410]];

function voice(r) {
  const out = made(TALK), woman = r.next() < 0.45, pitch = woman ? r.between(178, 232) : r.between(98, 142), mouth = woman ? 1.15 : 1;
  const state = [[0, 0], [0, 0], [0, 0]];
  let t = r.between(0, 1.2), phase = 0, form = VOWELS[0];
  while (t < TALK - 0.4) {
    const phrase = Math.min(t + r.between(0.9, 2.6), TALK - 0.1), rise = r.between(-0.12, 0.16);
    const began = t;
    while (t < phrase) {
      const long = r.between(0.11, 0.24), next = r.pick(VOWELS), hard = r.between(0.35, 1), from = Math.round(t * RATE), n = Math.round(long * RATE);
      for (let i = 0; i < n && from + i < out.length; i++) {
        const u = i / n, f0 = pitch * (1.08 + rise * (t - began) - 0.10 * u + 0.012 * Math.sin(from + i * 0.0016));
        phase = (phase + f0 / RATE) % 1;
        const buzz = (phase < 0.6 ? phase / 0.6 : (1 - phase) / 0.4) - 0.5 + 0.05 * (r.next() - 0.5);
        const envelope = Math.min(u / 0.18, 1) * Math.min((1 - u) / 0.3, 1);
        let sum = 0;
        for (let k = 0; k < 3; k++) {                    // three resonators
          const f = (form[k] + (next[k] - form[k]) * Math.min(u * 2.2, 1)) * mouth, width = [80, 110, 170][k];
          const q = Math.exp(-Math.PI * width / RATE), s = state[k];
          const v = buzz * (1 - q) + 2 * q * Math.cos(2 * Math.PI * f / RATE) * s[0] - q * q * s[1];
          s[1] = s[0];
          s[0] = v;
          sum += v * [1, 0.55, 0.18][k];
        }
        out[from + i] += hard * envelope * sum;
      }
      form = next;
      t += long * r.between(0.92, 1.12);
    }
    t += r.next() < 0.3 ? r.between(1.2, 2.8) : r.between(0.18, 0.6);
  }
  return level(out, 0.1);
}

function echo(ctx, seconds, r) {          // the walls of a lane or a vault: noise that dies away, darker and darker
  const n = Math.round(seconds * ctx.sampleRate), b = ctx.createBuffer(2, n, ctx.sampleRate);
  for (let c = 0; c < 2; c++) {
    const a = b.getChannelData(c);
    let last = 0;
    for (let i = 0; i < n; i++) {
      const u = i / n, open = 0.55 * (1 - u) + 0.06;
      last += open * (r.next() * 2 - 1 - last);
      a[i] = last * (1 - u) ** 2 * Math.exp(-3.2 * u);
    }
  }
  return b;
}

// ---------------------------------------------------------------- the mix
// How far each is turned up at its loudest, in decibels; `hear` turns it down by where you are. Measured, so that the
// whole comes to about -27 dB at the shore, -30 in a full souk, -38 in a quiet lane, and a step stands out by 12 to 15.
const LOUD = { sea: -9, foam: -16, wind: -21, crickets: -25, talk: -9, water: -17, bird: -25, swift: -37, gull: -26, step: -21 };

export class Sound {
  constructor(ctx, seed = 1) {
    this.ctx = ctx;
    this.r = dice(seed * 7919 + 17);
    this.out = ctx.createGain();
    this.out.gain.value = 0;
    const soft = ctx.createDynamicsCompressor();         // nothing ever jumps at you
    soft.threshold.value = -16;
    soft.ratio.value = 5;
    this.out.connect(soft).connect(ctx.destination);
    this.near = this.gain(1, this.out);                  // what is close: it also rings between the walls
    this.rooms = { lane: echo(ctx, 0.5, this.r), vault: echo(ctx, 1.7, this.r) };
    this.ring = Object.fromEntries(Object.entries(this.rooms).map(([name, buffer]) => {
      const send = this.gain(0, null), room = ctx.createConvolver();
      room.buffer = buffer;
      this.near.connect(send).connect(room).connect(this.out);
      return [name, send];
    }));
    this.shoes = this.filter('lowpass', 3000, 0.4);
    this.shoes.connect(this.near);
    this.breeze = this.filter('bandpass', 300, 0.7);
    this.loops = {};
    this.kinds = {};
    this.calls = { bird: 0, swift: 0, gull: 0 };         // when the next one comes
    this.place = null;
    this.wave = 0;
  }

  gain(value, to) {
    const g = this.ctx.createGain();
    g.gain.value = value;
    if (to) g.connect(to);
    return g;
  }

  buffer(numbers) {
    const b = this.ctx.createBuffer(1, numbers.length, RATE);
    b.copyToChannel(numbers, 0);
    return b;
  }

  filter(type, frequency, q = 0.7) {
    const f = this.ctx.createBiquadFilter();
    Object.assign(f, { type });
    f.frequency.value = frequency;
    f.Q.value = q;
    return f;
  }

  // One sound that goes on for ever at a loudness that starts at nothing: numbers -> filters -> `to`.
  loop(name, numbers, to, filters = [], pan = 0, rate = 1) {
    const source = this.ctx.createBufferSource(), loud = this.gain(0, null), side = this.ctx.createStereoPanner();
    source.buffer = this.buffer(numbers);
    source.loop = true;
    source.playbackRate.value = rate;
    side.pan.value = pan;
    [source, ...filters, loud, side].reduce((a, b) => a.connect(b)).connect(to);
    source.start(0, this.r.next() * source.buffer.duration);
    (this.loops[name] = this.loops[name] || []).push(loud.gain);
  }

  // Every sound takes a moment to make: one after the other with a rest between, so that no picture waits.
  async make(rest = () => new Promise((done) => setTimeout(done, 40))) {
    const { r } = this, several = (n, one) => Array.from({ length: n }, () => this.buffer(one()));
    this.kinds.hard = several(6, () => footstep(r, false));
    this.kinds.soft = several(6, () => footstep(r, true));
    const far = [
      () => this.loop('sea', noise(7.3, r, 0.93), this.out, [this.filter('lowpass', 620)], -0.25),
      () => this.loop('sea', noise(9.1, r, 0.93), this.out, [this.filter('lowpass', 480)], 0.3, 0.9),
      () => this.loop('foam', noise(5.9, r), this.out, [this.filter('bandpass', 2600, 0.5)], 0.15),
      () => this.loop('wind', noise(8.3, r, 0.4), this.out, [this.breeze]),
      ...[4080, 4390, 4720].map((pitch, k) => () => this.loop('crickets', crickets(5.3 + 1.7 * k, r, pitch), this.out, [], [-0.7, 0.1, 0.75][k])),
      () => { this.kinds.bird = several(7, () => chirp(r)); },
      () => { this.kinds.swift = several(3, () => swift(r)); },
      () => { this.kinds.gull = several(4, () => gull(r)); },
      () => this.loop('water', trickle(6.1, r), this.near, [this.filter('highpass', 400)]),
      ...Array.from({ length: VOICES }, () => () => {
        const away = r.next();                           // from close by to across the lane: softer and darker
        this.loop('talk', voice(r).map((v) => v * (1.15 - 0.7 * away)), this.near,
          [this.filter('lowpass', 2300 - 1300 * away), this.filter('highpass', 160)], r.between(-0.85, 0.85), r.between(0.94, 1.06));
      }),
    ];
    for (const one of far) {
      await rest();
      one();
      if (this.place) this.hear(this.place);
    }
  }

  // One call now or a little later.
  play(kind, loud, { pan = 0, rate = 1, at = 0, to = this.out } = {}) {
    if (!this.kinds[kind]) return;                       // not made yet
    const source = this.ctx.createBufferSource(), side = this.ctx.createStereoPanner();
    source.buffer = this.r.pick(this.kinds[kind]);
    source.playbackRate.value = rate;
    side.pan.value = pan;
    source.connect(this.gain(loud, side));
    side.connect(to);
    source.start(this.ctx.currentTime + at);
  }

  set(name, loud, slow = FADE) {
    const all = this.loops[name] || [];
    for (const g of all) g.setTargetAtTime(loud / Math.sqrt(all.length || 1), this.ctx.currentTime, slow);
  }

  // Where somebody is: { high: meters above the ground, sea: meters to open water, night, people: how many within 20 m,
  // roof: under a vault, tight: between walls, water: meters to a fountain }.
  hear(place) {
    this.place = place;
    const { high, sea, night, people, roof, tight, water } = place, now = this.ctx.currentTime;
    const down = Math.max(0, 1 - high / 90), shut = roof ? 0.25 : tight ? 0.6 : 1;       // walls keep the sea out
    const coast = 1 / (1 + (Math.hypot(sea, 0.7 * high) / 45) ** 1.35) * shut;
    if (now >= this.wave && this.loops.foam) this.wave = now + this.swell(coast);
    this.set('wind', db(LOUD.wind) * Math.min(0.35 + high / 60, 2.2) * (roof ? 0.15 : tight ? 0.5 : 1), 1.4);
    this.breeze.frequency.setTargetAtTime(this.r.between(210, 430) + Math.min(high, 200), now, 1.6);
    this.set('crickets', night ? db(LOUD.crickets) * down * (roof ? 0.1 : tight ? 0.6 : 1) : 0, 2);
    this.set('talk', db(LOUD.talk) * Math.min(Math.max(people - 1, 0) / 16, 1) ** 0.8 * down ** 3, 0.9);
    this.set('water', db(LOUD.water) * (water < 24 ? (1 - water / 24) ** 1.5 : 0) * down);
    this.ring.lane.gain.setTargetAtTime(roof ? 0.15 : tight ? 0.5 : 0.1, now, 0.3);
    this.ring.vault.gain.setTargetAtTime(roof ? 0.8 : 0, now, 0.3);
    if (!night) this.birds(place, down);
  }

  // One wave: it comes, breaks and draws back; the next one never takes the same time. Returns its length.
  swell(coast) {
    const { r } = this, now = this.ctx.currentTime, long = r.between(5.5, 9), high = r.between(0.65, 1.1);
    const move = (name, points) => {
      const all = this.loops[name];
      for (const g of all) for (const [t, v] of points) g.setTargetAtTime(v * db(LOUD[name]) * coast / Math.sqrt(all.length), now + t * long, long * 0.13);
    };
    move('sea', [[0, 0.75 * high], [0.3, 1.15 * high], [0.62, 0.6]]);
    move('foam', [[0, 0.25], [0.36, 1.2 * high], [0.6, 0.5 * high], [0.85, 0.2]]);
    return long;
  }

  birds({ sea, roof, high }, down) {
    const { r, calls } = this, now = this.ctx.currentTime;
    const after = (kind, a, b, call) => {
      if (now < calls[kind]) return;
      if (calls[kind] > 0) call();
      calls[kind] = now + r.between(a, b);
    };
    const dim = down * (roof ? 0.2 : 1);
    after('bird', 2.5, 11, () => {
      const pan = r.between(-0.9, 0.9), rate = r.between(0.9, 1.12), loud = db(LOUD.bird) * r.between(0.3, 1) * dim;
      for (let k = 0, at = 0; k < 2 + Math.floor(r.next() * 5); k++, at += r.between(0.13, 0.34)) this.play('bird', loud, { pan, rate, at });
    });
    after('swift', 9, 32, () => {
      const pan = r.between(-0.8, 0.8);
      for (let k = 0; k < 2; k++) this.play('swift', db(LOUD.swift) * (roof ? 0.1 : 1) * r.between(0.4, 1), { pan: pan * (1 - k), at: k * 0.5, rate: r.between(0.92, 1.06) });
    });
    after('gull', 8, 26, () => {
      const near = 1 / (1 + (sea / 120) ** 2) * (roof ? 0.1 : 1), pan = r.between(-0.8, 0.8), rate = r.between(0.9, 1.05);
      if (near < 0.05) return;
      for (let k = 0, at = 0; k < 3 + Math.floor(r.next() * 4); k++, at += r.between(0.36, 0.55)) {
        this.play('gull', db(LOUD.gull) * near * (1 - 0.1 * k), { pan, rate: rate * (1 - 0.012 * k), at });
      }
    });
  }

  step(soft, quick = false) {
    this.play(soft ? 'soft' : 'hard', db(LOUD.step) * this.r.between(0.75, 1) * (quick ? 1.25 : 1) * 2.2,
      { pan: (this.left = !this.left) ? -0.12 : 0.12, rate: this.r.between(0.93, 1.07), to: this.shoes });
  }

  turn(on, slow = 0.5) { this.out.gain.setTargetAtTime(on ? 1 : 0, this.ctx.currentTime, slow); }
}
