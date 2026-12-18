import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, BarChart, Bar } from 'recharts';

const axisStyle = { fill: '#586d7d', fontSize: 10 };
const tooltipStyle = {
  backgroundColor: '#ffffff',
  border: '1px solid #9aaab7',
  borderRadius: 5,
  color: '#172b3a',
  fontSize: 11,
};

export function SeriesChart({ data, keys }: { data: any[]; keys: string[] }) {
  return (
    <div className="chart">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 8, right: 12, bottom: 2, left: 0 }}>
          <CartesianGrid stroke="#d5dde5" />
          <XAxis dataKey="step" tick={axisStyle} axisLine={{ stroke: '#9aaab7' }} tickLine={{ stroke: '#9aaab7' }} />
          <YAxis tick={axisStyle} axisLine={{ stroke: '#9aaab7' }} tickLine={{ stroke: '#9aaab7' }} />
          <Tooltip contentStyle={tooltipStyle} labelStyle={{ color: '#172b3a' }} />
          <Line dataKey={keys[0]} name={keys[0]} stroke="#1769aa" dot={false} strokeWidth={2} activeDot={{ r: 4 }} />
          {keys[1] && <Line dataKey={keys[1]} name={keys[1]} stroke="#c05a16" dot={false} strokeWidth={2} activeDot={{ r: 4 }} />}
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
          <CartesianGrid stroke="#d5dde5" />
          <XAxis dataKey="bucket" tick={axisStyle} axisLine={{ stroke: '#9aaab7' }} tickLine={{ stroke: '#9aaab7' }} />
          <YAxis tick={axisStyle} axisLine={{ stroke: '#9aaab7' }} tickLine={{ stroke: '#9aaab7' }} />
          <Tooltip contentStyle={tooltipStyle} labelStyle={{ color: '#172b3a' }} />
          <Bar dataKey="count" name="Observations" fill="#1769aa" radius={[2, 2, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
