/**
 * Connection tests: people drop, refresh, open a second tab and come back.
 * Run: node test/battle-network.test.js
 */
const assert = require('assert');
const { startServer, Bot, startBattle, playOut, randomTeam, toMon, sleep, ps } = require('./battle-harness');

const mon = (species, moves, x = {}) => toMon({ species, moves, ability: x.ability || ps.Dex.species.get(species).abilities[0], level: x.level || 50, item: x.item, extra: x.extra });
const real = (ev, p) => ev === 'promptAction' && p.prompt && !p.prompt.wait;
const tests = [];
const test = (name, fn) => tests.push([name, fn]);
let server, n = 0;
async function pair({ names = [], teams, rules = { format: 'singles' }, autoplay = false } = {}) {
  n++;
  const a = new Bot(server.url, names[0] || `Ann${n}`, { id: `id-a${n}`, autoplay });
  const b = new Bot(server.url, names[1] || `Bob${n}`, { id: `id-b${n}`, autoplay });
  await a.connect(); await b.connect();
  const first = rules.teamPreview ? null : Promise.all([a.waitFor(real), b.waitFor(real)]);
  const room = await startBattle([a, b], teams || [randomTeam(), randomTeam()], rules);
  if (first) await first;
  return { a, b, room };
}
const auto = (...bots) => bots.forEach((x) => { x.autoplay = true; x.act(); });
const splash = { type: 'move', moveIndex: 0, moveId: 'splash' };
const wall = () => [mon('Snorlax', ['splash', 'bodyslam']), mon('Blissey', ['splash'])];

