/**
 * Shared helpers for battle server tests: starts a private copy of the server
 * on its own port and connects bots that behave like the real app.
 * Nothing here talks to the live server.
 */
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');
const os = require('os');
const { io } = require('socket.io-client');
const ps = require('pokemon-showdown');

const ROOT = path.resolve(__dirname, '..');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function startServer({ port, env = {} }) {
  const logFile = path.join(os.tmpdir(), `pokettrpg-test-${port}.log`);
  const out = fs.openSync(logFile, 'w');
  const entry = process.env.SERVER_ENTRY || path.join(ROOT, 'dist/server/index.js');
  const child = spawn(process.execPath, [entry], {
    cwd: ROOT, stdio: ['ignore', out, out],
    env: { ...process.env, PORT: String(port), IFDEX_DAILY_SYNC: 'false', DISABLE_IFDEX_DAILY_SYNC: '1', ...env },
  });
  const url = `http://127.0.0.1:${port}`;
  for (let i = 0; i < 100; i++) {
    try { const r = await fetch(`${url}/api/health`); if (r.ok) break; } catch {}
    if (child.exitCode !== null) throw new Error(`server exited early, see ${logFile}`);
    await sleep(100);
  }
  return { url, child, logFile, log: () => fs.readFileSync(logFile, 'utf8'), stop: () => child.kill('SIGKILL') };
}

let uid = 0;
function toMon(set) {
  const sp = ps.Dex.species.get(set.species);
  return {
    id: `mon-${++uid}`, name: set.name || sp.name, species: sp.name, level: set.level || 50,
    types: sp.types, ability: set.ability, item: set.item || '', nature: set.nature || 'Hardy',
    gender: set.gender || '', teraType: set.teraType,
    moves: set.moves.map((m) => { const d = ps.Dex.moves.get(m); return { id: d.id || m, name: d.name || m }; }),
    evs: set.evs, ivs: set.ivs, baseStats: sp.baseStats,
    stats: { hp: 100, atk: 100, def: 100, spa: 100, spd: 100, spe: 100 }, maxHP: 100, currentHP: 100, ...(set.extra || {}),
  };
}
const randomTeam = (format = 'gen9randombattle', seed) => ps.Teams.generate(format, seed ? { seed } : undefined).map(toMon);

/** A bot that talks to the server the same way tauri-app/src/net/pokettrpgClient.ts does. */
class Bot {
  constructor(url, name, { id, choose, autoplay = true, thinkMs = 0 } = {}) {
    this.url = url; this.name = name; this.id = id || `user-${name}`;
    this.choose = choose || defaultChoose; this.autoplay = autoplay; this.thinkMs = thinkMs;
    this.events = []; this.prompt = null; this.errors = []; this.ended = null; this.waiters = new Set();
    this.log = []; this.turn = 0; this.battleRoom = null; this.bytes = 0; this.missingRoomId = new Set();
  }
  connect() {
    this.socket = io(this.url, { transports: ['polling'], upgrade: false, forceNew: true, reconnection: false });
    this.socket.onAny((ev, p) => {
      this.events.push({ ev, p, t: Date.now() });
      if (this.events.length > 4000) this.events.splice(0, 2000);
      this.handle(ev, p);
      for (const w of [...this.waiters]) if (w.test(ev, p)) { this.waiters.delete(w); clearTimeout(w.timer); w.resolve(p); }
    });
    return new Promise((resolve, reject) => {
      this.socket.on('connect_error', reject);
      this.socket.on('connect', () => { this.socket.emit('identify', { username: this.name, userId: this.id }); });
      this.socket.once('identified', resolve);
    });
  }
  waitFor(test, ms = 5000, what = 'event') {
    const fn = typeof test === 'string' ? (ev) => ev === test : test;
    return new Promise((resolve, reject) => {
      const w = { test: fn, resolve };
      w.timer = setTimeout(() => { this.waiters.delete(w); reject(new Error(`${this.name}: timed out waiting for ${typeof test === 'string' ? test : what}`)); }, ms);
      this.waiters.add(w);
    });
  }
  handle(ev, p) {
    this.lastEventAt = Date.now();
    if (['battleUpdate', 'battleEnd', 'phase', 'chatMessage', 'teamPreviewSubmitted', 'teamPreviewProgress'].includes(ev) && !p?.roomId) this.missingRoomId.add(ev);
    if (ev === 'battleStarted') { this.battleRoom = p.roomId; this.state = p.state; }
    if (ev === 'battleUpdate') { this.lastResult = p.result; this.log.push(...(p.result?.events || [])); this.turn = p.result?.state?.turn; }
    if (ev === 'battleEnd') this.ended = p;
    if (ev === 'error') { this.errors.push(p); if (this.onError) this.onError(p); }
    if (ev === 'promptAction' && p.prompt) {
      if (p.prompt.wait) { this.waiting = true; return; }
      this.waiting = false; this.prompt = p; this.battleRoom = p.roomId;
      if (this.autoplay) setTimeout(() => this.act(), this.thinkMs);
    }
  }
  act(force) {
    const p = this.prompt; if (!p || !this.socket.connected) return;
    this.prompt = null;
    const action = force || this.choose(p.prompt, this);
    if (action) this.send(action, p.roomId);
  }
  send(action, roomId = this.battleRoom) { this.lastAction = action; this.socket.emit('sendAction', { roomId, playerId: this.id, action: { ...action, actorPlayerId: this.id } }); }
  /** Drop the connection the way a phone losing Wi-Fi does, or cleanly. */
  drop() { this.socket.disconnect(); this.prompt = null; }
  async reconnect(rooms = [this.battleRoom]) {
    await this.connect();
    this.socket.emit('joinRoom', { roomId: 'global-lobby', role: 'player' });
    for (const roomId of rooms.filter(Boolean)) {
      this.socket.emit('joinRoom', { roomId, role: 'player' });
      this.socket.emit('requestBattleState', { roomId });
    }
  }
}

