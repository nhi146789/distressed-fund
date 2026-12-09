/* Isometric office: demo of step 2 (docs/roadmap.md, "Isometric office").

   The whole floor of Howe & Partners, a distressed-debt fund, seen from one fixed
   elevated corner in the style of the reference Vinh chose: a soft low-poly room at
   three times the game's resolution, an orange hexagon carpet, dusty pink walls, lilac
   chairs, beige CRTs, yellow lamps, glass partitions, and long sun stripes through a
   wall of windows with violet shade wherever the sun does not reach.

   The rooms: the investment committee room, the analyst bank (dual screens), two
   portfolio manager offices (Ferrance in one), the research area with the shelves, the
   files and a shared table, the restricted group room, the lounge with sofas and coffee
   machines, and reception with the fund's name by the lifts. Unnamed staff fill the
   rooms as scenery; nobody new can be talked to, so the game is unchanged.

   The game's own logic does the work. Each station and each person from server.py
   (STATIONS, NPCS, BOSS, INTERN) is given a place in these rooms; `isoPlace` writes
   that place back as a front-view position every frame, and `nearest`/`nearestPerson`
   are replaced here by versions that measure in tiles. Walking, E, the dialogs, the
   terminal, chatter and the top bar are index.html's own.

   This is the office the game opens on. The front-view room in index.html remains as a
   fallback at `?classic`; every line there that serves this file mentions ISO.

   The light follows the live window's inputs: the hour where the player sits (`skyHour`,
   `?hour=`) and the credit cycle as a sky (`skyWeather`, `Macro.sky`, `?sky=`). Low warm
   stripes in the morning and evening, short ones at midday, none at night, duller as
   the market shuts. Like the window, it carries no price, name or answer. */
(function(){
'use strict';

const K = ISO_K;                 // canvas pixels per game pixel
const GX = 20, GY = 11;          // the floor in tiles; x runs down-right, y down-left
const TX = 14, TY = 7;           // half a tile across and down, in game pixels
const ZS = 0.66;                 // game pixels per unit of height
const ZU = 24;                   // units of height per tile, for shadows
const WALL = 110, GLASS = 52;    // full height: walls and pillars run out of the top of frame
/* The floor carries on past where you can walk: EX tiles more to the right, EY more
   towards you, with more of the firm out there. You never see the edge of the world. */
const EX = 12, EY = 12;
const OX = 177, OY = 45;         // where the back corner of the floor sits on screen
const P = (x, y, z = 0) => [OX + (x - y) * TX, OY + (x + y) * TY - z * ZS];

/* Front-view positions <-> tiles. The front view's walkable rectangle (X_MIN..X_MAX,
   FLOOR_TOP+6..FLOOR_BOT-18) is the whole floor, so its clamps are the room's edges. */
const FX0 = X_MIN, FXK = (X_MAX - X_MIN) / GX;
const FY0 = FLOOR_TOP + 6, FYK = ((FLOOR_BOT - 18) - (FLOOR_TOP + 6)) / GY;
window.ISO_TILE = [FXK, FYK];
const F = (gx, gy) => [FX0 + gx * FXK, FY0 + gy * FYK];
const G = (fx, fy) => [(fx - FX0) / FXK, (fy - FY0) / FYK];

function canvas(w, h, k = K){
  const c = document.createElement('canvas');
  c.width = Math.ceil(w * k); c.height = Math.ceil(h * k);
  c.getContext('2d').setTransform(k, 0, 0, k, 0, 0);
  return c;
}
/* The world: everything the camera can ever show, in game pixels. */
const WR = (() => {
  const xs = [P(0, GY + EY)[0], P(GX + EX, 0)[0]], ys = [P(0, 0, WALL)[1], P(GX + EX, GY + EY)[1]];
  return {x: Math.floor(xs[0]) - 8, y: Math.floor(ys[0]) - 8, w: Math.ceil(xs[1] - xs[0]) + 16, h: Math.ceil(ys[1] - ys[0]) + 16};
})();
function worldCanvas(k){
  const c = document.createElement('canvas');
  c.width = Math.ceil(WR.w * k); c.height = Math.ceil(WR.h * k);
  c.getContext('2d').setTransform(k, 0, 0, k, -WR.x * k, -WR.y * k);
  return c;
}
/* The camera. Close in and following you, so the office fills the screen; Z pulls
   back to the whole floor and in again. The floor layers are drawn once at a
   resolution good for the close view, so zooming in does not soften the carpet. */
const ZOOM = 2.1, KB = K > 3 ? 5 : 4;
const CAM = {x: 0, y: 0, z: ZOOM, tz: ZOOM, ready: false};
addEventListener('keydown', e => {
  if(typeof TE !== 'undefined' && TE.open) return;
  if(e.key === 'z' || e.key === 'Z') CAM.tz = CAM.tz > 1.01 ? 1 : ZOOM;
});
const onScreen = p => [(p[0] - CAM.x) * CAM.z, (p[1] - CAM.y) * CAM.z];
function follow(target){
  const first = !CAM.ready;
  CAM.z = first ? CAM.tz : CAM.z + (CAM.tz - CAM.z) * 0.12;
  const vw = W / CAM.z, vh = H / CAM.z, bar = 28 / CAM.z;     // the top bar covers 28px
  let tx, ty;
  if(CAM.tz <= 1.01){
    // the overview: the whole office, as it was framed before
    tx = Math.max(0, Math.min(W - vw, target[0] - vw / 2));
    ty = Math.max(-bar, Math.min(H - vh, target[1] - vh / 2 - 6));
  } else {
    // close in: anywhere on the floor, which runs on past the frame, but never so high
    // that the view looks over the top of the walls
    tx = Math.max(WR.x, Math.min(WR.x + WR.w - vw, target[0] - vw / 2));
    const wallTop = sx => OY + Math.abs(sx - OX) / TX * TY - WALL * ZS;
    const floorTop = Math.max(wallTop(tx), wallTop(tx + vw)) - bar;
    ty = Math.max(floorTop, Math.min(WR.y + WR.h - vh, target[1] - vh / 2 - 6));
  }
  if(first){ CAM.x = tx; CAM.y = ty; CAM.ready = true; return; }
  CAM.x += (tx - CAM.x) * 0.1; CAM.y += (ty - CAM.y) * 0.1;
}

/* ------------------------------------------------------------ primitives */
function poly(g, pts, col){
  if(pts.length < 3) return;
  g.beginPath(); g.moveTo(pts[0][0], pts[0][1]);
  for(let i = 1; i < pts.length; i++) g.lineTo(pts[i][0], pts[i][1]);
  g.closePath();
  g.fillStyle = col; g.fill();
  g.strokeStyle = col; g.lineWidth = 0.3; g.stroke();      // no seams between faces
}
function line(g, a, b, col, w = 0.45){
  g.beginPath(); g.moveTo(a[0], a[1]); g.lineTo(b[0], b[1]);
  g.strokeStyle = col; g.lineWidth = w; g.stroke();
}
function hull(pts){
  const s = pts.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]);
  const cr = (o, a, b) => (a[0]-o[0])*(b[1]-o[1]) - (a[1]-o[1])*(b[0]-o[0]);
  const lo = [], up = [];
  for(const p of s){ while(lo.length >= 2 && cr(lo[lo.length-2], lo[lo.length-1], p) <= 0) lo.pop(); lo.push(p); }
  for(const p of s.reverse()){ while(up.length >= 2 && cr(up[up.length-2], up[up.length-1], p) <= 0) up.pop(); up.push(p); }
  return lo.slice(0, -1).concat(up.slice(0, -1));
}
function clipFloor(pts){
  const cut = (a, b, k, v) => { const t = (v - a[k]) / (b[k] - a[k]);
                                return [a[0] + t*(b[0]-a[0]), a[1] + t*(b[1]-a[1])]; };
  const edges = [[p => p[0] >= 0, (a, b) => cut(a, b, 0, 0)], [p => p[0] <= GX + EX, (a, b) => cut(a, b, 0, GX + EX)],
                 [p => p[1] >= 0, (a, b) => cut(a, b, 1, 0)], [p => p[1] <= GY + EY, (a, b) => cut(a, b, 1, GY + EY)]];
  let out = pts;
  for(const [inside, at] of edges){
    const inp = out; out = [];
    for(let i = 0; i < inp.length; i++){
      const a = inp[i], b = inp[(i + 1) % inp.length];
      if(inside(b)){ if(!inside(a)) out.push(at(a, b)); out.push(b); }
      else if(inside(a)) out.push(at(a, b));
    }
    if(!out.length) break;
  }
  return out;
}
/* Faces turned from the light go towards a dusky violet, not towards black. */
const SHADE = '#4b3566';
const face = (col, k) => mix(col, SHADE, k);
function box(g, x, y, w, d, z0, h, col){
  const z1 = z0 + h;
  poly(g, [P(x, y+d, z0), P(x+w, y+d, z0), P(x+w, y+d, z1), P(x, y+d, z1)], face(col, 0.3));
  poly(g, [P(x+w, y, z0), P(x+w, y+d, z0), P(x+w, y+d, z1), P(x+w, y, z1)], face(col, 0.14));
  poly(g, [P(x, y, z1), P(x+w, y, z1), P(x+w, y+d, z1), P(x, y+d, z1)], col);
}
/* A quad on a plane of constant y (faces the viewer's left) or constant x (right). */
const onY = (g, y, x0, x1, z0, z1, col) => poly(g, [P(x0, y, z0), P(x1, y, z0), P(x1, y, z1), P(x0, y, z1)], col);
const onX = (g, x, y0, y1, z0, z1, col) => poly(g, [P(x, y0, z0), P(x, y1, z0), P(x, y1, z1), P(x, y0, z1)], col);
/* Text painted on a plane of constant y, running along x. */
function textOnY(g, str, x, y, z, size, col, bold){
  const [sx, sy] = P(x, y, z);
  g.save(); g.translate(sx, sy); g.transform(1, TY / TX, 0, 1, 0, 0);
  g.font = (bold ? 'bold ' : '') + size + 'px "Press Start 2P", ui-monospace, monospace';
  g.textBaseline = 'bottom'; g.fillStyle = col; g.fillText(str, 0, 0);
  g.restore();
}

/* --------------------------------------------------------------- the rooms
   Every rectangle is [x0, y0, x1, y1] in tiles. */
const ROOM = {
  ic:     [0, 0, 5, 5],          // investment committee
  pmA:    [13.2, 0, 16.6, 4.4],  // Ferrance
  pmB:    [16.6, 0, 20, 4.4],
  group:  [10.4, 7.4, 13.6, 11], // restricted: the ad hoc group's room
  lounge: [0, 5, 5.2, 11],
  recep:  [13.6, 4.4, 20, 11],
};
const inR = (r, x, y) => x >= r[0] && x <= r[2] && y >= r[1] && y <= r[3];
/* Glass partitions: [axis, at, from, to, gaps]. 'x' is a wall at constant x. */
const WALLS = [
  ['x', 5, 0, 5, []],                  ['y', 5, 0, 5, [[3.2, 4.8]]],
  ['x', 13.2, 0, 4.4, []],             ['y', 4.4, 13.2, 16.6, [[14.3, 15.7]]],
  ['x', 16.6, 0, 4.4, []],             ['y', 4.4, 16.6, 20, [[17.5, 18.9]]],
  ['x', 10.4, 7.4, 11, []],            ['y', 7.4, 10.4, 13.6, [[11.25, 12.65]]],
  ['x', 13.6, 7.4, 11, []],           ['y', 11, 10.4, 13.6, []],
  ['x', 20, 0, 4.4, []],
];
const PILLARS = [[5, 5], [13.2, 4.4], [10.4, 7.4], [13.6, 7.4], [23.5, 4.0], [27.5, 9.5], [24.0, 14.5]];
const CORE = [16.2, 6.0, 20, 8.2];     // the lifts

/* Where each game station sits, and where you stand to use it. */
const SPOT = {
  board:     [12.25, 1.3],   // the screen on the back wall by the bank
  phones:    [12.3, 3.95],   // the dealers' phone desk
  desk:      [6.68, 4.5],    // your seat in the bank
  research:  [6.8, 7.0],     // the shelves
  legal:     [9.15, 7.0],    // the files
  boardroom: [4.0, 5.55],    // the committee room's door
  group:     [11.95, 6.9],   // the group room's door
  exit:      [19.1, 8.75],   // the lifts
};
/* Where each named person sits, and which way they face ('n' = their back to you). */
const SEAT = {
  marcus: [6.68, 1.95, 'n'], hana: [8.58, 1.95, 'n'],
  tom:    [8.58, 4.45, 'n'], ade:  [10.48, 4.45, 'n'],
  ferrance: [15.0, 0.75, 's'], kamensky: [18.4, 0.75, 's'],
  intern: [5.42, 3.3, 's'],
};
const BANK = {xs: [5.8, 7.7, 9.6], w: 1.75, rows: [[0.4, 1.1], [2.9, 1.1]]};

/* Scenery staff: [x, y, facing, pose, shirt, hair, skin]. */
const STAFF = [
  [10.48, 1.95, 'n', 'sit', '#7fa7d9', '#2a1d16', '#c99470'],    // the third analyst
  [2.0, 1.05, 's', 'sit', '#9a7fc0', '#3a2a20', '#e2b896'],      // committee
  [3.4, 1.05, 's', 'sit', '#5fa88a', '#1d1510', '#8a5a3a'],
  [2.7, 3.45, 'n', 'sit', '#e58a7a', '#b8b0a8', '#e8c4a4'],
  [2.6, 6.95, 's', 'sit', '#e0b45a', '#24180f', '#a8744a'],      // lounge
  [1.25, 6.9, 'e', 'stand', '#8a8fa0', '#5a3a24', '#e6c3a0'],
  [7.0, 8.05, 's', 'sit', '#d97a8c', '#2b1d14', '#d8a579'],      // research table
  [8.6, 10.0, 'n', 'sit', '#6f9bd6', '#4a3a28', '#7a4e30'],
  [17.4, 8.6, 's', 'sit', '#c46a7a', '#1a1210', '#e0b78f'],      // reception
  [18.4, 0.75, 's', 'sit', '#4a5a8a', '#9aa0ad', '#d9b08c'],     // the other PM
];

/* --------------------------------------------------------------- the floor
   Hexagon outlines, orange on orange, worked out pixel by pixel once and kept;
   lavender in the private rooms, peach in the lounge, pale stone at reception. */
function zoneOf(x, y){
  if(inR(ROOM.recep, x, y)) return 'stone';
  if(inR(ROOM.ic, x, y) || inR(ROOM.pmA, x, y) || inR(ROOM.pmB, x, y) || inR(ROOM.group, x, y)) return 'lav';
  if(inR(ROOM.lounge, x, y)) return 'peach';
  return 'warm';
}
const PAL = {
  warm:  {base: '#e47038', line: '#f4965c', deep: '#d86430'},
  peach: {base: '#ee9670', line: '#f8b692', deep: '#e68a64'},
  lav:   {base: '#9676aa', line: '#b092c2', deep: '#8a6a9e'},
};
/* The carpet, drawn as shapes: every hexagon is four nested hexagons, an outline, a
   ring and a darker heart, so it stays sharp at any zoom. Each zone is clipped to its
   own rooms. */
