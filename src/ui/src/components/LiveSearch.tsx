import { useEffect, useRef, useState } from 'react';
import type { FormEvent } from 'react';
import { liveSearch } from '../api';
import type { Listing } from '../types';

const POLL_INTERVAL_MS = 10_000;

type SearchStatus = 'idle' | 'loading' | 'ready' | 'error';

export function LiveSearch() {
  const [criteriaInput, setCriteriaInput] = useState('');
  const [activeCriteria, setActiveCriteria] = useState<string | null>(null);
  const [status, setStatus] = useState<SearchStatus>('idle');
  const [error, setError] = useState<string | null>(null);
  const [listings, setListings] = useState<Listing[]>([]);
  const [freshIds, setFreshIds] = useState<Set<string>>(new Set());
  const seenIds = useRef<Set<string>>(new Set());

  useEffect(() => {
    if (!activeCriteria) return;
    let active = true;

    const pollOnce = async () => {
      try {
        const response = await liveSearch(activeCriteria, 20);
        if (!active) return;
        const fresh = response.listings.filter((listing) => !seenIds.current.has(listing.id));
        response.listings.forEach((listing) => seenIds.current.add(listing.id));
        setListings(response.listings);
        setFreshIds(new Set(fresh.map((listing) => listing.id)));
        setStatus('ready');
        setError(null);
      } catch (err) {
        if (!active) return;
        setStatus('error');
        setError(err instanceof Error ? err.message : 'Live search failed.');
      }
    };

    void pollOnce();
    const timer = window.setInterval(() => {
      void pollOnce();
    }, POLL_INTERVAL_MS);

    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, [activeCriteria]);

  const handleStart = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const trimmed = criteriaInput.trim();
    if (!trimmed) {
      setError('Enter an item name, base type or search phrase.');
      setStatus('error');
      return;
    }
    seenIds.current = new Set();
    setListings([]);
    setFreshIds(new Set());
    setError(null);
    setStatus('loading');
    setActiveCriteria(trimmed);
  };

  const handleStop = () => {
    setActiveCriteria(null);
    setStatus('idle');
  };

  const isRunning = activeCriteria !== null;

  return (
    <section className="section">
      <div className="section__head">
        <div>
          <h2>Live Search</h2>
          <p className="muted">
            Checks the official trade API every {POLL_INTERVAL_MS / 1000} seconds while running and
            marks new listings as in-app notifications. Each check is one read-only trade query.
          </p>
        </div>
      </div>

      <form className="search-form" onSubmit={handleStart}>
        <input
          className="input"
          type="text"
          value={criteriaInput}
          onChange={(event) => setCriteriaInput(event.target.value)}
          placeholder="Item name, base type or search phrase, e.g. Divine Orb"
          aria-label="Live search criteria"
        />
        {isRunning ? (
          <button className="button" type="button" onClick={handleStop}>
            Stop live search
          </button>
        ) : (
          <button className="button button--primary" type="submit">
            Start live search
          </button>
        )}
      </form>

      {error && (
        <div className="alert alert--error" role="alert">
          {error}
        </div>
      )}

      {isRunning && (
        <p className="muted small">
          Watching <strong>{activeCriteria}</strong> - one read-only query every{' '}
          {POLL_INTERVAL_MS / 1000} seconds.
        </p>
      )}

      {freshIds.size > 0 && status === 'ready' && (
        <div className="alert alert--info" role="status">
          {freshIds.size} new listing{freshIds.size === 1 ? '' : 's'} found.
        </div>
      )}

      {listings.length > 0 ? (
        <ul className="listing-list">
          {listings.map((listing) => (
            <li
              key={listing.id}
              className={`listing ${freshIds.has(listing.id) ? 'listing--fresh' : ''}`}
            >
              <div className="listing__main">
                <strong>{listing.item_name || 'Listing'}</strong>
                {freshIds.has(listing.id) && <span className="chip chip--fresh">new</span>}
                <span className="muted small">
                  {listing.seller || 'unknown seller'}
                  {listing.listed_at ? ` - ${new Date(listing.listed_at).toLocaleString()}` : ''}
                </span>
              </div>
              <div className="listing__price">
                {listing.price_amount} {listing.price_currency}
              </div>
            </li>
          ))}
        </ul>
      ) : (
        isRunning &&
        status === 'ready' && (
          <p className="muted">No online listings matched yet. New results will show up here.</p>
        )
      )}

      {!isRunning && (
        <div className="empty-state">
          <p>Live Search watches the trade API for new listings.</p>
          <p className="muted">
            Start a search to receive in-app notifications about fresh listings.
          </p>
        </div>
      )}
    </section>
  );
}
