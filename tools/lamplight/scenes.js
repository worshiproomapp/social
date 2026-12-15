// Lamplight scene library (lamplight-2; lamplight-1 scenes unchanged): original, procedurally drawn editorial illustration, seeded and reproducible.
// Signature: an arched opening in a quiet midnight-plum room; through it, the landscape for the moment.
// Built from layered vector shapes, soft light and fractal-noise texture. No photos, stock, clip art or AI imagery.
const NS = 'http://www.w3.org/2000/svg';
function rng(seed) { let a = seed >>> 0; return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
function el(tag, attrs, parent) { const e = document.createElementNS(NS, tag); for (const k in attrs) e.setAttribute(k, attrs[k]); if (parent) parent.appendChild(e); return e; }
let GID = 0; const uid = p => p + (GID++);
function lin(defs, stops, x2 = 0, y2 = 1, units) { const id = uid('l'); const g = el('linearGradient', Object.assign({ id, x1: 0, y1: 0, x2, y2 }, units ? { gradientUnits: 'userSpaceOnUse', ...units } : {}), defs); stops.forEach(([o, c, a = 1]) => el('stop', { offset: o, 'stop-color': c, 'stop-opacity': a }, g)); return `url(#${id})`; }
function rad(defs, stops, cx = .5, cy = .5, r = .5) { const id = uid('r'); const g = el('radialGradient', { id, cx, cy, r }, defs); stops.forEach(([o, c, a = 1]) => el('stop', { offset: o, 'stop-color': c, 'stop-opacity': a }, g)); return `url(#${id})`; }
function blur(defs, sd) { const id = uid('b'); const f = el('filter', { id, x: '-50%', y: '-50%', width: '200%', height: '200%' }, defs); el('feGaussianBlur', { stdDeviation: sd }, f); return `url(#${id})`; }
function rough(defs, scale, freq = .035, seed = 2) { // organic, hand-cut edges
  const id = uid('rf'); const f = el('filter', { id, x: '-5%', y: '-5%', width: '110%', height: '110%' }, defs);
  el('feTurbulence', { type: 'fractalNoise', baseFrequency: freq, numOctaves: 3, seed, result: 'n' }, f);
  el('feDisplacementMap', { in: 'SourceGraphic', in2: 'n', scale, xChannelSelector: 'R', yChannelSelector: 'G' }, f); return `url(#${id})`;
}
function cloudTex(defs, rgb, fx, fy, seed, density = 1.6, bias = -.62) { // wispy cloud texture tinted rgb
  const id = uid('cf'); const f = el('filter', { id, x: 0, y: 0, width: '100%', height: '100%' }, defs);
  el('feTurbulence', { type: 'fractalNoise', baseFrequency: `${fx} ${fy}`, numOctaves: 5, seed, result: 'n' }, f);
  const [r, g, b] = rgb; el('feColorMatrix', { in: 'n', type: 'matrix', values: `0 0 0 0 ${r} 0 0 0 0 ${g} 0 0 0 0 ${b} ${density} 0 0 0 ${bias}` }, f);
  return `url(#${id})`;
}
const hex = h => [1, 3, 5].map(i => parseInt(h.slice(i, i + 2), 16) / 255);

function ridge(R, x0, x1, y, amp, depth = 8) {
  let pts = [[x0, y + (R() - .5) * amp], [x1, y + (R() - .5) * amp]];
  for (let d = 0; d < depth; d++) {
    const next = [];
    for (let i = 0; i < pts.length - 1; i++) { const [ax, ay] = pts[i], [bx, by] = pts[i + 1]; next.push(pts[i], [(ax + bx) / 2, (ay + by) / 2 + (R() - .5) * amp]); }
    next.push(pts[pts.length - 1]); pts = next; amp *= .52;
  }
  return pts;
}
function smooth(pts) { let d = `M${pts[0][0].toFixed(1)},${pts[0][1].toFixed(1)}`; for (let i = 1; i < pts.length - 1; i++) { const mx = (pts[i][0] + pts[i + 1][0]) / 2, my = (pts[i][1] + pts[i + 1][1]) / 2; d += ` Q${pts[i][0].toFixed(1)},${pts[i][1].toFixed(1)} ${mx.toFixed(1)},${my.toFixed(1)}`; } const l = pts[pts.length - 1]; return d + ` L${l[0].toFixed(1)},${l[1].toFixed(1)}`; }

// a fir: a zig-zag silhouette of drooping branch tiers with a thin spire; uneven on purpose
function fir(R, x, base, h, w) {
  const n = 9 + Math.floor(R() * 5), L = [], Rt = [];
  const top = base - h, lean = (R() - .5) * w * .12;
  L.push([x + lean, top]);
  for (let i = 1; i <= n; i++) {
    const t = i / n, y = top + h * (.06 + .86 * Math.pow(t, 1.05)), cx = x + lean * (1 - t);
    const hw = w * .5 * Math.pow(t, .85) * (.72 + R() * .42), droop = h * .022 * (1 + R());
    const inset = hw * (.42 + R() * .2);
    L.push([cx - hw, y + droop], [cx - inset, y - h * .012]);
    Rt.push([cx + hw * (.9 + R() * .2), y + droop * (.6 + R())], [cx + inset * (.9 + R() * .2), y - h * .012]);
  }
  const trunkY = base;
  const pts = [...L, [x - w * .03, trunkY - h * .02], [x - w * .02, trunkY], [x + w * .02, trunkY], [x + w * .03, trunkY - h * .02], ...Rt.reverse()];
  return 'M' + pts.map(p => p[0].toFixed(1) + ',' + p[1].toFixed(1)).join(' L') + ' Z';
}

const TIMES = {
  predawn: { sky: [[0, '#0B0B1C'], [.45, '#15162E'], [.8, '#2A2D4E'], [1, '#5A4E6E']], glow: '#B9C2E8', core: '#F4F0FB',
    hills: [['#3E4466', '#2C3150'], ['#262A44', '#1B1E33'], ['#161829', '#0E0F1C']], shore: '#0B0B17', cloud: '#262A46', cloudLit: '#6E7AA6', stars: .7,
    water: [[0, '#3A3F62'], [.12, '#22263E'], [.5, '#14162A'], [1, '#0A0A18']] },
  dusk: { sky: [[0, '#100E21'], [.28, '#1E1934'], [.55, '#3A2D52'], [.76, '#7A4E67'], [.9, '#C98463'], [1, '#F1C690']], glow: '#FFDA99', core: '#FFF6E5',
    hills: [['#8A6A86', '#5E4A6E'], ['#56466C', '#3A2F52'], ['#352B4A', '#231C35']], shore: '#140F21', cloud: '#7A5470', cloudLit: '#F3B98A', stars: .2,
    water: [[0, '#C68A6E'], [.08, '#7A5470'], [.4, '#2E2440'], [1, '#110E20']] },
  night: { sky: [[0, '#0A0918'], [.4, '#141229'], [.75, '#262042'], [1, '#463A60']], glow: '#D2C1FF', core: '#FFF6E5',
    hills: [['#4A3F63', '#352C4C'], ['#2F2843', '#221C33'], ['#1C172B', '#120F1F']], shore: '#0C0A16', cloud: '#2C2646', cloudLit: '#8F7FB4', stars: 1,
    water: [[0, '#3C3256'], [.12, '#241E3A'], [.5, '#151227'], [1, '#0A0918']] },
  dawn: { sky: [[0, '#2A2448'], [.3, '#4F4268'], [.56, '#8E7290'], [.78, '#E0AE8C'], [.92, '#FFE1B4'], [1, '#FFF2D8']], glow: '#FFF6E5', core: '#FFFFFF',
    hills: [['#B79AA8', '#8F7A96'], ['#7B6589', '#5E4C72'], ['#4E3F62', '#362C4C']], shore: '#2A2140', cloud: '#B08EA6', cloudLit: '#FFE3C2', stars: 0,
    water: [[0, '#F3D2B2'], [.1, '#B08EA6'], [.45, '#4E3F62'], [1, '#231C36']] },
};

// LANDSCAPE inside a box (the view through the opening). kind: 'lake' | 'path' | 'hills'
function landscape(g, defs, box, o) {
  const R = rng(o.seed || 7), P = TIMES[o.time || 'dusk'], { x: X, y: Y, w: Wb, h: Hb } = box;
  const hz = Y + Hb * (o.horizon ?? .66), sx = X + Wb * (o.sunX ?? .58), kind = o.kind || 'lake';
  const out = { shimmer: [] };
  el('rect', { x: X, y: Y, width: Wb, height: Hb, fill: lin(defs, P.sky, 0, 1, { x1: 0, y1: Y, x2: 0, y2: hz }) }, g);
  const st = el('g', { opacity: P.stars }, g);
  for (let i = 0; i < 60; i++) { const y = Y + R() * (hz - Y) * .55; el('circle', { cx: X + R() * Wb, cy: y, r: R() < .12 ? 1.7 : 1, fill: '#F4F0FB', opacity: (.3 + R() * .6) * (1 - (y - Y) / ((hz - Y) * .6)) }, st); }
  if (o.time === 'night') { const mx = X + Wb * (o.moonX ?? .7), my = Y + (hz - Y) * .3; el('circle', { cx: mx, cy: my, r: Wb * .3, fill: rad(defs, [[0, '#F4F0FB', .22], [1, '#D2C1FF', 0]]) }, g); el('circle', { cx: mx, cy: my, r: Wb * .045, fill: '#FFF6E5' }, g); el('circle', { cx: mx + Wb * .012, cy: my - Wb * .006, r: Wb * .043, fill: '#E9E2F4', opacity: .35 }, g); out.moon = [mx, my]; }
  el('ellipse', { cx: sx, cy: hz, rx: Wb * .8, ry: (hz - Y) * .62, fill: rad(defs, [[0, P.glow, .6], [.3, P.glow, .2], [1, P.glow, 0]]) }, g);
  if (o.time !== 'night') el('ellipse', { cx: sx, cy: hz + 2, rx: Wb * .12, ry: Wb * .035, fill: rad(defs, [[0, P.core, .95], [.6, P.glow, .3], [1, P.glow, 0]]) }, g);
  // clouds: two strata of fractal-noise wisps, masked to bands, lit from beneath
  const cg = el('g', { id: 'clouds' }, g); out.clouds = cg;
  const mid = uid('m'); const mask = el('mask', { id: mid }, defs);
  el('rect', { x: X, y: Y, width: Wb, height: Hb, fill: lin(defs, [[0, '#000'], [.35, '#000'], [.62, '#fff', .9], [.86, '#fff', .9], [.98, '#000']], 0, 1, { x1: 0, y1: Y, x2: 0, y2: hz }) }, mask);
  el('rect', { x: X - 200, y: Y, width: Wb + 400, height: hz - Y, filter: cloudTex(defs, hex(P.cloud), .0028, .022, (o.seed || 7) % 97, 1.7, -.7), mask: `url(#${mid})`, opacity: .9 }, cg);
  el('rect', { x: X - 200, y: Y, width: Wb + 400, height: hz - Y, filter: cloudTex(defs, hex(P.cloudLit), .004, .03, ((o.seed || 7) + 31) % 97, 1.5, -.82), mask: `url(#${mid})`, opacity: .7 }, cg);
  // hills with atmospheric haze; the far ridge catches the light
  const hillPaths = [];
  P.hills.forEach(([top, bot], i) => {
    if (kind === 'path' && i === 2) return;
    const y = hz - Hb * (.07 - i * .022), amp = Hb * [.10, .07, .04][i];
    const pts = ridge(R, X - 30, X + Wb + 30, y, amp, 8).map(([x, yy]) => [x, Math.min(yy, hz)]);
    const d = smooth(pts) + ` L${X + Wb + 30},${hz + 1} L${X - 30},${hz + 1} Z`;
    hillPaths.push([d, top, bot]);
    el('path', { d, fill: lin(defs, [[0, top], [1, bot]], 0, 1, { x1: 0, y1: y - amp, x2: 0, y2: hz }), filter: rough(defs, 3, .05, i + 3) }, g);
    if (i === 0) el('path', { d: smooth(pts), fill: 'none', stroke: P.glow, 'stroke-width': 1.6, opacity: .45, filter: blur(defs, .8) }, g);
  });
  el('ellipse', { cx: X + Wb * .5, cy: hz - 10, rx: Wb * .75, ry: Hb * .025, fill: '#D2C1FF', opacity: .12, filter: blur(defs, 12) }, g);
  // trees
  const trees = [], tg = el('g', { filter: rough(defs, 2.2, .09, 9) }, g);
  const clusters = o.trees ?? [[.0, .24, 1], [.78, 1.02, .9]];
  clusters.forEach(([a, b, s]) => { for (let x = X + Wb * a; x < X + Wb * b; x += Wb * (.018 + R() * .028)) { const c = (a + b) / 2, d = Math.abs((x - X) / Wb - c) / ((b - a) / 2); const h = Hb * s * (.10 + .2 * (1 - d * d) + R() * .07); trees.push([x, h, R]); } });
  const treeD = trees.map(([x, h]) => fir(R, x, hz + 4, h, h * .36));
  treeD.forEach(d => el('path', { d, fill: P.shore }, tg));
  // rim light on the sun-facing edges of the nearest trees
  if (o.time !== 'night') treeD.forEach((d, i) => { if (trees[i][1] > Hb * .17) el('path', { d, fill: 'none', stroke: P.glow, 'stroke-width': 1.2, opacity: .18, transform: `translate(${trees[i][0] < sx ? 1.2 : -1.2} 0)` }, tg); });
  el('rect', { x: X, y: hz, width: Wb, height: 5, fill: P.shore }, g);
  if (kind === 'lake') {
    el('rect', { x: X, y: hz + 4, width: Wb, height: Y + Hb - hz, fill: lin(defs, P.water, 0, 1, { x1: 0, y1: hz, x2: 0, y2: Y + Hb }) }, g);
    const mir = el('g', { transform: `translate(0 ${2 * hz + 8}) scale(1 -1)`, opacity: .42, filter: blur(defs, 2.5) }, g);
    hillPaths.forEach(([d, top]) => el('path', { d, fill: top }, mir));
    treeD.forEach(d => el('path', { d, fill: P.shore }, mir));
    // broad ripples across the whole lake (sky reflections), then the column of light
    const rp = el('g', { opacity: .55 }, g);
    for (let i = 0; i < 70; i++) { const t = Math.pow(R(), 1.3), y = hz + 10 + t * (Y + Hb - hz - 10); const len = Wb * (.05 + R() * .3) * (1 - t * .3); el('rect', { x: X + R() * Wb - len / 2, y, width: len, height: 1 + t * 2.2, fill: R() < .5 ? P.cloudLit : '#D2C1FF', opacity: (.08 + R() * .14) * (1 - t * .6) }, rp); }
    const sh = el('g', { id: 'shimmer', filter: blur(defs, .6) }, g);
    const cx = o.time === 'night' && out.moon ? out.moon[0] : sx;
    for (let i = 0; i < 150; i++) {
      const t = Math.pow(R(), 1.5), y = hz + 10 + t * (Y + Hb - hz) * .8;
      const spread = Wb * (.02 + t * .16), x = cx + (R() - .5) * 2 * spread * (R() < .85 ? .55 : 1);
      const len = (8 + R() * Wb * .07) * (1 - t * .4), a = (1 - t * .8) * (.3 + R() * .6);
      const ln = el('rect', { x: x - len / 2, y, width: len, height: 1.4 + (1 - t) * 2 + R() * 1.2, rx: 1.2, fill: R() < .65 ? P.glow : P.core, opacity: a }, sh);
      out.shimmer.push({ el: ln, x, len, a, ph: R() * 6.283, sp: 1 + Math.floor(R() * 3), dx: 2 + R() * 7 });
    }
    el('rect', { x: X, y: hz + 4, width: Wb, height: Y + Hb - hz, fill: lin(defs, [[0, '#0F0E1E', 0], [.55, '#0F0E1E', .25], [1, '#0F0E1E', .7]], 0, 1, { x1: 0, y1: hz, x2: 0, y2: Y + Hb }) }, g);
  } else if (kind === 'path') {
    el('rect', { x: X, y: hz + 4, width: Wb, height: Y + Hb - hz, fill: lin(defs, [[0, '#4E3F62'], [1, '#1E1830']], 0, 1, { x1: 0, y1: hz, x2: 0, y2: Y + Hb }) }, g);
    const mx = X + Wb * .52, b = Y + Hb;
    el('path', { d: `M${mx - Wb * .3},${b} C${mx - Wb * .12},${b - Hb * .14} ${mx + Wb * .14},${hz + Hb * .14} ${mx - Wb * .01},${hz + 6} L${mx + Wb * .02},${hz + 6} C${mx + Wb * .22},${hz + Hb * .15} ${mx + Wb * .1},${b - Hb * .14} ${mx + Wb * .34},${b} Z`, fill: lin(defs, [[0, P.glow, .9], [.5, '#C9A08F', .6], [1, '#6E5877', .5]], 0, 1, { x1: 0, y1: hz, x2: 0, y2: b }), filter: rough(defs, 4, .03, 5) }, g);
    const rays = el('g', { id: 'rays', filter: blur(defs, 7) }, g); out.rays = rays;
    for (let i = 0; i < 8; i++) { const a = -2.6 + i * .3 + (R() - .5) * .1; el('path', { d: `M${sx},${hz} L${sx + Math.cos(a - .03) * Hb * 1.4},${hz + Math.sin(a - .03) * Hb * 1.4} L${sx + Math.cos(a + .03) * Hb * 1.4},${hz + Math.sin(a + .03) * Hb * 1.4} Z`, fill: P.core, opacity: .05 + R() * .05 }, rays); }
    const fg = el('g', { filter: rough(defs, 2.4, .08, 13) }, g);
    for (let x = X - 10; x < X + Wb * .3; x += Wb * (.03 + R() * .035)) { const t = (x - X) / (Wb * .3), h = Hb * (.55 - t * .32 + R() * .08); el('path', { d: fir(R, x, b - Hb * .02 * t, h, h * .36), fill: '#1C1530' }, fg); }
    for (let x = X + Wb * .72; x < X + Wb + 10; x += Wb * (.03 + R() * .035)) { const t = (X + Wb - x) / (Wb * .3), h = Hb * (.55 - t * .32 + R() * .08); el('path', { d: fir(R, x, b - Hb * .02 * t, h, h * .36), fill: '#1C1530' }, fg); }
  }
  if (kind === 'village') {
    const snow = o.weather === 'snow';
    el('rect', { x: X, y: hz + 4, width: Wb, height: Y + Hb - hz, fill: lin(defs, snow ? [[0, '#5B6286'], [.5, '#3A3F60'], [1, '#1A1C30']] : [[0, '#3A2F52'], [1, '#14111F']], 0, 1, { x1: 0, y1: hz, x2: 0, y2: Y + Hb }) }, g);
    // a low rise across the field, a fence line, a few houses; one kitchen window lit
    const rise = ridge(R, X - 20, X + Wb + 20, hz + Hb * .12, Hb * .05, 6);
    el('path', { d: smooth(rise) + ` L${X + Wb + 20},${Y + Hb} L${X - 20},${Y + Hb} Z`, fill: snow ? '#4A5072' : '#241D36', opacity: .45 }, g);
    const hs = o.houses || [[.22, .1, 0], [.38, .13, 1], [.7, .11, 0]];
    out.windows = [];
    hs.forEach(([fx, fw, lit], i) => {
      const hw = Wb * fw, hx = X + Wb * fx, by = hz + Hb * .14 + i * 2, hh = hw * .62, rh = hw * .42;
      el('path', { d: `M${hx},${by} v${-hh} l${hw / 2},${-rh} l${hw / 2},${rh} v${hh} Z`, fill: '#0E0D1C' }, g);
      if (snow) el('path', { d: `M${hx - 3},${by - hh + 1} l${hw / 2 + 3},${-rh - 3} l${hw / 2 + 3},${rh + 3} l-6,1 l${-hw / 2},${-rh + 4} l${-hw / 2 + 3},${rh - 4} Z`, fill: '#C9D0EC', opacity: .85 }, g);
      el('rect', { x: hx + hw * .62, y: by - hh - rh * .55, width: hw * .08, height: rh * .5, fill: '#0E0D1C' }, g);
      const wx = hx + hw * .28, wy = by - hh * .62, ww = hw * .2, wh = hh * .3;
      if (lit) { const glow = el('ellipse', { cx: wx + ww / 2, cy: wy + wh / 2, rx: ww * 2.6, ry: wh * 2.4, fill: rad(defs, [[0, '#FFDA99', .55], [1, '#FFDA99', 0]]) }, g);
        el('rect', { x: wx, y: wy, width: ww, height: wh, fill: '#FFD89A' }, g); el('rect', { x: wx + ww * .46, y: wy, width: ww * .08, height: wh, fill: '#8A5A1C', opacity: .6 }, g);
        el('ellipse', { cx: wx + ww / 2, cy: by + 6, rx: ww * 1.6, ry: 5, fill: '#FFDA99', opacity: snow ? .3 : .15, filter: blur(defs, 3) }, g); out.windows.push(glow); }
      else el('rect', { x: wx, y: wy, width: ww, height: wh, fill: '#1E1B33' }, g);
    });
    for (let fx = X; fx < X + Wb; fx += Wb * .045) el('rect', { x: fx, y: hz + Hb * .2 + Math.sin(fx * .02) * 3, width: 2.4, height: Hb * .035, fill: '#0E0D1C', opacity: .7 }, g);
    el('path', { d: `M${X},${hz + Hb * .215} Q${X + Wb * .5},${hz + Hb * .2} ${X + Wb},${hz + Hb * .222}`, stroke: '#0E0D1C', 'stroke-width': 1.6, fill: 'none', opacity: .6 }, g);
  }
  if (o.weather === 'snow') { // flakes fall in a seamless loop: each flake's phase wraps
    const fl = el('g', { id: 'snow' }, g); out.flakes = [];
    for (let i = 0; i < 90; i++) { const r = .8 + R() * 2.2; const f = el('circle', { r, fill: '#F4F0FB', opacity: .35 + R() * .5 }, fl); out.flakes.push({ el: f, x: X + R() * Wb, ph: R(), sp: 1 + Math.floor(R() * 2), sw: 4 + R() * 10, box: [X, Y, Wb, Hb] }); }
  }
  if (o.weather === 'rain') { // streaks on the glass, very quiet
    const rn = el('g', { id: 'rain', opacity: .5 }, g); out.drops = [];
    for (let i = 0; i < 46; i++) { const len = 14 + R() * 26; const d = el('rect', { width: 1.4, height: len, rx: .7, fill: '#C8C2E8', opacity: .25 + R() * .35 }, rn); out.drops.push({ el: d, x: X + R() * Wb, ph: R(), sp: 1 + Math.floor(R() * 2), len, box: [X, Y, Wb, Hb] }); }
    for (let i = 0; i < 26; i++) el('circle', { cx: X + R() * Wb, cy: Y + R() * Hb, r: 1.6 + R() * 2.6, fill: '#E8E2FA', opacity: .12 + R() * .14 }, g);
  }
  out.mist = el('ellipse', { cx: X + Wb * .5, cy: hz + 8, rx: Wb * .7, ry: Hb * .03, fill: o.time === 'dawn' ? '#FFF6E5' : '#D2C1FF', opacity: o.time === 'dawn' ? .2 : .1, filter: blur(defs, 16) }, g);
  out.hz = hz;
  return out;
}

// an arched opening (half-round top), as a path
function archPath(x, y, w, h) { const r = w / 2; return `M${x},${y + h} L${x},${y + r} A${r},${r} 0 0 1 ${x + w},${y + r} L${x + w},${y + h} Z`; }

// THE ROOM: midnight-plum wall, an arched opening onto the landscape, light spilling onto the wall, a deep sill.
function room(svg, W, H, arch, o = {}) {
  const defs = el('defs', {}, svg), g = el('g', {}, svg), R = rng((o.seed || 7) + 101);
  const { x, y, w, h } = arch;
  el('rect', { x: 0, y: 0, width: W, height: H, fill: lin(defs, [[0, '#14122A'], [.5, '#100E21'], [1, '#0C0B19']]) }, g);
  // plaster texture, barely there
  el('rect', { x: 0, y: 0, width: W, height: H, filter: cloudTex(defs, hex('#2A2442'), .004, .004, 4, .9, -.45), opacity: .10 }, g);
  el('rect', { x: 0, y: 0, width: W, height: H, fill: rad(defs, [[0, '#000', 0], [.7, '#000', .1], [1, '#000', .45]], .5, .42, .75) }, g);
  const P = TIMES[o.time || 'dusk'];
  // the opening's light on the wall: strongest beside and below the arch
  el('ellipse', { cx: x + w / 2, cy: y + h * .55, rx: w * 1.0, ry: h * .9, fill: rad(defs, [[0, P.glow, .14], [.55, P.glow, .045], [1, P.glow, 0]]) }, g);
  el('ellipse', { cx: x + w / 2, cy: y + h + h * .42, rx: w * .95, ry: h * .5, fill: rad(defs, [[0, P.glow, .07], [1, P.glow, 0]]) }, g);
  // reveal (the thickness of the wall around the opening)
  const rev = 22;
  el('path', { d: archPath(x - rev, y - rev, w + 2 * rev, h + rev), fill: '#1C1833' }, g);
  el('path', { d: archPath(x - rev, y - rev, w + 2 * rev, h + rev), fill: 'none', stroke: P.glow, 'stroke-width': 1.2, opacity: .18 }, g);
  const cp = uid('arch'); const clip = el('clipPath', { id: cp }, defs); el('path', { d: archPath(x, y, w, h) }, clip);
  const view = el('g', { 'clip-path': `url(#${cp})` }, g);
  const L = landscape(view, defs, { x, y, w, h }, o);
  // inner shadow of the reveal + the light catching its left jamb
  el('path', { d: archPath(x, y, w, h), fill: 'none', stroke: '#0C0B19', 'stroke-width': 10, opacity: .55, filter: blur(defs, 5) }, g);
  el('path', { d: `M${x + 3},${y + h} L${x + 3},${y + w / 2}`, stroke: P.glow, 'stroke-width': 2, opacity: .22 }, g);
  // sill
  const sy = y + h;
  el('rect', { x: x - rev - 26, y: sy, width: w + 2 * rev + 52, height: 26, rx: 4, fill: '#241E38' }, g);
  el('rect', { x: x - rev - 26, y: sy, width: w + 2 * rev + 52, height: 3, fill: P.glow, opacity: .32 }, g);
  el('rect', { x: x - rev - 26, y: sy + 26, width: w + 2 * rev + 52, height: 40, fill: lin(defs, [[0, '#000', .35], [1, '#000', 0]]) }, g);
  L.sill = sy;
  if (o.props) props(g, defs, x, sy, w, o);
  return L;
}

// on the sill: a closed notebook with a ribbon, a cup; sometimes a small pressed sprig
function props(g, defs, x, sy, w, o) {
  const p = o.props, R = rng((o.seed || 7) + 7);
  if (p.includes('notebook')) {
    const nx = x + w * .06, nw = w * .36, th = 16;
    el('path', { d: `M${nx},${sy} l${nw},0 l${-6},${-th} l${-nw + 12},0 Z`, fill: '#243939' }, g);
    el('path', { d: `M${nx + 8},${sy - th + 2} l${nw - 18},0 l-2,-5 l${-nw + 22},0 Z`, fill: '#EEE5D0', opacity: .9 }, g);
    el('path', { d: `M${nx + nw * .7},${sy - th - 2} l5,0 l-1,${th + 34} l-4,-7 l-4,7 Z`, fill: '#B5544A' }, g);
    el('path', { d: `M${nx},${sy} l${nw},0`, stroke: '#FFDA99', 'stroke-width': 1.2, opacity: .35 }, g);
  }
  if (p.includes('cup')) {
    const cx = x + w * (p.includes('notebook') ? .5 : .62), cw = 58, ch = 62, top = sy - ch;
    el('path', { d: `M${cx},${top} h${cw} v${ch * .7} q0,${ch * .3} ${-cw * .22},${ch * .3} h${-cw * .56} q${-cw * .22},0 ${-cw * .22},${-ch * .3} Z`, fill: '#CFC2AD' }, g);
    el('path', { d: `M${cx + cw},${top + ch * .2} q26,2 21,24 q-5,16 -21,13`, fill: 'none', stroke: '#CFC2AD', 'stroke-width': 8 }, g);
    el('path', { d: `M${cx},${top} h${cw * .32} v${ch * .98} h${-cw * .1} q${-cw * .22},0 ${-cw * .22},${-ch * .3} Z`, fill: '#FFDA99', opacity: .22 }, g);
    el('ellipse', { cx: cx + cw / 2, cy: top, rx: cw / 2, ry: 6, fill: '#4A3226' }, g);
    o._cup = [cx + cw / 2, top];
  }
}

// lamplight-2 props: each is a detail from the moment, drawn in the room's own light
function props2(svg, defs, arch, sy, o, W, H) {
  const p = o.props || [], { x, w } = arch, g = el('g', {}, svg);
  if (p.includes('lamp')) { // a warm light from above: an early kitchen light
    el('ellipse', { cx: x + w * .5, cy: arch.y - 30, rx: w * 1.1, ry: arch.h * 1.1, fill: rad(defs, [[0, '#FFDA99', .26], [.6, '#FFDA99', .05], [1, '#FFDA99', 0]]) }, g);
  }
  if (p.includes('chair')) { // the edge of an empty chair, pushed back against the wall below the window, caught by its light
    const c = '#07060F', rim = '#FFDA99', x0 = W - 140, top = sy + 34, bot = H * .66;
    const back = `M${x0},${bot} L${x0 + 4},${top + 26} Q${x0 + 6},${top} ${x0 + 40},${top - 4} L${W + 30},${top - 10} L${W + 30},${top + 22} L${x0 + 40},${top + 28} L${x0 + 30},${bot} Z`;
    el('path', { d: back, fill: c }, g);
    el('path', { d: `M${x0 + 4},${top + 26} Q${x0 + 6},${top} ${x0 + 40},${top - 4} L${W + 30},${top - 10}`, fill: 'none', stroke: rim, 'stroke-width': 2.4, opacity: .42 }, g);
    el('path', { d: `M${x0 + 1},${bot - 40} L${x0 + 4},${top + 26}`, fill: 'none', stroke: rim, 'stroke-width': 1.6, opacity: .22 }, g);
    [top + 96, top + 176].forEach(y => { el('rect', { x: x0 + 26, y, width: 200, height: 20, rx: 5, fill: c }, g); el('rect', { x: x0 + 26, y, width: 200, height: 2, fill: rim, opacity: .25 }, g); });
    el('rect', { x: x0 - 30, y: bot - 140, width: 260, height: H, fill: lin(defs, [[0, '#0E0D1D', 0], [.5, '#0E0D1D', 1]]) }, g);
  }
  const items = [];
  if (p.includes('book')) { // a closed book on the sill, a worn ribbon bookmark hanging over the edge
    const bx = x + w * .07, bw = w * .48, th = 30;
    el('path', { d: `M${bx},${sy} l${bw},0 l-5,${-th} l${-bw + 10},0 Z`, fill: '#3A2D52' }, g);
    el('path', { d: `M${bx + 7},${sy - th + 2} l${bw - 16},0 l-2,-6 l${-bw + 20},0 Z`, fill: '#EEE5D0', opacity: .85 }, g);
    el('path', { d: `M${bx + bw * .62},${sy - th} c2,${th * .5} -1,${th + 14} 3,${th + 70} l-4,-8 l-5,9 c-2,-40 1,-56 -1,${-th - 60} Z`, fill: '#C99A4A', opacity: .95 }, g);
    el('path', { d: `M${bx + bw * .62 - 3},${sy + 72} l-3,12 M${bx + bw * .62 + 1},${sy + 73} l1,12 M${bx + bw * .62 + 4},${sy + 71} l4,11`, stroke: '#B88A3E', 'stroke-width': 1.4, opacity: .8 }, g);
    el('path', { d: `M${bx},${sy} l${bw},0`, stroke: '#FFDA99', 'stroke-width': 1.2, opacity: .35 }, g);
  }
  if (p.includes('coldcup') || p.includes('cup2')) {
    const cx = x + w * (p.includes('book') ? .6 : .64), cw = 56, ch = 58, top = sy - ch;
    el('path', { d: `M${cx},${top} h${cw} v${ch * .7} q0,${ch * .3} ${-cw * .22},${ch * .3} h${-cw * .56} q${-cw * .22},0 ${-cw * .22},${-ch * .3} Z`, fill: '#B9AE9E' }, g);
    el('path', { d: `M${cx + cw},${top + ch * .2} q26,2 21,24 q-5,16 -21,13`, fill: 'none', stroke: '#B9AE9E', 'stroke-width': 8 }, g);
    el('ellipse', { cx: cx + cw / 2, cy: top, rx: cw / 2, ry: 6, fill: '#3A2A22' }, g);
    if (p.includes('cup2')) o._cup = [cx + cw / 2, top];
  }
  if (p.includes('keys')) { // keys set out the night before
    const kx = x + w * .26, ky = sy - 8;
    el('circle', { cx: kx, cy: ky - 14, r: 16, fill: 'none', stroke: '#C9B48A', 'stroke-width': 3, opacity: .85 }, g);
    el('path', { d: `M${kx + 8},${ky - 4} l44,8 l0,7 l-8,0 l0,6 l-7,0 l0,-6 l-29,-6 Z`, fill: '#C9B48A', opacity: .85 }, g);
    el('path', { d: `M${kx - 10},${ky - 2} l-22,8 l2,5 l5,-2 l2,4 l4,-2 l-2,-4 l13,-5 Z`, fill: '#9C8A66', opacity: .85 }, g);
  }
  return g;
}

function weatherTick(L, t, T) {
  const w = t / T;
  (L.flakes || []).forEach(f => { const [X, Y, Wb, Hb] = f.box; const k = (f.ph + w * f.sp) % 1; f.el.setAttribute('cx', (f.x + Math.sin(2 * Math.PI * (k * 2 + f.ph)) * f.sw).toFixed(1)); f.el.setAttribute('cy', (Y - 10 + k * (Hb + 20)).toFixed(1)); });
  (L.drops || []).forEach(d => { const [X, Y, Wb, Hb] = d.box; const k = (d.ph + w * d.sp) % 1; d.el.setAttribute('x', d.x.toFixed(1)); d.el.setAttribute('y', (Y - d.len + k * (Hb + d.len)).toFixed(1)); });
  (L.windows || []).forEach((g, i) => g.setAttribute('opacity', (.85 + .15 * Math.sin(2 * Math.PI * w + i)).toFixed(3)));
}

function steamPath(cx, cy, t, T) { const w = 2 * Math.PI * t / T; let d = `M${cx},${cy - 4}`; for (let i = 1; i < 10; i++) d += ` L${(cx + Math.sin(w + i * .65) * 9 * i / 9).toFixed(1)},${(cy - 4 - i * 13).toFixed(1)}`; return d; }

// a pressed olive sprig: stem + lanceolate leaves with midribs
function sprig(svg, x, y, scale, rot, seed, color = '#B9A67A') {
  const R = rng(seed), g = el('g', { transform: `translate(${x} ${y}) rotate(${rot}) scale(${scale})` }, svg);
  el('path', { d: 'M0,0 C30,-60 70,-120 120,-210', fill: 'none', stroke: color, 'stroke-width': 3, 'stroke-linecap': 'round', opacity: .85 }, g);
  for (let i = 0; i < 10; i++) {
    const t = .1 + i * .09, px = 120 * t * t * .3 + 120 * t * .7, py = -210 * t, side = i % 2 ? 1 : -1, len = 48 - i * 2.4 + R() * 8, ang = side * (34 + R() * 16) - 60;
    const lg = el('g', { transform: `translate(${px.toFixed(1)} ${py.toFixed(1)}) rotate(${ang.toFixed(1)})` }, g);
    el('path', { d: `M0,0 C${len * .3},-9 ${len * .75},-8 ${len},0 C${len * .75},8 ${len * .3},9 0,0 Z`, fill: color, opacity: .72 + R() * .2 }, lg);
    el('path', { d: `M2,0 L${len - 4},0`, stroke: '#2A2240', 'stroke-width': .9, opacity: .4 }, lg);
  }
  return g;
}
