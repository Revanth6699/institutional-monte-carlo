import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, BarChart, Bar } from 'recharts';

const axisStyle = { fill: '#9aabc0', fontSize: 10 };
const tooltipStyle = {
  backgroundColor: '#17263a',
  border: '1px solid #40536b',
  borderRadius: 6,
  color: '#edf3f9',
  fontSize: 11,
};

export function SeriesChart({ data, keys }: { data: any[]; keys: string[] }) {
  return (
    <div className="chart">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 8, right: 12, bottom: 2, left: 0 }}>
          <CartesianGrid stroke="#2a3b52" strokeDasharray="3 3" />
          <XAxis dataKey="step" tick={axisStyle} axisLine={{ stroke: '#40536b' }} tickLine={{ stroke: '#40536b' }} />
          <YAxis tick={axisStyle} axisLine={{ stroke: '#40536b' }} tickLine={{ stroke: '#40536b' }} />
          <Tooltip contentStyle={tooltipStyle} labelStyle={{ color: '#edf3f9' }} />
          <Line dataKey={keys[0]} name={keys[0]} stroke="#38bdf8" dot={false} strokeWidth={2} activeDot={{ r: 4 }} />
          {keys[1] && <Line dataKey={keys[1]} name={keys[1]} stroke="#fbbf24" dot={false} strokeWidth={2} activeDot={{ r: 4 }} />}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export function DistributionChart({ data }: { data: { bucket: string; count: number }[] }) {
  return (
    <div className="chart">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} margin={{ top: 8, right: 12, bottom: 2, left: 0 }}>
          <CartesianGrid stroke="#2a3b52" strokeDasharray="3 3" />
          <XAxis dataKey="bucket" tick={axisStyle} axisLine={{ stroke: '#40536b' }} tickLine={{ stroke: '#40536b' }} />
          <YAxis tick={axisStyle} axisLine={{ stroke: '#40536b' }} tickLine={{ stroke: '#40536b' }} />
          <Tooltip contentStyle={tooltipStyle} labelStyle={{ color: '#edf3f9' }} />
          <Bar dataKey="count" name="Observations" fill="#38bdf8" radius={[3, 3, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
