import { useState } from 'react';
import { api } from '../api/client';
import { Panel } from '../components/common/Panel';
import { Notice } from '../components/common/Notice';

export default function Reports() {
  const [payload, setPayload] = useState(`{
  "report_type": "research_run",
  "note": "Paste an executed API response here to export it."
}`);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const download = async (format: 'pdf' | 'csv' | 'json') => {
    setBusy(true);
    setError('');
    try {
      const parsed: unknown = JSON.parse(payload);
      const response = await api.post('/reports/generate', { payload: parsed, format }, { responseType: 'blob' });
      const url = URL.createObjectURL(response.data);
      const anchor = document.createElement('a');
      anchor.href = url;
      anchor.download = `quantitative-report.${format}`;
      anchor.click();
      URL.revokeObjectURL(url);
    } catch (e: any) {
      setError(e?.response?.data?.detail || e.message || 'Report generation failed.');
    } finally {
      setBusy(false);
    }
  };

  return <>
    <div className="page-title"><div><span className="eyebrow">RESEARCH OUTPUT</span><h2>Reports</h2><p>Export actual calculation results as PDF, CSV or JSON.</p></div></div>
    <Notice error={error} loading={busy} />
    <Panel title="Report payload" subtitle="Paste a completed API response or report JSON">
      <textarea value={payload} onChange={e => setPayload(e.target.value)} />
      <div className="actions">
        <button onClick={() => download('pdf')} disabled={busy}>Export PDF</button>
        <button className="secondary" onClick={() => download('csv')} disabled={busy}>Export CSV</button>
        <button className="secondary" onClick={() => download('json')} disabled={busy}>Export JSON</button>
      </div>
    </Panel>
  </>;
}
