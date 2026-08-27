import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
  ZAxis,
} from 'recharts'
import type { Aggregation } from '../types'

const seriesColors = ['#12715B', '#C67A25', '#325A8D', '#76528B', '#60746D']
const seriesDashes = ['', '8 4', '3 4', '10 3 2 3', '2 3']

function formatNumber(value: number): string {
  return new Intl.NumberFormat('fr-FR', {
    maximumFractionDigits: Math.abs(value) < 100 ? 1 : 0,
    notation: Math.abs(value) >= 1_000_000 ? 'compact' : 'standard',
  }).format(value)
}

function ShortLabel({ x = 0, y = 0, payload }: { x?: number; y?: number; payload?: { value: string } }) {
  const label = payload?.value ?? ''
  const short = label.length > 17 ? `${label.slice(0, 16)}…` : label
  return (
    <text x={x} y={y} dy={16} textAnchor="end" fill="#5C6C66" fontSize={11} transform={`rotate(-35 ${x} ${y})`}>
      {short}
    </text>
  )
}

interface AggregationChartProps {
  aggregation: Aggregation
}

export function AggregationChart({ aggregation }: AggregationChartProps) {
  const commonTooltip = {
    contentStyle: {
      border: '0',
      borderRadius: '8px',
      boxShadow: '0 10px 24px rgba(19, 35, 31, 0.16)',
      color: '#13231F',
    },
    formatter: (value: unknown) => {
      if (typeof value === 'number') return formatNumber(value)
      if (typeof value === 'string') return value
      if (Array.isArray(value)) return value.join(' – ')
      return '—'
    },
  }

  if (aggregation.chartType === 'scatter') {
    const scatterData = aggregation.data.filter((row) => row.gdpPerCapita > 0)

    return (
      <div
        className="h-[430px] w-full"
        role="img"
        aria-label={`${aggregation.title}. PIB par habitant sur une échelle logarithmique et espérance de vie.`}
      >
        <ResponsiveContainer width="100%" height="100%">
          <ScatterChart margin={{ top: 20, right: 24, bottom: 26, left: 8 }}>
            <CartesianGrid stroke="#D7DFDA" strokeDasharray="2 5" />
            <XAxis
              type="number"
              dataKey="gdpPerCapita"
              name="PIB par habitant"
              scale="log"
              domain={['auto', 'auto']}
              tickFormatter={formatNumber}
              tick={{ fill: '#5C6C66', fontSize: 12 }}
              tickLine={false}
              axisLine={{ stroke: '#9AA9A2' }}
            />
            <YAxis
              type="number"
              dataKey="lifeExpectancy"
              name="Espérance de vie"
              unit=" ans"
              domain={['dataMin - 2', 'dataMax + 2']}
              tick={{ fill: '#5C6C66', fontSize: 12 }}
              tickLine={false}
              axisLine={{ stroke: '#9AA9A2' }}
            />
            <ZAxis range={[48, 48]} />
            <Tooltip
              {...commonTooltip}
              cursor={{ stroke: '#9AA9A2', strokeDasharray: '3 3' }}
              labelFormatter={(_, payload) =>
                payload[0]?.payload?.country ? String(payload[0].payload.country) : ''
              }
            />
            <Scatter name="Pays" data={scatterData} fill="#12715B" stroke="#FFFFFF" strokeWidth={1} />
          </ScatterChart>
        </ResponsiveContainer>
      </div>
    )
  }

  if (aggregation.chartType === 'line') {
    const years = Array.from(
      new Set(aggregation.data.map((row) => row.year)),
    ).sort((a, b) => a - b)
    const groups = Array.from(new Set(aggregation.data.map((row) => row.incomeGroup)))
    const lineData = years.map((year) => {
      const point: Record<string, number> = { year }
      for (const row of aggregation.data) {
        if (row.year === year) {
          point[row.incomeGroup] = row.internetRate
        }
      }
      return point
    })

    return (
      <div
        className="h-[430px] w-full"
        role="img"
        aria-label={`${aggregation.title}. Une courbe par groupe de revenus.`}
      >
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={lineData} margin={{ top: 16, right: 24, bottom: 8, left: 8 }}>
            <CartesianGrid stroke="#D7DFDA" strokeDasharray="2 5" vertical={false} />
            <XAxis
              dataKey="year"
              tick={{ fill: '#5C6C66', fontSize: 12 }}
              tickLine={false}
              axisLine={{ stroke: '#9AA9A2' }}
            />
            <YAxis
              tickFormatter={formatNumber}
              tick={{ fill: '#5C6C66', fontSize: 12 }}
              tickLine={false}
              axisLine={{ stroke: '#9AA9A2' }}
            />
            <Tooltip {...commonTooltip} />
            <Legend wrapperStyle={{ paddingTop: 14, fontSize: 12 }} />
            {groups.map((group, index) => (
              <Line
                key={group}
                type="monotone"
                dataKey={group}
                name={group}
                stroke={seriesColors[index % seriesColors.length]}
                strokeDasharray={seriesDashes[index % seriesDashes.length]}
                strokeWidth={2.5}
                dot={{ r: 4, strokeWidth: 2, fill: '#FFFFFF' }}
                activeDot={{ r: 6 }}
                connectNulls={false}
              />
            ))}
          </LineChart>
        </ResponsiveContainer>
      </div>
    )
  }

  const barData =
    aggregation.slug === 'under-five-mortality'
      ? aggregation.data.map((row) => ({ label: row.country, value: row.variation }))
      : aggregation.data.map((row) => ({
          label: row.country,
          value: row.variationPoints,
        }))

  return (
    <div
      className="chart-scroll h-[460px] min-w-[680px] w-full"
      role="img"
      aria-label={`${aggregation.title}. Diagramme en barres par pays.`}
    >
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={barData} margin={{ top: 16, right: 16, bottom: 80, left: 8 }}>
          <CartesianGrid stroke="#D7DFDA" strokeDasharray="2 5" vertical={false} />
          <XAxis
            dataKey="label"
            height={80}
            interval={0}
            tick={<ShortLabel />}
            tickLine={false}
            axisLine={{ stroke: '#9AA9A2' }}
          />
          <YAxis
            tickFormatter={formatNumber}
            tick={{ fill: '#5C6C66', fontSize: 12 }}
            tickLine={false}
            axisLine={{ stroke: '#9AA9A2' }}
          />
          <Tooltip {...commonTooltip} labelFormatter={(label) => String(label)} />
          <Bar dataKey="value" name={aggregation.unit} radius={[4, 4, 0, 0]} maxBarSize={42}>
            {barData.map((entry, index) => (
              <Cell
                key={`${entry.label}-${index}`}
                fill={entry.value >= 0 ? '#12715B' : '#C67A25'}
                stroke={entry.value >= 0 ? '#0B5545' : '#8E531B'}
                strokeWidth={1}
              />
            ))}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
