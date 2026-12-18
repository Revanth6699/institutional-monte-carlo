import { useEffect, useState } from 'react';
import { getTelemetry, runBenchmark } from '../api/telemetry';
import { Panel } from '../components/common/Panel';
import { Notice } from '../components/common/Notice';
export default function Performance() {
 const [result,setResult]=useState<any>(null); const [benchmark,setBenchmark]=useState<any>(null); const [error,setError]=useState(''); const [busy,setBusy]=useState(false);
 useEffect(()=>{getTelemetry().then(setResult).catch(e=>setError(e.message));},[]);
 const execute=async()=>{setBusy(true);setError('');try{setBenchmark(await runBenchmark());}catch(e:any){setError(e.response?.data?.detail||e.message);}finally{setBusy(false);}};
 return <><div className="page-title"><div><span className="eyebrow">RUNTIME TELEMETRY</span><h2>Performance</h2><p>Measured request latency and Python, NumPy and Numba execution comparison.</p></div></div><Notice error={error} loading={busy}/><Panel title="Backend telemetry"><pre>{JSON.stringify(result,null,2)}</pre></Panel><Panel title="Simulation kernel benchmark" subtitle="Compilation is excluded from steady-state Numba timing"><button onClick={execute} disabled={busy}>Run benchmark</button>{benchmark&&<pre>{JSON.stringify(benchmark,null,2)}</pre>}</Panel></>;
}
