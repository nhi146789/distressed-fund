/* The desk, close up (the default when you sit down; ?nodesk skips it).

   Pressing E at your own desk sits you down in front of four screens, a phone and a
   notepad before the full terminal opens. Each screen is a door to one terminal screen:
   the board of names, the name you are on, your book, and your messages. They show only
   what can be read at a glance — a mark, a count, a headline — never a table to study:
   the reading happens in the terminal, one click or one key away.

   Drawn to sit with the isometric floor: dusty pink wall, a window whose sky follows
   skyHour and the market's weather, warm light wood, and the screens lighting the desk.
   The outer screens are angled in towards you, drawn in true perspective strip by strip.

   Like iso.js this adds no behaviour. Everything shown comes from S, the state the top
   bar reads: marks, your own counts of work, the tape. Nothing here is gated, so nothing
   here may carry an answer. */
(function(){
'use strict';

const FONT = 'ui-monospace, "SF Mono", Menlo, monospace';
const K = ISO_K;
const COL = {
  wall: '#d4aaa6', wallLo: '#b98f8f', trim: '#e6c7c0', mull: '#efe4dc',
  wood: '#d9b48a', woodHi: '#e8c79f', woodLo: '#b98d62', woodEdge: '#8f6845', knee: '#2a2030',
  bezel: '#16181d', screen: '#060a15', head: '#e0a93b', ink: '#e8e6df', mute: '#8a93ad',
  dim: '#4d5670', faint: '#222b44', bar: '#0e1529',
};

/* Drawing helpers that take the context, so the screens can be drawn off-canvas. */
const R = (g, x, y, w, h, c) => { g.fillStyle = c; g.fillRect(x, y, w, h); };
function T(g, s, x, y, c, size = 5, bold = false, align = 'left'){
  g.font = (bold ? '600 ' : '') + size + 'px ' + FONT;
  g.fillStyle = c; g.textAlign = align; g.textBaseline = 'top';
  g.fillText(s, x, y); g.textAlign = 'left';
}
function fitT(g, s, w, size, bold){
  g.font = (bold ? '600 ' : '') + size + 'px ' + FONT;
  if(g.measureText(s).width <= w) return s;
  while(s.length > 1 && g.measureText(s + '…').width > w) s = s.slice(0, -1);
  return s + '…';
}
function rrect(g, x, y, w, h, r){
  g.beginPath(); g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r);
  g.arcTo(x + w, y + h, x, y + h, r); g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r);
  g.closePath();
}
function poly(g, pts, c){ g.fillStyle = c; g.beginPath(); pts.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.closePath(); g.fill(); }
function shadow(g, cx, cy, rx, ry, a = 0.22){
  g.save(); g.fillStyle = `rgba(60,30,20,${a})`; g.beginPath(); g.ellipse(cx, cy, rx, ry, 0, 0, Math.PI * 2); g.fill(); g.restore();
}

const DESK = window.DESK = {on: false, hover: -1, boxes: [], t: 0};
function current(){ return S && (S.screen.find(r => r.id === S.current) || S.screen[0]); }

/* What each thing on the desk opens. */
const DOORS = [
  {k: '1', label: 'The screen',   sub: 'every name, its mark and your work',     go: () => ['SCRN']},
  {k: '2', label: 'This name',    sub: 'the one page on the name you are on',    go: () => ['DES', S.current]},
  {k: '3', label: 'The book',     sub: 'positions, NAV and closed cases',        go: () => ['PORT']},
  {k: '4', label: 'Messages',     sub: 'mail, and anything waiting on you',      go: () => ['MSG']},
  {k: 'P', label: 'The phone',    sub: 'a decision on the clock, if one is in',  go: () => [S.decision ? 'DEC' : 'MSG']},
  {k: 'W', label: 'The week',     sub: 'half-days, late nights, what to spend',  go: () => ['WEEK']},
  {k: 'E', label: 'The terminal', sub: 'the full terminal',                      go: () => ['SCRN']},
];

DESK.open = () => { DESK.on = true; document.body.classList.add('desk'); DESK.hover = -1; SND.init(); SND.inside(true); SND.screen(); };
DESK.close = () => { DESK.on = false; document.body.classList.remove('desk'); cv.style.cursor = ''; SND.inside(false); SND.close(); };
function use(i){
  const d = DOORS[i]; if(!d) return;
  const [fn, id] = d.go();
  SND.fill(); cv.style.cursor = '';
  termOpen(fn, id);
}

/* ------------------------------------------------------------- the four screens
   Each draws into its own small canvas at the office's resolution, which is then laid
   on the desk flat or turned in perspective. */