function hexes(g, pal, x0, y0, x1, y1){
  const R = 0.3, S3 = Math.sqrt(3);
  const hex = (cx, cy, r, col) => {
    const pts = [];
    for(let i = 0; i < 6; i++){ const a = i * Math.PI / 3; pts.push(P(cx + Math.cos(a) * r, cy + Math.sin(a) * r)); }
    poly(g, pts, col);
  };
  const q0 = Math.floor(x0 / (1.5 * R)) - 1, q1 = Math.ceil(x1 / (1.5 * R)) + 1;
  for(let q = q0; q <= q1; q++){
    const cx = 1.5 * R * q, off = (q & 1) ? S3 / 2 * R : 0;
    for(let cy = Math.floor(y0 / (S3 * R)) * S3 * R - S3 * R + off; cy <= y1 + S3 * R; cy += S3 * R){
      hex(cx, cy, R * 0.93, pal.line);
      hex(cx, cy, R * 0.84, pal.base);
      hex(cx, cy, R * 0.56, pal.line);
      hex(cx, cy, R * 0.43, pal.deep);
    }
  }
}
function drawCarpet(g){
  poly(g, floorPoly(), PAL.warm.line);
  hexes(g, PAL.warm, 0, 0, GX + EX, GY + EY);
  const zone = (r, fn) => { g.save(); g.beginPath();
    const pts = [P(r[0], r[1]), P(r[2], r[1]), P(r[2], r[3]), P(r[0], r[3])];
    g.moveTo(...pts[0]); for(const p of pts.slice(1)) g.lineTo(...p); g.closePath(); g.clip(); fn(); g.restore(); };
  for(const r of [ROOM.ic, ROOM.pmA, ROOM.pmB, ROOM.group]) zone(r, () => { poly(g, floorPoly(), PAL.lav.line); hexes(g, PAL.lav, r[0], r[1], r[2], r[3]); });
  zone(ROOM.lounge, () => { poly(g, floorPoly(), PAL.peach.line); hexes(g, PAL.peach, ROOM.lounge[0], ROOM.lounge[1], ROOM.lounge[2], ROOM.lounge[3]); });
  const rc = ROOM.recep;
  zone(rc, () => {
    for(let x = Math.floor(rc[0]); x < rc[2]; x++) for(let y = Math.floor(rc[1]); y < rc[3]; y++){
      poly(g, [P(x, y), P(x + 1, y), P(x + 1, y + 1), P(x, y + 1)], '#e2ccd0');
      poly(g, [P(x + 0.035, y + 0.035), P(x + 1, y + 0.035), P(x + 1, y + 1), P(x + 0.035, y + 1)], (x + y) % 2 ? '#f6e8e8' : '#f1e1e3');
    }
  });
}
const floorPoly = () => [P(0, 0), P(GX + EX, 0), P(GX + EX, GY + EY), P(0, GY + EY)];

/* ---------------------------------------------------------------- the sun
   The left wall is a run of tall glass bays between broad piers, the whole length of
   the building. The sun comes through every bay, so most of the floor is sunlit, and
   each pier throws a long stripe of shade across the room, as in the reference. */
const SILL = 3, TRANSOM = 66, HEAD = 100;
function panes(){
  const out = [], bay = 2.2, glass = 1.6;
  for(let y = 0.35; y + glass <= GY + EY; y += bay)
    for(const [z0, z1] of [[SILL, TRANSOM - 1.5], [TRANSOM + 1.5, HEAD]]) out.push({y0: y, y1: y + glass, z0, z1});
  return out;
}
function sun(h, weather){
  if(h < 6 || h > 19) return null;
  const s = (h - 6) / 13, arc = Math.sin(Math.PI * s);
  const elev = (7 + 40 * arc) * Math.PI / 180;
  const lat = Math.cos(Math.PI * s) * 0.55, n = Math.hypot(1, lat);
  const grey = GREY[weather] || 0;
  const strength = Math.min(1, arc * 4) * Math.max(0, 1 - grey * 1.15);
  if(strength <= 0.02) return null;
  return {dir: [1 / n, lat / n], run: 1 / Math.tan(elev), strength, arc,
          col: mix('#ffb070', '#fff0d8', Math.min(1, arc * 1.2))};
}
const land = (sn, x, y, z, zu = ZU) => [x + sn.dir[0] * (z / zu) * sn.run, y + sn.dir[1] * (z / zu) * sn.run];

/* --------------------------------------------------------------- furniture
   Each piece is {key, boxes, draw}: `key` sorts back to front (x + y of its middle),
   and `boxes` ([x, y, w, d, z0, h]) cast its shadow and are solid to walk into. */
const DESK_TOPS = ['#f3efe6', '#ef8a4a', '#f2cf5b'];
const CHAIR = '#6f63ad', CORAL = '#ef8a6a';
const item = (key, boxes, draw, extra) => Object.assign({key, boxes, draw}, extra || {});

function crt(g, x, y, z, faceY, glow){
  // a beige CRT, 0.62 wide; the screen is on the +y face when faceY, else on -y (unseen)
  box(g, x + 0.14, y + 0.12, 0.34, 0.3, z, 1, '#d8cfb6');
  box(g, x, y, 0.62, 0.5, z + 1, 8, '#ece4cc');
  box(g, x + 0.08, y + 0.06, 0.46, 0.36, z + 9, 0.9, '#e2d9be');
  if(faceY){
    const fy = y + 0.505;
    onY(g, fy, x + 0.07, x + 0.55, z + 2.6, z + 8.2, '#28343f');
    crtLife(g, x, fy, z, glow);
  }
}
/* What a colleague's screen is doing, for the look only: scrolling text with a cursor, a
   line wandering across a chart, bars rising and falling, or a grid of figures flicking.
   Each screen has its own pace and changes picture every several seconds with a flash.
   Nothing on it is data. The glow colour is the floor's mood, as before. */
function crtLife(g, x, fy, z, glow){
  const seed = Math.abs(Math.sin(x * 12.99 + fy * 78.23) * 43758.5) % 1;
  // (u, v) on the glass, 0..1 left to right and bottom to top
  const S_ = (u, v) => P(x + 0.1 + u * 0.42, fy, z + 3 + v * 4.8);
  const period = 6 + seed * 8, ph = t / period + seed * 5, mode = Math.floor(ph + seed * 4) % 4;
  const since = (ph % 1) * period;
  if(since < 0.12){ onY(g, fy, x + 0.07, x + 0.55, z + 2.6, z + 8.2, '#8fa6c8'); return; }   // the screen changing
  const amber = '#e5b04f', pale = '#c9d3e4';
  if(mode === 0){                                     // text, scrolling up
    const row = Math.floor(t * (0.8 + seed) + seed * 9);
    for(let k = 0; k < 4; k++){
      const n = row + k, len = 0.25 + (Math.abs(Math.sin(n * 7.1 + seed * 3)) * 0.7);
      line(g, S_(0, 0.92 - k * 0.24), S_(len, 0.92 - k * 0.24), k === 0 ? glow : amber, 0.5);
    }
    if(Math.floor(t * 2.5 + seed * 3) % 2) line(g, S_(0, 0.1), S_(0.1, 0.1), pale, 0.7);
  } else if(mode === 1){                              // a line wandering across a chart
    line(g, S_(0, 0.08), S_(1, 0.08), '#4a5868', 0.3);
    g.beginPath();
    for(let i = 0; i <= 10; i++){
      const u = i / 10, v = 0.5 + 0.28 * Math.sin(u * 5 + t * 1.3 + seed * 9) + 0.1 * Math.sin(u * 13 - t * 2.1);
      const [px_, py_] = S_(u, Math.max(0.1, Math.min(0.95, v)));
      i ? g.lineTo(px_, py_) : g.moveTo(px_, py_);
    }
    g.strokeStyle = glow; g.lineWidth = 0.45; g.stroke();
  } else if(mode === 2){                              // bars
    for(let i = 0; i < 6; i++){
      const u = 0.06 + i * 0.17, hgt = 0.2 + 0.65 * (0.5 + 0.5 * Math.sin(t * (1 + i * 0.3) + seed * 7 + i));
      line(g, S_(u, 0.06), S_(u, hgt), i % 3 ? amber : glow, 0.9);
    }
  } else {                                            // a grid of figures flicking
    for(let r = 0; r < 4; r++) for(let c = 0; c < 3; c++){
      const on = Math.sin(t * 3 + r * 5.3 + c * 2.7 + seed * 11) > -0.3;
      if(on) line(g, S_(c * 0.36, 0.88 - r * 0.25), S_(c * 0.36 + 0.24, 0.88 - r * 0.25), c === 0 ? pale : amber, 0.5);
    }
  }
}
const monGlow = () => mood() === 'panic' ? C.red : mood() === 'tense' ? C.amber : '#7a9ee0';
/* A desk of the bank: two screens, keyboard, papers, a drawer pedestal. `seat` is the
   side the occupant faces: 'n' (their back to you, so their screens face you, beyond
   them) or 's' (facing you, so you see the backs of their screens). A screen always
   faces the person using it, and the keyboard is on their side of the desk. */
function desk(x, y, w, d, top, seat, extras){
  const screensFace = seat === 'n';
  return item(x + w / 2 + y + d / 2, [[x, y, w, d, 0, 15]], g => {
    box(g, x + 0.06, y + 0.08, 0.14, 0.14, 0, 13.5, '#8a8796');
    box(g, x + 0.06, y + d - 0.22, 0.14, 0.14, 0, 13.5, '#8a8796');
    box(g, x + w - 0.68, y + 0.06, 0.62, d - 0.12, 0, 13.5, '#e9e6e0');
    for(const z of [3, 7, 11]) line(g, P(x + w - 0.62, y + d - 0.05, z), P(x + w - 0.12, y + d - 0.05, z), '#bdb6c4', 0.4);
    box(g, x, y, w, d, 13.5, 1.5, top);
    const my = screensFace ? y + 0.12 : y + d - 0.62;
    crt(g, x + 0.14, my, 15, screensFace, monGlow());
    crt(g, x + 0.86, my, 15, screensFace, monGlow());
    const ky = screensFace ? y + d - 0.36 : y + 0.1;
    box(g, x + 0.3, ky, 0.85, 0.24, 15, 0.6, '#efe7d2');
    box(g, x + w - 0.42, y + d / 2 - 0.25, 0.32, 0.42, 15, 0.35, '#fbf7ee');     // papers
    box(g, x + w - 0.3, ky + 0.02, 0.12, 0.12, 15, 2, '#fbf7ee');                   // a mug
    if(extras) extras(g);
  });
}
function chair(cx, cy, facing, col){
  col = col || CHAIR;
  const x = cx - 0.33, y = cy - 0.3;
  const back = facing === 'n' ? [x, y + 0.5, 0.66, 0.14] : facing === 's' ? [x, y, 0.66, 0.14]
             : facing === 'e' ? [x, y, 0.14, 0.6] : [x + 0.52, y, 0.14, 0.6];
  const seat = item(cx + cy - 0.06, [[x, y, 0.66, 0.6, 0, 9]], g => {
    box(g, x + 0.05, y + 0.27, 0.56, 0.08, 0, 0.8, '#3e3a4a');
    box(g, x + 0.29, y + 0.04, 0.08, 0.52, 0, 0.8, '#3e3a4a');
    box(g, x + 0.29, y + 0.26, 0.08, 0.08, 0.8, 6, '#3e3a4a');
    box(g, x, y, 0.66, 0.6, 6.8, 1.8, col);
  });
  const backKey = facing === 'n' || facing === 'w' ? cx + cy + 0.12 : cx + cy - 0.14;
  const bk = item(backKey, [], g => box(g, back[0], back[1], back[2], back[3], 8.6, 7, mix(col, '#ffffff', 0.08)));
  return [seat, bk];
}
function plant(x, y, h){
  return item(x + y, [[x - 0.28, y - 0.28, 0.56, 0.56, 0, h]], g => {
    box(g, x - 0.26, y - 0.26, 0.52, 0.52, 0, 5.5, '#f6f2ea');
    const leaves = ['#4f8a5c', '#6fae72', '#3f7450', '#86c07f'];
    for(let k = 0; k < 9; k++){
      const a = k * 2.399, dx = Math.cos(a) * 0.18, dy = Math.sin(a) * 0.18;
      const base = P(x + dx * 0.5, y + dy * 0.5, 5.5), tip = P(x + dx * 1.7, y + dy * 1.7, 5.5 + h * (0.65 + (k % 3) * 0.17));
      poly(g, [[base[0] - 1, base[1]], [base[0] + 1, base[1]], tip], leaves[k % 4]);
    }
  });
}
/* A lampshade, faceted like the reference's: a short truncated cone. */
function cone(g, x, y, z, r0, r1, h){
  const n = 6, p0 = [], p1 = [];
  for(let i = 0; i < n; i++){
    const a = i / n * Math.PI * 2 + 0.3;
    p0.push([x + Math.cos(a) * r0, y + Math.sin(a) * r0]); p1.push([x + Math.cos(a) * r1, y + Math.sin(a) * r1]);
  }
  for(let i = 0; i < n; i++){
    const j = (i + 1) % n, m = (i + 0.5) / n * Math.PI * 2 + 0.3, nx = Math.cos(m), ny = Math.sin(m);
    if(nx + ny < -0.2) continue;
    poly(g, [P(...p0[i], z), P(...p0[j], z), P(...p1[j], z + h), P(...p1[i], z + h)],
         face('#f4cc4a', Math.max(0, 0.22 - nx * 0.22)));
  }
}
function floorLamp(x, y){
  return item(x + y, [[x - 0.08, y - 0.08, 0.16, 0.16, 0, 30]], g => {
    box(g, x - 0.22, y - 0.22, 0.44, 0.44, 0, 0.8, '#4f4e5c');
    box(g, x - 0.04, y - 0.04, 0.08, 0.08, 0.8, 24, '#4f4e5c');
    cone(g, x, y, 24, 0.4, 0.16, 6.5);
  }, {lamp: [x, y, 42]});
}
function sofa(x, y, w, facing){
  const c = '#5e6f78';
  return item(x + w / 2 + y + 0.45, [[x, y, w, 0.9, 0, 11]], g => {
    const by = facing === 's' ? y : y + 0.62;
    box(g, x, by, w, 0.28, 0, 11, c);
    box(g, x, y + (facing === 's' ? 0.28 : 0), w, 0.62, 0, 5, mix(c, '#ffffff', 0.07));
    box(g, x, y, 0.26, 0.9, 0, 8, c); box(g, x + w - 0.26, y, 0.26, 0.9, 0, 8, c);
    const cy = facing === 's' ? y + 0.27 : y + 0.52;
    for(let k = 0.45; k < w - 0.5; k += 0.85) box(g, x + k, cy, 0.42, 0.13, 5, 4, '#8a5cc0');
  });
}
function armchair(x, y, facing){
  const c = '#e8a0a8';
  return item(x + y + 0.8, [[x, y, 0.8, 0.8, 0, 10]], g => {
    box(g, x, y, 0.8, 0.8, 0, 4.5, c);
    if(facing === 's') box(g, x, y, 0.8, 0.22, 4.5, 6, mix(c, '#ffffff', 0.05));
    else box(g, x, y, 0.22, 0.8, 4.5, 6, mix(c, '#ffffff', 0.05));
    box(g, x, y, 0.8, 0.12, 4.5, 2.5, c);
  });
}
function lowTable(x, y, w, d, col){
  return item(x + w / 2 + y + d / 2, [[x, y, w, d, 0, 6]], g => {
    box(g, x + 0.08, y + 0.08, 0.1, 0.1, 0, 5, '#5b5f6b'); box(g, x + w - 0.18, y + d - 0.18, 0.1, 0.1, 0, 5, '#5b5f6b');
    box(g, x + w - 0.18, y + 0.08, 0.1, 0.1, 0, 5, '#5b5f6b'); box(g, x + 0.08, y + d - 0.18, 0.1, 0.1, 0, 5, '#5b5f6b');
    box(g, x, y, w, d, 5, 1.2, col);
    box(g, x + w * 0.3, y + d * 0.3, 0.14, 0.14, 6.2, 1.6, '#fbf7ee');
  });
}
function table(x, y, w, d, col, things){
  return item(x + w / 2 + y + d / 2, [[x, y, w, d, 0, 15]], g => {
    box(g, x + w / 2 - 0.12, y + d / 2 - 0.12, 0.24, 0.24, 0, 13.5, '#8a8796');
    box(g, x + w / 2 - 0.5, y + d / 2 - 0.08, 1.0, 0.16, 0, 0.8, '#8a8796');
    box(g, x, y, w, d, 13.5, 1.5, col);
    if(things) things(g);
  });
}
function pillar(x, y){
  return item(x + y + 0.5, [[x - 0.25, y - 0.25, 0.5, 0.5, 0, WALL]], g => {
    box(g, x - 0.25, y - 0.25, 0.5, 0.5, 0, WALL, '#f4e8ec');
    box(g, x - 0.29, y - 0.29, 0.58, 0.58, 0, 2, '#e3d2d8');
  });
}

