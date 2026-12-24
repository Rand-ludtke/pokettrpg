/**
 * Plays battles with random teams from the WHOLE app dex on a private server.
 * Usage: node test/all-dex-soak.js [battles] [singles|doubles|triples]
 * Needs test/.app-dex.json, written by: node ../tauri-app/scripts/sync-battle-dex.mjs --dump test/.app-dex.json
 */
const H = require('./battle-harness');
const dex = JSON.parse(require('fs').readFileSync(process.env.APP_DEX || __dirname + '/.app-dex.json', 'utf8'));
const pick = (a) => a[Math.floor(Math.random() * a.length)];
const species = Object.values(dex.pokedex).filter((p) => p.baseStats && !p.battleOnly && !/^(Testmon|MissingNo|Dinomon)/.test(p.name));
const moves = Object.values(dex.moves).filter((m) => m.name && m.type && !m.isZ && !m.isMax && !/^(TM|HM)\d/.test(m.name));
const fan = { species: species.filter((p) => p.isNonstandard === 'Custom'), moves: moves.filter((m) => m.isNonstandard === 'Custom') };
const items = Object.values(dex.items);
const abilities = Object.values(dex.abilities).filter((a) => a.name);
const stoneFor = (p) => Object.values(dex.pokedex).find((q) => q.baseSpecies === p.name && q.isMega && q.requiredItem)?.requiredItem;
const mon = () => {
  const p = pick(Math.random() < 0.8 ? fan.species : species);
  return {
    id: `m${Math.random()}`, name: p.name, species: p.name, level: 50, types: p.types, baseStats: p.baseStats, currentHP: 100, maxHP: 100,
    ability: Math.random() < 0.6 ? pick(Object.values(p.abilities || { 0: 'Pressure' })) : pick(abilities).name, item: stoneFor(p) || pick(items).name, nature: 'Jolly', evs: { hp: 4 }, ivs: {},
    moves: [0, 1, 2, 3].map(() => pick(Math.random() < 0.7 ? fan.moves : moves)).map((m) => ({ name: m.name, type: m.type, category: m.category, power: m.basePower })),
  };
};
(async () => {
  const N = +process.argv[2] || 40, fmt = process.argv[3] || 'singles';
  const s = await H.startServer({ port: 4400 + Math.floor(Math.random() * 90) });
  let ok = 0, i = 0; const bad = [], refused = {};
  await Promise.all(Array.from({ length: 4 }, async () => {
    while (i < N) {
      const k = i++; const bots = [0, 1].map((b) => new H.Bot(s.url, `D${k}_${b}`));
      for (const b of bots) {
        b.onError = (e) => { const m = e.message.replace(/ (for|a target).*/, ''); refused[m] = (refused[m] || 0) + 1; };
        b.choose = (p, self) => { const a = H.defaultChoose(p, self); if (a?.type === 'move' && p.active?.[0]?.canMegaEvo) a.mega = true; return a; };
        await b.connect();
      }
      const teams = bots.map(() => Array.from({ length: 4 }, mon));
      let r; try { await H.startBattle(bots, teams, { format: fmt }); r = await H.playOut(bots, { stallMs: 4000, maxMs: 40000 }); } catch (e) { r = { ok: false, reason: e.message }; }
      const errs = bots[0].events.filter((e) => e.ev === 'battleNotice').map((e) => e.p.message);
      if (r.ok && !errs.length) ok++; else bad.push({ ...r, errs, teams: r.ok ? undefined : teams.map((t) => t.map((m) => m.name)), log: bots[0].log.slice(-6) });
      bots.forEach((b) => b.drop());
    }
  }));
  const problems = [...new Set(s.log().split('\n').filter((l) => /TypeError|ReferenceError|Engine error|not in the dex|unknown species|refused for/.test(l)).map((l) => l.replace(/\(\["[^)]*\)|room \w+/g, '').slice(0, 170)))];
  console.log(`${fmt}: ${ok}/${N} battles finished cleanly`); if (bad.length) console.log(JSON.stringify(bad.slice(0, 4), null, 1).slice(0, 3000));
  if (Object.keys(refused).length) console.log('refused choices', refused);
  if (problems.length) console.log(`server messages:\n  ${problems.slice(0, 25).join('\n  ')}`);
  s.stop(); process.exit(ok === N ? 0 : 1);
})();
