import { useState } from 'react';
import { historicalStress, stressPortfolio } from '../api/risk';
import { Panel } from '../components/common/Panel';
import { Notice } from '../components/common/Notice';

export default function StressTesting() {
  const [prices, setPrices] = useState('');
  const [weights, setWeights] = useState('');
  const [shocks, setShocks] = useState('');
  const [returns, setReturns] = useState('');
  const [capital, setCapital] = useState('1000000');
  const [horizon, setHorizon] = useState('1');
  const [result, setResult] = useState<any>(null);
  const [historicalResult, setHistoricalResult] = useState<any>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const parseVector = (value: string) => value.split(',').map(part => Number(part.trim()));
  const parseMatrix = (value: string) => value.trim().split('\n').map(line => line.split(',').map(part => Number(part.trim())));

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

  const runHistorical = async () => {
    setBusy(true);
    setError('');
    try {
      if (!returns.trim() || !weights.trim()) throw new Error('Enter historical returns and portfolio weights.');
      const matrix = parseMatrix(returns);
      const vector = parseVector(weights);
      if (matrix.some(row => row.length !== vector.length || row.some(value => !Number.isFinite(value)))) {
        throw new Error('Every historical return row must contain one finite value per portfolio weight.');
      }
      if (vector.some(value => !Number.isFinite(value))) throw new Error('Portfolio weights must be finite.');
      setHistoricalResult(await historicalStress({
        returns: matrix,
        weights: vector,
        capital: Number(capital),
        horizon_days: Number(horizon),
      }));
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
      <Panel title="Historical market replay" subtitle="Apply every rolling historical return window to the current portfolio capital">
        <label>
          Synchronized asset return matrix
          <textarea value={returns} onChange={event => setReturns(event.target.value)} placeholder={'0.01,-0.005\n-0.02,0.01\n0.004,0.008'} />
        </label>
        <label>
          Portfolio weights
          <input value={weights} onChange={event => setWeights(event.target.value)} placeholder="0.60, 0.40" />
        </label>
        <div className="form-grid">
          <label>
            Replay horizon (days)
            <input type="number" min="1" value={horizon} onChange={event => setHorizon(event.target.value)} />
          </label>
          <label>
            Initial capital
            <input type="number" min="0" value={capital} onChange={event => setCapital(event.target.value)} />
          </label>
        </div>
        <button onClick={runHistorical} disabled={busy || !returns.trim() || !weights.trim()}>Run historical replay</button>
      </Panel>
      {historicalResult && (
        <Panel title="Historical replay results">
          <pre>{JSON.stringify(historicalResult, null, 2)}</pre>
        </Panel>
      )}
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