/* A glass wall, cut into pieces a tile long so each sorts with what stands near it. */
function glassPieces(w){
  const [axis, at, from, to, gaps] = w, out = [];
  const solid = [];
  let a = from;
  for(const [g0, g1] of gaps.concat([[to, to]])){ if(g0 > a) solid.push([a, g0]); a = g1; }
  for(const [s0, s1] of solid){
    const n = Math.max(1, Math.round(s1 - s0));
    for(let i = 0; i < n; i++){
      const p0 = s0 + (s1 - s0) * i / n, p1 = s0 + (s1 - s0) * (i + 1) / n;
      const mid = (p0 + p1) / 2;
      const key = axis === 'x' ? at + mid : mid + at;
      out.push(item(key + 0.02, [], g => {
        const Q = axis === 'x' ? (u, z) => P(at, u, z) : (u, z) => P(u, at, z);
        g.save(); g.globalAlpha = 0.18; poly(g, [Q(p0, 0), Q(p1, 0), Q(p1, GLASS), Q(p0, GLASS)], '#dff0f8'); g.restore();
        const fr = '#fbf4f6';
        line(g, Q(p0, 0), Q(p0, GLASS), fr, 0.9); line(g, Q(p1, 0), Q(p1, GLASS), fr, 0.9);
        line(g, Q(p0, GLASS), Q(p1, GLASS), fr, 1.2); line(g, Q(p0, 0.6), Q(p1, 0.6), fr, 1.2);
        g.save(); g.globalAlpha = 0.3; line(g, Q(p0 + 0.2, GLASS - 10), Q(p0 + 0.5, GLASS - 3), '#ffffff', 0.6); g.restore();
      }, {solid: axis === 'x' ? [at - 0.06, p0, at + 0.06, p1] : [p0, at - 0.06, p1, at + 0.06]}));
    }
  }
  return out;
}

/* ------------------------------------------------------------------ people
   Low-poly, like the furniture: legs, a body in their shirt colour, a head, hair, and
   a face when they are turned towards you. */
function body(g, x, y, z, n, facing, pose){
  const shirt = n.shirt || '#5a7fd0', skin = n.skin || '#d8a579', hair = n.hair || '#2d2118';
  const side = facing === 'e' || facing === 'w';
  const bw = side ? 0.3 : 0.42, bd = side ? 0.42 : 0.3;
  // Arms at the sides: swinging against the legs when walking, forward onto the desk
  // when seated. The arm nearer the viewer is drawn after the torso, the other before.
  const fd = {s: [0, 1], n: [0, -1], e: [1, 0], w: [-1, 0]}[facing] || [0, 1];
  const ac = side ? [0, 1] : [1, 0], sleeve = mix(shirt, SHADE, 0.14);
  const arm = k => {
    const ox = x + ac[0] * k * (bw / 2 + 0.055), oy = y + ac[1] * k * (bd / 2 + 0.055);
    if(pose && pose.sit){
      const ex = ox + fd[0] * 0.3, ey = oy + fd[1] * 0.3;                       // upper arm down, forearm forward
      box(g, ox - 0.05, oy - 0.05, 0.1, 0.1, z + 4.4, 3.6, sleeve);
      box(g, Math.min(ox, ex) - 0.05, Math.min(oy, ey) - 0.05, Math.abs(ex - ox) + 0.1, Math.abs(ey - oy) + 0.1, z + 4, 1.2, sleeve);
      box(g, ex - 0.045, ey - 0.045, 0.09, 0.09, z + 4, 1.1, skin);
    } else {
      const sw = (pose && pose.swing || 0) * k, ax = ox + fd[0] * sw, ay = oy + fd[1] * sw;
      box(g, ax - 0.05, ay - 0.06, 0.1, 0.12, z + 1.6, 6.2, sleeve);
      box(g, ax - 0.045, ay - 0.05, 0.09, 0.1, z + 0.4, 1.3, skin);             // the hand
    }
  };
  const near = (ac[0] + ac[1]) > 0 ? 1 : -1;
  arm(-near);
  box(g, x - bw / 2, y - bd / 2, bw, bd, z, 8, shirt);                         // the torso, three shades
  box(g, x - bw / 2 - 0.005, y - bd / 2 - 0.005, bw + 0.01, bd + 0.01, z, 0.7, mix(n.trousers || '#3f4256', '#000000', 0.25));   // a belt
  box(g, x - bw / 2 - 0.02, y - bd / 2 - 0.02, bw + 0.04, bd + 0.04, z + 7.2, 0.8, mix(shirt, '#ffffff', 0.12));   // shoulders, catching the light
  if(facing === 's'){                                                           // the front: a collar, and a tie if they wear one
    const fy = y + bd / 2 + 0.004;
    if(n.tie){
      poly(g, [P(x - 0.09, fy, z + 8), P(x + 0.09, fy, z + 8), P(x, fy, z + 4.6)], '#e9eef5');
      poly(g, [P(x - 0.025, fy, z + 7.6), P(x + 0.025, fy, z + 7.6), P(x + 0.035, fy, z + 2.6), P(x, fy, z + 2), P(x - 0.035, fy, z + 2.6)], n.tie);
    } else poly(g, [P(x - 0.08, fy, z + 8), P(x + 0.08, fy, z + 8), P(x, fy, z + 6.4)], mix(shirt, '#ffffff', 0.35));
  }
  arm(near);
  box(g, x - 0.06, y - 0.06, 0.12, 0.12, z + 7.8, 1.4, mix(skin, SHADE, 0.2));  // the neck
  head(g, x, y, z + 11.2, n, facing, skin, hair);
}
/* A rounded head, lit from the window side and shaded on the other, with the hair as
   the portrait has it (short, long, bun, crop, bald) and a face when it is turned to you. */
function head(g, x, y, z, n, facing, skin, hair){
  const [hx, hy] = P(x, y, z), r = 3.0, ry = r * 1.1;
  const shape = () => { g.beginPath(); g.ellipse(hx, hy, r, ry, 0, 0, Math.PI * 2); };
  const st = n.style || (n.bald ? 'bald' : 'short');
  if(st === 'long' && facing !== 'n'){                                          // long hair, behind the head
    g.fillStyle = hair; g.beginPath(); g.ellipse(hx, hy + 1.4, r + 0.6, ry + 1.6, 0, 0, Math.PI * 2); g.fill(); }
  if(st !== 'bald' && st !== 'crop'){                                           // volume: the hair stands a little proud of the skull
    g.fillStyle = mix(hair, SHADE, 0.15); g.beginPath(); g.ellipse(hx + 0.1, hy - 0.7, r + 0.35, ry + 0.1, 0, Math.PI, Math.PI * 2); g.fill(); }
  if(facing === 's'){                                                           // ears
    g.fillStyle = mix(skin, SHADE, 0.15);
    g.beginPath(); g.ellipse(hx - r + 0.1, hy + 0.5, 0.55, 0.8, 0, 0, Math.PI * 2); g.fill();
    g.beginPath(); g.ellipse(hx + r - 0.1, hy + 0.5, 0.55, 0.8, 0, 0, Math.PI * 2); g.fill();
  }
  const sk = g.createRadialGradient(hx - 1.2, hy - 1.3, 0.3, hx, hy, r * 1.3);
  sk.addColorStop(0, mix(skin, '#ffffff', 0.2)); sk.addColorStop(0.55, skin); sk.addColorStop(1, mix(skin, SHADE, 0.35));
  g.fillStyle = sk; shape(); g.fill();
  g.save(); shape(); g.clip();
  const hs = mix(hair, SHADE, 0.3);
  if(st === 'bald'){                                                            // hair low at the sides and back only
    g.fillStyle = hair;
    if(facing !== 'e') g.fillRect(hx - r, hy - 0.2, 1.1, 2.2);
    if(facing !== 'w') g.fillRect(hx + r - 1.1, hy - 0.2, 1.1, 2.2);
    if(facing === 'n') g.fillRect(hx - r, hy + 0.4, 2 * r, 1.8);
  } else {
    const low = facing === 'n' ? hy + ry * 0.55 : st === 'crop' ? hy - ry * 0.45 : hy - ry * 0.2;
    const hg = g.createLinearGradient(hx - r, 0, hx + r, 0);
    hg.addColorStop(0, mix(hair, '#ffffff', 0.12)); hg.addColorStop(1, hs);
    g.fillStyle = hg; g.fillRect(hx - r - 1, hy - ry - 1, 2 * r + 2, low - (hy - ry - 1));
    if(facing === 's' && st !== 'crop'){                                        // a parting: the fringe dips at one side
      g.beginPath(); g.ellipse(hx - 1.2, low, 1.8, 0.9, 0, 0, Math.PI); g.fill(); }
    if(facing === 'e') g.fillRect(hx - r, hy - ry, 1.6, ry * 1.4);              // hair at the back of the head
    if(facing === 'w') g.fillRect(hx + r - 1.6, hy - ry, 1.6, ry * 1.4);
  }
  if(n.beard && facing !== 'n'){ g.fillStyle = n.beard; g.fillRect(hx - r, hy + ry * 0.35, 2 * r, ry); }
  g.restore();
  if(st === 'bun'){ g.fillStyle = hair; g.beginPath(); g.ellipse(hx + 0.4, hy - ry - 0.6, 1.3, 1.1, 0, 0, Math.PI * 2); g.fill(); }
  g.strokeStyle = mix(skin, SHADE, 0.55); g.lineWidth = 0.25; shape(); g.stroke();   // a fine edge, as the furniture has
  const eye = '#2a2030';
  if(facing === 's'){
    g.fillStyle = eye; g.fillRect(hx - 1.3, hy + 0.1, 0.6, 0.75); g.fillRect(hx + 0.7, hy + 0.1, 0.6, 0.75);
    g.fillStyle = mix(hair, '#000000', 0.1); g.fillRect(hx - 1.45, hy - 0.5, 0.9, 0.25); g.fillRect(hx + 0.55, hy - 0.5, 0.9, 0.25);   // brows
    g.fillStyle = 'rgba(210,110,90,.22)'; g.fillRect(hx - 2, hy + 1.1, 0.8, 0.5); g.fillRect(hx + 1.2, hy + 1.1, 0.8, 0.5);    // cheeks
    if(!n.beard){ g.fillStyle = mix(skin, '#7a3a32', 0.55); g.fillRect(hx - 0.55, hy + 1.75, 1.1, 0.3); }                      // the mouth
    if(n.glasses){ g.strokeStyle = n.glasses; g.lineWidth = 0.3; g.strokeRect(hx - 1.8, hy, 1.4, 1.2); g.strokeRect(hx + 0.4, hy, 1.4, 1.2); }
  } else if(facing === 'e'){ g.fillStyle = eye; g.fillRect(hx + 1.3, hy + 0.2, 0.6, 0.8); }
  else if(facing === 'w'){ g.fillStyle = eye; g.fillRect(hx - 1.9, hy + 0.2, 0.6, 0.8); }
}
/* A person dressed from their portrait (career/floor.py's look), so the face you talk
   to and the figure at the desk are the same person. */
function dressed(n){
  if(!n || !n.key) return n;
  const L = (S && S.floor && S.floor[n.key] && S.floor[n.key].look) || {};
  return {...n, shirt: L.shirt || n.shirt, hair: L.hair || n.hair, skin: L.skin || n.skin,
          tie: L.tie || n.tie, beard: L.beard || n.beard, glasses: L.glasses, style: L.style || n.style,
          bald: L.style === 'bald' || n.bald};
}
/* Scenery people: their colours pulled a shade towards the room's grey, so the
   colleagues you can talk to are the ones that read first. */
const EXTRA_GREY = '#a4a1ad';
function extra(n){
  return {...n, shirt: mix(n.shirt, EXTRA_GREY, 0.45), hair: mix(n.hair, EXTRA_GREY, 0.25),
          skin: mix(n.skin, EXTRA_GREY, 0.3), trousers: mix(n.trousers || '#3f4256', EXTRA_GREY, 0.35)};
}
function seated(x, y, facing, n){
  const dy = facing === 'n' ? -1 : facing === 's' ? 1 : 0, dx = facing === 'e' ? 1 : facing === 'w' ? -1 : 0;
  return item(x + y, [[x - 0.2, y - 0.2, 0.4, 0.4, 9, 14]], g => {
    box(g, x - 0.2 + Math.min(0, dx) * 0.4, y - 0.18 + Math.min(0, dy) * 0.4, 0.4 + Math.abs(dx) * 0.4, 0.36 + Math.abs(dy) * 0.4, 6.5, 2, n.trousers || '#3f4256');
    body(g, x, y, 8.4, n, facing, {sit: true});
    if(n.key) PLATES.push({n, at: [x, y], head: P(x, y, 24)});
  }, {person: n});
}
function standingBody(g, x, y, n, facing, bob, walk){
  // `walk`, when given, is a phase: the body rises a little on each step and the legs
  // take turns. Without it, `bob` is the old two-frame lift (0 or 1).
  const trou = n.trousers || '#3f4256';
  const sw = walk === undefined ? null : Math.sin(walk);
  const z = sw === null ? (bob ? 0.6 : 0) : Math.abs(sw) * 0.8;
  const la = sw === null ? 0 : Math.max(0, sw) * 0.9, lb = sw === null ? 0 : Math.max(0, -sw) * 0.9;
  const shoe = '#2a2430', fs = {s: [0, 0.05], n: [0, -0.05], e: [0.05, 0], w: [-0.05, 0]}[facing] || [0, 0];
  box(g, x - 0.17 + fs[0], y - 0.1 + fs[1], 0.14, 0.2, la, 1.2, shoe);        // shoes, a little forward of the legs
  box(g, x + 0.03 + fs[0], y - 0.1 + fs[1], 0.14, 0.2, lb, 1.2, shoe);
  box(g, x - 0.16, y - 0.08, 0.12, 0.16, la + 1.2, 8 + z - la - 1.2, trou);
  box(g, x + 0.04, y - 0.08, 0.12, 0.16, lb + 1.2, 8 + z - lb - 1.2, trou);
  body(g, x, y, 8 + z, n, facing, {swing: sw === null ? 0 : sw * 0.1});
  return P(x, y, 25 + z);
}

