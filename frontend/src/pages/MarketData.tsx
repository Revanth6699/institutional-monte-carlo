import { useEffect, useState } from 'react';
import { getAssets, ingestAsset, uploadAsset, getQuality, getDrift, getMarketSeries } from '../api/data';
import { Panel } from '../components/common/Panel';
import { Notice } from '../components/common/Notice';
import { SeriesChart } from '../components/charts/Chart';

const formatMetric = (value: unknown) =>
  typeof value === 'number' && Number.isFinite(value) ? value.toFixed(4) : 'N/A';

export default function MarketData() {
  const [assets, setAssets] = useState<any[]>([]);
  const [quality, setQuality] = useState<any>({});
  const [drift, setDrift] = useState<any>({});
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [message, setMessage] = useState('');
  const [selected, setSelected] = useState('');
  const [series, setSeries] = useState<any[]>([]);
  const refresh = async () => { const [q, d] = await Promise.all([getQuality(), getDrift()]); setQuality(q); setDrift(d); };
  useEffect(() => { getAssets().then(r => { setAssets(r.assets); if (r.assets.length) setSelected(r.assets[0].id); }).catch(e => setError(e.message)); refresh().catch(() => undefined); }, []);
  useEffect(() => { if (selected) getMarketSeries(selected).then(r => setSeries(r.observations.map((v: any) => ({ step: v.date.slice(0, 10), value: v.value })))).catch(() => setSeries([])); }, [selected, message]);
  const ingest = async (id: string) => {
    setBusy(true); setError(''); setMessage('');
    try { const r = await ingestAsset(id); setMessage(`${id}: ${r.metadata.rows} rows downloaded from ${r.metadata.source}`); await refresh(); }
    catch (e: any) { setError(e.response?.data?.detail || e.message); }
    finally { setBusy(false); }
  };
  const ingestAll = async () => {
    setBusy(true);
    setError('');
    setMessage('');
    const succeeded: string[] = [];
    const failed: string[] = [];
    for (const asset of assets) {
      try {
        const response = await ingestAsset(asset.id);
        succeeded.push(`${asset.id}: ${response.metadata.rows} rows`);
      } catch (e: any) {
        failed.push(`${asset.id}: ${e.response?.data?.detail || e.message}`);
      }
    }
    try {
      await refresh();
    } catch (e: any) {
      failed.push(`refresh: ${e.message}`);
    }
    setMessage(`Downloaded ${succeeded.length}/${assets.length} configured sources. ${succeeded.join(' · ')}`);
    if (failed.length) setError(failed.join(' | '));
    setBusy(false);
  };
  const importCsv = async (id: string, file: File) => {
    setBusy(true); setError(''); setMessage('');
    try { const r = await uploadAsset(id, file); setMessage(`${id}: ${r.metadata.rows} CSV rows imported`); await refresh(); }
    catch (e: any) { setError(e.response?.data?.detail || e.message); }
    finally { setBusy(false); }
  };
  return <>
    <div className="page-title"><div><span className="eyebrow">DATA ENGINEERING</span><h2>Market data</h2><p>Download, validate and cache historical market observations.</p></div></div>
    <Notice error={error} loading={busy} />
    {message && <div className="notice success">{message}</div>}
    <Panel title="Historical data sources" subtitle="Provider responses are validated and raw downloads are preserved">
      <button onClick={ingestAll} disabled={busy || assets.length === 0}>Download all configured market data</button>
      {assets.map(a => <div className="data-row" key={a.id}>
        <div><b>{a.name}</b><small>{a.symbol} · {a.currency} · {a.kind}</small></div>
        <div className="actions"><button onClick={() => ingest(a.id)} disabled={busy}>Download history</button><label className="upload-label">Import CSV<input type="file" accept=".csv,text/csv" disabled={busy} onChange={e => { const file = e.target.files?.[0]; if (file) void importCsv(a.id, file); e.target.value = ''; }} /></label></div>
      </div>)}
    </Panel>
    <Panel title="Historical observations" subtitle="Latest cached market price or yield observations"><label>Instrument<select value={selected} onChange={e=>setSelected(e.target.value)}>{assets.map(a=><option key={a.id} value={a.id}>{a.name}</option>)}</select></label>{series.length?<SeriesChart data={series} keys={['value']}/>:<p className="muted">Ingest a data source to display its historical series.</p>}</Panel>
    <div className="two-col">
      <Panel title="Data quality" subtitle="Validation results from current session">{Object.entries(quality).length ? Object.entries(quality).map(([k, v]: any) => <div className="data-row" key={k}><b>{k}</b><span>{v.rows} rows · {v.valid ? 'VALID' : v.issues.join(', ')}</span></div>) : <p className="muted">No data has been ingested.</p>}</Panel>
      <Panel title="Statistical drift" subtitle="Trailing 60-observation comparison">{Object.entries(drift).length ? Object.entries(drift).map(([k, v]: any) => {
        const blockBootstrapP = v.ks_pvalue_block_bootstrap;
        const iidP = v.ks_pvalue_iid;
        const pValue = blockBootstrapP ?? iidP;
        const pValueLabel = blockBootstrapP !== undefined ? 'KS p (block bootstrap)' : 'KS p (IID)';
        return <div className="data-row" key={k}><b>{k}</b><span>{pValueLabel}={formatMetric(pValue)} · PSI={formatMetric(v.psi)}</span></div>;
      }) : <p className="muted">Drift results appear after sufficient history is loaded.</p>}</Panel>
    </div>
  </>;
}
