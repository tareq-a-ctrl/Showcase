import test from 'node:test';
import assert from 'node:assert/strict';
import {fresh,normalize,save,load,rebirth} from '../src/state.mjs';
import {buyDefender,buyDefenderAmmo,installDefenderAmmo} from '../src/defender-economy.mjs';
test('migrate old V4 local save safely', () => {
  const s=normalize({version:4,wallet:50000,superHardUnlocked:true});
  assert.equal(s.wallet,50000);
  assert.deepEqual(s.defense,{owned:[],equipped:null,reserve:{},loaded:{}});
});
test('owned defense and installed missiles survive save/load and Rebirth', () => {
  let s=buyDefender({...fresh(),wallet:150000},'noob');
  s=buyDefenderAmmo(s,'noob',2,{noob:1000});
  s=installDefenderAmmo(s,'noob',2);
  const m=new Map();const store={setItem:(k,v)=>m.set(k,v),getItem:k=>m.get(k)};
  assert.equal(save(store,s),true);
  assert.deepEqual(load(store),s);
  const reset=rebirth(s);
  assert.deepEqual(reset.defense,s.defense);
});