/* ------------------------------------------------------------------- walls */
function walls(g, phase, weather){
  const lw = '#f3e3e6', bw = '#efd6dc';
  onX(g, 0, 0, GY + EY, 0, WALL, face(lw, 0.16));
  onY(g, 0, 0, GX + EX, 0, WALL, bw);
  onY(g, 0, 0, GX + EX, 0, 2, '#d9bcc6');
  const grey = GREY[weather] || 0, overcast = phase === 'day' ? '#9aa3b0' : '#2a2f3e';
  const stops = PHASES[phase].map(s => mix(s, overcast, grey));
  const sky = (top, bot) => { const grd = g.createLinearGradient(0, top, 0, bot);
    grd.addColorStop(0, stops[0]); grd.addColorStop(0.6, stops[1]); grd.addColorStop(1, stops[2]); return grd; };
  const city = (pt) => { g.fillStyle = Math.random() < 0.7 ? '#f0cf7a' : '#b4cdee'; g.fillRect(pt[0], pt[1], 0.7, 0.7); };
  const night = phase === 'night' || phase === 'dusk', fr = '#fbf6f2';
  // the left wall: tall bays between piers
  for(const p of panes()){
    onX(g, 0, p.y0, p.y1, p.z0, p.z1, sky(P(0, p.y0, p.z1)[1], P(0, p.y0, p.z0)[1]));
    if(night) for(let k = 0; k < 5; k++)
      city(P(0, p.y0 + ((k * 0.37 + p.y0) % 1) * (p.y1 - p.y0), p.z0 + 2 + ((k * 13 + p.y0 * 5) % (p.z1 - p.z0 - 3))));
    line(g, P(0, (p.y0 + p.y1) / 2, p.z0), P(0, (p.y0 + p.y1) / 2, p.z1), fr, 0.5);
  }
  onX(g, 0, 0, GY + EY, TRANSOM - 1.5, TRANSOM + 1.5, fr);
  // the back wall: the same bays over the bank, the offices and the floor beyond
  for(const [a, b] of BACK_RUNS){
    for(let x = a; x + 1.6 <= b + 0.01; x += 2.2){
      onY(g, 0.01, x, x + 1.6, 14, HEAD, sky(P(x, 0, HEAD)[1], P(x, 0, 14)[1]));
      if(night) for(let k = 0; k < 4; k++) city(P(x + 0.2 + k * 0.33, 0, 30 + (k * 17 + x * 7) % 55));
      line(g, P(x + 0.8, 0.01, 14), P(x + 0.8, 0.01, HEAD), fr, 0.5);
    }
    onY(g, 0.02, a, b, TRANSOM - 1.5, TRANSOM + 1.5, fr);
  }
  line(g, P(0, 0, WALL), P(0, GY + EY, WALL), '#ffffff', 0.7);
  line(g, P(0, 0, WALL), P(GX + EX, 0, WALL), '#ffffff', 0.7);

  // the committee room's screen, showing the firm's name and nothing else
  onY(g, 0.02, 1.6, 3.6, 15, 29, '#2b2f3e');
  textOnY(g, 'H&P', 2.25, 0.03, 20, 4, '#f3c9b8');
  // the board: the screen by the bank, the same one the live office's board shows
  onY(g, 0.02, 11.45, 13.05, 12, 34, '#3b3f52');
  onY(g, 0.03, 11.55, 12.95, 13.5, 32.5, '#1c2433');
  // the clock everyone on a desk watches, at the time it actually is
  const [cx, cy] = P(4.2, 0, 40);
  g.beginPath(); g.ellipse(cx, cy, 2.6, 2.9, 0, 0, Math.PI * 2); g.fillStyle = '#fbf8f4'; g.fill();
  const hr = skyHour(), ah = (hr % 12) / 12 * Math.PI * 2, am = (hr % 1) * Math.PI * 2;
  line(g, [cx, cy], [cx + Math.sin(ah) * 1.5, cy - Math.cos(ah) * 1.5], '#3a3a44', 0.5);
  line(g, [cx, cy], [cx + Math.sin(am) * 2.2, cy - Math.cos(am) * 2.2], '#3a3a44', 0.4);
}
/* The back wall's runs of glass: over the bank, the two offices and the floor beyond. */
const BACK_RUNS = [[5.4, 11.2], [13.4, 16.4], [16.8, 19.8], [20.4, GX + EX]];
function backBays(){
  const out = [];
  for(const [a, b] of BACK_RUNS) for(let x = a; x + 1.6 <= b + 0.01; x += 2.2) out.push([x, x + 1.6]);
  return out;
}

/* Rain on the glass when the market's sky says rain, heavier in a storm, and in a storm
   the odd flash of lightning with the thunder a beat behind it, as the old office had.
   Drawn every frame over the window bays only. */
let FLASH = 0, NEXT_FLASH = 0;
function rainOnGlass(g, weather){
  if(weather !== 'rain' && weather !== 'storm') return;
  const heavy = weather === 'storm', per = heavy ? 9 : 5, fall = heavy ? 46 : 30;
  g.save(); g.globalAlpha = heavy ? 0.55 : 0.4;
  const streak = (a, b) => line(g, a, b, '#dce6f6', 0.35);
  let seed = 1;
  for(const p of panes()){
    const span = p.z1 - p.z0;
    for(let i = 0; i < per; i++){
      seed = (seed * 9301 + 49297) % 233280;
      const u = p.y0 + 0.08 + (seed / 233280) * (p.y1 - p.y0 - 0.16);
      const z = CALM ? p.z0 + ((i * 37 + seed) % span) : p.z1 - ((seed % 97) + t * fall) % span;
      streak(P(0, u, z), P(0, u + 0.04, Math.max(p.z0, z - (heavy ? 5 : 3.5))));
    }
  }
  for(const [x0, x1] of backBays()){
    for(let i = 0; i < per + 2; i++){
      seed = (seed * 9301 + 49297) % 233280;
      const u = x0 + 0.08 + (seed / 233280) * (x1 - x0 - 0.16), span = HEAD - 14;
      const z = CALM ? 14 + ((i * 37 + seed) % span) : HEAD - ((seed % 97) + t * fall) % span;
      streak(P(u, 0.02, z), P(u - 0.04, 0.02, Math.max(14, z - (heavy ? 5 : 3.5))));
    }
  }
  g.restore();
  if(!heavy || CALM) return;
  if(t > NEXT_FLASH){
    if(NEXT_FLASH) SND.thunder();
    FLASH = 0.14; NEXT_FLASH = t + 9 + (Math.sin(t * 7.3) + 1) * 6;
  }
  if(FLASH > 0){
    g.save(); g.globalAlpha = Math.min(0.6, FLASH * 4.5); g.fillStyle = '#eef2ff';
    for(const p of panes()) onX(g, 0, p.y0, p.y1, p.z0, p.z1, '#eef2ff');
    for(const [x0, x1] of backBays()) onY(g, 0.02, x0, x1, 14, HEAD, '#eef2ff');
    g.restore();
    FLASH -= 1 / 60;
  }
}
/* The live part of the board: bars that move, coloured by the floor's mood. */
function boardBars(g){
  for(let i = 0; i < 5; i++){
    const len = 0.3 + ((i * 7 + ((t * 0.5) | 0)) % 9) * 0.1;
    onY(g, 0.04, 11.7, 11.7 + len, 29 - i * 3.4, 30.2 - i * 3.4,
        i === 1 ? C.amber : i === 3 ? (mood() === 'panic' ? C.red : '#7a9ee0') : '#7a9ee0');
  }
}

/* ------------------------------------------------------------------ scenery */
function scenery(){
  const items = [];
  const push = (...xs) => { for(const x of xs) Array.isArray(x) ? items.push(...x) : items.push(x); };

  // the analyst bank: two rows of three, everyone facing the back wall and their screens
  BANK.rows.forEach(([y, d], r) => BANK.xs.forEach((x, i) => {
    const mine = r === 1 && i === 0;
    push(desk(x, y, BANK.w, d, DESK_TOPS[(i + r) % 3], 'n', mine ? g => toys(g, x + 1.05, y + 0.15) : null));
    push(chair(x + 0.88, y + d + 0.45, 'n'));
  }));
  // the dealers' phone desk
  push(item(12.3 + 3.0, [[11.6, 2.6, 1.4, 0.8, 0, 15]], g => {
    box(g, 11.65, 2.65, 0.12, 0.12, 0, 13.5, '#8a8796'); box(g, 12.83, 3.23, 0.12, 0.12, 0, 13.5, '#8a8796');
    box(g, 11.6, 2.6, 1.4, 0.8, 13.5, 1.5, '#f2cf5b');
    const ring = (mood() === 'tense' || mood() === 'panic') && Math.floor(t * (mood() === 'panic' ? 6 : 3)) % 4 === 0;
    for(const dx of [0, 0.7]){
      const jig = ring && dx === 0 ? (Math.floor(t * 30) % 2) * 0.8 : 0;
      box(g, 11.75 + dx, 2.8, 0.4, 0.4, 15, 1.6, '#3a3846');
      box(g, 11.75 + dx, 2.82, 0.4, 0.12, 16.6 + jig, 1, '#f3efe6');
    }
    if(ring){ const [rx, ry] = P(11.95, 3.0, 22); line(g, [rx - 4, ry], [rx - 2, ry - 1.5], C.amber, 0.7); line(g, [rx + 4, ry], [rx + 2, ry - 1.5], C.amber, 0.7); }
  }));

  // the investment committee room
  push(table(1.2, 1.6, 2.9, 1.3, '#f3efe6', g => {
    for(const x of [1.5, 2.4, 3.3]) box(g, x, 1.85, 0.45, 0.32, 15, 0.3, '#fbf7ee');
    box(g, 2.5, 2.4, 0.14, 0.14, 15, 1.6, '#3a3846');
  }));
  for(const x of [2.0, 2.7, 3.4]) push(chair(x, 1.05, 's', CORAL));
  for(const x of [2.0, 2.7, 3.4]) push(chair(x, 3.45, 'n', CORAL));
  push(plant(0.55, 4.45, 18), plant(4.45, 0.55, 16));

  // Ferrance's office and the other PM's
  push(desk(14.0, 1.2, 2.0, 0.75, '#5a4a6a', 's'), chair(15.0, 0.75, 's', '#3f3a52'));
  push(chair(14.3, 2.6, 'n', CORAL));
  push(item(13.6 + 0.3, [[13.4, 0.15, 0.6, 1.6, 0, 26]], g => {
    box(g, 13.4, 0.15, 0.6, 1.6, 0, 26, '#f0ebe4');
    const spines = ['#e0574c', '#4caf7d', '#5a7fd0', '#e0a93b', '#9a5fc0'];
    for(let r = 0; r < 3; r++) for(let i = 0; i < 6; i++)
      onX(g, 14.005, 0.25 + i * 0.24, 0.42 + i * 0.24, 2 + r * 8, 8 + r * 8 + (i % 2), spines[(i + r) % 5]);
  }));
  push(plant(16.2, 0.55, 18));
  push(desk(17.4, 1.2, 2.0, 0.75, '#f3efe6', 's'), chair(18.4, 0.75, 's', '#3f3a52'));
  push(armchair(18.9, 3.0, 'w'), plant(19.55, 0.55, 20));

  // the research area: shelves, the files, and a long shared table
  push(item(6.8 + 6.3, [[5.6, 6.0, 2.4, 0.5, 0, 30]], g => {
    box(g, 5.6, 6.0, 2.4, 0.5, 0, 30, '#f0ebe4');
    const spines = ['#e0574c', '#4caf7d', '#5a7fd0', '#e0a93b', '#9a5fc0', '#4aa3a0'];
    for(let r = 0; r < 3; r++){
      onY(g, 6.505, 5.65, 7.95, 2 + r * 9.5, 2.6 + r * 9.5, '#d8cfd2');
      for(let i = 0; i < 9; i++)
        onY(g, 6.51, 5.72 + i * 0.25, 5.9 + i * 0.25, 2.6 + r * 9.5, 9 + r * 9.5 + (i % 3) * 0.6, spines[(i + r * 2) % 6]);
    }
  }));
  push(item(9.15 + 6.3, [[8.3, 6.0, 1.7, 0.55, 0, 20]], g => {
    for(let k = 0; k < 2; k++){
      const x = 8.3 + k * 0.85;
      box(g, x, 6.0, 0.8, 0.55, 0, 20, '#e9e6e0');
      for(let r = 0; r < 3; r++){
        onY(g, 6.555, x + 0.06, x + 0.74, 1.5 + r * 6.2, 6.8 + r * 6.2, '#dad5d6');
        onY(g, 6.56, x + 0.3, x + 0.5, 5 + r * 6.2, 5.6 + r * 6.2, '#8a8796');
      }
    }
  }));
  push(table(6.0, 8.5, 3.5, 1.05, '#f3efe6', g => {
    box(g, 6.4, 8.7, 0.6, 0.42, 15, 0.4, '#3a3846'); box(g, 6.42, 8.72, 0.56, 0.06, 15.4, 3.6, '#4a4a58');
    box(g, 7.6, 8.75, 0.5, 0.36, 15, 0.3, '#fbf7ee'); box(g, 8.3, 9.0, 0.45, 0.32, 15, 0.3, '#fbf7ee');
    box(g, 8.9, 8.65, 0.5, 0.36, 15, 0.6, '#f2cf5b');
  }));
  for(const x of [6.5, 7.75]) push(chair(x, 8.05, 's'));
  for(const x of [7.4, 8.6]) push(chair(x, 10.0, 'n'));
  push(plant(5.65, 10.5, 20));

  // the group room: restricted, a square table, four chairs
  push(table(11.2, 8.6, 1.6, 1.3, '#f3efe6', g => box(g, 11.6, 9.0, 0.5, 0.36, 15, 0.3, '#fbf7ee')));
  push(chair(11.6, 8.15, 's'), chair(12.4, 8.15, 's'), chair(11.6, 10.35, 'n'), chair(12.4, 10.35, 'n'));
  push(plant(13.15, 10.55, 18));

  // the lounge: coffee, a sofa, armchairs, a low table
  push(item(0.55 + 7.1, [[0.15, 5.6, 0.8, 3.1, 0, 15]], g => {
    box(g, 0.15, 5.6, 0.8, 3.1, 0, 14, '#f3efe6');
    for(let r = 0; r < 3; r++) onX(g, 0.955, 5.7 + r * 1.0, 6.6 + r * 1.0, 1.5, 12.5, '#e2dcd8');
    box(g, 0.15, 5.6, 0.8, 3.1, 14, 1, '#ef8a4a');
    for(const y of [5.85, 6.95]){                                         // coffee machines
      box(g, 0.25, y, 0.55, 0.6, 15, 7, '#3a3846');
      box(g, 0.25, y, 0.55, 0.6, 22, 0.8, '#c98a5a');
      onX(g, 0.805, y + 0.15, y + 0.45, 17, 20, '#1c2030');
      box(g, 0.6, y + 0.22, 0.14, 0.14, 15, 1.4, '#fbf7ee');
    }
    for(const y of [8.0, 8.2, 8.4]) box(g, 0.4, y, 0.14, 0.14, 15, 1.6, '#fbf7ee');
  }));
  push(item(0.55 + 9.25, [[0.15, 8.9, 0.8, 0.8, 0, 30]], g => {
    box(g, 0.15, 8.9, 0.8, 0.8, 0, 30, '#e9e6e0');
    onX(g, 0.955, 9.6, 9.65, 12, 26, '#bdb6c4');
  }));
  push(sofa(1.6, 6.4, 2.8, 's'));
  push(lowTable(2.0, 7.85, 1.8, 0.7, '#f2cf5b'));
  push(armchair(1.3, 9.0, 's'), armchair(3.7, 9.0, 's'));
  push(floorLamp(4.6, 6.4), plant(0.6, 10.45, 22), plant(4.7, 10.5, 16));

  // reception: the lifts, the fund's name, the desk, somewhere to wait
  push(item(CORE[0] + CORE[1] + 2.6, [[CORE[0], CORE[1], CORE[2] - CORE[0], CORE[3] - CORE[1], 0, 46]], g => {
    const [x0, y0, x1, y1] = CORE;
    box(g, x0, y0, x1 - x0, y1 - y0, 0, 46, '#efd6dc');
    onY(g, y1 + 0.005, x0, x1, 0, 2, '#d9bcc6');
    onY(g, y1 + 0.01, x0 + 0.2, x0 + 2.1, 17, 33, '#3d3550');                // the name
    textOnY(g, 'H&P', x0 + 0.5, y1 + 0.02, 27.5, 5, '#f4cc4a');
    textOnY(g, 'HOWE & PARTNERS', x0 + 0.32, y1 + 0.02, 21.5, 2.6, '#fbe6dc');
    for(const lx of [x0 + 2.35, x0 + 3.05]){                                  // the lifts
      onY(g, y1 + 0.01, lx, lx + 0.6, 0, 22, '#c9c4cc');
      line(g, P(lx + 0.3, y1 + 0.02, 0), P(lx + 0.3, y1 + 0.02, 22), '#a8a2ae', 0.4);
      onY(g, y1 + 0.02, lx + 0.25, lx + 0.35, 24, 25.5, '#f4cc4a');
    }
  }));
  push(item(17.4 + 9.4, [[16.4, 9.0, 2.0, 0.75, 0, 15]], g => {
    box(g, 16.4, 9.0, 2.0, 0.75, 0, 13.5, CORAL);
    box(g, 16.35, 8.95, 2.1, 0.85, 13.5, 1.5, '#fbf4f0');
    textOnY(g, 'H&P', 17.15, 9.755, 6, 3, '#fbe6dc');
    crt(g, 16.7, 9.05, 15, false, '#7a9ee0');
  }));
  push(armchair(14.0, 8.5, 'w'), armchair(14.0, 9.6, 'w'), lowTable(14.95, 8.9, 0.7, 0.7, '#f3efe6'));
  push(plant(19.55, 10.5, 22), plant(14.05, 6.7, 18), floorLamp(15.4, 10.6));

  // the edge of where you can walk: low planters, and past them the rest of the firm
  const planter = (x0, y0, x1, y1) => {
    push(item((x0 + x1) / 2 + (y0 + y1) / 2, [[x0, y0, x1 - x0, y1 - y0, 0, 6]], g => {
      box(g, x0, y0, x1 - x0, y1 - y0, 0, 6, '#f3ece6');
      const along = x1 - x0 > y1 - y0, len = along ? x1 - x0 : y1 - y0;
      const leaves = ['#4f8a5c', '#6fae72', '#3f7450', '#86c07f'];
      for(let u = 0.3; u < len - 0.1; u += 0.32){
        const cx = along ? x0 + u : (x0 + x1) / 2, cy = along ? (y0 + y1) / 2 : y0 + u;
        const b = P(cx, cy, 6), tp = P(cx + 0.05, cy - 0.05, 12 + ((u * 7) % 3) * 2);
        poly(g, [[b[0] - 1.2, b[1]], [b[0] + 1.2, b[1]], tp], leaves[Math.round(u * 9) % 4]);
      }
    }));
  };
  planter(0.3, 11.15, 10.3, 11.6); planter(13.7, 11.15, 19.7, 11.6); planter(20.15, 4.7, 20.6, 11.0);
  extension(push);

  for(const [x, y] of PILLARS) push(pillar(x, y));
  for(const w of WALLS) push(glassPieces(w));

  // the background staff, scenery only, a shade greyer than anyone you can talk to
  for(const [x, y, facing, pose, shirt, hair, skin] of STAFF){
    const n = extra({shirt, hair, skin});
    if(pose === 'sit') push(seated(x, y, facing, n));
    else push(item(x + y, [], g => {
      standingBody(g, x, y, n, facing, false);
      box(g, x + 0.25, y - 0.05, 0.12, 0.12, 13, 1.6, '#fbf7ee');              // a coffee
    }));
  }
  return items;
}
/* The rest of the floor, past where you can walk: more desks and the people at them,
   a second lounge, more plants. Scenery, so the room never ends at the frame. */