const P = 5;   // padding inside a screen
function header(g, w, n, code, right){
  R(g, 0, 0, w, 11, COL.bar);
  rrect(g, P - 1, 2.5, 7, 6, 1.2); g.fillStyle = '#1f2a48'; g.fill();
  T(g, n, P + 2.5, 3.2, COL.mute, 4.5, true, 'center');
  T(g, code, P + 9, 3, COL.head, 5, true);
  if(right) T(g, fitT(g, right, w - 40, 4.5), w - P, 3.2, COL.mute, 4.5, false, 'right');
}
function pips(g, x, y, n, of = 6){
  for(let i = 0; i < of; i++){ R(g, x + i * 3.6, y, 2.6, 2.6, i < n ? COL.head : COL.faint); }
}
function big(g, label, value, y, col = COL.ink){
  T(g, label, P, y, COL.dim, 4.2, true);
  T(g, value, P - 0.5, y + 5.5, col, 14, true);
}

function scrBoard(g, w, h){
  header(g, w, '1', 'SCRN', S.screen.length + ' names');
  T(g, 'NAME', P, 15, COL.dim, 4, true); T(g, 'WORK', P + 26, 15, COL.dim, 4, true);
  T(g, 'MARK', w - P, 15, COL.dim, 4, true, 'right');
  const rows = S.screen.slice(0, Math.floor((h - 24) / 7.4));
  rows.forEach((r, i) => {
    const y = 22 + i * 7.4, me = r.id === S.current;
    if(me){ rrect(g, 2, y - 1.4, w - 4, 7, 1.5); g.fillStyle = '#18223f'; g.fill(); R(g, 2, y - 1.4, 1.2, 7, COL.head); }
    T(g, r.id, P, y, me || r.done ? COL.ink : COL.mute, 5, me);
    pips(g, P + 26, y + 1.4, Math.min(6, r.done));
    T(g, r.px.toFixed(1), w - P, y, COL.ink, 5, false, 'right');
  });
}
function scrName(g, w, h){
  const r = current();
  header(g, w, '2', 'DES', r ? r.id : '');
  if(!r) return;
  T(g, fitT(g, r.name, w - 2 * P, 6.5, true), P, 16, COL.ink, 6.5, true);
  T(g, fitT(g, [r.sector, r.stage].filter(Boolean).join(' · '), w - 2 * P, 4.4), P, 25, COL.mute, 4.4);
  big(g, 'MARK', r.px.toFixed(1), 38);
  T(g, 'WORK DONE', P, h - 17, COL.dim, 4.2, true);
  pips(g, P, h - 10, Math.min(6, r.done));
  if(r.approved) T(g, 'IC $' + r.approved + 'M', w - P, h - 11, COL.head, 5, true, 'right');
}
function scrBook(g, w, h){
  header(g, w, '3', 'PORT', S.rank);
  big(g, 'CAPITAL', '$' + S.capital.toFixed(1) + 'M', 16);
  [['Standing', S.standing], ['Street', S.street], ['Credibility', S.credibility]].forEach(([l, v], i) => {
    const y = 39 + i * 7.6;
    T(g, l, P, y, COL.mute, 4.6);
    T(g, String(Math.round(v)), w - P, y, COL.ink, 4.6, true, 'right');
    R(g, P, y + 5.8, w - 2 * P, 0.4, COL.faint);
  });
  if(S.next_rank){
    T(g, 'TO ' + S.next_rank[0].toUpperCase(), P, h - 15, COL.dim, 4.2, true);
    rrect(g, P, h - 8, w - 2 * P, 3, 1.5); g.fillStyle = COL.faint; g.fill();
    rrect(g, P, h - 8, Math.max(3, (w - 2 * P) * Math.min(1, S.progress)), 3, 1.5); g.fillStyle = COL.head; g.fill();
  }
}
function scrMail(g, w, h){
  header(g, w, '4', 'MSG', S.parked ? S.parked + ' parked' : '');
  big(g, 'UNREAD', String(S.unread), 16, S.unread ? COL.ink : COL.mute);
  if(S.decision){
    const c = S.decision.left <= 2 ? C.red : COL.head;
    T(g, S.decision.case + ' DECISION', w - P, 18, c, 4.4, true, 'right');
    T(g, S.decision.left + ' desk days', w - P, 24, c, 4.4, false, 'right');
  }
  // The tape, rolling up: the same lines as the ticker along the top.
  const top = 42, lines = S.ticker || [], lh = 7.2;
  R(g, P, top - 3, w - 2 * P, 0.4, COL.faint);
  if(!lines.length) return;
  g.save(); g.beginPath(); g.rect(0, top, w, h - top - 2); g.clip();
  const off = (DESK.t * 3.5) % (lines.length * lh);
  for(let i = 0; i < lines.length * 2; i++){
    const y = top + i * lh - off;
    if(y < top - lh || y > h) continue;
    T(g, fitT(g, lines[i % lines.length], w - 2 * P, 4.4), P, y, COL.mute, 4.4);
  }
  g.restore();
}
const SCREENS = [scrBoard, scrName, scrBook, scrMail];

