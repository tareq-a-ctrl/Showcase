import { freshDefense, normalizeDefense } from './defender-economy.mjs';
export const KEY='sentinel.frontier.v4';
export const PRICE=25000;
export const fresh=()=>({version:4,wallet:0,superHardUnlocked:false,device:'pc',city:1,rebirths:0,visits:[],volume:0.5,defense:freshDefense()});
export function normalize(raw){const d=fresh();if(!raw||typeof raw!=='object')return d;const n=(x,max=Number.MAX_SAFE_INTEGER)=>Number.isSafeInteger(x)&&x>=0?Math.min(x,max):0;return {...d,wallet:n(raw.wallet),superHardUnlocked:raw.superHardUnlocked===true,device:raw.device==='mobile'?'mobile':'pc',city:Math.max(1,n(raw.city,25)),rebirths:n(raw.rebirths,15),visits:Array.isArray(raw.visits)?[...new Set(raw.visits.filter(x=>typeof x==='string'&&x.length<40))].slice(0,8):[],volume:typeof raw.volume==='number'&&Number.isFinite(raw.volume)?Math.max(0,Math.min(1,raw.volume)):d.volume,defense:normalizeDefense(raw.defense)};}
export function unlock(s){if(s.superHardUnlocked||s.wallet<PRICE)return s;return {...s,wallet:s.wallet-PRICE,superHardUnlocked:true};}
export function reward(s,hard=false){if(hard&&!s.superHardUnlocked)return s;return {...s,wallet:Math.min(Number.MAX_SAFE_INTEGER,s.wallet+(hard?250000:1000))};}
export function rebirth(s){if(s.rebirths>=15||s.wallet<50000)return s;return {...s,wallet:0,city:1,rebirths:s.rebirths+1};}
export function upgrade(s){let cost=s.city*1000;return s.city<25&&s.wallet>=cost?{...s,wallet:s.wallet-cost,city:s.city+1}:s;}
export function load(store){try{return normalize(JSON.parse(store.getItem(KEY)));}catch{return fresh();}}
export function save(store,s){try{store.setItem(KEY,JSON.stringify(s));return true;}catch{return false;}}
