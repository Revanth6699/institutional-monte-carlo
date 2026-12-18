import { useEffect, useState } from 'react';
import { getAssets } from '../api/data';
import { marketHistoricalStress, stressPortfolio } from '../api/risk';
import { Panel } from '../components/common/Panel';
import { Notice } from '../components/common/Notice';

export default function StressTesting() {
  const [assets, setAssets] = useState<any[]>([]);
  const [selected, setSelected] = useState<string[]>([]);
  const [weights, setWeights] = useState('');
  const [currency, setCurrency] = useState<'native' | 'INR'>('native');
  const [prices, setPrices] = useState('');
  const [shocks, setShocks] = useState('');
  const [capital, setCapital] = useState('1000000');
  const [horizon, setHorizon] = useState('1');
  const [result, setResult] = useState<any>(null);
  const [historicalResult, setHistoricalResult] = useState<any>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    getAssets()
      .then(response => setAssets(response.assets.filter((asset: any) => asset.kind !== 'yield' && asset.kind !== 'fx')))
      .catch((e: any) => setError(e.response?.data?.detail || e.message));
  }, []);

  const parseVector = (value: string) => value.split(',').map(part => Number(part.trim()));

  const runHistorical = async () => {
    setBusy(true);
    setError('');
    try {
      const vector = parseVector(weights);
      if (!selected.length || !weights.trim()) throw new Error('Select ingested price assets and enter one weight per asset.');
      if (vector.length !== selected.length || vector.some(value => !Number.isFinite(value))) {
        throw new Error('The number of finite portfolio weights must match the selected assets.');
      }
      setHistoricalResult(await marketHistoricalStress({
        assets: selected,
        weights: vector,
        currency,
        capital: Number(capital),
        horizon_days: Number(horizon),
      }));
    } catch (e: any) {
      setError(e.response?.data?.detail || e.message);
    } finally {
      setBusy(false);
    }
  };

  const runHypothetical = async () => {
    setBusy(true);
    setError('');
    try {
      const p = parseVector(prices);
      const w = parseVector(weights);
      const s = parseVector(shocks);
      if (!prices.trim() || !weights.trim() || !shocks.trim() || p.length !== w.length || p.length !== s.length) {
        throw new Error('Enter matching price, weight and shock vectors.');
      }
      if ([...p, ...w, ...s].some(value => !Number.isFinite(value))) {
        throw new Error('All scenario inputs must be finite numbers.');
      }
      setResult(await stressPortfolio({ prices: p, weights: w, shocks: s, capital: Number(capital) }));
    } catch (e: any) {
      setError(e.response?.data?.detail || e.message);
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <div className="page-title">
        <div>
          <span className="eyebrow">SCENARIO ANALYSIS</span>
          <h2>Stress testing</h2>
          <p>Replay observed historical market shocks and evaluate explicit hypothetical scenarios.</p>
        </div>
      </div>
      <Notice error={error} loading={busy} />
      <Panel title="Historical market replay" subtitle="Replay rolling windows directly from ingested historical market data">
        <label>
          Price assets
          <select multiple value={selected} onChange={event => setSelected(Array.from(event.target.selectedOptions, option => option.value))}>
            {assets.map(asset => <option key={asset.id} value={asset.id}>{asset.name} ({asset.id})</option>)}
          </select>
        </label>
        <label>
          Portfolio weights
          <input value={weights} onChange={event => setWeights(event.target.value)} placeholder="0.60, 0.40" />
        </label>
        <div className="form-grid">
          <label>
            Portfolio currency
            <select value={currency} onChange={event => setCurrency(event.target.value as 'native' | 'INR')}>
              <option value="native">Native currency</option>
              <option value="INR">Convert USD assets to INR</option>
            </select>
          </label>
          <label>
            Replay horizon (days)
            <input type="number" min="1" value={horizon} onChange={event => setHorizon(event.target.value)} />
          </label>
          <label>
            Initial capital
            <input type="number" min="0" value={capital} onChange={event => setCapital(event.target.value)} />
          </label>
        </div>
        <button onClick={runHistorical} disabled={busy || selected.length === 0 || !weights.trim()}>Run historical replay</button>
      </Panel>
      {historicalResult && <Panel title="Historical replay results"><pre>{JSON.stringify(historicalResult, null, 2)}</pre></Panel>}
      <Panel title="Hypothetical scenario" subtitle="Asset shocks are decimal returns specified explicitly by the researcher">
        <label>Asset prices<input value={prices} onChange={event => setPrices(event.target.value)} placeholder="100, 250" /></label>
        <label>Portfolio weights<input value={weights} onChange={event => setWeights(event.target.value)} placeholder="0.60, 0.40" /></label>
        <label>Asset shocks<input value={shocks} onChange={event => setShocks(event.target.value)} placeholder="-0.10, -0.15" /></label>
        <label>Initial capital<input type="number" value={capital} onChange={event => setCapital(event.target.value)} /></label>
        <button onClick={runHypothetical} disabled={busy}>Run hypothetical scenario</button>
      </Panel>
      {result && <Panel title="Hypothetical scenario result"><pre>{JSON.stringify(result, null, 2)}</pre></Panel>}
    </>
  );
}
