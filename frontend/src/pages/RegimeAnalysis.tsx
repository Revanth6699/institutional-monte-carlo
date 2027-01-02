import { useEffect, useState } from 'react';
import { getAssets, getMarketAnalytics } from '../api/data';
import {
  fitRegime,
  getRegime,
  inferRegime,
  fitGarch,
  fitCopula,
  trainSurrogate,
  getSurrogateStatus,
  predictSurrogate,
} from '../api/models';
import { Panel } from '../components/common/Panel';
import { Notice } from '../components/common/Notice';

export default function RegimeAnalysis() {
  const [assets, setAssets] = useState<any[]>([]);
  const [selected, setSelected] = useState<string[]>([]);
  const [currency, setCurrency] = useState('native');
  const [raw, setRaw] = useState('');
  const [marketSummary, setMarketSummary] = useState<any>(null);
  const [result, setResult] = useState<any>(null);
  const [inference, setInference] = useState<any>(null);
  const [garch, setGarch] = useState<any>(null);
  const [copula, setCopula] = useState<any>(null);
  const [copulaKind, setCopulaKind] = useState<'gaussian' | 'student_t'>('gaussian');
  const [lowerBounds, setLowerBounds] = useState('');
  const [upperBounds, setUpperBounds] = useState('');
  const [sampleCount, setSampleCount] = useState('25000');
  const [optionType, setOptionType] = useState<'call' | 'put'>('call');
  const [surrogateStatus, setSurrogateStatus] = useState<any>(null);
  const [predictionFeatures, setPredictionFeatures] = useState('');
  const [prediction, setPrediction] = useState<any>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    getAssets()
      .then(response => {
        const priceAssets = response.assets.filter((asset: any) => asset.kind !== 'yield' && asset.kind !== 'fx');
        setAssets(priceAssets);
        const defaultAsset = priceAssets.find((asset: any) => asset.id === 'NIFTY50') || priceAssets[0];
        if (defaultAsset) setSelected(current => current.length ? current : [defaultAsset.id]);
      })
      .catch((e: any) => setError(e.response?.data?.detail || e.message));
  }, []);

  const rows = () => raw.trim().split('\n').map(line => line.split(',').map(Number));
  const parseVector = (value: string) => value.split(',').map(part => Number(part.trim()));
  const execute = async (action: () => Promise<any>, setter: (value: any) => void) => {
    try {
      setBusy(true);
      setError('');
      setter(await action());
    } catch (e: any) {
      setError(e.response?.data?.detail || e.message);
    } finally {
      setBusy(false);
    }
  };

  const loadHistoricalReturns = () => execute(async () => {
    const data = await getMarketAnalytics(selected, currency);
    setRaw(data.historical_returns.map((row: number[]) => row.join(',')).join('\n'));
    return {
      observations: data.observations,
      start: data.start,
      end: data.end,
      assets: data.assets,
      currency: data.currency,
    };
  }, setMarketSummary);

  const trainFinancialSurrogate = () => execute(() => {
    const lower = parseVector(lowerBounds);
    const upper = parseVector(upperBounds);
    if (lower.length !== 8 || upper.length !== 8 || [...lower, ...upper].some(value => !Number.isFinite(value))) {
      throw new Error('Enter eight finite lower and upper bounds in the documented feature order.');
    }
    return trainSurrogate({
      lower_bounds: lower,
      upper_bounds: upper,
      n_samples: Number(sampleCount),
      option_type: optionType,
      confidence_level: 0.99,
      seed: 42,
    });
  }, setSurrogateStatus);

  const runSurrogatePrediction = () => execute(() => {
    const features = parseVector(predictionFeatures);
    if (features.length !== 8 || features.some(value => !Number.isFinite(value))) {
      throw new Error('Enter exactly eight finite prediction features in the documented feature order.');
    }
    return predictSurrogate(features);
  }, setPrediction);

  const refreshSurrogate = () => execute(() => getSurrogateStatus(), setSurrogateStatus);

  return (
    <>
      <div className="page-title">
        <div>
          <span className="eyebrow">MACHINE LEARNING</span>
          <h2>Regime analysis</h2>
          <p>Fit volatility regimes and dependency models from synchronized historical market observations.</p>
        </div>
      </div>
      <Notice error={error} loading={busy} />
      <Panel title="Load actual market returns" subtitle="Fetch synchronized decimal log returns from ingested historical datasets">
        <div className="regime-field">
          <span className="regime-field-label">Price assets</span>
          <div className="asset-picker" role="group" aria-label="Select price assets">
            {assets.map(asset => (
              <label className="asset-option" key={asset.id}>
                <input
                  type="checkbox"
                  checked={selected.includes(asset.id)}
                  onChange={() => setSelected(current => current.includes(asset.id)
                    ? current.filter(id => id !== asset.id)
                    : [...current, asset.id])}
                />
                <span>{asset.name} <small>({asset.id})</small></span>
              </label>
            ))}
          </div>
        </div>
        <label>
          Portfolio currency
          <select value={currency} onChange={event => setCurrency(event.target.value)}>
            <option value="native">Native currency</option>
            <option value="INR">Convert USD assets to INR</option>
          </select>
        </label>
        <div className="actions regime-actions">
          <button disabled={busy || selected.length === 0} onClick={loadHistoricalReturns}>Load synchronized returns</button>
          <span className="muted">NIFTY50 is preselected. Choose additional assets if needed.</span>
        </div>
        {marketSummary && <div className="data-row"><b>Loaded sample</b><span>{marketSummary.observations} observations · {marketSummary.start} to {marketSummary.end}</span></div>}
      </Panel>
      <Panel title="Historical return matrix" subtitle="The loaded matrix can be inspected or edited before fitting">
        <textarea value={raw} onChange={event => setRaw(event.target.value)} placeholder={'0.0012,-0.0021,0.0008\n0.0004,0.0011,-0.0005'} />
        {!raw.trim() && <p className="muted regime-help">Load synchronized market returns above to enable HMM, GARCH and copula fitting.</p>}
        <div className="actions">
          <button disabled={busy || !raw.trim()} onClick={() => execute(() => fitRegime(rows()), setResult)}>Fit three-state HMM</button>
          <button className="secondary" disabled={busy || !raw.trim()} onClick={() => execute(() => inferRegime(rows()), setInference)}>Filtered regime inference</button>
          <button className="secondary" disabled={busy} onClick={() => execute(() => getRegime(), setResult)}>Refresh HMM status</button>
        </div>
      </Panel>
      <div className="two-col">
        <Panel title="GARCH(1,1)" subtitle="Fit QMLE to the first asset return series">
          <button disabled={busy || !raw.trim()} onClick={() => execute(() => fitGarch(rows().map(row => row[0])), setGarch)}>Fit GARCH</button>
          {garch && <pre>{JSON.stringify(garch, null, 2)}</pre>}
        </Panel>
        <Panel title="Copula dependence" subtitle="Rank-based marginal transformation and copula dependence estimation">
          <label>
            Copula family
            <select value={copulaKind} onChange={event => setCopulaKind(event.target.value as 'gaussian' | 'student_t')}>
              <option value="gaussian">Gaussian</option>
              <option value="student_t">Student-t</option>
            </select>
          </label>
          <button disabled={busy || !raw.trim()} onClick={() => execute(() => fitCopula(rows(), copulaKind), setCopula)}>Fit copula</button>
          {copula && <pre>{JSON.stringify(copula, null, 2)}</pre>}
        </Panel>
      </div>
      {result && <Panel title="HMM model diagnostics"><pre>{JSON.stringify(result, null, 2)}</pre></Panel>}
      {inference && <Panel title="Filtered state probabilities"><pre>{JSON.stringify(inference, null, 2)}</pre></Panel>}
      <Panel title="Financial LightGBM surrogate" subtitle="Latin-hypercube training for parametric portfolio CVaR and Black–Scholes–Merton option Delta/Gamma">
        <p className="muted">Feature order: spot, strike, option volatility, risk-free rate, maturity years, portfolio drift, portfolio volatility, capital.</p>
        <label>Lower bounds<input value={lowerBounds} onChange={event => setLowerBounds(event.target.value)} placeholder="Eight comma-separated lower bounds" /></label>
        <label>Upper bounds<input value={upperBounds} onChange={event => setUpperBounds(event.target.value)} placeholder="Eight comma-separated upper bounds" /></label>
        <div className="form-grid regime-form-grid">
          <label>Training samples<input type="number" min="500" max="25000" value={sampleCount} onChange={event => setSampleCount(event.target.value)} /></label>
          <label>
            Option type
            <select value={optionType} onChange={event => setOptionType(event.target.value as 'call' | 'put')}>
              <option value="call">Call</option>
              <option value="put">Put</option>
            </select>
          </label>
        </div>
        <div className="actions">
          <button disabled={busy || !lowerBounds.trim() || !upperBounds.trim()} onClick={trainFinancialSurrogate}>Train 3-target surrogate</button>
          <button className="secondary" disabled={busy} onClick={refreshSurrogate}>Refresh surrogate status</button>
        </div>
        {surrogateStatus && <pre>{JSON.stringify(surrogateStatus, null, 2)}</pre>}
        <label>Prediction feature vector<input value={predictionFeatures} onChange={event => setPredictionFeatures(event.target.value)} placeholder="spot,strike,volatility,rate,maturity,drift,portfolio_volatility,capital" /></label>
        <button className="secondary" disabled={busy || !predictionFeatures.trim()} onClick={runSurrogatePrediction}>Run surrogate inference</button>
        {prediction && <pre>{JSON.stringify(prediction, null, 2)}</pre>}
      </Panel>
    </>
  );
}
