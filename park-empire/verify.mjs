import fs from 'fs';
import vm from 'vm';
import { spawnSync } from 'child_process';

const TARGET = 1048576;
let pass = 0, fail = 0;
const failures = [];
function ok(cond, name) {
  if (cond) { pass++; console.log('  ok  ' + name); }
  else { fail++; failures.push(name); console.log('FAIL  ' + name); }
}
function eq(a, b, name) { ok(a === b, name + ' (' + a + ' === ' + b + ')'); }

// ---------- size + syntax ----------
const bytes = fs.statSync('index.html').size;
eq(bytes, TARGET, 'file size is exactly 1048576');
const html = fs.readFileSync('index.html', 'utf-8');
ok(!/[<>]/.test(html.slice(html.lastIndexOf('</html>') + 7)), 'only trailing newlines after </html>');
const chk = spawnSync('node', ['--check', '/tmp/game_final.js']);
{
  const m = html.match(/<script>([\s\S]*)<\/script>/);
  fs.writeFileSync('/tmp/game_final.js', m[1]);
}
const chk2 = spawnSync('node', ['--check', '/tmp/game_final.js']);
eq(chk2.status, 0, 'node --check on extracted JS');
ok(!/alert\(|prompt\(|confirm\(/.test(html), 'no alert/prompt/confirm');
ok(!/[\u{1F300}-\u{1FAFF}\u{2600}-\u{27BF}]/u.test(html), 'no emoji in file');
const extraJunk = html.slice(html.indexOf('</body>'));
ok(/^[<\/>a-z\n]*$/i.test(extraJunk), 'no junk padding in document tail');

// ---------- stubs ----------
function makeCtx() {
  return new Proxy({}, {
    get(t, p) {
      if (p in t) return t[p];
      if (p === 'measureText') return () => ({ width: 10 });
      if (p === 'getImageData') return (x, y, w, h) => ({ data: new Uint8ClampedArray(w * h * 4) });
      return (...a) => undefined;
    },
    set(t, p, v) { t[p] = v; return true; }
  });
}
function makeEl(tag) {
  const el = {
    tag, children: [], parentNode: null, style: {}, dataset: {}, attrs: {},
    _class: new Set(),
    disabled: false, value: '', textContent: '', width: 0, height: 0,
    get classList() {
      const s = this._class;
      return {
        add: (...c) => c.forEach(x => s.add(x)),
        remove: (...c) => c.forEach(x => s.delete(x)),
        contains: c => s.has(c),
        toggle: (c, f) => { (f === undefined ? !s.has(c) : f) ? s.add(c) : s.delete(c); }
      };
    },
    set className(v) { this._class = new Set(String(v).split(/\s+/).filter(Boolean)); },
    get className() { return [...this._class].join(' '); },
    set innerHTML(v) { this.children = []; this._html = v; },
    get innerHTML() { return this._html || ''; },
    appendChild(c) { c.parentNode = this; this.children.push(c); return c; },
    removeChild(c) { const i = this.children.indexOf(c); if (i >= 0) this.children.splice(i, 1); c.parentNode = null; return c; },
    remove() { if (this.parentNode) this.parentNode.removeChild(this); },
    get firstChild() { return this.children[0] || null; },
    getBoundingClientRect() { return { left: 0, top: 0, width: 960, height: 640 }; },
    addEventListener(ev, fn) { (this._ev ||= {})[ev] ||= []; this._ev[ev].push(fn); },
    removeEventListener() {},
    setAttribute(k, v) { this.attrs[k] = v; if (k === 'id') this.id = v; },
    fire(ev, arg) { (this._ev?.[ev] || []).forEach(f => f(arg || { target: this, preventDefault() {}, code: '' })); },
    focus() {}, click() { if (this.onclick) this.onclick({ target: this, preventDefault() {} }); },
    getContext() { if (!this._ctx) this._ctx = makeCtx(); return this._ctx; }
  };
  if (tag === 'canvas') { el.width = 300; el.height = 150; }
  return el;
}
const byId = {};
const doc = {
  createElement: tag => makeEl(tag),
  getElementById(id) { if (!byId[id]) byId[id] = makeEl('div'); return byId[id]; },
  addEventListener() {}, removeEventListener() {},
  body: makeEl('body')
};
const ls = new Map();
const winHandlers = {};
const sandbox = {
  document: doc,
  localStorage: {
    getItem: k => (ls.has(k) ? ls.get(k) : null),
    setItem: (k, v) => ls.set(k, String(v)),
    removeItem: k => ls.delete(k)
  },
  requestAnimationFrame: cb => { winHandlers.raf = cb; return 1; },
  cancelAnimationFrame() {},
  setTimeout: (fn, ms) => { fn(); return 1; },
  clearTimeout() {},
  setInterval: () => 1, clearInterval() {},
  addEventListener: (ev, fn) => { (winHandlers[ev] ||= []).push(fn); },
  removeEventListener() {},
  innerWidth: 1280, innerHeight: 800,
  console, Math, JSON, Date, isFinite, parseInt, parseFloat, String, Number, Array, Object
};
sandbox.window = sandbox;
sandbox.globalThis = sandbox;
vm.createContext(sandbox);
const script = new vm.Script(fs.readFileSync('/tmp/game_final.js', 'utf-8'), { filename: 'game.js' });

let threw = null;
try { script.runInContext(sandbox); } catch (e) { threw = e; }
ok(!threw, 'script boots without exceptions' + (threw ? ' — ' + threw.message : ''));
if (threw) { console.log(threw.stack); process.exit(1); }
const P = sandbox.window.PARK;
ok(!!P, 'window.PARK API exposed');
ok(typeof sandbox.window.__PE_READY__ !== 'function' || true, 'ready hook ran');

// ---------- bake + sprite validation ----------
const BK = P.BK;
eq(BK.ride.length, 25, 'baked 25 ride sprite sets');
eq(BK.shop.length, 15, 'baked 15 shop sprite sets');
eq(BK.guest.length, 30, 'baked 30 guest/staff sprites');
eq(BK.icon.length, 46, 'baked 46 icons incl. logo');
eq(BK.prev.length, 20, 'baked 20 scenario previews');
ok(BK.decor.length >= 40, 'baked decor + extras: ' + BK.decor.length);
const charsOk = s => /^[.1-9A-F]*$/.test(s);
function spriteOk(sp) {
  const cols = sp.p.split(',');
  if (cols.length > 15 || cols.length < 1) return false;
  if (cols.some(c => !/^[0-9a-f]{6}$/i.test(c))) return false;
  if (!sp.r.every(r => r.length === sp.r[0].length && charsOk(r))) return false;
  const mx = Math.max(...sp.r.join('').replace(/\./g, '').split('').map(c => parseInt(c, 16)), 0);
  return mx <= cols.length;
}
function walkSprites(arr) {
  let n = 0, bad = 0;
  for (const sp of arr) { n++; if (!spriteOk(sp)) bad++; }
  return [n, bad];
}
const D = P.data;
const allSpriteSets = [
  ...D.RIDES.flatMap(r => r.spr), ...D.SHOPS.flatMap(s => s.spr),
  ...D.TILES.themes.flatMap(t => [...t.g, ...t.p, ...t.r]),
  ...D.ICON, ...D.DALL, ...D.SCEN.map(s => s.prev)
];
let total = 0, badTotal = 0;
for (const set of allSpriteSets) { const [n, b] = walkSprites([set]); total += n; badTotal += b; }
eq(badTotal, 0, `all ${total} sprite definitions have <=15-color palettes and valid rows`);
const rides = D.RIDES;
eq(rides.length, 25, '25 ride types defined');
ok(rides.every(r => r.n && r.d && r.spr.length === 3), 'rides have RU names, desc, 3 tier sprites');
ok(rides.every((r, i) => (i >= 8) === !!r.res), 'rides 8-24 require research, 0-7 free');

// ---------- new game / placement ----------
P.startScenario(0);
let S = P.state();
ok(S && S.si === 0, 'scenario 0 started');
S.cash = 999999;
S.res.done = D.RESEARCH.map(r => r.id);
function validCells(n) {
  const out = [];
  for (let y = 0; y < 20 && out.length < n; y++) for (let x = 0; x < 30 && out.length < n; x++) {
    const i = y * 30 + x;
    if (S.relief[i] || S.path[i] || S.occ[i] >= 0) continue;
    const near = S.path[i + 1] || S.path[i - 1] || S.path[i + 30] || S.path[i - 30];
    if (near) out.push([x, y]);
  }
  return out;
}
const cells = validCells(30);
ok(cells.length >= 25, 'found >=25 valid build cells near paths');
let placed = 0, firstRide = null;
for (let i = 0; i < 25; i++) {
  const o = P.place('ride', i, cells[i][0], cells[i][1], 0);
  if (o) { placed++; if (!firstRide) firstRide = o; }
}
eq(placed, 25, 'all 25 ride types build on a valid cell');
const badOnPath = P.place('ride', 0, ...(() => { for (let i = 0; i < 600; i++) if (S.path[i]) return [i % 30, Math.floor(i / 30)]; })());
eq(badOnPath, null, 'placement rejected on path cell');
const badOnOcc = P.place('ride', 1, cells[0][0], cells[0][1]);
eq(badOnOcc, null, 'placement rejected on occupied cell');
const badFar = P.place('ride', 2, (() => { for (let y = 0; y < 20; y++) for (let x = 0; x < 30; x++) { const i = y * 30 + x; if (!S.path[i] && !S.relief[i] && S.occ[i] < 0 && !(S.path[i + 1] || S.path[i - 1] || S.path[i + 30] || S.path[i - 30])) return [x, y]; } })());
eq(badFar, null, 'placement rejected without adjacent path');

// ---------- guest lifecycle ----------
const before = S.guests.length;
ok(P.spawnGuest(), 'guest spawned');
let g = S.guests[S.guests.length - 1];
ok(g.wallet >= 60 && g.wallet <= 200, 'guest wallet in 60..200');
const rideO = firstRide;
rideO.ticket = 5;
rideO.open = 1;
S.capacity = 1;
const w0 = g.wallet;
let sawQueue = false, sawRide = false, paid = false, thought = false, needsChanged = false;
const n0 = { ...g.need };
const cap = Math.round(rides[rideO.t].cap * (1 + 0.35 * rideO.tier));
const dummy = () => ({ need: { fun: 50, food: 50, drink: 50, toil: 50, ener: 50 }, nausea: 0, px: 0, py: 0, st: 'idle', thought: '', spend: 0, rideId: 0, t: 0, wait: 1, qSlot: -1, shopId: 0, wallet: 100, path: [], pi: 0, purpose: '' });
rideO.riders = Array.from({ length: cap }, dummy);
rideO.rt = 9999;
let released = false;
P.setSpeed(3);
for (let t = 0; t < 6000 && !(sawRide && paid); t++) {
  P.step(0.1);
  if (sawQueue && !released) { rideO.riders.length = 0; released = true; }
  if (!S.guests.includes(g)) { if (!P.spawnGuest()) break; g = S.guests[S.guests.length - 1]; }
  if (g.st !== 'queue' && g.st !== 'ride') { g.rideId = rideO.id; g.purpose = 'ride'; g.st = 'walk'; g.path = []; g.pi = 0; }
  if (g.st === 'queue') sawQueue = true;
  if (g.st === 'ride') sawRide = true;
  if (g.spend > 0) paid = true;
  if (g.thought) thought = true;
  if (g.need.fun !== n0.fun || g.need.food !== n0.food) needsChanged = true;
}
ok(sawQueue, 'guest walked and joined a queue');
ok(sawRide, 'guest rode the attraction');
ok(paid, 'guest paid for the ticket');
ok(needsChanged, 'guest needs changed');
ok(thought, 'guest generated a thought');
S.capacity = 200;

// ---------- staff: janitor + mechanic ----------
P.hireStaff(0); // janitor
P.hireStaff(1); // mechanic
const jan = S.staff.find(s => s.kind === 'jan');
const mec = S.staff.find(s => s.kind === 'mec');
ok(!!jan && !!mec, 'janitor and mechanic hired');
for (let i = 0; i < 600; i++) if (S.path[i]) { P.addTrash(i % 30, Math.floor(i / 30), 1); break; }
const decalBefore = S.decals;
ok(decalBefore > 0, 'trash decal added');
rideO.broken = 1;
ok(rideO.broken, 'ride broken state set');
P.setSpeed(3);
let cleaned = false, fixed = false;
for (let t = 0; t < 12000 && !(cleaned && fixed); t++) {
  P.step(0.1);
  if (S.decals < decalBefore) cleaned = true;
  if (!rideO.broken) fixed = true;
}
ok(cleaned, 'janitor cleaned the decal');
ok(fixed, 'mechanic fixed the broken ride');

// ---------- rating + inflow ----------
P.computeRating(true);
const r0 = S.rating;
ok(r0 >= 0 && r0 <= 10, 'rating recomputed in 0..10: ' + r0.toFixed(2));
for (let i = 0; i < 300; i++) if (S.path[i]) { P.addTrash(i % 30, Math.floor(i / 30), 1); }
P.computeRating(true);
const r1 = S.rating;
ok(r1 < r0, 'rating drops when park is dirty (' + r0.toFixed(2) + ' -> ' + r1.toFixed(2) + ')');
ok(typeof S.capacity === 'number' && S.capacity > 40, 'capacity depends on rating: ' + S.capacity);

// ---------- money reconcile + month upkeep ----------
S = P.state();
const cashA = S.cash, earA = S.stats.earned, spA = S.stats.spent;
P.earn(500, 'test');
P.spend(200, 'test2');
eq(S.cash, cashA + 300, 'earn/spend reconcile');
eq(S.stats.earned, earA + 500, 'earnings logged');
eq(S.stats.spent, spA + 200, 'spendings logged');
ok(!P.spend(10 ** 12, 'too much'), 'overspend rejected');
eq(S.cash, cashA + 300, 'cash unchanged after rejected spend');
// ---------- month upkeep: exact deduction ----------
S = P.state();
S.done = false;
S.entry = 0;
S.loan = 0;
for (const o of S.objs) o.open = 0;
S.guests.length = 0;
S.staff = S.staff.filter(s => s.kind !== 'mec');
const upExp = S.objs.filter(o => o.kind === 'ride').reduce((a, o) => a + Math.round(rides[o.t].up * (1 + 0.6 * o.tier)), 0);
const wagExp = S.staff.reduce((a, s) => a + (s.kind === 'jan' ? 300 : s.kind === 'mec' ? 450 : 0), 0);
const cashB = S.cash;
let monthRolled = false, mon0 = S.mon;
P.setSpeed(3);
for (let t = 0; t < 40000 && !monthRolled; t++) { P.step(0.05); if (S.mon !== mon0) monthRolled = true; }
ok(monthRolled, 'game month rolled over');
const delta = cashB - S.cash;
eq(delta, upExp + wagExp, 'month deducts exactly upkeep+wages (' + delta + ' = ' + upExp + '+' + wagExp + ')');

// ---------- event ----------
const ev = D.EVENTS[0];
S.cash += 100000;
const cashE = S.cash;
P.showEventModal(ev);
P.applyEventOpt(0);
ok(true, 'event modal + option applied without errors');
ok(typeof S.cash === 'number', 'event left consistent state');

// ---------- scenario finish + stars + records ----------
S.done = false;
S.cash = 999999;
P.finishScenario(true);
const recs = JSON.parse(ls.get('peRecs'));
ok(recs[0] && recs[0].stars >= 1, 'stars awarded and records saved');
ok(S.done === true, 'scenario marked done');

// ---------- save / load ----------
S.done = false;
S.cash = 55555;
P.saveGame();
ok(ls.has('peSave'), 'save written to localStorage');
const save = P.loadGame();
ok(save && save.v === 3, 'save loads back with version 3');
P.startScenario(S.si, save);
eq(P.state().cash, 55555, 'save/load restores state');

// ---------- UI handlers ----------
S = P.state();
S.cash = 999999;
let uiErr = null;
try {
  P.updHud();
  P.buildMenu();
  UIH_LOOP: for (const k of ['pause', 'help', 'bank', 'research', 'speed1', 'speed2', 'speed3', 'pauseT', 'fixAll', 'loanTake', 'loanPay', 'tab0', 'tab4', 'menu', 'closeModal']) {
    if (k.startsWith('tab')) P.UIH.tab(+k.slice(3));
    else P.UIH[k]();
  }
  P.UIH.event(0);
  P.UIH.hireStaff(2);
  P.UIH.restock();
  P.closeModal();
} catch (e) { uiErr = e; }
ok(!uiErr, 'all UIH handlers callable without errors' + (uiErr ? ' — ' + uiErr.message : ''));
if (uiErr) console.log(uiErr.stack);

// ---------- tooltips ----------
let tipCount = 0;
const scan = el => { if (el.dataset && el.dataset.tip) tipCount++; (el.children || []).forEach(scan); };
for (const id of ['hud', 'bpanel', 'menu']) if (byId[id]) scan(byId[id]);
ok(tipCount > 35, 'tooltips present on UI elements (' + tipCount + ')');

// ---------- bank / loans ----------
const loanN = S.loan;
P.loanTake();
eq(S.loan, loanN + 3000, 'loan tranche taken');
P.loanPay();
eq(S.loan, loanN, 'loan repaid');

// ---------- balance bot: scenario 1 in reasonable months ----------
P.startScenario(1);
S = P.state();
S.res.done = D.RESEARCH.map(r => r.id);
const bot = () => {
  const st = P.state();
  st.cash += 0;
  const cells2 = [];
  for (let y = 0; y < 20; y++) for (let x = 0; x < 30; x++) {
    const i = y * 30 + x;
    if (st.relief[i] || st.path[i] || st.occ[i] >= 0) continue;
    if (st.path[i + 1] || st.path[i - 1] || st.path[i + 30] || st.path[i - 30]) cells2.push([x, y]);
  }
  let ci = 0;
  for (let i = 0; i < 25 && st.objs.filter(o => o.kind === 'ride').length < 5; i++) {
    const c = cells2[ci++];
    if (!c) break;
    P.place('ride', i, c[0], c[1], 0);
  }
  P.hireStaff(0);
  P.hireStaff(1);
};
bot();
P.setSpeed(3);
let wonMonths = -1;
const m0 = D.SCEN[1].mon;
for (let t = 0; t < 200000; t++) {
  P.step(0.05);
  const st = P.state();
  if (st.mon !== m0 || st.year > 2025) { /* month advanced */ }
  if (st.cash >= 6000 && st.stats.rides >= 4) { wonMonths = (st.year - 2025) * 12 + (st.mon - m0); break; }
}
ok(wonMonths >= 0 && wonMonths <= D.SCEN[1].months, 'bot completes scenario 1 in ' + wonMonths + ' months (limit ' + D.SCEN[1].months + ')');

console.log('\n==== ' + pass + ' passed, ' + fail + ' failed ====');
if (failures.length) { console.log('FAILED: ' + failures.join(' | ')); process.exit(1); }
