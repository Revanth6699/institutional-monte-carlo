import { useEffect, useState } from 'react';
import { getMarketSeries } from '../api/data';
import { priceEuropean, priceAsian, priceBarrier } from '../api/pricing';
import { Panel } from '../components/common/Panel';
import { Notice } from '../components/common/Notice';

export default function DerivativesPricing() {
  const [kind, setKind] = useState('european');
  const [optionType, setOptionType] = useState('call');
  const [barrierType, setBarrierType] = useState('up_and_out');
  const [barrier, setBarrier] = useState('');
  const [steps, setSteps] = useState(52);
  const [rateSource, setRateSource] = useState('Load DGS10 from Market Data to populate a historical rate proxy.');
  const [spot, setSpot] = useState(''); const [strike, setStrike] = useState(''); const [vol, setVol] = useState(''); const [rate, setRate] = useState(''); const [maturity, setMaturity] = useState('');
  const [result, setResult] = useState<any>(null); const [error, setError] = useState(''); const [busy, setBusy] = useState(false);
  useEffect(() => {
    getMarketSeries('DGS10')
      .then(response => {
        const latest = response.observations[response.observations.length - 1];
        if (latest && Number.isFinite(latest.value)) {
          setRate(current => current.trim() ? current : String(latest.value));
          setRateSource(`FRED DGS10 latest observation: ${latest.date.slice(0, 10)}. Value is decimal.`);
        }
      })
      .catch(() => setRateSource('DGS10 is not ingested. Enter the annualized decimal rate manually.'));
  }, []);

  const run = async () => {
    const values = [spot, strike, vol, rate, maturity].map(Number);
    if ([spot, strike, vol, rate, maturity].some(v => v.trim() === '') || values.some(v => !Number.isFinite(v)) || values[0] <= 0 || values[1] <= 0 || values[2] <= 0 || values[4] <= 0) { setError('Enter valid spot, strike, volatility, rate and maturity inputs.'); return; }
    setBusy(true); setError('');
    try {
      const [s, k, v, r, t] = values; const p = { spot:s, strike:k, volatility:v, rate:r, maturity:t, option_type:optionType, paths:100000, seed:42 };
      if (kind === 'european') setResult(await priceEuropean(p));
      else if (kind === 'asian') setResult(await priceAsian({...p,steps}));
      else { const level=Number(barrier); if (!barrier.trim() || !Number.isFinite(level) || level<=0) throw new Error('Enter a positive barrier level.'); setResult(await priceBarrier({...p,barrier:level,barrier_type:barrierType,steps,continuous:true})); }
    } catch (e: any) { setError(e.response?.data?.detail || e.message); }
    finally { setBusy(false); }
  };
  return <>
    <div className="page-title"><div><span className="eyebrow">DERIVATIVES</span><h2>Option pricing</h2><p>Black–Scholes–Merton reference pricing and Monte Carlo path-dependent contracts.</p></div></div>
    <Notice error={error} loading={busy}/>
    <p className="muted">{rateSource} DGS10 is a 10-year constant-maturity Treasury yield, not a universal instantaneous risk-free curve; use it as an explicit proxy only.</p>
    <Panel title="Contract configuration"><div className="form-grid">
      <label>Contract<select value={kind} onChange={e=>setKind(e.target.value)}><option value="european">European</option><option value="asian">Arithmetic Asian</option><option value="barrier">Barrier</option></select></label>
      <label>Option type<select value={optionType} onChange={e=>setOptionType(e.target.value)}><option value="call">Call</option><option value="put">Put</option></select></label>
      <label>Spot<input type="number" value={spot} onChange={e=>setSpot(e.target.value)} placeholder="Underlying spot"/></label>
      <label>Strike<input type="number" value={strike} onChange={e=>setStrike(e.target.value)} placeholder="Option strike"/></label>
      <label>Volatility<input type="number" step="0.01" value={vol} onChange={e=>setVol(e.target.value)} placeholder="Annualized volatility"/></label>
      <label>Annualized discount rate<input type="number" step="0.001" value={rate} onChange={e=>setRate(e.target.value)} placeholder="Annualized decimal rate"/></label>
      <label>Maturity (years)<input type="number" step="0.1" value={maturity} onChange={e=>setMaturity(e.target.value)} placeholder="Years to expiry"/></label>
      {kind === 'asian' && <label>Monitoring steps<input type="number" min="2" max="1000" value={steps} onChange={e=>setSteps(Number(e.target.value))}/></label>}
      {kind === 'barrier' && <><label>Barrier level<input type="number" value={barrier} onChange={e=>setBarrier(e.target.value)} placeholder="Barrier price"/></label><label>Barrier direction<select value={barrierType} onChange={e=>setBarrierType(e.target.value)}><option value="up_and_out">Up-and-out</option><option value="up_and_in">Up-and-in</option><option value="down_and_out">Down-and-out</option><option value="down_and_in">Down-and-in</option></select></label><label>Monitoring steps<input type="number" min="2" max="2000" value={steps} onChange={e=>setSteps(Number(e.target.value))}/></label></>}
    </div><button onClick={run} disabled={busy}>Calculate price</button></Panel>
    {result&&<Panel title="Executed pricing result"><pre>{JSON.stringify(result,null,2)}</pre></Panel>}
  </>;
}