test('messages carry the room id and error text the app needs', async () => {
  const { a, b } = await pair();
  auto(a, b);
  assert((await playOut([a, b])).ok);
  assert.deepStrictEqual([...a.missingRoomId], []);
  a.socket.emit('joinRoom', { roomId: 'nope', role: 'player' });
  assert((await a.waitFor('error')).message);
});
test('drop before choosing, come back, battle goes on', async () => {
  const { a, b } = await pair({ teams: [wall(), wall()] });
  a.drop(); await sleep(150); b.send(splash);
    await a.connect(); // like a refresh: the app does not know its room any more
  await sleep(200);
  assert(a.prompt, 'no choices after coming back');
  const next = b.waitFor(real, 3000, 'next turn');
  a.send(splash); await next;
});
test('drop after choosing: the choice still counts', async () => {
  const { a, b } = await pair({ teams: [wall(), wall()] });
  a.send(splash); await sleep(100); a.drop();
  const next = b.waitFor(real, 3000, 'next turn');
  b.send(splash); await next;
  await a.reconnect(); await sleep(200);
  assert(a.prompt && a.prompt.state.turn === 2, 'should be asked for turn 2');
});
test('coming back delivers everything that was missed', async () => {
  const { a, b } = await pair({ teams: [wall(), wall()] });
  a.send(splash); await sleep(80); a.drop();
  const next = b.waitFor(real, 3000); b.send({ type: 'move', moveIndex: 1, moveId: 'bodyslam' }); await next;
  await a.reconnect(); await sleep(200);
  assert(a.state.log.some((l) => l.includes('Body Slam')), 'missed turn is not in the log');
  assert(a.state.log.some((l) => l === '|turn|2'));
});
test('both away longer than the old 15 second limit', async () => {
  const { a, b, room } = await pair({ teams: [wall(), wall()] });
  a.drop(); b.drop(); await sleep(17000);
  await a.reconnect([room]); await b.reconnect([room]); await sleep(200);
  assert(a.prompt && b.prompt, 'the battle was thrown away');
});
test('both players drop, battle survives', async () => {
  const { a, b, room } = await pair({ teams: [wall(), wall()] });
  a.drop(); b.drop(); await sleep(300);
  await a.reconnect([room]); await b.reconnect([room]); await sleep(200);
  assert(a.prompt && b.prompt);
  const next = b.waitFor(real, 3000); a.send(splash); b.send(splash); await next;
});
test('drop while having to replace a fainted Pokemon', async () => {
  const { a, b } = await pair({ teams: [[mon('Electrode', ['explosion']), mon('Snorlax', ['splash'])], wall()] });
  const p = a.waitFor((ev, q) => real(ev, q) && q.prompt.forceSwitch, 3000);
  a.send({ type: 'move', moveIndex: 0, moveId: 'explosion' }); b.send(splash); await p;
  a.drop(); await sleep(150); await a.reconnect(); await sleep(200);
  assert(a.prompt?.prompt.forceSwitch, 'no replacement screen after reconnect');
  const next = b.waitFor(real, 3000); a.send({ type: 'switch', toIndex: 1 }); await next;
});
test('drop during team preview', async () => {
  const { a, b, room } = await pair({ rules: { format: 'singles', teamPreview: true } });
  await sleep(100); a.drop(); await sleep(200); await a.reconnect([room]); await sleep(200);
  assert(a.prompt?.prompt.teamPreview, 'team preview did not come back');
  auto(a, b); assert((await playOut([a, b])).ok);
});
test('second tab opens and closes: first tab keeps playing', async () => {
  const { a, b, room } = await pair({ teams: [wall(), wall()] });
  const tab = new Bot(server.url, a.name, { id: a.id, autoplay: false });
  await tab.connect(); tab.socket.emit('joinRoom', { roomId: room, role: 'player' }); await sleep(150);
  tab.drop(); await sleep(150);
  const next = a.waitFor(real, 3000, 'turn 2 in the first tab');
  a.send(splash); b.send(splash); await next;
});
test('a late duplicate of an old action does not play the next turn', async () => {
  const { a, b, room } = await pair({ teams: [wall(), wall()] });
  const seq = a.prompt.seq;
  const next = a.waitFor(real, 3000);
  const send = () => a.socket.emit('sendAction', { roomId: room, playerId: a.id, seq, action: { ...splash, actorPlayerId: a.id } });
  send(); b.send(splash); await next; send(); await sleep(100);
  b.send(splash); await sleep(300);
  assert.strictEqual(b.turn, 2, 'turn 3 started without a real choice');
});
test('an impossible choice is refused and the choices come back', async () => {
  const { a, b } = await pair({ teams: [[mon('Snorlax', ['splash']), mon('Blissey', ['splash'])], [mon('Wobbuffet', ['splash'], { ability: 'Shadow Tag' }), mon('Blissey', ['splash'])]] });
  const again = a.waitFor(real, 3000);
  const err = a.waitFor('error', 3000);
  a.send({ type: 'switch', toIndex: 1 }); await again;
  assert(/trapped/i.test((await err).message));
  const next = b.waitFor(real, 3000); a.send(splash); b.send(splash); await next;
});
test('U-turn, then the rest of the turn, then a faint', async () => {
  const { a, b } = await pair({ teams: [[mon('Scizor', ['uturn'], { level: 30 }), mon('Magikarp', ['splash'], { level: 1 }), mon('Snorlax', ['splash'])], [mon('Shuckle', ['rockslide'], { level: 100 })]] });
  auto(a, b); a.choose = (p) => p.forceSwitch ? { type: 'switch', toIndex: p.side.pokemon.findIndex((m) => !m.active && !/fnt/.test(m.condition)) } : { type: 'move', moveIndex: 0, moveId: p.active[0].moves[0].id };
  a.act(); await sleep(1200);
  assert(a.ended || a.turn >= 2, 'battle froze');
});
test('last Pokemon faints on entry hazards: battle ends', async () => {
  const { a, b } = await pair({
    teams: [[mon('Electrode', ['explosion']), mon('Charizard', ['splash'], { extra: { currentHP: 5, maxHP: 100 } })], [mon('Snorlax', ['splash'])]],
    rules: { format: 'singles', startConditions: { side1: { sideHazards: { stealthRock: true } } } } });
  const p = a.waitFor((ev, q) => real(ev, q) && q.prompt.forceSwitch, 3000);
  a.send({ type: 'move', moveIndex: 0, moveId: 'explosion' }); b.send(splash); await p;
  const end = a.waitFor('battleEnd', 3000); a.send({ type: 'switch', toIndex: 1 });
  assert.strictEqual((await end).winner, b.id);
});
test('two players called Trainer: the right one wins', async () => {
  const { a, b } = await pair({ names: ['Trainer', 'Trainer'], teams: [[mon('Magikarp', ['splash'], { level: 1 })], [mon('Machamp', ['machpunch'])]] });
  const end = b.waitFor('battleEnd', 3000);
  a.send(splash); b.send({ type: 'move', moveIndex: 0, moveId: 'machpunch' });
  assert.strictEqual((await end).winner, b.id);
});
test('challenge survives a short drop', async () => {
  n++;
  const a = new Bot(server.url, `Ann${n}`, { id: `id-a${n}` }), b = new Bot(server.url, `Bob${n}`, { id: `id-b${n}` });
  await a.connect(); await b.connect();
  for (const x of [a, b]) x.socket.emit('joinRoom', { roomId: 'global-lobby', role: 'player' });
  await sleep(80);
  const made = b.waitFor('challengeCreated');
  a.socket.emit('createChallenge', { roomId: 'global-lobby', player: { id: a.id, name: a.name, team: randomTeam() }, rules: { format: 'singles' } });
  const { challenge } = await made;
  a.drop(); await sleep(200); await a.reconnect([]);
  const started = Promise.all([a.waitFor('battleStarted'), b.waitFor('battleStarted')]);
  b.socket.emit('respondChallenge', { roomId: 'global-lobby', challengeId: challenge.id, accepted: true, player: { id: b.id, name: b.name, team: randomTeam() } });
  await started;
});
test('Species Clause refuses a team and leaves the challenge open', async () => {
  n++;
  const bots = ['Ann', 'Bob'].map((x) => new Bot(server.url, `${x}${n}`, { id: `id-${x}${n}` }));
  for (const b of bots) { await b.connect(); b.socket.emit('joinRoom', { roomId: 'global-lobby', role: 'player' }); }
  await sleep(80);
  const made = bots[1].waitFor('challengeCreated');
  const team = (list) => ({ id: 'x', name: 'x', team: list });
  bots[0].socket.emit('createChallenge', { roomId: 'global-lobby', player: team(randomTeam()), rules: { format: 'singles', clauses: ['species'] } });
  const { challenge } = await made;
  const answer = (list) => bots[1].socket.emit('respondChallenge', { roomId: 'global-lobby', challengeId: challenge.id, accepted: true, player: team(list) });
  const err = bots[1].waitFor('error'); answer([mon('Snorlax', ['splash']), mon('Snorlax', ['splash'])]);
  assert(/Species Clause/.test((await err).message));
  const start = bots[1].waitFor('battleStarted'); answer(wall()); await start;
});
test('a spectator cannot act for a player', async () => {
  const { a, b, room } = await pair({ teams: [wall(), wall()] });
  const s = new Bot(server.url, 'Watcher', { autoplay: false }); await s.connect();
  s.socket.emit('joinRoom', { roomId: room, role: 'player' }); await sleep(100);
  s.socket.emit('sendAction', { roomId: room, playerId: a.id, action: splash }); await sleep(100);
  b.send(splash); await sleep(200);
  assert.strictEqual(b.lastResult?.state?.turn ?? 1, 1);
  assert(s.errors.length);
});
test('a team with a big custom sprite does not break the connection', async () => {
  const team = wall(); team[0].sprite = 'data:image/png;base64,' + 'A'.repeat(1_500_000);
  const { a, b } = await pair({ teams: [team, wall()] });
  assert(a.socket.connected && b.socket.connected);
});
test('20 random battles with constant connection drops all finish', async () => {
  const results = await Promise.all(Array.from({ length: 20 }, async () => {
    const { a, b, room } = await pair({ teams: [randomTeam().slice(0, 4), randomTeam().slice(0, 4)] });
    let live = true;
    const chaos = (async () => { while (live) { await sleep(60 + Math.random() * 250); if (!live) break; const x = Math.random() < 0.5 ? a : b; x.drop(); await sleep(Math.random() * 200); await x.reconnect([room]); } })();
    auto(a, b); a.thinkMs = b.thinkMs = 5;
    const r = await playOut([a, b], { stallMs: 5000, maxMs: 60000 }); live = false; await chaos.catch(() => {});
    a.drop(); b.drop(); return r;
  }));
  const bad = results.filter((r) => !r.ok);
  assert.strictEqual(bad.length, 0, `${bad.length}/20 froze: ${JSON.stringify(bad[0])}`);
});

process.on('unhandledRejection', () => {}); // a failed test already reports itself
(async () => {
  const only = process.argv[2];
  server = await startServer({ port: 4700 + Math.floor(Math.random() * 90) });
  let failed = 0;
  for (const [name, fn] of tests) {
    if (only && !name.includes(only)) continue;
    try { await fn(); console.log(`ok    ${name}`); } catch (e) { failed++; console.log(`FAIL  ${name}\n      ${String(e.message).split('\n')[0]}`); }
  }
  server.stop();
  console.log(failed ? `${failed} failed` : 'all passed');
  process.exit(failed ? 1 : 0);
})();
