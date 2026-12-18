import { useEffect, useState } from 'react';
import { getAssets, getMarketAnalytics } from '../api/data';
import { portfolioRisk, backtestRisk } from '../api/risk';
import { Panel } from '../components/common/Panel';
import { Notice } from '../components/common/Notice';

export default function PortfolioRisk() {
  const [assets, setAssets] = useState<any[]>([]);
  const [selected, setSelected] = useState<string[]>([]);
  const [currency, setCurrency] = useState('native');
  const [weights, setWeights] = useState('');
  const [capital, setCapital] = useState('1000000');
  const [estimates, setEstimates] = useState<any>(null);
  const [result, setResult] = useState<any>(null);
  const [backtest, setBacktest] = useState<any>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    getAssets()
      .then(response => setAssets(response.assets.filter((asset: any) => asset.kind !== 'yield' && asset.kind !== 'fx')))
      .catch((e: any) => setError(e.response?.data?.detail || e.message));
  }, []);

  const loadMarketReturns = async () => {
    setBusy(true);
    setError('');
    setEstimates(null);
    setResult(null);
    setBacktest(null);
    try {
      const data = await getMarketAnalytics(selected, currency);
      setEstimates(data);
    } catch (e: any) {
      setError(e.response?.data?.detail || e.message);
    } finally {
      setBusy(false);
    }
  };

  const runRisk = async () => {
    if (!estimates) return;
    setBusy(true);
    setError('');
    try {
      const vector = weights.split(',').map(value => Number(value.trim()));
      if (vector.length !== selected.length || vector.some(value => !Number.isFinite(value))) {
        throw new Error('Provide one finite portfolio weight per selected asset.');
      }
      setResult(await portfolioRisk({
        returns: estimates.historical_simple_returns,
        weights: vector,
        capital: Number(capital),
      }));
    } catch (e: any) {
      setError(e.response?.data?.detail || e.message);
    } finally {
      setBusy(false);
    }
  };

  const runBacktest = async () => {
    if (!estimates) return;
    setBusy(true);
    setError('');
    try {
      const vector = weights.split(',').map(value => Number(value.trim()));
      if (vector.length !== selected.length || vector.some(value => !Number.isFinite(value))) {
        throw new Error('Provide one finite portfolio weight per selected asset.');
      }
      setBacktest(await backtestRisk({
        returns: estimates.historical_simple_returns,
        weights: vector,
        capital: Number(capital),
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
          <span className="eyebrow">PORTFOLIO RISK</span>
          <h2>Risk analytics</h2>
          <p>Calculate VaR, Expected Shortfall, drawdown and backtesting from ingested historical market returns.</p>
        </div>
      </div>
      <Notice error={error} loading={busy} />
      <Panel title="Historical portfolio calibration" subtitle="Select ingested assets and align their returns on the common market calendar">
        <label>
          Price assets
          <select multiple value={selected} onChange={event => setSelected(Array.from(event.target.selectedOptions, option => option.value))}>
            {assets.map(asset => <option key={asset.id} value={asset.id}>{asset.name} ({asset.id})</option>)}
          </select>
        </label>
        <label>
          Portfolio currency
          <select value={currency} onChange={event => setCurrency(event.target.value)}>
            <option value="native">Native currency</option>
            <option value="INR">Convert USD assets to INR</option>
          </select>
        </label>
        <button onClick={loadMarketReturns} disabled={busy || selected.length === 0}>Load synchronized historical returns</button>
        {estimates && <div className="data-row"><b>Calibration sample</b><span>{estimates.observations} observations · {estimates.start} to {estimates.end}</span></div>}
        <label>
          Portfolio weights
          <input value={weights} onChange={event => setWeights(event.target.value)} placeholder="0.60, 0.40" />
        </label>
        <label>
          Initial capital
          <input type="number" min="0" value={capital} onChange={event => setCapital(event.target.value)} />
        </label>
        <button onClick={runRisk} disabled={busy || !estimates || !weights.trim()}>Calculate portfolio risk</button>
      </Panel>
      {result && <Panel title="Portfolio risk results"><pre>{JSON.stringify(result, null, 2)}</pre></Panel>}
      {estimates && (
        <Panel title="Chronological VaR backtesting" subtitle="Rolling one-step-ahead historical VaR using the calibrated return history">
          <button onClick={runBacktest} disabled={busy}>Run 99% VaR backtest</button>
          {backtest && <pre>{JSON.stringify(backtest, null, 2)}</pre>}
        </Panel>
      )}
    </>
  );
}
