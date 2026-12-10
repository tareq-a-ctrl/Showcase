/** Fictional Sentinel Frontier arcade defender economy; no real-world behavior. */
export const DEFENDER_TIERS = Object.freeze([
  { id: 'noob', name: 'Noob Defender', unlockCost: 50_000 },
  { id: 'patriot', name: 'Patriot Air Defense', unlockCost: 90_000 },
  { id: 'thaad', name: 'THAAD', unlockCost: 165_000 },
  { id: 'davids-sling', name: "David's Sling", unlockCost: 300_000 },
  { id: 'iron-dome', name: 'Iron Dome', unlockCost: 550_000 },
  { id: 's-300', name: 'S-300', unlockCost: 1_000_000 },
  { id: 's-400', name: 'S-400', unlockCost: 1_850_000 },
  { id: 's-500', name: 'S-500', unlockCost: 3_500_000 },
].map(tier => Object.freeze(tier)));
export const TOTAL_DEFENDER_COST = DEFENDER_TIERS.reduce((sum, tier) => sum + tier.unlockCost, 0);
const ids = new Set(DEFENDER_TIERS.map(tier => tier.id));
const count = value => Number.isSafeInteger(value) && value >= 0 && value <= 1_000_000 ? value : 0;
const validWallet = value => Number.isSafeInteger(value) && value >= 0;
export const freshDefense = () => ({ owned: [], equipped: null, reserve: {}, loaded: {} });

/** Preserve only known defender IDs and safe inventory quantities. */
export function normalizeDefense(raw) {
  if (!raw || typeof raw !== 'object') return freshDefense();
  const owned = DEFENDER_TIERS.map(t => t.id).filter(id => Array.isArray(raw.owned) && raw.owned.includes(id));
  const reserve = {};
  const loaded = {};
  for (const id of ids) {
    if (count(raw.reserve?.[id])) reserve[id] = count(raw.reserve[id]);
    if (count(raw.loaded?.[id])) loaded[id] = count(raw.loaded[id]);
  }
  return { owned, equipped: owned.includes(raw.equipped) ? raw.equipped : null, reserve, loaded };
}

/** Defender tiers must be purchased in order; purchases persist after Rebirth. */
export function buyDefender(state, id) {
  const index = DEFENDER_TIERS.findIndex(t => t.id === id);
  if (index < 0 || !validWallet(state?.wallet)) return state;
  const defense = normalizeDefense(state.defense);
  if (defense.owned.includes(id) || (index > 0 && !defense.owned.includes(DEFENDER_TIERS[index - 1].id))) return state;
  const price = DEFENDER_TIERS[index].unlockCost;
  if (state.wallet < price) return state;
  return { ...state, wallet: state.wallet - price, defense: { ...defense, owned: [...defense.owned, id], equipped: id } };
}

export function equipDefender(state, id) {
  const defense = normalizeDefense(state?.defense);
  if (!defense.owned.includes(id)) return state;
  return { ...state, defense: { ...defense, equipped: id } };
}

/** Prices are supplied by game balance config, never invented by this module. */
export function buyDefenderAmmo(state, id, quantity, unitPrices) {
  if (!validWallet(state?.wallet) || !ids.has(id) || !Number.isSafeInteger(quantity) || quantity < 1 || quantity > 1000) return state;
  const unitPrice = unitPrices?.[id];
  if (!Number.isSafeInteger(unitPrice) || unitPrice < 1) return state;
  const defense = normalizeDefense(state.defense);
  if (!defense.owned.includes(id)) return state;
  const total = quantity * unitPrice;
  const oldReserve = defense.reserve[id] ?? 0;
  if (!Number.isSafeInteger(total) || total > state.wallet || !Number.isSafeInteger(oldReserve + quantity) || oldReserve + quantity > 1_000_000) return state;
  return { ...state, wallet: state.wallet - total, defense: { ...defense, reserve: { ...defense.reserve, [id]: oldReserve + quantity } } };
}

/** Manual installation consumes exactly one purchased inventory item. */
export function installDefenderAmmo(state, id, capacity) {
  if (!ids.has(id) || !Number.isSafeInteger(capacity) || capacity < 1 || capacity > 1000) return state;
  const defense = normalizeDefense(state?.defense);
  const loaded = defense.loaded[id] ?? 0;
  const stored = defense.reserve[id] ?? 0;
  if (!defense.owned.includes(id) || !stored || loaded >= capacity) return state;
  return { ...state, defense: { ...defense, reserve: { ...defense.reserve, [id]: stored - 1 }, loaded: { ...defense.loaded, [id]: loaded + 1 } } };
}

/** Called only after a valid fictional arcade launch event. Does not auto-reload. */
export function consumeDefenderAmmo(state, id) {
  const defense = normalizeDefense(state?.defense);
  const loaded = defense.loaded[id] ?? 0;
  if (!defense.owned.includes(id) || !loaded) return state;
  return { ...state, defense: { ...defense, loaded: { ...defense.loaded, [id]: loaded - 1 } } };
}

export function isDefenderOutOfAmmo(state, id) {
  if (!ids.has(id)) return true;
  const defense = normalizeDefense(state?.defense);
  return !defense.owned.includes(id) || !(defense.loaded[id] > 0);
}
