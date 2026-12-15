import { useEffect, useState } from 'react';
import { onHotkey } from './api';
import { PriceCheck } from './components/PriceCheck';
import { LiveSearch } from './components/LiveSearch';
import { CurrencyConverter } from './components/CurrencyConverter';

type TabId = 'price-check' | 'live-search' | 'currency';

const TABS: Array<{ id: TabId; label: string; hint: string }> = [
  { id: 'price-check', label: 'Price Check', hint: 'Ctrl+D' },
  { id: 'live-search', label: 'Live Search', hint: 'notifications' },
  { id: 'currency', label: 'Currency', hint: 'converter' },
];

export default function App() {
  const [activeTab, setActiveTab] = useState<TabId>('price-check');
  const [hotkeyTick, setHotkeyTick] = useState(0);

  useEffect(
    () =>
      onHotkey(() => {
        setActiveTab('price-check');
        setHotkeyTick((value) => value + 1);
      }),
    [],
  );

  return (
    <div className="app">
      <header className="app__header">
        <div>
          <h1>PoE 2 Trade Companion</h1>
          <p className="app__subtitle">
            Read-only companion: one key press, one clipboard read, one trade query.
          </p>
        </div>
        <span className="badge badge--readonly">read-only</span>
      </header>

      <nav className="tabs" role="tablist" aria-label="Companion sections">
        {TABS.map((tab) => (
          <button
            key={tab.id}
            type="button"
            role="tab"
            aria-selected={activeTab === tab.id}
            className={`tabs__button ${activeTab === tab.id ? 'tabs__button--active' : ''}`}
            onClick={() => setActiveTab(tab.id)}
          >
            <span>{tab.label}</span>
            <span className="tabs__hint">{tab.hint}</span>
          </button>
        ))}
      </nav>

      <main className="panel">
        {activeTab === 'price-check' && <PriceCheck hotkeyTick={hotkeyTick} />}
        {activeTab === 'live-search' && <LiveSearch />}
        {activeTab === 'currency' && <CurrencyConverter />}
      </main>
    </div>
  );
}
