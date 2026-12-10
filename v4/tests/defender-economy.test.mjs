import test from 'node:test';
import assert from 'node:assert/strict';
import { DEFENDER_TIERS, TOTAL_DEFENDER_COST, freshDefense, normalizeDefense, buyDefender, equipDefender, buyDefenderAmmo, installDefenderAmmo, consumeDefenderAmmo, isDefenderOutOfAmmo } from '../src/defender-economy.mjs';
const starter = (wallet = 10_000_000) => ({ wallet, defense: freshDefense() });
test('exact tier economy, no x3 legacy prices', () => {
  assert.deepEqual(DEFENDER_TIERS.map(t => t.unlockCost), [50000,90000,165000,300000,550000,1000000,1850000,3500000]);
  assert.equal(TOTAL_DEFENDER_COST, 7505000);
});
test('defender unlocks are sequential, exact-cost, and never charged twice', () => {
  const zero = starter(49999);
  assert.equal(buyDefender(zero,'noob'), zero);
  const skip = starter();
  assert.equal(buyDefender(skip,'patriot'), skip);
  let s = starter(140000);
  s = buyDefender(s,'noob');
  assert.equal(s.wallet,90000);
  s = buyDefender(s,'patriot');
  assert.equal(s.wallet,0);
  assert.deepEqual(s.defense.owned,['noob','patriot']);
  assert.equal(buyDefender(s,'patriot'),s);
  assert.equal(equipDefender(s,'s-500'),s);
});
test('separate purchases and manual load; no free auto-restock', () => {
  let s = buyDefender(starter(100000),'noob');
  const noPrices = s;
  assert.equal(buyDefenderAmmo(s,'noob',3),noPrices);
  s = buyDefenderAmmo(s,'noob',3,{noob:1000});
  assert.equal(s.wallet,47000);
  assert.equal(s.defense.reserve.noob,3);
  assert.equal(isDefenderOutOfAmmo(s,'noob'),true);
  s = installDefenderAmmo(s,'noob',2);
  s = installDefenderAmmo(s,'noob',2);
  assert.equal(s.defense.loaded.noob,2);
  assert.equal(s.defense.reserve.noob,1);
  assert.equal(installDefenderAmmo(s,'noob',2),s);
  s = consumeDefenderAmmo(s,'noob');
  s = consumeDefenderAmmo(s,'noob');
  assert.equal(isDefenderOutOfAmmo(s,'noob'),true);
  assert.equal(s.defense.reserve.noob,1);
  assert.equal(consumeDefenderAmmo(s,'noob'),s);
});
test('reject negative, unknown, invalid or unaffordable transactions', () => {
  const s = buyDefender(starter(50000),'noob');
  for(const qty of [-1,0,1.5,1001]) assert.equal(buyDefenderAmmo(s,'noob',qty,{noob:1}),s);
  assert.equal(buyDefenderAmmo(s,'noob',1,{noob:0}),s);
  assert.equal(buyDefenderAmmo(s,'s-500',1,{'s-500':1}),s);
  assert.equal(installDefenderAmmo(s,'noob',4),s);
});
test('normalize strips unknown defender IDs and unsafe ammo quantities', () => {
  assert.deepEqual(normalizeDefense({owned:['bogus','noob','noob'],equipped:'bogus',reserve:{noob:-1,bogus:9},loaded:{noob:2.4}}), {owned:['noob'],equipped:null,reserve:{},loaded:{}});
});