function extension(push){
  const shirts = ['#7fa7d9', '#e58a7a', '#9a7fc0', '#5fa88a', '#e0b45a', '#8a8fa0', '#d97a8c', '#6f9bd6'];
  const hairs = ['#2a1d16', '#3a2a20', '#1d1510', '#b8b0a8', '#5a3a24', '#24180f'];
  const skins = ['#c99470', '#e2b896', '#8a5a3a', '#e8c4a4', '#a8744a', '#7a4e30'];
  let k = 0;
  const someone = (x, y, f) => { const n = extra({shirt: shirts[k % 8], hair: hairs[k % 6], skin: skins[(k * 5) % 6]}); k++; push(seated(x, y, f, n)); };
  // a bank to the right of reception, and one in front of the lounge and research
  for(const [x0, y0, cols, rows] of [[21.6, 0.6, 3, 2], [1.2, 12.6, 4, 2], [13.0, 12.6, 3, 2]]){
    for(let r = 0; r < rows; r++) for(let c = 0; c < cols; c++){
      const x = x0 + c * 1.95, y = y0 + r * 2.7;
      push(desk(x, y, 1.75, 1.1, DESK_TOPS[(c + r + k) % 3], 'n'));
      push(chair(x + 0.88, y + 1.55, 'n'));
      if((c + r * 2 + x0) % 3 !== 1) someone(x + 0.88, y + 1.55, 'n');
    }
  }
  // a second lounge
  push(sofa(23.0, 7.8, 3.0, 's'), lowTable(23.5, 9.3, 1.8, 0.7, '#f2cf5b'));
  push(armchair(22.6, 9.9, 's'), armchair(25.6, 9.9, 's'), floorLamp(27.0, 8.2));
  someone(24.0, 8.35, 's');
  // a meeting table out front
  push(table(21.8, 13.2, 3.0, 1.2, '#f3efe6'));
  for(const x of [22.4, 23.3, 24.2]) { push(chair(x, 12.75, 's', CORAL)); push(chair(x, 14.85, 'n', CORAL)); }
  someone(22.4, 12.75, 's'); someone(24.2, 14.85, 'n');
  for(const [x, y, h] of [[21.0, 6.2, 20], [28.2, 5.4, 22], [10.8, 13.0, 18], [20.6, 16.0, 22], [6.0, 17.5, 20], [16.5, 17.8, 18]])
    push(plant(x, y, h));
  for(let x = 1.2; x < 30; x += 4.0) push(desk(x, 18.6, 1.75, 1.1, DESK_TOPS[Math.round(x) % 3], 'n'));
}
/* A lucite block on your desk for every case you saw through; a loss has a crack. */
function toys(g, x, y){
  const shelf = (S && S.room && S.room.shelf) || [];
  shelf.slice(-6).forEach((tq, i) => {
    g.save(); g.globalAlpha = 0.85;
    box(g, x + (i % 3) * 0.16, y + Math.floor(i / 3) * 0.18 + 0.55, 0.12, 0.12, 15, 3.5, tq.cracked ? '#a9b9c6' : '#c6ecf6');
    g.restore();
  });
}

/* ------------------------------------------------------------- the light
   The sunlit floor is the carpet as it is, warmed; everywhere else the same carpet is
   multiplied towards violet. The light is cut out of a lit copy and laid over a
   shaded one, so shade reads coloured, as in the reference, not grey. */
/* Where the shade falls: everywhere, less what each bay lights, plus what every piece
   of furniture, person and pillar stands in the way of. */
function shadowMask(sn, items){
  const m = worldCanvas(KB), l = m.getContext('2d');
  poly(l, floorPoly(), '#fff');
  l.globalCompositeOperation = 'destination-out';
  const far = 80, reach = q => [q[0] + sn.dir[0] * far, q[1] + sn.dir[1] * far];
  for(const p of panes()){
    if(p.z0 > SILL) continue;                      // one shaft per bay, sill to head
    const q = clipFloor([land(sn, 0, p.y0, SILL), land(sn, 0, p.y1, SILL), reach([0, p.y1]), reach([0, p.y0])]);
    poly(l, q.map(([x, y]) => P(x, y)), '#000');
  }
  l.globalCompositeOperation = 'source-over';
  for(const it of items) for(const [x, y, w, d, z0, h] of it.boxes){
    const base = [[x, y], [x + w, y], [x + w, y + d], [x, y + d]];
    const top = base.map(([bx, by]) => land(sn, bx, by, z0 + h));
    poly(l, hull(base.concat(top)).map(([a, b]) => P(a, b)), '#fff');
  }
  return m;
}
function shadeOf(phase, weather, sn){
  const grey = GREY[weather] || 0;
  const c = {night: '#2e2a5a', dawn: '#9a6a9a', dusk: '#8e5e92', day: sn ? '#b07aa6' : '#c49ab8'}[phase];
  return mix(c, '#8f8f9c', grey * 0.6);
}
function tint(g, phase, weather){
  const grey = GREY[weather] || 0;
  g.save(); g.globalCompositeOperation = 'source-atop';
  if(grey > 0){ g.globalAlpha = grey * 0.15; g.fillStyle = '#6b7080'; g.fillRect(-2000, -2000, 5000, 5000); }
  const dark = {night: 0.55, dawn: 0.16, dusk: 0.2, day: 0}[phase];
  if(dark){ g.globalAlpha = dark; g.fillStyle = phase === 'night' ? '#141842' : '#4a2a5a'; g.fillRect(-2000, -2000, 5000, 5000); }
  g.restore();
}
function glows(phase, weather, lamps){
  const c = worldCanvas(2), g = c.getContext('2d');
  const glow = {night: 1, dusk: 0.6, dawn: 0.45, day: 0}[phase] + (GREY[weather] || 0) * 0.35;
  if(glow <= 0) return c;
  g.globalCompositeOperation = 'lighter';
  for(const [x, y, r, col] of lamps){
    const [sx, sy] = P(x, y, 0);
    const grd = g.createRadialGradient(sx, sy, 0, sx, sy, r);
    grd.addColorStop(0, col); grd.addColorStop(1, col + '00');     // fade to nothing, not to black
    g.globalAlpha = Math.min(1, glow); g.fillStyle = grd;
    g.beginPath(); g.ellipse(sx, sy, r, r * 0.55, 0, 0, Math.PI * 2); g.fill();
  }
  return c;
}
/* Pendant lamps: over the bank, the tables, the PM desks and reception. */
const PENDANTS = [[6.7, 1.0], [8.6, 1.0], [10.5, 1.0], [6.7, 3.5], [8.6, 3.5], [10.5, 3.5],
                  [2.65, 2.25], [7.75, 9.0], [12.0, 9.25], [15.0, 1.6], [18.4, 1.6], [17.4, 9.4]];
function pendants(g, phase){
  for(const [x, y] of PENDANTS){
    const [sx, sy] = P(x, y, 31);
    line(g, [sx, WR.y], [sx, sy], '#6a6676', 0.3);
    cone(g, x, y, 27, 0.3, 0.09, 4.5);
    if(phase !== 'day'){ g.fillStyle = '#fff3c8'; g.fillRect(sx - 0.8, P(x, y, 26.6)[1], 1.6, 0.6); }
  }
}

/* ------------------------------------------------------ the game's logic, placed */
const tileDist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
function seatOf(n){
  if(SEAT[n.key]) return SEAT[n.key];
  return S.boss && n.key === S.boss.key ? SEAT.ferrance : null;
}
/* Write each person's and station's place back as a front-view position, so the
   sound's left-right pan and anything else that reads n.x still agrees. */
function isoPlace(){
  for(const s of S.stations){ const sp = SPOT[s.key]; if(sp){ [s.x, s.y] = F(sp[0], sp[1]); } }
  for(const n of people()){ const st = seatOf(n); if(st){ [n.x, n.y] = F(st[0], st[1]); } }
}
window.nearest = function(){
  if(!S) return null;
  const me = G(player.x, player.y);
  let best = null, bd = 1.5;
  for(const s of S.stations){ const sp = SPOT[s.key]; if(!sp) continue;
    const d = tileDist(me, sp); if(d < bd){ bd = d; best = s; } }
  return best;
};
window.nearestPerson = function(){
  if(!S || !S.floor) return null;
  const me = G(player.x, player.y);
  let best = null, bd = 1.7;
  for(const n of people()){ const st = seatOf(n); if(!st) continue;
    const d = tileDist(me, st); if(d < bd){ bd = d; best = n; } }
  return best;
};
/* Walls and furniture are solid. You are a quarter of a tile wide. */
let SOLIDS = [];
window.isoBlocked = function(fx, fy){
  const [x, y] = G(fx, fy), r = 0.2;
  if(x < r || y < r || x > GX - r || y > GY - r) return true;
  for(const [x0, y0, x1, y1] of SOLIDS) if(x > x0 - r && x < x1 + r && y > y0 - r && y < y1 + r) return true;
  return false;
};

/* ------------------------------------------------------------------ TOUR
   Martin Ferrance's walk round the floor, once per campaign, straight after the intro.
   He gets up from his office, meets you off the lift, and walks you past every station,
   saying what each one is for; you follow his trail. ENTER moves on, S skips. While he
   walks he is drawn standing here and left out of STATIC; at the end he goes back to
   his desk. Lines are written here; each station's name and sub-line are server.py's.
   It carries no price, name on the screen or answer, like everything else in the room. */
const TOUR = window.TOUR = {
  on: false, i: -1, at: null, trail: [], path: [], waiting: false, facing: 's',
  last: 0, done: null, box: null,
  // [station key or null, where he stands, the way there, what he says]
  stops(){
    const who = k => { const n = (S.npcs || []).find(p => p.key === k); return n ? n.name : null; };
    const marcus = who('marcus'), hana = who('hana'), ade = who('ade'), tom = who('tom');
    const staff = [marcus, hana, tom].filter(Boolean);
    return [
      ['exit', [15.0, 4.85], [[15.0, 4.85]],
       `Morning. Walk with me. Those are the lifts: taking them ends your day. The market keeps
        moving while you are out, but nothing that needs your decision is decided without you.`],
      ['phones', [12.5, 4.95], [[14.2, 5.35], [12.5, 4.95]],
       `The dealers' desk. The sell side calls here with paper to show, and you call them
        for colour on a name. Lender calls come in here too.${marcus ? ` ${marcus} runs trading; he hears everything first.` : ''}`],
      ['group', [12.0, 6.5], [[12.4, 5.5], [12.0, 6.5]],
       `The group room. When creditors organise, the ad hoc group meets in there. It is
        restricted: you go in only when they ask for you, and they ask people they trust.`],
      ['legal', [9.15, 5.6], [[11.0, 5.6], [9.15, 5.6]],
       `Documents. Credit agreements, indentures, and restructuring counsel on the phone.${hana ? ` ${hana} knows every covenant in the building.` : ''}
        Most mistakes on this floor start with somebody not reading these.`],
      ['research', [6.9, 5.6], [[6.9, 5.6]],
       `Research. Industry work and comparables.${ade ? ` ${ade} sits over here; ask him what a sector looks like before you model it.` : ''}`],
      ['boardroom', [4.0, 5.6], [[4.0, 5.6]],
       `The committee room. Nothing goes on the book until the committee approves the size,
        and they read your memo before they read anything else.`],
      ['board', [10.9, 2.55], [[5.6, 5.8], [5.6, 2.55], [10.9, 2.55]],
       `The screen. Every name being shown today and where it trades. TAB brings it up from
        anywhere on the floor. There are more names on it than you will ever cover.`],
      ['desk', [7.4, 5.3], [[5.6, 2.55], [5.6, 5.3], [7.4, 5.3]],
       `And this is you.${staff.length ? ` ${staff.length > 1 ? staff.slice(0, -1).join(', ') + ' and ' + staff[staff.length - 1] : staff[0]} sit around you; talk to anyone with E, it costs a quarter of an hour.` : ''}
        Filings, the model and the memo are all at your desk. Sit down with E and log on.`],
    ];
  },

  start(){
    return new Promise(res => {
      if(!S || !S.boss){ res(); return; }
      this.done = res; this.on = true; this.i = -1; this.waiting = false;
      this.at = [15.0, 2.3];                     // up from his desk this.trail = [];
      this.list = this.stops(); STATIC = null;              // he stands up: rebuilt without him
      this.box = document.getElementById('tour');
      this.next();
    });
  },

  next(){
    if(!this.on) return;
    this.i++;
    this.hide();
    if(this.i >= this.list.length) return this.end();
    this.path = this.list[this.i][2].slice();
    this.waiting = false;
  },

  arrive(){
    this.waiting = true; this.facing = 's';
    const [key, , , line] = this.list[this.i];
    const st = (S.stations || []).find(s => s.key === key) || {};
    const boss = S.boss.name.toUpperCase(), n = this.list.length;
    this.box.innerHTML = `<div class="tk">${(st.name || '').toUpperCase()}
        ${st.sub ? `<span>· ${st.sub}</span>` : ''}<em>${this.i + 1} / ${n}</em></div>
      <div class="tw">${boss}</div><p>${line.replace(/\s+/g, ' ')}</p>
      <div class="tf"><b>ENTER</b> ${this.i + 1 < n ? 'WALK ON' : 'DONE'} &nbsp;·&nbsp; <b>S</b> SKIP THE TOUR</div>`;
    this.box.className = 'on';
    if(SND.ctx && SND.on) SND.phrase('ferrance', 0, SND.ctx.currentTime + 0.1);
  },
  hide(){ if(this.box) this.box.className = ''; },

  end(){
    if(!this.on) return;
    this.on = false; this.hide(); STATIC = null;           // back to his desk
    jfetch('/api/intro', {method: 'POST', headers: {'Content-Type': 'application/json'},
                          body: JSON.stringify({part: 'tour'})})
      .then(r => r.json()).then(st => { if(st && !st.error) S = st; }).catch(() => {});
    if(this.done) this.done();
  },

  key(e){
    const k = e.key.toLowerCase();
    e.preventDefault();
    if(k === 's' || k === '`') this.end();
    else if((k === 'enter' || k === ' ' || k === 'e') && this.waiting) this.next();
  },

  /* Every frame: he walks the path; you walk his trail a step and a bit behind. */
  step(){
    const dt = Math.min(0.05, Math.max(0, t - this.last)); this.last = t;
    if(!this.on) return;
    const sp = 2.6 * dt;
    if(!this.waiting && this.path.length){
      const [tx, ty] = this.path[0], dx = tx - this.at[0], dy = ty - this.at[1], d = Math.hypot(dx, dy);
      if(d <= sp){ this.at = [tx, ty]; this.path.shift(); if(!this.path.length) this.arrive(); }
      else {
        this.at = [this.at[0] + dx / d * sp, this.at[1] + dy / d * sp];
        this.facing = Math.abs(dx) > Math.abs(dy) ? (dx > 0 ? 'e' : 'w') : (dy > 0 ? 's' : 'n');
      }
      const lt = this.trail[this.trail.length - 1];
      if(!lt || tileDist(lt, this.at) > 0.08) this.trail.push(this.at.slice());
    }
    // you: along his trail, stopping about a tile and a quarter behind him
    const me = G(player.x, player.y);
    while(this.trail.length > 1 && tileDist(me, this.trail[0]) < 0.12) this.trail.shift();
    const goal = this.trail[0];
    if(goal && tileDist(me, this.at) > 1.25){
      const dx = goal[0] - me[0], dy = goal[1] - me[1], d = Math.hypot(dx, dy) || 1, s2 = Math.min(d, sp * 1.1);
      [player.x, player.y] = F(me[0] + dx / d * s2, me[1] + dy / d * s2);
      player.bob = Math.floor(t * 9) % 2; player.moving = true;
      if(t - (player.lastStep || 0) > 0.34){ player.lastStep = t; SND.step(); }
    } else { player.bob = 0; player.moving = false; }
  },

  draw(){
    const [x, y] = this.at, moving = !this.waiting && this.path.length;
    return item(x + y, [], g => {
      const [sx, sy] = P(x, y, 0);
      g.save(); g.globalAlpha = 0.25; g.fillStyle = SHADE; g.beginPath(); g.ellipse(sx, sy, 4, 2, 0, 0, Math.PI * 2); g.fill(); g.restore();
      const head = standingBody(g, x, y, dressed(S.boss), this.facing, 0, moving ? t * 8 : undefined);
      PLATES.push({n: S.boss, at: [x, y], head});
    });
  },
};