const pick = (a) => a[Math.floor(Math.random() * a.length)];
const alive = (p) => !/ fnt$/.test(p.condition) && !/^0\b/.test(p.condition);
function benchIndexes(side, reviving) {
  return side.pokemon.map((p, i) => ({ p, i })).filter(({ p }) => (reviving ? !alive(p) : !p.active && alive(p))).map(({ i }) => i);
}
function slotAction(slot, active, side, used, allySlots, switchRate) {
  const bench = benchIndexes(side).filter((i) => !used.has(i));
  if (bench.length && !active.trapped && !active.maybeTrapped && Math.random() < switchRate) {
    const toIndex = pick(bench); used.add(toIndex); return { type: 'switch', slotIndex: slot, toIndex };
  }
  const moves = active.moves.map((m, i) => ({ m, i })).filter(({ m }) => !m.disabled && m.pp !== 0);
  const { m, i } = pick(moves.length ? moves : active.moves.map((m, i) => ({ m, i })));
  let targetLoc;
  if (allySlots > 1 && ['normal', 'any', 'adjacentFoe'].includes(m.target)) targetLoc = 1 + Math.floor(Math.random() * allySlots);
  if (allySlots > 1 && m.target === 'adjacentAlly') targetLoc = -(slot === 0 ? 2 : 1);
  if (allySlots > 1 && m.target === 'adjacentAllyOrSelf') targetLoc = -(slot + 1);
  return { type: 'move', slotIndex: slot, moveIndex: i, moveId: m.id, targetLoc };
}
function defaultChoose(prompt, bot) {
  const switchRate = bot.switchRate ?? 0.1;
  if (prompt.teamPreview) return { type: 'team', order: prompt.side.pokemon.map((_, i) => i + 1) };
  if (prompt.forceSwitch) {
    const req = prompt.forceSwitch; const used = new Set(); const choices = [];
    req.forEach((need, slotIndex) => {
      if (!need) return;
      const reviving = !!prompt.side.pokemon.filter((p) => p.active)[slotIndex]?.reviving;
      const bench = benchIndexes(prompt.side, reviving).filter((i) => !used.has(i));
      if (!bench.length) return;
      const toIndex = pick(bench); used.add(toIndex); choices.push({ type: 'switch', slotIndex, toIndex });
    });
    if (req.length > 1 || !choices.length) return { type: 'switch', choices };
    return { type: 'switch', toIndex: choices[0].toIndex, switchTo: choices[0].toIndex };
  }
  if (!prompt.active?.length) return null;
  const used = new Set();
  if (prompt.active.length === 1) return slotAction(0, prompt.active[0], prompt.side, used, prompt.bossSlot !== undefined ? 2 : 1, switchRate);
  const actives = prompt.side.pokemon.filter((p) => p.active);
  const choices = [];
  prompt.active.forEach((a, i) => { if (a && actives[i] && alive(actives[i])) choices.push(slotAction(i, a, prompt.side, used, prompt.active.length, 0)); });
  return { type: 'multi-choice', choices };
}

/** Challenge + accept through the lobby, exactly like the app. Returns the bots' battle room id. */
async function startBattle(bots, teams, rules = {}) {
  const LOBBY = 'global-lobby';
  for (const b of bots) b.socket.emit('joinRoom', { roomId: LOBBY, role: 'player' });
  await sleep(60);
  const [a, ...rest] = bots;
  const payload = (b, i) => ({ id: b.id, name: b.name, username: b.name, team: teams[i], activeIndex: 0 });
  const created = a.waitFor((ev, p) => ev === 'challengeCreated' && p.challenge.owner?.id === a.id || (ev === 'challengeCreated' && p.challenge.owner?.playerId === a.id), 4000, 'challengeCreated');
  a.socket.emit('createChallenge', { roomId: LOBBY, player: payload(a, 0), format: 'Singles', rules });
  const { challenge } = await created;
  const started = Promise.all(bots.map((b) => b.waitFor((ev) => ev === 'battleStarted' || ev === 'teamPreviewStarted' || ev === 'battleStartError', 6000, 'battle start')));
  for (let i = 0; i < rest.length; i++) { rest[i].socket.emit('respondChallenge', { roomId: LOBBY, challengeId: challenge.id, accepted: true, player: payload(rest[i], i + 1) }); await sleep(30); }
  const ps_ = await started;
  return ps_[0].roomId;
}

/** Run until every bot saw battleEnd, or nothing has happened for stallMs. */
async function playOut(bots, { stallMs = 4000, maxMs = 120000 } = {}) {
  const t0 = Date.now();
  while (Date.now() - t0 < maxMs) {
    if (bots.every((b) => b.ended)) return { ok: true, ms: Date.now() - t0 };
    const last = Math.max(...bots.map((b) => b.lastEventAt || 0));
    if (Date.now() - last > stallMs) return { ok: false, reason: 'stalled', turn: Math.max(...bots.map((b) => b.turn || 0)) };
    await sleep(25);
  }
  return { ok: false, reason: 'too long' };
}
module.exports = { startServer, Bot, startBattle, playOut, randomTeam, toMon, sleep, benchIndexes, defaultChoose, ps };
