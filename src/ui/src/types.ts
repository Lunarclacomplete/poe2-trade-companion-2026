export type Rarity =
  | 'Normal'
  | 'Magic'
  | 'Rare'
  | 'Unique'
  | 'Currency'
  | 'Gem'
  | 'Divination Card'
  | 'Quest'
  | 'Relic'
  | 'Unknown'
  | string;

export interface ItemData {
  name: string;
  base_type: string;
  mods: string[];
  rarity: Rarity;
  item_class: string;
  item_level: number | null;
}

export interface PriceResult {
  low: number;
  median: number;
  high: number;
  currency: string;
  sample_size: number;
  updated_at: number;
  source?: 'live' | 'cache';
}

export interface Listing {
  id: string;
  item_name: string;
  price_amount: number;
  price_currency: string;
  seller: string;
  listed_at: string;
}

export interface CurrencyRates {
  chaos_to_divine: number;
  exalted_to_chaos: number;
  updated_at: number;
}
