import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid, BarChart, Bar } from 'recharts';

const axisStyle = { fill: '#66634A', fontSize: 10 };
const tooltipStyle = {
  backgroundColor: '#FFFFFF',
  border: '1px solid #A69A89',
  borderRadius: 5,
  color: '#303030',
  fontSize: 11,
};

export function SeriesChart({ data, keys }: { data: any[]; keys: string[] }) {
  return (
    <div className="chart">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 8, right: 12, bottom: 2, left: 0 }}>
          <CartesianGrid stroke="#DED8CE" />
          <XAxis dataKey="step" tick={axisStyle} axisLine={{ stroke: '#A69A89' }} tickLine={{ stroke: '#A69A89' }} />
          <YAxis tick={axisStyle} axisLine={{ stroke: '#A69A89' }} tickLine={{ stroke: '#A69A89' }} />
          <Tooltip contentStyle={tooltipStyle} labelStyle={{ color: '#303030' }} />
          <Line dataKey={keys[0]} name={keys[0]} stroke="#702D3C" dot={false} strokeWidth={2} activeDot={{ r: 4 }} />
          {keys[1] && <Line dataKey={keys[1]} name={keys[1]} stroke="#A34F24" dot={false} strokeWidth={2} activeDot={{ r: 4 }} />}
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
          <CartesianGrid stroke="#DED8CE" />
          <XAxis dataKey="bucket" tick={axisStyle} axisLine={{ stroke: '#A69A89' }} tickLine={{ stroke: '#A69A89' }} />
          <YAxis tick={axisStyle} axisLine={{ stroke: '#A69A89' }} tickLine={{ stroke: '#A69A89' }} />
          <Tooltip contentStyle={tooltipStyle} labelStyle={{ color: '#303030' }} />
          <Bar dataKey="count" name="Observations" fill="#702D3C" radius={[2, 2, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
