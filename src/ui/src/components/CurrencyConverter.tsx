import { useCallback, useEffect, useMemo, useState } from 'react';
import { getRates } from '../api';
import type { CurrencyRates } from '../types';

const REFRESH_INTERVAL_MS = 60_000;
const CURRENCIES = ['chaos', 'divine', 'exalted'] as const;
type CurrencyCode = (typeof CURRENCIES)[number];

const LABELS: Record<CurrencyCode, string> = {
  chaos: 'Chaos Orb',
  divine: 'Divine Orb',
  exalted: 'Exalted Orb',
};

function chaosPerUnit(rates: CurrencyRates): Record<CurrencyCode, number> {
  return {
    chaos: 1,
    divine: rates.chaos_to_divine,
    exalted: rates.exalted_to_chaos,
  };
}

export function CurrencyConverter() {
  const [rates, setRates] = useState<CurrencyRates | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [amount, setAmount] = useState('1');
  const [fromCurrency, setFromCurrency] = useState<CurrencyCode>('divine');
  const [toCurrency, setToCurrency] = useState<CurrencyCode>('chaos');

  const loadRates = useCallback(async (force = false) => {
    setLoading(true);
    try {
      const nextRates = await getRates(force);
      setRates(nextRates);
      setError(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Unable to load currency rates.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadRates(false);
    const timer = window.setInterval(() => {
      void loadRates(false);
    }, REFRESH_INTERVAL_MS);
    return () => window.clearInterval(timer);
  }, [loadRates]);

  const parsedAmount = Number.parseFloat(amount.replace(',', '.'));
  const converted = useMemo(() => {
    if (!rates || !Number.isFinite(parsedAmount) || parsedAmount < 0) return null;
    const factors = chaosPerUnit(rates);
    if (factors[fromCurrency] <= 0 || factors[toCurrency] <= 0) return null;
    return (parsedAmount * factors[fromCurrency]) / factors[toCurrency];
  }, [rates, parsedAmount, fromCurrency, toCurrency]);

  const swapCurrencies = () => {
    setFromCurrency(toCurrency);
    setToCurrency(fromCurrency);
  };

  return (
    <section className="section">
      <div className="section__head">
        <div>
          <h2>Currency Converter</h2>
          <p className="muted">
            Rates are refreshed from the official trade exchange at most once every 60 seconds and
            served from memory in between.
          </p>
        </div>
        <button
          className="button"
          type="button"
          onClick={() => void loadRates(true)}
          disabled={loading}
        >
          {loading ? 'Refreshing...' : 'Refresh rates'}
        </button>
      </div>

      {error && (
        <div className="alert alert--error" role="alert">
          {error}
        </div>
      )}

      <article className="card converter-card">
        <div className="converter-row">
          <label className="field field--grow">
            <span>Amount</span>
            <input
              type="text"
              inputMode="decimal"
              value={amount}
              onChange={(event) => setAmount(event.target.value)}
              placeholder="1"
            />
          </label>
          <label className="field">
            <span>From</span>
            <select
              value={fromCurrency}
              onChange={(event) => setFromCurrency(event.target.value as CurrencyCode)}
            >
              {CURRENCIES.map((code) => (
                <option key={code} value={code}>
                  {LABELS[code]}
                </option>
              ))}
            </select>
          </label>
          <button
            className="button button--icon"
            type="button"
            onClick={swapCurrencies}
            aria-label="Swap currencies"
          >
            Swap
          </button>
          <label className="field">
            <span>To</span>
            <select
              value={toCurrency}
              onChange={(event) => setToCurrency(event.target.value as CurrencyCode)}
            >
              {CURRENCIES.map((code) => (
                <option key={code} value={code}>
                  {LABELS[code]}
                </option>
              ))}
            </select>
          </label>
        </div>
        <div className="converter-result">
          <span className="muted">
            {amount || '0'} {fromCurrency} =
          </span>
          <strong>
            {converted === null ? '-' : converted.toFixed(converted >= 100 ? 1 : 3)} {toCurrency}
          </strong>
        </div>
      </article>

      <div className="rates-grid">
        <article className="card rate-card">
          <span className="muted">Divine Orb</span>
          <strong>{rates ? `${rates.chaos_to_divine.toFixed(1)} chaos` : '...'}</strong>
          <span className="muted small">chaos per 1 divine</span>
        </article>
        <article className="card rate-card">
          <span className="muted">Exalted Orb</span>
          <strong>{rates ? `${rates.exalted_to_chaos.toFixed(1)} chaos` : '...'}</strong>
          <span className="muted small">chaos per 1 exalted</span>
        </article>
      </div>

      {rates && rates.updated_at > 0 && (
        <p className="muted small">
          Rates updated {new Date(rates.updated_at * 1000).toLocaleString()}
        </p>
      )}
    </section>
  );
}