/* ----------------------------------------------------------------- SCENE
   The opening cutscene, once per campaign, between the title card and TOUR. First a
   short film seen through your eyes (#film in index.html, drawn here on a 256 by 144
   canvas scaled up square-pixelled, letterboxed, subtitled): Ferrance across the committee
   table, backlit by the morning window behind him, talking, then standing and reaching over to shake your
   hand. Then the lift up to 31 (#lift), and the floor seen whole before the camera
   closes in on you at the lifts. You have no control; ENTER moves on a line, S skips the
   lot. He murmurs his lines (SND.phrase), as he does on the floor. Nothing in it carries a price, a name on the
   screen or an answer. */
const FW = 256, FH = 144, FS = 5;          // drawn in 256 by 144 units, at five pixels each
// The city through the glass: fixed, so every playing shows the same skyline.
const SKYLINE = (() => { let s = 7, out = [], x = -6;
  const r = () => (s = (s * 9301 + 49297) % 233280) / 233280;
  while(x < FW + 6){ const w = 8 + Math.floor(r() * 16), h = 14 + Math.floor(r() * 46);
    const lit = []; for(let i = 0; i < w * h / 26; i++) lit.push([2 + Math.floor(r() * (w - 4)), 3 + Math.floor(r() * (h - 4))]);
    out.push({x, w, h, c: r() < 0.5 ? '#3b3552' : '#463e60', lit}); x += w + Math.floor(r() * 3); }
  return out; })();

