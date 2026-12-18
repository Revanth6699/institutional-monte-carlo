import { useEffect, useState } from 'react';
import { getAssets, getMarketAnalytics } from '../api/data';
import { fitRegime, getRegime, inferRegime, fitGarch, fitCopula, trainSurrogate, getSurrogateStatus, predictSurrogate } from '../api/models';
import { Panel } from '../components/common/Panel';
import { Notice } from '../components/common/Notice';

export default function RegimeAnalysis() {
  const [assets,setAssets]=useState<any[]>([]); const [selected,setSelected]=useState<string[]>([]); const [currency,setCurrency]=useState('native'); const [raw, setRaw] = useState(''); const [result, setResult] = useState<any>(null); const [inference, setInference] = useState<any>(null); const [garch, setGarch] = useState<any>(null); const [copula, setCopula] = useState<any>(null); const [copulaKind, setCopulaKind] = useState<'gaussian'|'student_t'>('gaussian'); const [lowerBounds,setLowerBounds]=useState(''); const [upperBounds,setUpperBounds]=useState(''); const [sampleCount,setSampleCount]=useState('25000'); const [optionType,setOptionType]=useState<'call'|'put'>('call'); const [surrogateStatus,setSurrogateStatus]=useState<any>(null); const [predictionFeatures,setPredictionFeatures]=useState(''); const [prediction,setPrediction]=useState<any>(null); const [error, setError] = useState(''); const [busy, setBusy] = useState(false);
  const rows = () => raw.trim().split('\n').map(line => line.split(',').map(Number));
  const execute = async (action:()=>Promise<any>, setter:(v:any)=>void) => { try { setBusy(true); setError(''); setter(await action()); } catch(e:any) { setError(e.response?.data?.detail||e.message); } finally { setBusy(false); } };
  const rowsFromVector = (value: string) => value.split(',').map(part => Number(part.trim()));
  const trainFinancialSurrogate = () => execute(() => {
    const lower = rowsFromVector(lowerBounds);
    const upper = rowsFromVector(upperBounds);
    if (lower.length !== 8 || upper.length !== 8 || [...lower, ...upper].some(value => !Number.isFinite(value))) {
      throw new Error('Enter eight finite lower and upper bounds in the documented feature order.');
    }
    return trainSurrogate({ lower_bounds: lower, upper_bounds: upper, n_samples: Number(sampleCount), option_type: optionType, confidence_level: 0.99, seed: 42 });
  }, setSurrogateStatus);
  const runSurrogatePrediction = () => execute(() => {
    const features = rowsFromVector(predictionFeatures);
    if (features.length !== 8 || features.some(value => !Number.isFinite(value))) {
      throw new Error('Enter exactly eight finite prediction features in the documented feature order.');
    }
    return predictSurrogate(features);
  }, setPrediction);
  const refreshSurrogate = () => execute(() => getSurrogateStatus(), setSurrogateStatus);
  return <><div className="page-title"><div><span className="eyebrow">MACHINE LEARNING</span><h2>Regime analysis</h2><p>Fit volatility regimes and dependency models from synchronized historical return observations.</p></div></div><Notice error={error} loading={busy}/>
    <Panel title="Load actual market returns" subtitle="Fetch synchronized decimal log returns from the ingested historical datasets">
      <label>Price assets<select multiple value={selected} onChange={e=>setSelected(Array.from(e.target.selectedOptions,o=>o.value))}>{assets.map(a=><option key={a.id} value={a.id}>{a.name} ({a.id})</option>)}</select></label>
      <label>Portfolio currency<select value={currency} onChange={e=>setCurrency(e.target.value)}><option value="native">Native currency</option><option value="INR">Convert USD assets to INR</option></select></label>
      <button disabled={busy||!selected.length} onClick={loadHistoricalReturns}>Load synchronized returns</button>
      {marketSummary&&<div className="data-row"><b>Loaded sample</b><span>{marketSummary.observations} observations · {marketSummary.start} to {marketSummary.end}</span></div>}
    </Panel>
    <Panel title="Historical return matrix" subtitle="Paste decimal log returns, one synchronized observation per row and one asset per column"><textarea value={raw} onChange={e=>setRaw(e.target.value)} placeholder={'0.0012,-0.0021,0.0008\n0.0004,0.0011,-0.0005'}/><div className="actions"><button disabled={busy||!raw.trim()} onClick={()=>execute(()=>fitRegime(rows()),setResult)}>Fit three-state HMM</button><button className="secondary" disabled={busy||!raw.trim()} onClick={()=>execute(()=>inferRegime(rows()),setInference)}>Filtered regime inference</button><button className="secondary" onClick={()=>execute(()=>getRegime(),setResult)}>Refresh HMM status</button></div></Panel>
    <div className="two-col"><Panel title="GARCH(1,1)" subtitle="Fit QMLE to the first asset return series"><button disabled={busy||!raw.trim()} onClick={()=>execute(()=>fitGarch(rows().map(row=>row[0])),setGarch)}>Fit GARCH</button>{garch&&<pre>{JSON.stringify(garch,null,2)}</pre>}</Panel><Panel title="Copula dependence" subtitle="Rank-based marginal transformation and copula dependence estimation"><label>Copula family<select value={copulaKind} onChange={e=>setCopulaKind(e.target.value as 'gaussian'|'student_t')}><option value="gaussian">Gaussian</option><option value="student_t">Student-t</option></select></label><button disabled={busy||!raw.trim()} onClick={()=>execute(()=>fitCopula(rows(),copulaKind),setCopula)}>Fit copula</button>{copula&&<pre>{JSON.stringify(copula,null,2)}</pre>}</Panel></div>
    {result&&<Panel title="HMM model diagnostics"><pre>{JSON.stringify(result,null,2)}</pre></Panel>}{inference&&<Panel title="Filtered state probabilities"><pre>{JSON.stringify(inference,null,2)}</pre></Panel>}
    <Panel title="Financial LightGBM surrogate" subtitle="Latin-hypercube training for parametric portfolio CVaR and Black–Scholes–Merton option Delta/Gamma">
      <p className="muted">Feature order: spot, strike, option volatility, risk-free rate, maturity years, portfolio drift, portfolio volatility, capital.</p>
      <label>Lower bounds<input value={lowerBounds} onChange={e=>setLowerBounds(e.target.value)} placeholder="Eight comma-separated lower bounds"/></label>
      <label>Upper bounds<input value={upperBounds} onChange={e=>setUpperBounds(e.target.value)} placeholder="Eight comma-separated upper bounds"/></label>
      <div className="form-grid">
        <label>Training samples<input type="number" min="500" max="25000" value={sampleCount} onChange={e=>setSampleCount(e.target.value)}/></label>
        <label>Option type<select value={optionType} onChange={e=>setOptionType(e.target.value as 'call'|'put')}><option value="call">Call</option><option value="put">Put</option></select></label>
      </div>
      <div className="actions"><button disabled={busy||!lowerBounds.trim()||!upperBounds.trim()} onClick={trainFinancialSurrogate}>Train 3-target surrogate</button><button className="secondary" disabled={busy} onClick={refreshSurrogate}>Refresh surrogate status</button></div>
      {surrogateStatus&&<pre>{JSON.stringify(surrogateStatus,null,2)}</pre>}
      <label>Prediction feature vector<input value={predictionFeatures} onChange={e=>setPredictionFeatures(e.target.value)} placeholder="spot,strike,volatility,rate,maturity,drift,portfolio_volatility,capital"/></label>
      <button className="secondary" disabled={busy||!predictionFeatures.trim()} onClick={runSurrogatePrediction}>Run surrogate inference</button>
      {prediction&&<pre>{JSON.stringify(prediction,null,2)}</pre>}
    </Panel>
  </>;
}
