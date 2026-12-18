import { useEffect, useState } from 'react';
import { getAssets, getMarketAnalytics } from '../api/data';
import { fitRegime, getRegime, inferRegime } from '../api/models';
import { runSimulation, getSimulation } from '../api/simulations';
import { Panel } from '../components/common/Panel';
import { Notice } from '../components/common/Notice';
import { Metric } from '../components/common/Metric';
import { SeriesChart } from '../components/charts/Chart';

export default function MonteCarlo() {
  const [assets, setAssets] = useState<any[]>([]);
  const [selected, setSelected] = useState<string[]>([]);
  const [currency, setCurrency] = useState('native');
  const [estimates, setEstimates] = useState<any>(null);
  const [paths, setPaths] = useState(100000);
  const [horizon, setHorizon] = useState(252);
  const [seed, setSeed] = useState(42);
  const [model, setModel] = useState('gbm');
  const [job, setJob] = useState('');
  const [result, setResult] = useState<any>(null);
  const [regimeStatus, setRegimeStatus] = useState<any>(null);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  useEffect(() => { getAssets().then(r => setAssets(r.assets.filter((asset: any) => asset.kind !== 'yield' && asset.kind !== 'fx'))).catch(e => setError(e.message)); }, []);
  const estimate = async () => {
    setBusy(true); setError('');
    try { setEstimates(await getMarketAnalytics(selected,currency)); }
    catch (e: any) { setError(e.response?.data?.detail || e.message); }
    finally { setBusy(false); }
  };
  const fitRegimes = async () => {
    if (!estimates) return;
    setBusy(true); setError('');
    try { setRegimeStatus(await fitRegime(estimates.historical_returns)); }
    catch (e: any) { setError(e.response?.data?.detail || e.message); }
    finally { setBusy(false); }
  };
  const run = async () => {
    if (!estimates) { setError('Load actual historical estimates before running a simulation.'); return; }
    setBusy(true); setError(''); setResult(null);
    try {
      const payload: any = { assets: estimates.assets, initial_prices: estimates.latest_prices, drift: estimates.drift_annualized, volatility: estimates.volatility_annualized, correlation: estimates.correlation, historical_returns: model === 'bootstrap' ? estimates.historical_returns : undefined, paths, horizon_days: horizon, model, seed };
      if (model === 'regime_gbm') {
        const fitted = regimeStatus?.fitted ? regimeStatus : await getRegime();
        if (!fitted.fitted) throw new Error('Fit the three-state HMM on the selected historical data first.');
        const inferred = await inferRegime(estimates.historical_returns);
        const m = estimates.assets.length;
        payload.regime_state_drifts = fitted.means.map((row: number[],i:number) => row.slice(0,m).map((v:number,j:number) => v*252 + 0.5*fitted.covariances[i][j][j]*252));
        payload.regime_state_covariances = fitted.covariances.map((matrix:number[][]) => matrix.slice(0,m).map(row => row.slice(0,m).map(v=>v*252)));
        payload.regime_transition_matrix = fitted.transition_matrix;
        payload.regime_initial_probabilities = inferred.latest_probabilities;
      }
      const submitted = await runSimulation(payload);
      setJob(submitted.simulation_id);
      let status: any;
      for (let i = 0; i < 120; i++) { await new Promise(resolve => setTimeout(resolve, 500)); status = await getSimulation(submitted.simulation_id); if (status.status === 'completed') break; }
      if (status.status !== 'completed') throw new Error('Simulation has not completed yet. Job ID is retained above.');
      setResult(status.result);
    } catch (e: any) { setError(e.response?.data?.detail || e.message); }
    finally { setBusy(false); }
  };
  const chart = result?.sample_paths?.[0]?.map((row: number[], i: number) => ({ step: i, ...Object.fromEntries(estimates.assets.map((name: string, j: number) => [name, row[j]])) })) || [];
  return <>
    <div className="page-title"><div><span className="eyebrow">STOCHASTIC ENGINE</span><h2>Monte Carlo simulator</h2><p>Simulation parameters are estimated from ingested historical observations.</p></div></div>
    <Notice error={error} loading={busy} />
    <Panel title="Historical calibration" subtitle="Select at least one ingested asset to estimate drift, volatility and dependence from synchronized returns">
      <label>Asset universe<select multiple value={selected} onChange={e => setSelected(Array.from(e.target.selectedOptions, o => o.value))}>{assets.map(a => <option key={a.id} value={a.id}>{a.name} ({a.id})</option>)}</select></label>
      <label>Portfolio currency<select value={currency} onChange={e=>{setCurrency(e.target.value);setEstimates(null);}}><option value="native">Native asset currencies</option><option value="INR">Convert USD assets to INR</option></select></label>
      <button onClick={estimate} disabled={busy || selected.length === 0}>Estimate from historical data</button>
      {estimates && <><div className="data-row"><b>Calibration sample</b><span>{estimates.observations} synchronized observations · {estimates.start} to {estimates.end}</span></div><pre>{JSON.stringify({assets:estimates.assets,latest_prices:estimates.latest_prices,annualized_drift:estimates.drift_annualized,annualized_volatility:estimates.volatility_annualized,correlation:estimates.correlation,measure:estimates.measure},null,2)}</pre></>}
    </Panel>
    <Panel title="Simulation configuration">
      <div className="form-grid"><label>Model<select value={model} onChange={e => setModel(e.target.value)}><option value="gbm">Multi-asset GBM</option><option value="merton">Merton jump diffusion</option><option value="student_t">Multivariate Student-t innovations</option><option value="bootstrap">Stationary block bootstrap</option><option value="regime_gbm">Regime-switching GBM</option></select></label><label>Paths<input type="number" min="100" max="500000" value={paths} onChange={e => setPaths(Number(e.target.value))}/></label><label>Horizon (days)<input type="number" min="1" max="2520" value={horizon} onChange={e => setHorizon(Number(e.target.value))}/></label><label>Random seed<input type="number" value={seed} onChange={e => setSeed(Number(e.target.value))}/></label></div>
      {estimates && <button className="secondary" onClick={fitRegimes} disabled={busy}>Fit three-state HMM</button>}
      {regimeStatus?.fitted && <span className="pill">REGIME MODEL FITTED</span>}
      <button onClick={run} disabled={busy || !estimates}>Run simulation</button>{job && <small className="muted">Job ID: {job}</small>}
    </Panel>
    {result && <><div className="metric-grid"><Metric label="PATHS" value={result.paths.toLocaleString()}/><Metric label="HORIZON" value={`${result.horizon_days} days`}/><Metric label="MODEL" value={result.model.toUpperCase()}/><Metric label="EXECUTION" value={`${result.execution_seconds.toFixed(3)} s`}/></div><Panel title="Sample path" subtitle="One sampled path from the executed simulation"><SeriesChart data={chart} keys={estimates.assets.slice(0,2)}/></Panel><Panel title="Terminal distribution summary"><pre>{JSON.stringify({mean:result.mean_terminal,quantiles:result.terminal_quantiles,mcse:result.mcse_terminal,streaming:result.streaming,memory_note:result.memory_note},null,2)}</pre></Panel></>}
  </>;
}