const SCENE = window.SCENE = {
  on: false, phase: '', i: 0, waiting: false, path: [], last: 0, done: null, timers: [],
  el: null, cv: null, g: null, buf: null, b: null, t0: 0, stand: 0, reach: 0, shakeAt: 0,
  raf: 0,
  lines(){
    const day = S.hours_max || 8, cost = S.cover_hours || 0;
    return [
      `Thank you for coming back in. I will keep this short.`,
      `We buy the debt of companies that cannot pay what they owe. When the price is wrong,
       it is usually because nobody read the credit agreement, or nobody worked out who gets
       paid first.`,
      `You will get ${day} hours a day. One name done properly, screened, worked, written up
       and taken to committee, costs ${cost}. More names will cross your screen than you can
       cover. Choosing which to drop is the job.`,
      null,                                  // he stands and reaches across the table
      `The committee met this morning. Congratulations. Welcome to Howe & Partners.`,
      `Thirty-first floor, tomorrow at seven. I will meet you off the lift, and we will start
       with one name together: Calderon Stores.`,
    ];
  },

  play(){
    return new Promise(res => {
      if(!S || !S.boss){ res(); return; }
      this.done = res; this.on = true; this.list = this.lines(); this.i = -1;
      this.phase = 'film'; this.stand = 0; this.reach = 0; this.shakeAt = 0; this.path = [];
      this.el = document.getElementById('film');
      this.el.innerHTML = `<canvas></canvas><div class="bar top"></div><div class="bar bot">
          <div class="sub"></div><div class="foot"><b>ENTER</b> CONTINUE &nbsp;·&nbsp; <b>S</b> SKIP</div></div>`;
      this.cv = this.el.querySelector('canvas'); this.cv.width = FW * FS; this.cv.height = FH * FS;
      this.g = this.cv.getContext('2d');
      this.el.className = 'on';
      requestAnimationFrame(() => this.el.classList.add('vis'));
      this.t0 = performance.now();
      const frame = () => { if(!this.on || this.phase !== 'film') return; this.paint(); this.raf = requestAnimationFrame(frame); };
      this.raf = requestAnimationFrame(frame);
      this.after(1300, () => this.next());
    });
  },
  after(ms, fn){ this.timers.push(setTimeout(() => { if(this.on) fn(); }, ms)); },

  /* His line types out a letter at a time, with a blip every other letter, as old games
     did; a stop or a comma holds a beat. ENTER while it types shows the rest at once. */
  say(line){
    const text = line.replace(/\s+/g, ' ');
    const sub = this.el.querySelector('.sub');
    sub.innerHTML = `<b>${S.boss.name.toUpperCase()}</b><span></span>`;
    const out = sub.querySelector('span');
    let n = 0; this.waiting = true; this.typing = true;
    const type = () => {
      if(!this.on || !this.typing) return;
      const ch = text[n++]; out.textContent = text.slice(0, n);
      if(n >= text.length){ this.typing = false; return; }
      if(/[a-z0-9]/i.test(ch) && n % 2) SND.blip('ferrance');
      this.typer = setTimeout(type, /[.,:;?]/.test(ch) ? 200 : 34);
    };
    this.typeAll = () => { this.typing = false; clearTimeout(this.typer); out.textContent = text; };
    type();
  },

  next(){
    if(!this.on || this.phase !== 'film') return;
    this.i++; this.waiting = false;
    this.el.querySelector('.sub').innerHTML = '';
    if(this.i >= this.list.length){
      this.el.classList.add('black');                     // cut to black, then the lift
      return this.after(1100, () => this.lift());
    }
    const line = this.list[this.i];
    if(line) return this.say(line);
    // he closes the folder, stands, and reaches across; your hand comes up to meet his
    SND.noise(0.14, 260, 0.025); SND.noise(0.2, 200, 0.02, 0.3);          // the chair goes back
    this.ease('stand', 1300);
    this.after(1500, () => this.ease('reach', 1100));
    this.after(2700, () => { this.shakeAt = performance.now(); SND.shake(); });
    this.after(3700, () => { this.i++; this.say(this.list[this.i]); });
  },
  ease(k, ms){
    const t0 = performance.now();
    const go = () => { if(!this.on) return; const u = Math.min(1, (performance.now() - t0) / ms);
      this[k] = u * u * (3 - 2 * u); if(u < 1) requestAnimationFrame(go); };
    requestAnimationFrame(go);
  },

  /* One frame of the film. He sits against the morning window, so he is a soft dark
     shape with a warm rim of light: no face to stare back at you, as in a real shot. */
  paint(){
    const g = this.g, now = performance.now(), T = (now - this.t0) / 1000;
    const R = (x, y, w, h, c) => { g.fillStyle = c; g.fillRect(x, y, w, h); };
    g.setTransform(FS, 0, 0, FS, 0, 0); g.clearRect(0, 0, FW, FH);
    // the camera: a slow push in, a breath of handheld sway, a tilt up as he stands
    const z = 1 + Math.min(T, 40) * 0.0025 + this.stand * 0.04;
    const sx = Math.sin(T * 0.7) * 0.8, sy = Math.sin(T * 0.53) * 0.5 - this.stand * 10;
    g.setTransform(z * FS, 0, 0, z * FS, (FW / 2 * (1 - z) + sx) * FS, (FH / 2 * (1 - z) - sy) * FS);
    // the room: back wall, the window and the city, bright with the morning
    R(-20, -40, FW + 40, FH + 80, '#241d30');
    const sky = g.createLinearGradient(0, -30, 0, 92);
    sky.addColorStop(0, '#8aa0d0'); sky.addColorStop(0.55, '#f2c49a'); sky.addColorStop(1, '#fde3b8');
    g.fillStyle = sky; g.fillRect(14, -30, FW - 28, 122);
    for(const b of SKYLINE){ const top = 92 - b.h;
      R(b.x + 14, top, b.w, b.h, b.c === '#3b3552' ? '#8a7f9c' : '#9a8aa6');           // hazy in the light
      for(const [lx, ly] of b.lit) R(b.x + 14 + lx, top + ly, 1, 1, '#fff0c8'); }
    for(let x = 14; x <= FW - 14; x += 38) R(x - 1, -30, 3, 122, '#1e1a2a');          // mullions
    R(14, 90, FW - 28, 3, '#1e1a2a');
    // the fund's name, lettered in gold leaf across the glass
    g.textAlign = 'center'; g.textBaseline = 'top';
    g.font = '600 11px Georgia, "Times New Roman", serif';
    if(g.letterSpacing !== undefined) g.letterSpacing = '2.2px';
    g.fillStyle = 'rgba(255,243,214,.8)'; g.fillText('HOWE & PARTNERS', FW / 2, 5.6);
    g.fillStyle = '#4e3210'; g.fillText('HOWE & PARTNERS', FW / 2, 6);
    g.font = '600 4.6px ui-monospace, Menlo, monospace';
    if(g.letterSpacing !== undefined) g.letterSpacing = '1.4px';
    g.fillStyle = '#5e3e16'; g.fillText('CREDIT OPPORTUNITIES', FW / 2, 21);
    if(g.letterSpacing !== undefined) g.letterSpacing = '0px';
    R(FW / 2 - 34, 19, 68, 0.4, '#5e3e16');
    R(-20, 93, FW + 40, 60, '#2e2638');                                             // below the sill
    R(197, 74, 14, 20, '#2a2230');                                                  // a plant, backlit
    for(const [px, py, rx, ry, c] of [[204, 62, 13, 12, '#2f3a34'], [196, 56, 8, 9, '#35423a'], [211, 54, 8, 10, '#33403a'], [204, 47, 7, 8, '#3a4a40']]){
      g.fillStyle = c; g.beginPath(); g.ellipse(px, py, rx, ry, 0, 0, Math.PI * 2); g.fill(); }
    // the light behind him
    const cx = 128 + Math.sin(T * 0.9) * 0.3, rise = this.stand * 30;
    const by = 34 - rise + Math.sin(T * 1.6) * 0.5;                                  // the top of his head
    const glow = g.createRadialGradient(cx, by + 30, 4, cx, by + 30, 90);
    glow.addColorStop(0, 'rgba(255,236,200,.55)'); glow.addColorStop(1, 'rgba(255,236,200,0)');
    g.fillStyle = glow; g.fillRect(cx - 100, by - 70, 200, 200);
    // his outline: drawn first in the rim colour, nudged up and out, so the window light edges him
    const L = Object.assign({skin: '#d6a384', hair: '#2a1f19', shirt: '#23242b'},
                            (S.floor && S.floor.ferrance && S.floor.ferrance.look) || {});
    const rim = '#ffd9a0';
    const shape = (col, dx, dy) => {
      g.fillStyle = col; g.beginPath();
      g.ellipse(cx + dx, by + 20 + dy, 13, 17, 0, 0, Math.PI * 2);                  // head
      if(L.style === 'bun') g.ellipse(cx + 2 + dx, by + 1 + dy, 6, 5, 0, 0, Math.PI * 2);   // the bun
      g.fill();
      g.fillRect(cx - 6 + dx, by + 32 + dy, 12, 12);                                // neck
      g.beginPath();                                                                // shoulders and suit
      g.moveTo(cx - 14 + dx, by + 42 + dy);
      g.lineTo(cx - 30 + dx, by + 47 + dy);
      g.quadraticCurveTo(cx - 37 + dx, by + 50 + dy, cx - 37 + dx, by + 60 + dy);
      g.lineTo(cx - 39 + dx, by + 140 + dy); g.lineTo(cx + 39 + dx, by + 140 + dy);
      g.lineTo(cx + 37 + dx, by + 60 + dy);
      g.quadraticCurveTo(cx + 37 + dx, by + 50 + dy, cx + 30 + dx, by + 47 + dy);
      g.closePath(); g.fill();
    };
    shape(rim, -1, -1); shape(rim, 1, -1); shape('rgba(255,217,160,.35)', 0, -2);
    // him, in his own colours (floor.py's look for him), lit softly from the room
    const ell = (x, y, rx, ry, col, rot = 0) => { g.fillStyle = col; g.beginPath(); g.ellipse(x, y, rx, ry, rot, 0, Math.PI * 2); g.fill(); };
    const line = (pts, col, w) => { g.strokeStyle = col; g.lineWidth = w; g.lineCap = 'round'; g.lineJoin = 'round';
      g.beginPath(); g.moveTo(pts[0], pts[1]); for(let k = 2; k < pts.length; k += 4) g.quadraticCurveTo(pts[k], pts[k + 1], pts[k + 2], pts[k + 3]); g.stroke(); };
    const suit = L.shirt, hair = L.hair, skin = L.skin;
    shape(suit, 0, 0);                                                               // suit and the shape of him
    if(L.style === 'bun') ell(cx + 2, by + 1, 6, 5, hair);
    if(L.style !== 'bald') ell(cx, by + 19, 13.6, 17.2, hair);                       // the hair behind his face
    g.fillStyle = 'rgba(0,0,0,.18)'; g.fillRect(cx - 6, by + 32, 12, 12);            // neck in the shade of his jaw
    g.fillStyle = skin; g.fillRect(cx - 5.5, by + 31, 11, 13);
    g.fillStyle = '#dfe8f2'; g.beginPath(); g.moveTo(cx - 9, by + 43); g.lineTo(cx, by + 58); g.lineTo(cx + 9, by + 43); g.fill();   // shirt, pale blue
    if(L.tie){ g.fillStyle = L.tie; g.beginPath(); g.moveTo(cx - 2, by + 44); g.lineTo(cx + 2, by + 44); g.lineTo(cx + 3, by + 60); g.lineTo(cx, by + 64); g.lineTo(cx - 3, by + 60); g.fill();
               g.fillStyle = 'rgba(255,255,255,.18)'; for(let k = 0; k < 4; k++) g.fillRect(cx - 1.5 + (k % 2), by + 47 + k * 3.5, 1, 1); }   // the tie, a small pattern in it
    g.fillStyle = 'rgba(0,0,0,.22)';                                                // lapels
    g.beginPath(); g.moveTo(cx - 9, by + 43); g.lineTo(cx - 2, by + 66); g.lineTo(cx - 15, by + 46); g.fill();
    g.beginPath(); g.moveTo(cx + 9, by + 43); g.lineTo(cx + 2, by + 66); g.lineTo(cx + 15, by + 46); g.fill();
    ell(cx - 12.2, by + 22, 2, 3, skin); ell(cx + 12.2, by + 22, 2, 3, skin);       // ears
    ell(cx, by + 21, 12, 15.4, skin);                                                // face
    g.save(); g.beginPath(); g.ellipse(cx, by + 21, 12, 15.4, 0, 0, Math.PI * 2); g.clip();
    g.fillStyle = 'rgba(90,45,30,.14)'; g.fillRect(cx + 3, by + 4, 12, 34);          // the side away from the window light
    if(L.style === 'bald'){                                                          // a bare crown: hair only low at the sides
      g.fillStyle = hair; g.fillRect(cx - 13, by + 13, 3.2, 9); g.fillRect(cx + 9.8, by + 13, 3.2, 9);
      g.fillStyle = 'rgba(255,240,220,.22)'; g.beginPath(); g.ellipse(cx - 2, by + 8, 6, 3, -0.2, 0, Math.PI * 2); g.fill();
    } else {
      g.fillStyle = hair; g.beginPath();                                            // short hair, swept back from a side parting
      g.moveTo(cx - 14, by + 18); g.quadraticCurveTo(cx - 13, by + 3, cx - 2, by + 4);
      g.quadraticCurveTo(cx + 14, by + 4, cx + 14, by + 18);
      g.quadraticCurveTo(cx + 11, by + 9, cx + 2, by + 9);
      g.quadraticCurveTo(cx - 8, by + 9, cx - 14, by + 18); g.fill();
    }
    if(L.beard){                                                                     // a full, close beard, grey through the dark
      g.fillStyle = L.beard; g.beginPath();
      g.moveTo(cx - 12, by + 20); g.quadraticCurveTo(cx - 13, by + 36, cx, by + 38);
      g.quadraticCurveTo(cx + 13, by + 36, cx + 12, by + 20);
      g.quadraticCurveTo(cx + 9, by + 29, cx, by + 28);
      g.quadraticCurveTo(cx - 9, by + 29, cx - 12, by + 20); g.fill();
      for(let k = 0; k < 14; k++){ g.fillStyle = k % 2 ? hair : '#a9a5a0'; g.fillRect(cx - 9 + (k * 5.3) % 18, by + 29 + (k * 3.1) % 7, 0.8, 0.8); }
    }
    g.restore();
    if(L.streak) line([cx - 2, by + 4.5, cx + 5, by + 5, cx + 10, by + 10], L.streak, 1.1);   // a grey streak, if the look has one
    // his face: brows, eyes (behind glasses if the look has them), a nose, and a mouth that moves while he talks
    const blink = (now % 4300) < 140, talking = this.typing && Math.floor(now / 95) % 2 === 0;
    const pleased = !!this.shakeAt;
    line([cx - 7.5, by + 17.2, cx - 5.5, by + 16.4, cx - 3, by + 17], hair, 0.9);
    line([cx + 3, by + 17, cx + 5.5, by + 16.4, cx + 7.5, by + 17.2], hair, 0.9);
    if(blink){ line([cx - 6.5, by + 21, cx - 5, by + 21.6, cx - 3.5, by + 21], '#2a1d18', 0.7);
               line([cx + 3.5, by + 21, cx + 5, by + 21.6, cx + 6.5, by + 21], '#2a1d18', 0.7); }
    else { ell(cx - 5, by + 20.8, 1.25, 1.55, '#2a1d18'); ell(cx + 5, by + 20.8, 1.25, 1.55, '#2a1d18');
           ell(cx - 4.6, by + 20.3, 0.4, 0.4, 'rgba(255,255,255,.8)'); ell(cx + 5.4, by + 20.3, 0.4, 0.4, 'rgba(255,255,255,.8)'); }
    if(L.glasses){
      g.strokeStyle = L.glasses; g.lineWidth = 0.65;
      g.beginPath(); g.ellipse(cx - 5, by + 21, 3.6, 3, 0, 0, Math.PI * 2); g.stroke();
      g.beginPath(); g.ellipse(cx + 5, by + 21, 3.6, 3, 0, 0, Math.PI * 2); g.stroke();
      line([cx - 1.4, by + 20.6, cx, by + 19.9, cx + 1.4, by + 20.6], L.glasses, 0.6);
    }
    line([cx + 0.2, by + 23.5, cx + 1.4, by + 27, cx - 0.4, by + 27.6], 'rgba(120,70,50,.5)', 0.6);   // nose
    ell(cx - 7, by + 27, 2.2, 1.2, 'rgba(210,110,90,.16)'); ell(cx + 7, by + 27, 2.2, 1.2, 'rgba(210,110,90,.16)');
    if(talking) ell(cx, by + 31, 2.2, 1.3, '#6a2f2a');
    else if(pleased) line([cx - 3, by + 30.4, cx, by + 32.2, cx + 3, by + 30.4], '#8a4038', 0.75);
    else if(L.mood === 'grin') line([cx - 3, by + 30.6, cx, by + 32, cx + 3, by + 30.6], '#8a4038', 0.75);   // he smiles easily
    else line([cx - 2.6, by + 31, cx, by + 31.5, cx + 2.6, by + 31], '#8a4038', 0.75);
    const glint = 0.5 * Math.max(0, Math.sin(T * 0.6) - 0.6) / 0.4;               // now and then, a lens catches the light
    if(L.glasses && glint > 0.02) line([cx + 3, by + 19.4, cx + 4, by + 18.6, cx + 5.2, by + 18.6], `rgba(255,240,210,${glint})`, 0.5);
    // the table, catching the window, with his folder and a glass of water
    const top = g.createLinearGradient(0, 112, 0, 144);
    top.addColorStop(0, '#d9c6ae'); top.addColorStop(0.2, '#a8957f'); top.addColorStop(1, '#4a3e3a');
    g.fillStyle = top; g.fillRect(-20, 112, FW + 40, 50);
    R(-20, 112, FW + 40, 1, '#fde3b8');
    R(cx - 30, 113, 60, 3, 'rgba(255,230,190,.25)');                                 // the window's reflection
    if(this.stand < 0.5){ R(104, 109, 48, 6, '#241e2c'); R(106, 108, 44, 1, '#e8d8c0'); }
    else R(150, 111, 34, 4, '#241e2c');
    R(70, 98, 9, 14, 'rgba(230,240,250,.35)'); R(71, 104, 7, 8, 'rgba(250,230,190,.45)'); R(70, 98, 9, 1, '#fff6e0');
    // the handshake: his arm out of the light, yours out of the foreground; then two pumps
    const sh = this.shakeAt ? Math.max(0, 1 - (now - this.shakeAt) / 900) : 0;
    const pump = Math.sin((now - this.shakeAt) / 1000 * 14) * 3 * sh;
    const youSkin = '#a57c5e', youSleeve = '#1e2436', youCuff = '#b08440';         // you, lit from behind too
    if(this.reach > 0){
      const r = this.reach, arm = (x0, y0, x1, y1, w, col) => { g.strokeStyle = col; g.lineWidth = w;
        g.lineCap = 'round'; g.beginPath(); g.moveTo(x0, y0); g.lineTo(x1, y1); g.stroke(); };
      const mx = 126, my = 104 + pump;
      const hx = cx - 36 + (mx - 4 - (cx - 36)) * r, hy = by + 70 + (my - (by + 70)) * r;
      arm(cx - 30, by + 57, hx - 6, hy, 12, suit); arm(cx - 30, by + 57, hx - 6, hy, 12, 'rgba(0,0,0,.12)');
      g.fillStyle = rim; g.beginPath(); g.ellipse(hx + 1.5, hy - 0.6, 7, 5, 0.15, 0, Math.PI * 2); g.fill();
      R(hx - 9, hy - 4, 4, 8, '#f2efe8');                                            // his cuff
      g.fillStyle = skin; g.beginPath(); g.ellipse(hx + 1.5, hy, 7, 5, 0.15, 0, Math.PI * 2); g.fill();   // his hand
      const yx = 250 + (mx + 14 - 250) * r, yy = 190 + (my + 4 - 190) * r;
      arm(262, 200, yx + 12, yy + 4, 20, youSleeve);
      g.fillStyle = youCuff; g.beginPath(); g.ellipse(yx + 4, yy + 2, 3, 8, -0.3, 0, Math.PI * 2); g.fill();
      g.fillStyle = youSkin; g.beginPath(); g.ellipse(yx - 4, yy + 1, 9, 7, -0.2, 0, Math.PI * 2); g.fill();
      g.strokeStyle = 'rgba(255,217,160,.6)'; g.lineWidth = 0.8; g.beginPath(); g.ellipse(yx - 4, yy + 1, 9, 7, -0.2, Math.PI * 1.1, Math.PI * 1.7); g.stroke();   // light along your knuckles
    } else {
      // your hands, resting on the table
      g.fillStyle = youSkin;
      g.beginPath(); g.ellipse(62, 136, 12, 6, 0.1, 0, Math.PI * 2); g.ellipse(194, 136, 12, 6, -0.1, 0, Math.PI * 2); g.fill();
      g.strokeStyle = 'rgba(255,217,160,.5)'; g.lineWidth = 0.8; g.beginPath(); g.ellipse(62, 136, 12, 6, 0.1, Math.PI * 1.15, Math.PI * 1.85); g.stroke();
      g.beginPath(); g.ellipse(194, 136, 12, 6, -0.1, Math.PI * 1.15, Math.PI * 1.85); g.stroke();
      R(40, 140, 30, 8, youSleeve); R(186, 140, 30, 8, youSleeve);
    }
    // grain and a vignette
    g.setTransform(FS, 0, 0, FS, 0, 0);
    for(let k = 0; k < 220; k++){ g.fillStyle = Math.random() < 0.5 ? 'rgba(255,255,255,.04)' : 'rgba(0,0,0,.06)';
      g.fillRect(Math.random() * FW, Math.random() * FH, 0.4, 0.4); }
    const v = g.createRadialGradient(FW / 2, FH / 2, FH * 0.4, FW / 2, FH / 2, FW * 0.62);
    v.addColorStop(0, 'rgba(0,0,0,0)'); v.addColorStop(1, 'rgba(0,0,0,.5)');
    g.fillStyle = v; g.fillRect(0, 0, FW, FH);
  },

  /* Every frame of the office: in the reveal, you walk out from the lift. */
  step(){
    const dt = Math.min(0.05, Math.max(0, t - this.last)); this.last = t;
    if(!this.on || !this.path.length) return;
    const sp = 1.7 * dt, me = G(player.x, player.y);
    const [tx, ty] = this.path[0], dx = tx - me[0], dy = ty - me[1], d = Math.hypot(dx, dy);
    if(d <= sp){ me[0] = tx; me[1] = ty; this.path.shift(); }
    else { me[0] += dx / d * sp; me[1] += dy / d * sp; }
    [player.x, player.y] = F(me[0], me[1]);
    player.moving = !!this.path.length; player.bob = player.moving ? Math.floor(t * 9) % 2 : 0;
    if(t - (player.lastStep || 0) > 0.36){ player.lastStep = t; SND.step(); }
    if(!this.path.length && this.phase === 'out') this.finish();
  },

  /* The lift: doors shut, the floors count up to 31, a ding, the doors open on the floor. */
  lift(){
    this.phase = 'lift'; cancelAnimationFrame(this.raf);
    const el = document.getElementById('lift');
    const when = `${(S.date || '').toUpperCase()} &nbsp;·&nbsp; 7.12 AM`;
    el.innerHTML = `<div class="shaft"><div class="panel">
        <div class="kick">${when}</div><div class="n">G</div><div class="arrow">&#9650;</div></div>
        <div class="doors"><i class="l"></i><i class="r"></i></div></div>
      <div class="foot"><b>S</b> SKIP</div>`;
    el.className = 'on';
    requestAnimationFrame(() => el.classList.add('vis'));
    this.after(950, () => { this.el.className = ''; this.el.innerHTML = ''; });     // the film, gone under it
    const n = el.querySelector('.n'), shaft = el.querySelector('.shaft');
    this.after(900, () => { shaft.classList.add('shut'); SND.doors(1.0); });
    this.after(2100, () => {
      SND.hum(4.6);
      let f = 1;
      const tick = () => { if(!this.on || this.phase !== 'lift') return;
        n.textContent = f; if(f++ < 31) this.timers.push(setTimeout(tick, 60 + f * f * 0.12)); };
      tick();
    });
    this.after(6900, () => {
      SND.ding(); n.textContent = '31'; el.querySelector('.arrow').style.visibility = 'hidden';
      // behind the closed doors the floor is set out, whole, with you at the lifts
      [player.x, player.y] = F(19.2, 8.55);
      CAM.tz = 1; CAM.ready = false;
    });
    this.after(7900, () => { el.classList.add('open'); shaft.classList.remove('shut'); SND.doors(1.1); });
    this.after(9300, () => { el.classList.remove('vis'); this.reveal(); });
    this.after(10300, () => { el.className = ''; el.innerHTML = ''; });
  },

  /* The floor whole, then the camera eases in on you, and you step out to meet him. */
  reveal(){
    this.phase = 'reveal';
    const t0 = performance.now(), dur = 2800;
    const ease = () => {
      if(!this.on) return;
      const u = Math.min(1, (performance.now() - t0) / dur), e = u * u * (3 - 2 * u);
      CAM.tz = 1 + (ZOOM - 1) * e;
      if(u < 1) requestAnimationFrame(ease);
    };
    this.after(1400, () => { requestAnimationFrame(ease);
      this.phase = 'out'; this.path = [[18.9, 8.65], [15.3, 8.6], [15.0, 5.6]]; });
  },

  finish(){
    if(!this.on) return;
    this.on = false; this.phase = '';
    for(const id of this.timers) clearTimeout(id);
    this.timers = []; this.path = []; this.typing = false; clearTimeout(this.typer); cancelAnimationFrame(this.raf); CAM.tz = ZOOM;
    for(const id of ['lift', 'film']){ const el = document.getElementById(id); if(el){ el.className = ''; el.innerHTML = ''; } }
    // The cutscene stood in for the set-up cards, so both parts of the morning are marked.
    const mark = part => jfetch('/api/intro', {method: 'POST', headers: {'Content-Type': 'application/json'},
                                               body: JSON.stringify({part})}).then(r => r.json());
    mark('intro').then(() => mark('scene')).then(st => { if(st && !st.error) S = st; }).catch(() => {});
    if(this.done) this.done();
  },

  /* S skips the whole of it: you are put off the lift, as TOUR expects. */
  skip(){
    [player.x, player.y] = F(15.0, 5.6); CAM.ready = false;
    this.finish();
  },

  key(e){
    const k = e.key.toLowerCase();
    e.preventDefault();
    if(k === 's' || k === '`') this.skip();
    else if((k === 'enter' || k === ' ' || k === 'e') && this.phase === 'film' && this.waiting){
      if(this.typing) this.typeAll(); else this.next();
    }
  },
};

/* --------------------------------------------------------------- the frame */
/* Walls down: how far each tall thing in front of you is cut, 0 standing to 1 down.
   Kept per item, so the cut eases over a few frames; people are never cut. */
