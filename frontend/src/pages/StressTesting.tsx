import { useEffect, useState } from 'react';
import { getAssets, getMarketAnalytics } from '../api/data';
import { factorStress, marketHistoricalStress, stressPortfolio } from '../api/risk';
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
  const [rateDurations, setRateDurations] = useState('');
  const [fxBetas, setFxBetas] = useState('');
  const [liquidityHaircuts, setLiquidityHaircuts] = useState('');
  const [rateShock, setRateShock] = useState('100');
  const [fxShock, setFxShock] = useState('0.02');
  const [volatilityMultiplier, setVolatilityMultiplier] = useState('1.5');
  const [correlationMultiplier, setCorrelationMultiplier] = useState('1.25');
  const [marketReturns, setMarketReturns] = useState<any>(null);
  const [result, setResult] = useState<any>(null);
  const [historicalResult, setHistoricalResult] = useState<any>(null);
  const [factorResult, setFactorResult] = useState<any>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    getAssets()
      .then(response => setAssets(response.assets.filter((asset: any) => asset.kind !== 'yield' && asset.kind !== 'fx')))
      .catch((e: any) => setError(e.response?.data?.detail || e.message));
  }, []);

  const parseVector = (value: string) => value.split(',').map(part => Number(part.trim()));

  const loadMarketReturns = async () => {
    setBusy(true);
    setError('');
    try {
      const data = await getMarketAnalytics(selected, currency);
      setMarketReturns(data);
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
      const vector = parseVector(weights);
      if (!selected.length || vector.length !== selected.length || vector.some(value => !Number.isFinite(value))) {
        throw new Error('Select ingested price assets and enter one finite weight per asset.');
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

  const runFactorStress = async () => {
    setBusy(true);
    setError('');
    try {
      if (!marketReturns) throw new Error('Load synchronized historical returns before running factor stress.');
      const vector = parseVector(weights);
      const duration = parseVector(rateDurations);
      const beta = parseVector(fxBetas);
      const haircut = parseVector(liquidityHaircuts);
      if ([vector, duration, beta, haircut].some(values => values.length !== selected.length || values.some(value => !Number.isFinite(value)))) {
        throw new Error('Weights, durations, FX betas and liquidity haircuts must each contain one finite value per selected asset.');
      }
      setFactorResult(await factorStress({
        returns: marketReturns.historical_simple_returns,
        weights: vector,
        rate_durations: duration,
        fx_betas: beta,
        liquidity_haircuts: haircut,
        rate_shock_bps: Number(rateShock),
        fx_shock_decimal: Number(fxShock),
        volatility_multiplier: Number(volatilityMultiplier),
        correlation_multiplier: Number(correlationMultiplier),
        capital: Number(capital),
        confidence_level: 0.99,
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
          <p>Historical replay and rate, FX, volatility, correlation and liquidity stress scenarios.</p>
        </div>
      </div>
      <Notice error={error} loading={busy} />
      <Panel title="Historical market replay" subtitle="Replay rolling windows directly from ingested historical market data">
        <label>
          Price assets
          <select multiple value={selected} onChange={event => { setSelected(Array.from(event.target.selectedOptions, option => option.value)); setMarketReturns(null); }}>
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
            <select value={currency} onChange={event => { setCurrency(event.target.value as 'native' | 'INR'); setMarketReturns(null); }}>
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
        <div className="actions">
          <button onClick={runHistorical} disabled={busy || selected.length === 0 || !weights.trim()}>Run historical replay</button>
          <button className="secondary" onClick={loadMarketReturns} disabled={busy || selected.length === 0}>Load return history for factor stress</button>
        </div>
        {marketReturns && <div className="data-row"><b>Stress calibration</b><span>{marketReturns.observations} observations · {marketReturns.start} to {marketReturns.end}</span></div>}
      </Panel>
      {historicalResult && <Panel title="Historical replay results"><pre>{JSON.stringify(historicalResult, null, 2)}</pre></Panel>}
      <Panel title="Multi-factor market stress" subtitle="Explicit factor exposures are supplied per selected asset; volatility and correlation are recalibrated from historical returns">
        <div className="form-grid">
          <label>Rate shock (basis points)<input type="number" value={rateShock} onChange={event => setRateShock(event.target.value)} /></label>
          <label>FX shock (decimal return)<input type="number" step="0.001" value={fxShock} onChange={event => setFxShock(event.target.value)} /></label>
          <label>Volatility multiplier<input type="number" min="0.01" step="0.1" value={volatilityMultiplier} onChange={event => setVolatilityMultiplier(event.target.value)} /></label>
          <label>Correlation multiplier<input type="number" min="0.01" step="0.1" value={correlationMultiplier} onChange={event => setCorrelationMultiplier(event.target.value)} /></label>
        </div>
        <label>Modified duration per asset (years)<input value={rateDurations} onChange={event => setRateDurations(event.target.value)} placeholder="0, 0" /></label>
        <label>FX beta per asset<input value={fxBetas} onChange={event => setFxBetas(event.target.value)} placeholder="0, 1" /></label>
        <label>Liquidity haircut per asset (decimal)<input value={liquidityHaircuts} onChange={event => setLiquidityHaircuts(event.target.value)} placeholder="0.01, 0.02" /></label>
        <button onClick={runFactorStress} disabled={busy || !marketReturns || !weights.trim()}>Run multi-factor stress</button>
      </Panel>
      {factorResult && <Panel title="Multi-factor stress results"><pre>{JSON.stringify(factorResult, null, 2)}</pre></Panel>}
      <Panel title="Hypothetical asset shock" subtitle="Apply explicit decimal return shocks to the supplied asset prices">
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