/* Something going on, for the look only: each screen's command line types a few
   commands at its own pace, a clock runs, and a faint scan line drifts down the glass.
   None of it is data, so none of it can say anything about a name. */
const TYPED = [['SCRN', 'SCRN SORT WORK', 'WEEK'], ['DES', 'FIL', 'CAP', 'NEWS'],
               ['PORT', 'PERF', 'CAL'], ['MSG', 'MACRO', 'DEC']];
function life(g, w, h, i){
  const t = DESK.t + i * 2.7, y = h - 7;
  R(g, 0, y, w, 7, '#0a1022'); R(g, 0, y, w, 0.4, COL.faint);
  // The command being typed: a character every 0.12s, held, then cleared.
  const list = TYPED[i], cyc = 4.2, n = Math.floor(t / cyc) % list.length, u = t % cyc;
  const cmd = list[n].slice(0, Math.max(0, Math.floor((u - 0.4) / 0.12)));
  const shown = u > cyc - 0.5 ? '' : cmd;
  T(g, '>', P, y + 1.6, COL.head, 4.4, true);
  T(g, shown, P + 4.5, y + 1.6, COL.ink, 4.4);
  g.font = '4.4px ' + FONT;
  if(Math.floor(DESK.t * 2.4 + i) % 2 === 0) R(g, P + 4.8 + g.measureText(shown).width, y + 1.6, 2.2, 4, COL.ink);
  // A clock, and a small light that flickers like a feed coming in.
  const d = new Date(), clock = [d.getHours(), d.getMinutes(), d.getSeconds()].map(v => String(v).padStart(2, '0')).join(':');
  T(g, clock, w - P, y + 1.6, COL.mute, 4.4, false, 'right');
  g.font = '4.4px ' + FONT;
  const lx = w - P - g.measureText(clock).width - 4.5;
  const on = Math.sin(DESK.t * (5 + i * 1.3)) + Math.sin(DESK.t * (2.1 + i)) > 0.4;
  R(g, lx, y + 2.6, 2, 2, on ? COL.head : COL.faint);
  // The scan line, slow, and a different place on each screen.
  const sy = ((DESK.t * 9 + i * 23) % (h + 20)) - 10;
  const sg = g.createLinearGradient(0, sy - 6, 0, sy + 6);
  sg.addColorStop(0, 'rgba(140,170,255,0)'); sg.addColorStop(0.5, 'rgba(140,170,255,0.05)'); sg.addColorStop(1, 'rgba(140,170,255,0)');
  g.fillStyle = sg; g.fillRect(0, sy - 6, w, 12);
}

const OFF = [0, 1, 2, 3].map(() => document.createElement('canvas'));
function paintScreen(i, w, h){
  const c = OFF[i], cw = Math.ceil(w * K), ch = Math.ceil(h * K);
  if(c.width !== cw || c.height !== ch){ c.width = cw; c.height = ch; }
  const g = c.getContext('2d');
  g.setTransform(K, 0, 0, K, 0, 0);
  // The bezel, the glass and the picture.
  g.clearRect(0, 0, w, h);
  rrect(g, 0, 0, w, h, 2.5); g.fillStyle = COL.bezel; g.fill();
  const b = 2.2;
  g.save(); g.translate(b, b);
  const iw = w - 2 * b, ih = h - 2 * b - 2.5;
  R(g, 0, 0, iw, ih, COL.screen);
  g.beginPath(); g.rect(0, 0, iw, ih); g.clip();
  SCREENS[i](g, iw, ih - 7);
  life(g, iw, ih, i);
  // A faint sheen across the glass.
  const sh = g.createLinearGradient(0, 0, iw * 0.7, ih);
  sh.addColorStop(0, 'rgba(255,255,255,0.06)'); sh.addColorStop(0.45, 'rgba(255,255,255,0)');
  g.fillStyle = sh; g.fillRect(0, 0, iw, ih);
  g.restore();
  R(g, w / 2 - 1.5, h - 2, 3, 0.8, '#3a3f4a');   // the power light's strip
  return c;
}
/* Lay a screen on the desk. turn is -1 (left screen, angled in), 0 flat, or 1. The outer
   edge comes towards you and is drawn taller, strip by strip, which canvas cannot do with
   one transform. */
