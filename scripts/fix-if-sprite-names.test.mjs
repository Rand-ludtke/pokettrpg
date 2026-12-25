// node --test scripts/fix-if-sprite-names.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import { planNames, makeConverter, letters } from './fix-if-sprite-names.mjs';

const ifToNat = { 319: 390, 390: 304, 276: 252, 252: 298, 552: 351, 553: 351 };
const natToIf = { 390: 319, 304: 390, 252: 276, 298: 252, 351: 552 };
const convert = makeConverter(ifToNat, natToIf);
const originals = [['319', 'chimchar'], ['390', 'aron'], ['276', 'treecko'], ['276a', 'treecko-a'], ['252', 'azurill'],
  ['552', 'castform'], ['552a', 'castform-a'], ['553', 'sunny'], ['1.319', 'bulba-chim'], ['25', 'pika']];
const result = (files, p) => {
  const now = new Map(files.map((f) => [f.name, f.md5]));
  const moved = p.moves.map((m) => [m.to, now.get(m.from)]);
  for (const x of [...p.moves, ...p.park]) now.delete(x.from);
  for (const [to, md5] of moved) { assert.ok(!now.has(to), `clash on ${to}`); now.set(to, md5); }
  return Object.fromEntries(now);
};
const want = { 390: 'chimchar', 304: 'aron', 252: 'treecko', '252a': 'treecko-a', 298: 'azurill', 351: 'castform', '351a': 'castform-a', '351b': 'sunny', '1.390': 'bulba-chim', 25: 'pika' };

test('original, over-renamed and correct folders all end up the same', () => {
  const raw = originals.map(([name, md5]) => ({ name, md5 }));
  const twice = [['304', 'chimchar'], ['304a', 'aron'], ['298', 'treecko'], ['298a', 'treecko-a'], ['298b', 'azurill'], ['351', 'sunny'], ['351a', 'castform'], ['351aa', 'castform-a'], ['1.304', 'bulba-chim'], ['25', 'pika']].map(([name, md5]) => ({ name, md5 }));
  const right = Object.entries(want).map(([name, md5]) => ({ name, md5 }));
  for (const files of [raw, twice, right]) assert.deepEqual(result(files, planNames(files, originals, convert)), want);
  const again = planNames(right, originals, convert);
  assert.equal(again.moves.length + again.park.length + again.copies.length, 0);
});

test('duplicates are parked and unidentified files are left alone unless they hold a needed name', () => {
  const files = [{ name: '319', md5: 'chimchar' }, { name: '304', md5: 'chimchar' }, { name: '390', md5: 'mystery' }, { name: '40001', md5: 'delta' }];
  const p = planNames(files, originals, convert);
  assert.deepEqual(p.moves.map((m) => m.to), ['390']);
  assert.deepEqual(p.park.map((x) => x.why).sort(), ['duplicate', 'unidentified']);
  assert.deepEqual(p.unknown, ['40001']);
});

test('letters', () => assert.deepEqual([0, 25, 26, 52].map(letters), ['a', 'z', 'aa', 'ba']));