const CUT = 7;                         // the stub left standing, in the same units as WALL
const CUTS = new WeakMap();
function cutLevel(it, hidden){
  const was = CUTS.get(it) || 0, now = was + ((hidden ? 1 : 0) - was) * 0.2;
  const v = Math.abs(now - (hidden ? 1 : 0)) < 0.01 ? (hidden ? 1 : 0) : now;
  CUTS.set(it, v);
  return v;
}
let PFACE = 's';
let KEY = '', BASE = null, GLOW = null, ITEMS = null, STATIC = null, PLATES = [], YOU = null, SPAWNED = false;

function build(){
  STATIC = scenery();
  for(const n of S.npcs){ const st = SEAT[n.key]; if(st) STATIC.push(seated(st[0], st[1], st[2], dressed(n))); }
  if(S.boss && !TOUR.on) STATIC.push(seated(SEAT.ferrance[0], SEAT.ferrance[1], 's', dressed(S.boss)));   // TOUR: up and walking
  if(S.cohead) STATIC.push(seated(SEAT.kamensky[0], SEAT.kamensky[1], 's', dressed(S.cohead)));
  SOLIDS = [];
  for(const it of STATIC){
    if(it.solid) SOLIDS.push(it.solid);
    if(!it.person) for(const [x, y, w, d] of it.boxes) SOLIDS.push([x, y, x + w, y + d]);
  }
}
function rebuild(h, phase, weather){
  BASE = worldCanvas(KB);
  const g = BASE.getContext('2d');
  g.fillStyle = '#3a2e44'; g.fillRect(WR.x, WR.y, WR.w, WR.h);      // the ceiling's shadow
  walls(g, phase, weather);
  const rugs = [[[1.3, 6.2, 4.7, 10.0], '#c98ab8'], [[14.1, 0.5, 16.2, 3.2], '#c4a0cc'], [[17.2, 0.5, 19.6, 3.2], '#c4a0cc'],
                [[22.5, 7.6, 27.5, 10.8], '#c98ab8']];
  const floor = gg => { drawCarpet(gg); for(const [[x0, y0, x1, y1], col] of rugs) poly(gg, [P(x0, y0), P(x1, y0), P(x1, y1), P(x0, y1)], col); };
  floor(g);
  const sn = sun(h, weather);
  if(sn){
    // the floor in sun: the carpet warmed
    g.save(); g.globalCompositeOperation = 'screen'; g.globalAlpha = 0.32 * sn.strength; poly(g, floorPoly(), sn.col); g.restore();
    // the floor in shade: the carpet pulled towards dusty violet, laid over where shade falls
    const sh = worldCanvas(KB), l = sh.getContext('2d');
    floor(l);
    l.save(); l.globalAlpha = 0.5; poly(l, floorPoly(), shadeOf(phase, weather, sn)); l.restore();
    l.save(); l.setTransform(1, 0, 0, 1, 0, 0); l.globalCompositeOperation = 'destination-in';
    l.filter = 'blur(' + (0.7 * KB) + 'px)'; l.drawImage(shadowMask(sn, STATIC), 0, 0); l.restore();
    g.save(); g.globalAlpha = 0.6 + 0.4 * sn.strength; g.setTransform(1, 0, 0, 1, 0, 0); g.drawImage(sh, 0, 0); g.restore();
  } else {
    g.save(); g.globalAlpha = phase === 'night' ? 0.6 : 0.45; poly(g, floorPoly(), shadeOf(phase, weather, sn)); g.restore();
  }
  BASE.sun = sn;
  tint(g, phase, weather);
  const lamps = PENDANTS.map(([x, y]) => [x, y, 26, '#7a4e22']);
  for(const it of STATIC) if(it.lamp) lamps.push([it.lamp[0], it.lamp[1], it.lamp[2], '#8a5a1c']);
  GLOW = glows(phase, weather, lamps);
}

window.isoDraw = function(){
  if(!S) return;
  const h = skyHour(), phase = skyPhase(h), weather = skyWeather();
  TOUR.step(); SCENE.step();            // first: either may clear STATIC when it ends
  if(!STATIC) build();
  isoPlace();
  if(!SPAWNED){ [player.x, player.y] = F(15.0, 5.6); SPAWNED = true; }     // off the lift
  const key = Math.round(h * 10) + '|' + weather;
  if(key !== KEY){ KEY = key; rebuild(h, phase, weather); }
  { const [pgx0, pgy0] = G(player.x, player.y); follow(P(pgx0, pgy0, 12)); }
  ctx.fillStyle = '#1b1722'; ctx.fillRect(0, 0, W, H);
  const world = (fn) => { ctx.save(); ctx.scale(CAM.z, CAM.z); ctx.translate(-CAM.x, -CAM.y); fn(); ctx.restore(); };
  world(() => { ctx.drawImage(BASE, WR.x, WR.y, WR.w, WR.h); rainOnGlass(ctx, weather); });
  SND.weather(weather);                  // the rain you can hear, when the sky says rain

  const [pgx, pgy] = G(player.x, player.y);
  // Which way you face: from the keys you hold, not from how far you moved, so it
  // cannot flicker. One key moves you along both floor axes at once (a tie), and a wall
  // that stops one axis would swap the winner every frame. On a diagonal you keep the
  // facing you had if it is one of the two directions held.
  if(player.moving && typeof keys !== 'undefined'){
    const k = c => keys[c[0]] || keys[c[1]];
    const sx = (k(['arrowright', 'd']) ? 1 : 0) - (k(['arrowleft', 'a']) ? 1 : 0);
    const sy = (k(['arrowdown', 's']) ? 1 : 0) - (k(['arrowup', 'w']) ? 1 : 0);
    const h = sx > 0 ? 'e' : sx < 0 ? 'w' : null, v = sy > 0 ? 's' : sy < 0 ? 'n' : null;
    if(h && v){ if(PFACE !== h && PFACE !== v) PFACE = v; }
    else if(h || v) PFACE = h || v;
  }
  const walk = player.moving ? t * 9 : undefined;
  const dyn = [item(pgx + pgy, [], g => {
    const [sx, sy] = P(pgx, pgy, 0);
    // a soft shadow under you, darker at the middle, so you stand on the floor
    const sh = g.createRadialGradient(sx, sy, 0, sx, sy, 6);
    sh.addColorStop(0, 'rgba(30,20,40,.45)'); sh.addColorStop(1, 'rgba(30,20,40,0)');
    g.save(); g.fillStyle = sh; g.beginPath(); g.ellipse(sx, sy, 6, 3, 0, 0, Math.PI * 2); g.fill(); g.restore();
    // a thin dark outline: the figure in one colour, nudged a hair each way, then you on top
    const ink = '#1c1626', you = {shirt: '#e0a93b', hair: '#241a12', skin: '#e0b78f', trousers: '#2b3350'};
    const sil = {shirt: ink, hair: ink, skin: ink, trousers: ink};
    for(const [ox, oy] of [[-0.45, 0], [0.45, 0], [0, -0.45], [0, 0.45]]){
      g.save(); g.translate(ox, oy); standingBody(g, pgx, pgy, sil, PFACE, 0, walk); g.restore(); }
    const [hx, hy] = standingBody(g, pgx, pgy, you, PFACE, 0, walk);
    const hop = Math.sin(t * 4) > 0 ? 0 : 0.8;
    poly(g, [[hx - 2, hy - 4 + hop], [hx + 2, hy - 4 + hop], [hx, hy - 1.2 + hop]], C.gold);
    const [ux, uy] = onScreen([hx, hy]);
    YOU = {x: ux, top: uy, at: [pgx, pgy]};
  })];
  if(TOUR.on) dyn.push(TOUR.draw());
  if(S.intern){
    const n = dressed(S.intern), [ix, iy] = SEAT.intern;
    dyn.push(item(ix + iy, [], g => {
      const head = standingBody(g, ix, iy, n, 'e', Math.floor(t * 1.3) % 2);
      box(g, ix + 0.22, iy - 0.05, 0.06, 0.24, 12, 3, '#f6f2ea');
      PLATES.push({n, at: [ix, iy], head});
    }));
  }
  const all = STATIC.concat(dyn).sort((a, b) => a.key - b.key);
  if(!ITEMS || ITEMS.width !== Math.ceil(W * K)) ITEMS = canvas(W, H);   // W follows the window
  const f = ITEMS.getContext('2d');
  f.setTransform(1, 0, 0, 1, 0, 0); f.clearRect(0, 0, ITEMS.width, ITEMS.height);
  f.setTransform(K * CAM.z, 0, 0, K * CAM.z, -CAM.x * K * CAM.z, -CAM.y * K * CAM.z);
  PLATES = [];
  boardBars(f);
  // Walls down, as The Sims does it: anything tall standing between the camera and you
  // (a pillar, a glass partition, the lifts) is cut down to a stub a little above the
  // floor, with a faint ghost of the rest, so you never lose yourself behind it. The cut
  // eases in and out rather than snapping. Only height is cut; nothing is moved.
  const myKey = pgx + pgy, foot = P(pgx, pgy, 0), head = P(pgx, pgy, 27);
  const me0 = [foot[0] - 7, head[1] - 3, foot[0] + 7, foot[1] + 4];          // you on screen, with a margin
  const tall = it => it.boxes.concat(it.solid ? [[it.solid[0], it.solid[1], it.solid[2] - it.solid[0],
                                                  it.solid[3] - it.solid[1], 0, GLASS]] : [])
                             .filter(([, , , , z0, h]) => z0 + h >= 18);
  const hides = it => {
    if(it.key <= myKey || it.person) return false;
    for(const [x, y, w, d, z0, h] of tall(it)){
      const pts = [[x, y], [x + w, y], [x + w, y + d], [x, y + d]].flatMap(([a, b]) => [P(a, b, z0), P(a, b, z0 + h)]);
      const xs = pts.map(q => q[0]), ys = pts.map(q => q[1]);
      if(Math.max(...xs) > me0[0] && Math.min(...xs) < me0[2] && Math.max(...ys) > me0[1] && Math.min(...ys) < me0[3]) return true;
    }
    return false;
  };
  const stub = (g, it) => {                       // the part of each tall box below the cut
    g.beginPath();
    for(const [x, y, w, d, z0, h] of tall(it)){
      if(z0 >= CUT) continue;
      const base = [[x, y], [x + w, y], [x + w, y + d], [x, y + d]];
      const q = hull(base.map(([a, b]) => P(a, b, z0)).concat(base.map(([a, b]) => P(a, b, Math.min(z0 + h, CUT)))));
      g.moveTo(q[0][0], q[0][1]); for(const r of q.slice(1)) g.lineTo(r[0], r[1]); g.closePath();
    }
  };
  // What E reaches: a soft gold ring on the floor at it, under everything else
  const busy = dialog || TOUR.on || SCENE.on;
  const reach = busy ? null : (() => {
    const p = nearestPerson(); if(p){ const st = seatOf(p); if(st) return {at: [st[0], st[1]], z: 26}; }
    const s = nearest(); if(s && SPOT[s.key]) return {at: SPOT[s.key], z: 30};
    return null;
  })();
  if(reach){
    const [rx, ry] = P(reach.at[0], reach.at[1], 0), pulse = 0.75 + 0.25 * Math.sin(t * 3);
    const rg = f.createRadialGradient(rx, ry, 0, rx, ry, 9);
    rg.addColorStop(0, `rgba(240,190,80,${0.38 * pulse})`); rg.addColorStop(1, 'rgba(240,190,80,0)');
    f.save(); f.fillStyle = rg; f.beginPath(); f.ellipse(rx, ry, 9, 4.5, 0, 0, Math.PI * 2); f.fill();
    f.strokeStyle = `rgba(240,190,80,${0.7 * pulse})`; f.lineWidth = 0.6;
    f.beginPath(); f.ellipse(rx, ry, 6, 3, 0, 0, Math.PI * 2); f.stroke(); f.restore();
  }
  for(const it of all){
    const lv = it.boxes.length || it.solid ? cutLevel(it, hides(it)) : 0;
    if(lv < 0.01){ it.draw(f); continue; }
    f.save(); f.globalAlpha = 1 - 0.85 * lv; it.draw(f); f.restore();          // the ghost of the whole
    f.save(); stub(f, it); f.clip(); f.globalAlpha = lv; it.draw(f); f.restore();   // the stub, solid
  }
  pendants(f, phase);
  tint(f, phase, weather);
  ctx.drawImage(ITEMS, 0, 0, W, H);
  if(reach) world(() => {                        // and a small gold chevron bobbing over it
    const [mx, my] = P(reach.at[0], reach.at[1], reach.z), bob = Math.sin(t * 4) * 0.9;
    const cx = mx, cy = my;
    poly(ctx, [[cx - 2.4, cy - 4 + bob], [cx + 2.4, cy - 4 + bob], [cx, cy - 0.8 + bob]], '#1c1626');
    poly(ctx, [[cx - 1.8, cy - 3.6 + bob], [cx + 1.8, cy - 3.6 + bob], [cx, cy - 1.2 + bob]], C.gold);
  });
  world(() => { ctx.globalCompositeOperation = 'screen'; ctx.drawImage(GLOW, WR.x, WR.y, WR.w, WR.h); });
  if(FLASH > 0){ ctx.save(); ctx.globalAlpha = Math.min(0.18, FLASH); ctx.fillStyle = '#e8eeff'; ctx.fillRect(0, 0, W, H); ctx.restore(); }   // the room lights up with it

  // Only what is right next to you is named; the prompt names the one you would use.
  const near = nearest(), who = nearestPerson(), me = [pgx, pgy];
  const named = who ? who.key : '';
  for(const p of PLATES){
    if(p.n.key === named || tileDist(me, p.at) > 2.6) continue;
    const [hx, hy] = onScreen(p.head);
    nameplate({...p.n, x: hx, y: hy + 28, name: p.n.plate || p.n.name});
  }
  // Pulled back with Z, every station is named, so the floor reads as a map of the work.
  if(CAM.z < 1.3 && !dialog) for(const s of S.stations){
    const sp = SPOT[s.key]; if(!sp) continue;
    const [lx, ly] = onScreen(P(sp[0], sp[1], 30));
    stationLabel({...s, x: lx, y: ly - (LABEL_TOP[s.kind] || -50)}, near && near.key === s.key);
  }
  if(CHAT.who && !dialog){
    const w = CHAT.who, plate = PLATES.find(p => p.n.key === w.key);
    if(plate && tileDist(me, plate.at) < 5){ const [hx, hy] = onScreen(plate.head);
      CHAT.who = {...w, x: hx, y: hy + 40}; drawChatter(); CHAT.who = w; }
  }
  if((who || near) && !dialog && YOU && !TOUR.on && !SCENE.on){
    const fl = who && S.floor[who.key];
    const lbl = who ? '[E] TALK TO ' + fl.name.split(' ')[0].toUpperCase() + (fl.talked ? ' · SPOKE TODAY' : '')
              : '[E] ' + (near.key === 'board' ? 'THE SCREEN' : near.key === 'exit' ? 'END THE DAY' : near.name.toUpperCase());
    setFont(); const w = ctx.measureText(lbl).width;
    const x = Math.max(2, Math.min(W - w - 10, YOU.x - w / 2 - 4)), y = Math.max(30, YOU.top - 17);
    px(x, y, w + 8, 12, C.panel2); px(x, y, w + 8, 1, C.gold);
    text(lbl, x + 4, y + 2, C.gold);
  }
  if(CASE){
    // Just above the key line (#hint), which now has a solid backing and would cover a
    // label drawn in the last rows. Measured each frame: the line wraps on a narrow window.
    const l = CASE.id + ' ' + CASE.name;
    let ly = H - 14;
    const hb = document.getElementById('hint'), cr = cv.getBoundingClientRect();
    // Not offsetParent: it is always null for a fixed element, which #hint is.
    if(hb && getComputedStyle(hb).display !== 'none' && cr.height){
      const top = (hb.getBoundingClientRect().top - cr.top) * H / cr.height;
      ly = Math.min(ly, Math.floor(top) - 16);
    }
    px(6, ly, Math.min(W - 12, CW * (l.length + 1) + 6), 12, 'rgba(10,15,30,.75)');
    text(l, 9, ly + 2, C.mute);
  }
};
})();
