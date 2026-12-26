/**
 * Battle map tests: people drop, everybody leaves, the server restarts, tokens reach the edge.
 * Run: node test/map-room.test.js
 */
const assert = require('assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { startServer, Bot, sleep } = require('./battle-harness');

const mapFile = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'pokettrpg-map-')), 'map-rooms.json');
const env = { MAP_ROOMS_FILE: mapFile };
const port = 4391;
const tests = [];
const test = (name, fn) => tests.push([name, fn]);
let server, n = 0;

const isMap = (roomId) => (ev, p) => ev === 'mapState' && p.roomId === roomId;
async function bot(name, id) { const b = new Bot(server.url, name, { id }); await b.connect(); return b; }
async function join(b, roomId, role = 'player') {
  const state = b.waitFor(isMap(roomId), 2000, 'the map');
  b.socket.emit('joinRoom', { roomId, role });
  return (await state).state;
}
/** An owner and a player on a fresh map, as the app does it (create, then join). */
async function table() {
  n++;
  const gm = await bot(`GM${n}`, `gm-${n}`); const pl = await bot(`Player${n}`, `pl-${n}`);
  const created = gm.waitFor('roomCreated');
  gm.socket.emit('createRoom', { name: `Map ${n}`, roomType: 'map' });
  const { id } = await created;
  await join(gm, id); await join(pl, id);
  return { gm, pl, id };
}
const listed = async (id) => (await (await fetch(`${server.url}/api/rooms`)).json()).find((r) => r.id === id);
async function edit(b, roomId, state) {
  // Moves from other people may still be on their way, so wait for this very change.
  const applied = (p) => Object.entries(state).every(([key, value]) => p.state[key] === value);
  const next = b.waitFor((ev, p) => isMap(roomId)(ev, p) && applied(p), 2000, 'the changed map');
  b.socket.emit('mapUpdate', { roomId, state });
  return (await next).state;
}
async function move(b, roomId, tokenId, x, y) {
  const next = b.waitFor(isMap(roomId), 2000, 'the map');
  b.socket.emit('mapTokenMove', { roomId, tokenId, x, y });
  return (await next).state.tokens.find((t) => t.id === tokenId);
}

test('the map survives everybody losing their connection', async () => {
  const { gm, pl, id } = await table();
  await move(pl, id, pl.id, 320, 256);
  gm.drop(); pl.drop(); await sleep(200);
  await pl.connect();
  const state = await join(pl, id);
  assert.strictEqual(state.tokens.find((t) => t.id === pl.id).x, 320);
});
test('the map survives everybody leaving, and the owner still owns it', async () => {
  const { gm, pl, id } = await table();
  gm.socket.emit('leaveRoom', { roomId: id }); pl.socket.emit('leaveRoom', { roomId: id }); await sleep(100);
  assert.strictEqual((await listed(id))?.mapOwnerId, gm.id);
  await join(gm, id);
  assert.strictEqual((await edit(gm, id, { gridSize: 40 })).gridSize, 40);
});
test('the map survives a server restart', async () => {
  const { gm, pl, id } = await table();
  await edit(gm, id, { background: 'https://example.com/cave.png' });
  await move(pl, id, pl.id, 128, 96);
  await sleep(1500);
  gm.drop(); pl.drop(); server.stop(); await sleep(300);
  server = await startServer({ port, env });
  assert.deepStrictEqual((await listed(id))?.players, []);
  await pl.connect();
  const state = await join(pl, id);
  assert.strictEqual(state.background, 'https://example.com/cave.png');
  assert.strictEqual(state.tokens.find((t) => t.id === pl.id).x, 128);
});
test('a damaged save file does not stop the server', async () => {
  server.stop(); await sleep(300);
  fs.writeFileSync(mapFile, '{"rooms": [{"id": 5}, null');
  server = await startServer({ port, env });
  await table();
});
test('a token cannot be dropped where nobody can see it', async () => {
  const { pl, id } = await table();
  const t = await move(pl, id, pl.id, 99999, 99999);
  assert(t.x + t.size <= 960 && t.y + t.size <= 640, `token ended at ${t.x},${t.y}`);
});
test('making the map smaller keeps every token on it', async () => {
  const { gm, pl, id } = await table();
  await move(pl, id, pl.id, 900, 600);
  const state = await edit(gm, id, { width: 400, height: 300 });
  for (const t of state.tokens) assert(t.x + t.size <= 400 && t.y + t.size <= 300, `${t.name} is off the map`);
});
test('saving only the settings leaves the tokens alone', async () => {
  const { gm, pl, id } = await table();
  await move(pl, id, pl.id, 320, 256);
  const state = await edit(gm, id, { gridSize: 64 });
  assert.strictEqual(state.tokens.length, 2);
  assert.strictEqual(state.tokens.find((t) => t.id === pl.id).x, 320);
});
test('only the owner can delete a map', async () => {
  const { gm, pl, id } = await table();
  pl.socket.emit('deleteMapRoom', { roomId: id }); await sleep(150);
  assert(await listed(id));
  const gone = pl.waitFor((ev, p) => ev === 'roomRemoved' && p === id, 2000, 'roomRemoved');
  gm.socket.emit('deleteMapRoom', { roomId: id }); await gone;
  assert(!(await listed(id)));
});
test('ordinary empty rooms are still cleaned up', async () => {
  const a = await bot('Solo', 'solo');
  const created = a.waitFor('roomCreated');
  a.socket.emit('createRoom', { name: 'Battle' });
  const { id } = await created;
  a.socket.emit('joinRoom', { roomId: id, role: 'player' }); await sleep(100);
  a.socket.emit('leaveRoom', { roomId: id }); await sleep(100);
  assert(!(await listed(id)));
});

(async () => {
  server = await startServer({ port, env });
  let failed = 0;
  for (const [name, fn] of tests) {
    try { await fn(); console.log(`ok   ${name}`); }
    catch (err) { failed++; console.log(`FAIL ${name}\n     ${err.message}`); }
  }
  server.stop();
  console.log(`${tests.length - failed}/${tests.length} passed`);
  process.exit(failed ? 1 : 0);
})();