function layScreen(src, x, y, w, h, turn){
  if(!turn){ ctx.drawImage(src, x, y, w, h); return [[x, y], [x + w, y], [x + w, y + h], [x, y + h]]; }
  const squeeze = 0.84, near = 1.1, strips = 48, sw = src.width / strips, cy = y + h / 2;
  const dw = w * squeeze;
  const x0 = turn < 0 ? x + (w - dw) : x;
  for(let s = 0; s < strips; s++){
    const u = (s + 0.5) / strips;
    // Turned in towards you, so the outer edge is the nearer one and stands taller.
    const k = turn < 0 ? near + (1 - near) * u : 1 + (near - 1) * u;
    const hh = h * k;
    ctx.drawImage(src, s * sw, 0, sw + 0.5, src.height, x0 + dw * s / strips, cy - hh / 2, dw / strips + 0.3, hh);
  }
  const hl = h * (turn < 0 ? near : 1), hr = h * (turn < 0 ? 1 : near);
  return [[x0, cy - hl / 2], [x0 + dw, cy - hr / 2], [x0 + dw, cy + hr / 2], [x0, cy + hl / 2]];
}

/* ------------------------------------------------------------------ the room */
function sky(x, y, w, h){
  const phase = skyPhase(skyHour()), wx = skyWeather(), stops = PHASES[phase];
  const grey = GREY[wx] || 0;
  const g = ctx.createLinearGradient(0, y, 0, y + h);
  stops.forEach((s, i) => g.addColorStop(i / 2, mix(s, '#7d8494', grey * (phase === 'night' ? 0.3 : 0.8))));
  ctx.fillStyle = g; ctx.fillRect(x, y, w, h);
  // The city across the street: a fixed skyline, lit windows after dark.
  const lit = phase === 'night' || phase === 'dusk' || phase === 'dawn';
  let bx = x - 4, n = 0;
  while(bx < x + w){
    const seed = Math.sin(++n * 91.7) * 1e4, r = seed - Math.floor(seed);
    const bw = 14 + r * 22, bh = 18 + ((r * 7.3) % 1) * (h * 0.55);
    const shade = phase === 'day' ? mix('#8aa0bc', '#9aa3b2', grey) : mix('#1a2238', '#2a2f3c', grey);
    R(ctx, bx, y + h - bh, bw, bh, shade);
    if(lit) for(let wy = y + h - bh + 4; wy < y + h - 3; wy += 5)
      for(let wxx = bx + 3; wxx < bx + bw - 3; wxx += 4){
        const q = Math.sin(wxx * 12.9 + wy * 78.2) * 4e4; if(q - Math.floor(q) < 0.32) R(ctx, wxx, wy, 1.6, 2, '#f2c46a');
      }
    bx += bw + 2;
  }
  if(wx === 'rain' || wx === 'storm'){
    ctx.save(); ctx.strokeStyle = 'rgba(220,230,255,0.25)'; ctx.lineWidth = 0.5; ctx.beginPath();
    for(let i = 0; i < (wx === 'storm' ? 70 : 40); i++){
      const rx = x + ((i * 37.3 + DESK.t * 60) % w), ry = y + ((i * 53.1 + DESK.t * 140) % h);
      ctx.moveTo(rx, ry); ctx.lineTo(rx - 1.2, ry + 5);
    }
    ctx.stroke(); ctx.restore();
  }
}

function room(){
  const top = 28;
  // The wall, with a wide window cut into it.
  const wg = ctx.createLinearGradient(0, top, 0, 172);
  wg.addColorStop(0, COL.wall); wg.addColorStop(1, COL.wallLo);
  ctx.fillStyle = wg; ctx.fillRect(0, top, W, 150);
  const wx = 14, wy = top + 6, ww = W - 28, wh = 98;
  sky(wx, wy, ww, wh);
  // Mullions and the frame.
  const panes = Math.max(3, Math.round(ww / 120));
  for(let i = 0; i <= panes; i++) R(ctx, wx + i * ww / panes - 1.5, wy, 3, wh, COL.mull);
  R(ctx, wx - 2, wy - 2, ww + 4, 3, COL.mull); R(ctx, wx - 4, wy + wh, ww + 8, 4, COL.trim);
  R(ctx, wx - 4, wy + wh + 4, ww + 8, 1.2, 'rgba(90,50,50,.25)');
  // Daylight from the window falls across the wall below it.
  const ph = skyPhase(skyHour());
  if(ph === 'day' || ph === 'dusk' || ph === 'dawn'){
    ctx.save(); ctx.globalCompositeOperation = 'soft-light'; ctx.globalAlpha = 0.4;
    const lg = ctx.createLinearGradient(0, wy + wh, 0, 172);
    lg.addColorStop(0, ph === 'day' ? '#fff4e0' : '#ffb070'); lg.addColorStop(1, 'rgba(0,0,0,0)');
    ctx.fillStyle = lg; ctx.fillRect(0, wy + wh, W, 172 - wy - wh); ctx.restore();
  }
}

