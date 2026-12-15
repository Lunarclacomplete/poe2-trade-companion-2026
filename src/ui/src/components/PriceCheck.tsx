import { useCallback, useEffect, useRef, useState } from 'react';
import { priceCheck } from '../api';
import type { ItemData, PriceResult } from '../types';

interface PriceCheckProps {
  hotkeyTick?: number;
}

type RequestStatus = 'idle' | 'loading' | 'ready' | 'error';

function formatPrice(value: number): string {
  if (!Number.isFinite(value)) return '-';
  if (value >= 100) return value.toFixed(0);
  return value.toFixed(2).replace(/\.?0+$/, '');
}

export function PriceCheck({ hotkeyTick = 0 }: PriceCheckProps) {
  const [status, setStatus] = useState<RequestStatus>('idle');
  const [error, setError] = useState<string | null>(null);
  const [item, setItem] = useState<ItemData | null>(null);
  const [price, setPrice] = useState<PriceResult | null>(null);
  const latestRequest = useRef(0);
  const lastTick = useRef(0);

  const runPriceCheck = useCallback(async () => {
    const requestId = latestRequest.current + 1;
    latestRequest.current = requestId;
    setStatus('loading');
    setError(null);
    try {
      const response = await priceCheck();
      if (requestId !== latestRequest.current) return;
      setItem(response.item);
      setPrice(response.price);
      setStatus('ready');
    } catch (err) {
      if (requestId !== latestRequest.current) return;
      setError(err instanceof Error ? err.message : 'Price check failed.');
      setStatus('error');
    }
  }, []);

  useEffect(() => {
    if (hotkeyTick > 0 && hotkeyTick !== lastTick.current) {
      lastTick.current = hotkeyTick;
      void runPriceCheck();
    }
  }, [hotkeyTick, runPriceCheck]);

  return (
    <section className="section">
      <div className="section__head">
        <div>
          <h2>Price Check</h2>
          <p className="muted">
            Copy an item in game (Ctrl+C), then press Ctrl+D. One press reads the clipboard once
            and sends one trade query.
          </p>
        </div>
        <button
          className="button button--primary"
          type="button"
          onClick={() => void runPriceCheck()}
          disabled={status === 'loading'}
        >
          {status === 'loading' ? 'Checking...' : 'Check clipboard (Ctrl+D)'}
        </button>
      </div>

      {status === 'error' && (
        <div className="alert alert--error" role="alert">
          {error}
        </div>
      )}

      {item && (
        <article className="card item-card">
          <header className="item-card__header">
            <div>
              <h3>{item.name || item.base_type || 'Unknown item'}</h3>
              {item.base_type && item.base_type !== item.name && (
                <p className="muted">{item.base_type}</p>
              )}
            </div>
            <div className="chips">
              <span className={`chip chip--${item.rarity.toLowerCase().replace(/\s+/g, '-')}`}>
                {item.rarity}
              </span>
              {item.item_class && <span className="chip">{item.item_class}</span>}
              {item.item_level !== null && item.item_level !== undefined && (
                <span className="chip">iLvl {item.item_level}</span>
              )}
            </div>
          </header>
          {item.mods.length > 0 && (
            <ul className="mods">
              {item.mods.map((mod, index) => (
                <li key={`${index}-${mod}`}>{mod}</li>
              ))}
            </ul>
          )}
        </article>
      )}

      {price && (
        <article className="card price-card">
          <header className="price-card__header">
            <h3>Estimated price</h3>
            <span className="chips">
              <span className={`chip ${price.source === 'cache' ? 'chip--cache' : 'chip--live'}`}>
                {price.source === 'cache' ? 'offline cache' : 'live trade API'}
              </span>
              <span className="chip">
                {price.sample_size} listing{price.sample_size === 1 ? '' : 's'}
              </span>
            </span>
          </header>
          <div className="price-grid">
            <div className="price-grid__cell">
              <span className="price-grid__label">Low</span>
              <strong>
                {formatPrice(price.low)} {price.currency}
              </strong>
            </div>
            <div className="price-grid__cell price-grid__cell--median">
              <span className="price-grid__label">Median</span>
              <strong>
                {formatPrice(price.median)} {price.currency}
              </strong>
            </div>
            <div className="price-grid__cell">
              <span className="price-grid__label">High</span>
              <strong>
                {formatPrice(price.high)} {price.currency}
              </strong>
            </div>
          </div>
          {price.sample_size === 0 && (
            <p className="muted">No online listings were found for this item.</p>
          )}
          {price.updated_at > 0 && (
            <p className="muted small">
              Updated {new Date(price.updated_at * 1000).toLocaleString()}
            </p>
          )}
        </article>
      )}

      {status === 'idle' && !item && (
        <div className="empty-state">
          <p>No price check yet.</p>
          <p className="muted">
            Hover an item in your stash or inventory, press Ctrl+C in game, then hit Ctrl+D or the
            button above.
          </p>
        </div>
      )}
    </section>
  );
}
