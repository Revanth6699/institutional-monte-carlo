import { useEffect, useState } from 'react';
import { getAssets } from '../api/data';
import { generateResearchReport } from '../api/reports';
import { Panel } from '../components/common/Panel';
import { Notice } from '../components/common/Notice';

export default function Reports() {
  const [assets, setAssets] = useState<any[]>([]);
  const [selected, setSelected] = useState<string[]>([]);
  const [weights, setWeights] = useState('');
  const [currency, setCurrency] = useState<'native' | 'INR'>('native');
  const [capital, setCapital] = useState('1000000');
  const [horizon, setHorizon] = useState('1');
  const [simulationId, setSimulationId] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    getAssets()
      .then(response => setAssets(response.assets.filter((asset: any) => asset.kind !== 'yield' && asset.kind !== 'fx')))
      .catch((e: any) => setError(e.response?.data?.detail || e.message));
  }, []);

  const download = async (format: 'pdf' | 'csv' | 'json') => {
    setBusy(true);
    setError('');
    try {
      const vector = weights.split(',').map(value => Number(value.trim()));
      if (!selected.length || vector.length !== selected.length || vector.some(value => !Number.isFinite(value))) {
        throw new Error('Select ingested price assets and provide one finite portfolio weight per asset.');
      }
      const response = await generateResearchReport({
        assets: selected,
        weights: vector,
        currency,
        capital: Number(capital),
        horizon_days: Number(horizon),
        simulation_id: simulationId.trim() || undefined,
      }, format);
      const url = URL.createObjectURL(response.data);
      const anchor = document.createElement('a');
      anchor.href = url;
      anchor.download = `institutional-monte-carlo-research.${format}`;
      anchor.click();
      URL.revokeObjectURL(url);
    } catch (e: any) {
      setError(e?.response?.data?.detail || e.message || 'Research report generation failed.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <>
      <div className="page-title">
        <div>
          <span className="eyebrow">RESEARCH OUTPUT</span>
          <h2>Reports</h2>
          <p>Assemble a research report directly from ingested market data, calibration, portfolio risk and historical replay.</p>
        </div>
      </div>
      <Notice error={error} loading={busy} />
      <Panel title="Research report configuration" subtitle="The report is calculated from the selected historical datasets; no manually pasted result payload is required">
        <label>
          Price assets
          <select multiple value={selected} onChange={event => setSelected(Array.from(event.target.selectedOptions, option => option.value))}>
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
            <select value={currency} onChange={event => setCurrency(event.target.value as 'native' | 'INR')}>
              <option value="native">Native currency</option>
              <option value="INR">Convert USD assets to INR</option>
            </select>
          </label>
          <label>
            Initial capital
            <input type="number" min="0" value={capital} onChange={event => setCapital(event.target.value)} />
          </label>
          <label>
            Historical replay horizon (days)
            <input type="number" min="1" value={horizon} onChange={event => setHorizon(event.target.value)} />
          </label>
          <label>
            Completed simulation ID (optional)
            <input value={simulationId} onChange={event => setSimulationId(event.target.value)} placeholder="Include a saved simulation summary" />
          </label>
        </div>
        <div className="actions">
          <button onClick={() => download('pdf')} disabled={busy || selected.length === 0}>Generate PDF</button>
          <button className="secondary" onClick={() => download('csv')} disabled={busy || selected.length === 0}>Export CSV</button>
          <button className="secondary" onClick={() => download('json')} disabled={busy || selected.length === 0}>Export JSON</button>
        </div>
      </Panel>
    </>
  );
}
