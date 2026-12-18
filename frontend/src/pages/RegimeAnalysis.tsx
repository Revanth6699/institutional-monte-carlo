import { useState } from 'react';
import { fitRegime, getRegime, inferRegime, fitGarch, fitCopula } from '../api/models';
import { Panel } from '../components/common/Panel';
import { Notice } from '../components/common/Notice';

export default function RegimeAnalysis() {
  const [raw, setRaw] = useState(''); const [result, setResult] = useState<any>(null); const [inference, setInference] = useState<any>(null); const [garch, setGarch] = useState<any>(null); const [copula, setCopula] = useState<any>(null); const [copulaKind, setCopulaKind] = useState<'gaussian'|'student_t'>('gaussian'); const [error, setError] = useState(''); const [busy, setBusy] = useState(false);
  const rows = () => raw.trim().split('\n').map(line => line.split(',').map(Number));
  const execute = async (action:()=>Promise<any>, setter:(v:any)=>void) => { try { setBusy(true); setError(''); setter(await action()); } catch(e:any) { setError(e.response?.data?.detail||e.message); } finally { setBusy(false); } };
  return <><div className="page-title"><div><span className="eyebrow">MACHINE LEARNING</span><h2>Regime analysis</h2><p>Fit volatility regimes and dependency models from synchronized historical return observations.</p></div></div><Notice error={error} loading={busy}/>
    <Panel title="Historical return matrix" subtitle="Paste decimal log returns, one synchronized observation per row and one asset per column"><textarea value={raw} onChange={e=>setRaw(e.target.value)} placeholder={'0.0012,-0.0021,0.0008\n0.0004,0.0011,-0.0005'}/><div className="actions"><button disabled={busy||!raw.trim()} onClick={()=>execute(()=>fitRegime(rows()),setResult)}>Fit three-state HMM</button><button className="secondary" disabled={busy||!raw.trim()} onClick={()=>execute(()=>inferRegime(rows()),setInference)}>Filtered regime inference</button><button className="secondary" onClick={()=>execute(()=>getRegime(),setResult)}>Refresh HMM status</button></div></Panel>
    <div className="two-col"><Panel title="GARCH(1,1)" subtitle="Fit QMLE to the first asset return series"><button disabled={busy||!raw.trim()} onClick={()=>execute(()=>fitGarch(rows().map(row=>row[0])),setGarch)}>Fit GARCH</button>{garch&&<pre>{JSON.stringify(garch,null,2)}</pre>}</Panel><Panel title="Copula dependence" subtitle="Rank-based marginal transformation and copula dependence estimation"><label>Copula family<select value={copulaKind} onChange={e=>setCopulaKind(e.target.value as 'gaussian'|'student_t')}><option value="gaussian">Gaussian</option><option value="student_t">Student-t</option></select></label><button disabled={busy||!raw.trim()} onClick={()=>execute(()=>fitCopula(rows(),copulaKind),setCopula)}>Fit copula</button>{copula&&<pre>{JSON.stringify(copula,null,2)}</pre>}</Panel></div>
    {result&&<Panel title="HMM model diagnostics"><pre>{JSON.stringify(result,null,2)}</pre></Panel>}{inference&&<Panel title="Filtered state probabilities"><pre>{JSON.stringify(inference,null,2)}</pre></Panel>}
  </>;
}