function desk(){
  const y0 = 160, y1 = 236;
  poly(ctx, [[-10, y0], [W + 10, y0], [W + 40, y1], [-40, y1]], COL.wood);
  // A gentle sheen towards the back and a few grain lines.
  const g = ctx.createLinearGradient(0, y0, 0, y1);
  g.addColorStop(0, COL.woodHi); g.addColorStop(0.5, 'rgba(0,0,0,0)'); g.addColorStop(1, 'rgba(90,55,30,0.12)');
  ctx.fillStyle = g; ctx.fillRect(0, y0, W, y1 - y0);
  ctx.save(); ctx.strokeStyle = 'rgba(150,105,65,0.16)'; ctx.lineWidth = 0.5;
  for(let i = 0; i < 9; i++){ const yy = y0 + 6 + i * 8.3; ctx.beginPath(); ctx.moveTo(0, yy); ctx.bezierCurveTo(W * 0.3, yy - 1.5, W * 0.6, yy + 1.8, W, yy - 0.5); ctx.stroke(); }
  ctx.restore();
  R(ctx, 0, y1, W, 5, COL.woodLo); R(ctx, 0, y1 + 5, W, 1.2, COL.woodEdge);
  const kg = ctx.createLinearGradient(0, y1 + 6, 0, 270);
  kg.addColorStop(0, '#3a2b34'); kg.addColorStop(1, COL.knee);
  ctx.fillStyle = kg; ctx.fillRect(0, y1 + 6, W, 270 - y1 - 6);
}

/* ------------------------------------------------------------------ the props */
function plant(x, y){
  shadow(ctx, x, y + 1, 10, 2.5);
  poly(ctx, [[x - 7, y - 12], [x + 7, y - 12], [x + 5.5, y], [x - 5.5, y]], '#e9e0d2');
  R(ctx, x - 7, y - 12, 14, 2, '#f6efe4');
  const leaves = [[-9, -30, -1], [-3, -36, 0], [4, -33, 1], [9, -26, 1], [-11, -22, -1], [1, -28, 0]];
  leaves.forEach(([lx, ly, s], i) => {
    ctx.fillStyle = i % 2 ? '#5f9a6a' : '#4f8a5c';
    ctx.beginPath(); ctx.moveTo(x, y - 12);
    ctx.quadraticCurveTo(x + lx * 0.3 + s * 6, y + ly * 0.5, x + lx, y + ly);
    ctx.quadraticCurveTo(x + lx * 0.6 - s * 3, y + ly * 0.4, x, y - 12); ctx.fill();
  });
}

function phone(x, y, hov){
  shadow(ctx, x + 30, y + 30, 34, 5);
  poly(ctx, [[x + 6, y], [x + 56, y], [x + 62, y + 28], [x, y + 28]], hov ? '#4a4f5a' : '#3a3e47');
  poly(ctx, [[x, y + 28], [x + 62, y + 28], [x + 62, y + 31], [x, y + 31]], '#24272d');
  // The handset on its cradle and the cord coiling off the side.
  poly(ctx, [[x + 2, y + 3], [x + 20, y + 3], [x + 19, y + 25], [x + 3, y + 25]], '#2b2e35');
  R(ctx, x + 4, y + 4, 14, 1, '#4a4f5a');
  ctx.save(); ctx.strokeStyle = '#2b2e35'; ctx.lineWidth = 1.1; ctx.beginPath();
  for(let i = 0; i <= 30; i++){ const u = i / 30, cx = x + 2 - u * 10 + Math.sin(u * 40) * 1.6, cy = y + 22 + u * 14; i ? ctx.lineTo(cx, cy) : ctx.moveTo(cx, cy); }
  ctx.stroke(); ctx.restore();
  // The little screen, the keys and the light.
  R(ctx, x + 26, y + 4, 28, 9, '#9cc2ae'); R(ctx, x + 26, y + 4, 28, 1, '#b8d8c6');
  T(ctx, S.decision ? S.decision.case + ' ' + S.decision.left + 'D' : 'NO CALLS', x + 28, y + 6, '#2c4236', 4.2, true);
  for(let r = 0; r < 3; r++) for(let c = 0; c < 4; c++) R(ctx, x + 27 + c * 7, y + 15.5 + r * 4, 5, 2.6, '#565b66');
  if(S.decision && Math.floor(DESK.t * 2.2) % 2 === 0){
    const c = S.decision.left <= 2 ? C.red : COL.head;
    ctx.save(); ctx.globalCompositeOperation = 'lighter'; ctx.fillStyle = c; ctx.globalAlpha = 0.35;
    ctx.beginPath(); ctx.arc(x + 57, y + 24, 4, 0, 7); ctx.fill(); ctx.restore();
    R(ctx, x + 56, y + 23, 2.4, 2.4, c);
  }
}

