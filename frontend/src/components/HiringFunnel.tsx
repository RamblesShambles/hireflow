import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from 'recharts';
import { FunnelStage } from '../lib/api-client';

interface Props {
  data: FunnelStage[];
}

const STAGE_COLORS = [
  '#4F46E5', // Applied - indigo
  '#6366F1', // Screening
  '#818CF8', // Phone Screen
  '#A5B4FC', // Interview
  '#7C3AED', // Technical - violet
  '#10B981', // Offer - emerald
  '#059669', // Hired - green
  '#EF4444', // Rejected - red
];

export default function HiringFunnel({ data }: Props) {
  return (
    <div className="rounded-xl border border-gray-200 bg-white shadow-sm">
      <div className="border-b border-gray-200 px-5 py-4">
        <h3 className="text-base font-semibold text-gray-900">Hiring Funnel</h3>
        <p className="mt-1 text-sm text-gray-500">
          Candidates by pipeline stage
        </p>
      </div>
      <div className="p-5">
        {data.length === 0 ? (
          <div className="flex h-64 items-center justify-center text-sm text-gray-400">
            No pipeline data available
          </div>
        ) : (
          <ResponsiveContainer width="100%" height={320}>
            <BarChart
              data={data}
              layout="vertical"
              margin={{ top: 5, right: 30, left: 20, bottom: 5 }}
            >
              <CartesianGrid strokeDasharray="3 3" horizontal={false} />
              <XAxis type="number" allowDecimals={false} />
              <YAxis
                dataKey="stage"
                type="category"
                width={100}
                tick={{ fontSize: 13 }}
              />
              <Tooltip
                contentStyle={{
                  borderRadius: '8px',
                  border: '1px solid #E5E7EB',
                  boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)',
                }}
                formatter={(value: number) => [value, 'Candidates']}
              />
              <Bar dataKey="count" radius={[0, 6, 6, 0]} barSize={28}>
                {data.map((_, index) => (
                  <Cell
                    key={`cell-${index}`}
                    fill={STAGE_COLORS[index % STAGE_COLORS.length]}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        )}
      </div>
    </div>
  );
}
