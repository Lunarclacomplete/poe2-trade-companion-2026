import type { CurrencyRates, ItemData, Listing, PriceResult } from './types';

export interface PriceCheckResponse {
  item: ItemData;
  price: PriceResult;
  item_hash: string;
}

export interface LiveSearchResponse {
  listings: Listing[];
}

export interface ConvertResponse {
  amount: number;
  from_currency: string;
  to_currency: string;
  value: number;
  rates: CurrencyRates;
}

interface CompanionBridge {
  request<T>(method: string, params?: Record<string, unknown>): Promise<T>;
  onHotkey(callback: () => void): () => void;
}

declare global {
  interface Window {
    poe2Companion?: CompanionBridge;
  }
}

export class BackendUnavailableError extends Error {
  constructor(message: string) {
    super(message);
    this.name = 'BackendUnavailableError';
  }
}

export async function requestBackend<T>(
  method: string,
  params: Record<string, unknown> = {},
): Promise<T> {
  const bridge = window.poe2Companion;
  if (!bridge) {
    throw new BackendUnavailableError(
      'Desktop bridge is not available. Launch the app through electron:dev or electron:start.',
    );
  }
  return bridge.request<T>(method, params);
}

export function priceCheck(text?: string, useCache = true): Promise<PriceCheckResponse> {
  const params: Record<string, unknown> = { use_cache: useCache };
  if (text !== undefined) {
    params.text = text;
  }
  return requestBackend<PriceCheckResponse>('price_check', params);
}

export function liveSearch(criteria: string, limit = 20): Promise<LiveSearchResponse> {
  return requestBackend<LiveSearchResponse>('live_search', { criteria, limit });
}

export function getRates(force = false): Promise<CurrencyRates> {
  return requestBackend<CurrencyRates>('get_rates', { force });
}

export function convertCurrency(
  amount: number,
  from: string,
  to: string,
): Promise<ConvertResponse> {
  return requestBackend<ConvertResponse>('convert', { amount, from, to });
}

export function onHotkey(callback: () => void): () => void {
  const bridge = window.poe2Companion;
  if (!bridge) {
    return () => undefined;
  }
  return bridge.onHotkey(callback);
}