function keyboard(x, y, w, hov){
  const h = 22, inset = 6;
  shadow(ctx, x + w / 2, y + h + 2, w / 2 + 4, 4);
  poly(ctx, [[x + inset, y], [x + w - inset, y], [x + w, y + h], [x, y + h]], hov ? '#3c414c' : '#2c3038');
  poly(ctx, [[x, y + h], [x + w, y + h], [x + w, y + h + 2.5], [x, y + h + 2.5]], '#1c1f24');
  for(let r = 0; r < 5; r++){
    const t0 = r / 5, t1 = (r + 0.78) / 5;
    const lx0 = x + inset * (1 - t0) + 2, lx1 = x + w - inset * (1 - t0) - 2;
    const n = r === 4 ? 1 : 15;
    for(let c = 0; c < n; c++){
      const kw = (lx1 - lx0) / n;
      const ky = y + 2 + t0 * (h - 3), kh = (t1 - t0) * (h - 3);
      const kx = r === 4 ? lx0 + (lx1 - lx0) * 0.25 : lx0 + c * kw;
      const kww = r === 4 ? (lx1 - lx0) * 0.5 : kw - 1;
      R(ctx, kx, ky, kww, kh, (r === 0 && c >= 11) ? '#6b5320' : '#454a56');
      R(ctx, kx, ky, kww, 0.5, '#596070');
    }
  }
}

function notepad(x, y, hov){
  shadow(ctx, x + 26, y + 40, 30, 4);
  ctx.save(); ctx.translate(x + 26, y + 20); ctx.rotate(-0.06); ctx.translate(-26, -20);
  R(ctx, 1.5, 1.5, 52, 40, 'rgba(0,0,0,.12)');
  R(ctx, 0, 0, 52, 40, hov ? '#fbe99a' : '#f4e08a');
  R(ctx, 0, 0, 52, 5, '#a8463f'); R(ctx, 0, 5, 52, 0.6, '#7e322d');
  for(let r = 0; r < 5; r++) R(ctx, 2, 12 + r * 6, 48, 0.5, '#d7c06a');
  R(ctx, 9, 5, 0.5, 35, '#e48c8c');
  T(ctx, 'The week', 12, 7.5, '#4a3c18', 5.4, true);
  T(ctx, S.hours.toFixed(1) + ' h left', 12, 13.6, '#5a4a20', 4.4);
  T(ctx, 'desk day ' + S.desk_day, 12, 19.6, '#5a4a20', 4.4);
  ctx.restore();
  // A pen across it.
  ctx.save(); ctx.translate(x + 40, y + 30); ctx.rotate(-0.5);
  R(ctx, -14, -1, 28, 2.2, '#20304a'); R(ctx, 14, -0.6, 3, 1.4, '#c9c9c9'); R(ctx, -10, -1.3, 1.6, 2.8, '#d0a640');
  ctx.restore();
}

function mug(x, y){
  shadow(ctx, x + 6, y + 15, 9, 2.4);
  R(ctx, x, y, 12, 15, '#f1ebe2'); R(ctx, x, y, 12, 2, '#fbf7f0');
  R(ctx, x + 1, y + 1, 10, 1.4, '#5a3a24');
  ctx.save(); ctx.strokeStyle = '#f1ebe2'; ctx.lineWidth = 1.8; ctx.beginPath(); ctx.arc(x + 12.5, y + 7, 3.2, -1.3, 1.3); ctx.stroke(); ctx.restore();
  R(ctx, x + 3, y + 6, 6, 5, '#c94f3f');
  ctx.save(); ctx.strokeStyle = 'rgba(255,255,255,0.35)'; ctx.lineWidth = 0.7;
  for(let s = 0; s < 2; s++){
    ctx.beginPath();
    for(let i = 0; i <= 12; i++){ const u = i / 12, sx = x + 4 + s * 4 + Math.sin(u * 5 + DESK.t * 2 + s) * 1.6, sy = y - 1 - u * 12; i ? ctx.lineTo(sx, sy) : ctx.moveTo(sx, sy); }
    ctx.stroke();
  }
  ctx.restore();
}

/* The deal toys: a lucite block for every case seen through, cracked for a loss. */
function toys(x, y){
  const list = ((S.room && S.room.shelf) || []).slice(-8);
  list.forEach((q, i) => {
    const bx = x + i * 9, h = 9 + (i % 3) * 2;
    shadow(ctx, bx + 3.5, y + 1, 5, 1.4, 0.15);
    ctx.save(); ctx.globalAlpha = 0.8;
    R(ctx, bx, y - h, 7, h, q.cracked ? '#a9bccb' : '#cdebf4');
    R(ctx, bx, y - h, 7, 1, '#ffffff'); R(ctx, bx + 1.5, y - h + 4, 4, 1, q.cracked ? '#6a7380' : COL.head);
    if(q.cracked){ ctx.strokeStyle = '#3a4252'; ctx.lineWidth = 0.5; ctx.beginPath(); ctx.moveTo(bx + 2, y - h); ctx.lineTo(bx + 4, y - h / 2); ctx.lineTo(bx + 3, y); ctx.stroke(); }
    ctx.restore();
  });
}

/* ------------------------------------------------------------------ the scene */
DESK.draw = (dt) => {
  DESK.t += dt || 0.016;
  const boxes = DESK.boxes = [];
  room();
  desk();

  // Four screens on a single arm, the outer two turned in.
  const gap = 2, outer = 0.84;
  const mw = Math.min(124, (W - 40) / (2 + 2 * outer) - gap);
  const mh = Math.round(Math.min(98, Math.max(90, mw * 0.78)));
  const total = mw * (2 + 2 * outer) + gap * 3, x0 = (W - total) / 2, y0 = 54;
  const xs = [x0, x0 + mw * outer + gap, x0 + mw * outer + mw + 2 * gap, x0 + mw * outer + 2 * mw + 3 * gap];
  // The arm and its foot, behind the screens.
  shadow(ctx, W / 2, 170, 34, 4, 0.25);
  R(ctx, W / 2 - 2.5, y0 + mh - 10, 5, 168 - y0 - mh + 10, '#3a3e46'); R(ctx, W / 2 - 2.5, y0 + mh - 10, 1.2, 168 - y0 - mh + 10, '#555a64');
  poly(ctx, [[W / 2 - 22, 166], [W / 2 + 22, 166], [W / 2 + 26, 171], [W / 2 - 26, 171]], '#2e3138');
  R(ctx, x0 + mw * 0.4, y0 + mh / 2 - 2, total - mw * 0.8, 4, '#2e3138');

  // The screens light the desk in front of them, more so after dark.
  const ph = skyPhase(skyHour()), dark = ph === 'night' ? 1 : ph === 'day' ? 0.35 : 0.65;
  if(ph !== 'day'){ ctx.save(); ctx.fillStyle = `rgba(14,18,40,${ph === 'night' ? 0.42 : 0.2})`; ctx.fillRect(0, 28, W, 242); ctx.restore(); }
  ctx.save(); ctx.globalCompositeOperation = 'lighter';
  const lg = ctx.createRadialGradient(W / 2, 168, 4, W / 2, 168, total * 0.6);
  lg.addColorStop(0, `rgba(70,100,170,${0.22 * dark})`); lg.addColorStop(1, 'rgba(0,0,0,0)');
  ctx.fillStyle = lg; ctx.fillRect(0, 140, W, 100); ctx.restore();

  for(let i = 0; i < 4; i++){
    const w = i === 0 || i === 3 ? mw / outer : mw;    // painted at full width, squeezed when turned
    const src = paintScreen(i, mw, mh);
    const turn = i === 0 ? -1 : i === 3 ? 1 : 0;
    const quad = layScreen(src, turn ? (i === 0 ? xs[0] - (mw - mw * outer) : xs[3]) : xs[i], y0, mw, mh, turn);
    if(DESK.hover === i){
      ctx.save(); ctx.strokeStyle = COL.head; ctx.lineWidth = 1.2; ctx.beginPath();
      quad.forEach(([qx, qy], j) => j ? ctx.lineTo(qx, qy) : ctx.moveTo(qx, qy)); ctx.closePath(); ctx.stroke(); ctx.restore();
    }
    const qx = quad.map(q => q[0]), qy = quad.map(q => q[1]);
    boxes.push({i, x: Math.min(...qx), y: Math.min(...qy), w: Math.max(...qx) - Math.min(...qx), h: Math.max(...qy) - Math.min(...qy)});
  }

  // The things on the desk, back to front.
  plant(30, 172);
  toys(W - 96, 174);
  const kw = Math.min(150, W * 0.32), kx = W / 2 - kw / 2;
  keyboard(kx, 200, kw, DESK.hover === 6); boxes.push({i: 6, x: kx, y: 200, w: kw, h: 25});
  shadow(ctx, kx + kw + 26, 220, 7, 2);
  rrect(ctx, kx + kw + 21, 207, 10, 14, 4.5); ctx.fillStyle = '#2c3038'; ctx.fill();
  R(ctx, kx + kw + 25.6, 208, 0.8, 5, '#4a4f5a');
  phone(22, 196, DESK.hover === 4); boxes.push({i: 4, x: 14, y: 194, w: 66, h: 40});
  mug(W - 98, 190);
  notepad(W - 72, 188, DESK.hover === 5); boxes.push({i: 5, x: W - 74, y: 186, w: 56, h: 44});

  // A label beside whatever the pointer is on.
  const h = DOORS[DESK.hover], b = boxes.find(b => b.i === DESK.hover);
  if(h && b){
    ctx.font = '600 5.5px ' + FONT; const w1 = ctx.measureText(h.label).width;
    ctx.font = '4.6px ' + FONT; const w2 = ctx.measureText(h.sub).width;
    const lw = Math.max(w1 + 12, w2) + 10, lx = Math.max(4, Math.min(W - lw - 4, b.x + b.w / 2 - lw / 2));
    const ly = b.y > 150 ? b.y - 22 : b.y + b.h + 4;
    rrect(ctx, lx, ly, lw, 19, 3); ctx.fillStyle = 'rgba(12,16,30,.92)'; ctx.fill();
    rrect(ctx, lx + 4, ly + 3.5, 8, 7, 1.5); ctx.fillStyle = COL.head; ctx.fill();
    T(ctx, h.k, lx + 8, ly + 4.4, '#1a1206', 5, true, 'center');
    T(ctx, h.label, lx + 15, ly + 4.2, COL.ink, 5.5, true);
    T(ctx, h.sub, lx + 5, ly + 12, COL.mute, 4.6);
  }
  // The keys, on a dark strip: each key a small amber chip, its word in full ink. It sat
  // at 55% opacity on the desk wood and could not be read.
  {
    const keys = [['1–4', 'a screen'], ['P', 'phone'], ['W', 'week'], ['E', 'full terminal'], ['`', 'stand up']];
    ctx.font = '600 5.4px ' + FONT;
    const parts = keys.map(([k, l]) => {
      const kw = ctx.measureText(k).width + 5;
      ctx.font = '5.4px ' + FONT; const lw = ctx.measureText(l).width; ctx.font = '600 5.4px ' + FONT;
      return {k, l, kw, lw, w: kw + 3 + lw};
    });
    const kgap = 10, total = parts.reduce((a, p) => a + p.w, 0) + kgap * (parts.length - 1);
    let kx = W / 2 - total / 2;
    rrect(ctx, kx - 7, 251, total + 14, 12, 3); ctx.fillStyle = 'rgba(8,10,18,.82)'; ctx.fill();
    for(const p of parts){
      rrect(ctx, kx, 253, p.kw, 8, 1.5); ctx.fillStyle = COL.head; ctx.fill();
      T(ctx, p.k, kx + p.kw / 2, 254.3, '#1a1206', 5.4, true, 'center');
      T(ctx, p.l, kx + p.kw + 3, 254.3, '#ecebe5', 5.4);
      kx += p.w + kgap;
    }
  }
};

/* ------------------------------------------------------------------ input */
DESK.key = (e) => {
  const k = e.key.toLowerCase();
  if(k === '`' || k === 'escape' || k === 'backspace'){ e.preventDefault(); DESK.close(); return true; }
  if(/^[1-4]$/.test(k)){ use(+k - 1); return true; }
  if(k === 'p'){ use(4); return true; }
  if(k === 'w'){ use(5); return true; }
  if(k === 'e' || k === 'enter' || k === ' '){ e.preventDefault(); use(6); return true; }
  if(k === 'm' || k === 'n' || k === 'f') return false;    // mute, music, full screen still work
  return true;                                             // no walking while seated
};
function at(ev){
  const r = cv.getBoundingClientRect(), s = r.width / W;
  const x = (ev.clientX - r.left) / s, y = (ev.clientY - r.top) / s;
  const b = DESK.boxes.find(b => x >= b.x && x <= b.x + b.w && y >= b.y && y <= b.y + b.h);
  return b ? b.i : -1;
}
DESK.click = (ev) => { const i = at(ev); if(i >= 0) use(i); };
cv.addEventListener('mousemove', (ev) => {
  if(!DESK.on || TE.open) return;
  const i = at(ev);
  if(i !== DESK.hover && i >= 0) SND.tick();
  DESK.hover = i;
  cv.style.cursor = i >= 0 ? 'pointer' : '';
});
})();
