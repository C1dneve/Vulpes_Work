import type { ReactNode } from 'react'

type LineSeries = { name: string; values: number[]; color: string }

function linePath(values: number[], width: number, height: number, max: number): string {
  const step = width / Math.max(values.length - 1, 1)
  return values.map((value, index) => {
    const x = index * step
    const y = height - (value / max) * height
    return `${index === 0 ? 'M' : 'L'} ${x.toFixed(1)} ${y.toFixed(1)}`
  }).join(' ')
}

function ChartLegend({ series }: { series: LineSeries[] }) {
  return <div className="chart-legend">{series.map(item => <span key={item.name}><i style={{ background: item.color }} />{item.name}</span>)}</div>
}

export function LineChart({ series, labels, height = 190, fillFirst = false }: {
  series: LineSeries[]; labels: string[]; height?: number; fillFirst?: boolean
}) {
  const width = 640
  const max = Math.max(1, ...series.flatMap(item => item.values)) * 1.16
  const plotHeight = height - 26
  return <div className="chart-frame">
    <svg className="line-chart" viewBox={`0 0 ${width} ${height}`} role="img" aria-label="Gráfico de linhas demonstrativo">
      {[0, 1, 2, 3].map(tick => {
        const y = plotHeight - (tick / 3) * plotHeight
        return <line key={tick} x1="0" x2={width} y1={y} y2={y} className="chart-gridline" />
      })}
      {series.map((item, index) => {
        const path = linePath(item.values, width, plotHeight, max)
        const area = `${path} L ${width} ${plotHeight} L 0 ${plotHeight} Z`
        return <g key={item.name}>
          {fillFirst && index === 0 && <path d={area} fill={item.color} opacity=".10" />}
          <path d={path} fill="none" stroke={item.color} strokeWidth="3" strokeLinecap="round" strokeLinejoin="round" />
          {item.values.map((value, pointIndex) => <circle key={`${item.name}-${pointIndex}`} cx={pointIndex * (width / Math.max(item.values.length - 1, 1))} cy={plotHeight - (value / max) * plotHeight} r="3.6" fill="white" stroke={item.color} strokeWidth="2.5" />)}
        </g>
      })}
      {labels.map((label, index) => <text key={label} x={index * (width / Math.max(labels.length - 1, 1))} y={height - 3} textAnchor={index === 0 ? 'start' : index === labels.length - 1 ? 'end' : 'middle'} className="chart-axis-label">{label}</text>)}
    </svg>
    <ChartLegend series={series} />
  </div>
}

export function DonutChart({ segments, centerValue, centerLabel }: {
  segments: { label: string; value: number; color: string }[]; centerValue: string; centerLabel: string
}) {
  const total = segments.reduce((sum, part) => sum + part.value, 0) || 1
  let offset = 0
  return <div className="donut-layout">
    <div className="donut-wrap">
      <svg viewBox="0 0 180 180" role="img" aria-label="Distribuição de status demonstrativa">
        <circle cx="90" cy="90" r="66" fill="none" stroke="#eef0f4" strokeWidth="19" />
        {segments.map(part => {
          const length = (part.value / total) * 414.69
          const currentOffset = offset
          offset += length
          return <circle key={part.label} cx="90" cy="90" r="66" fill="none" stroke={part.color} strokeWidth="19"
            strokeDasharray={`${length} ${414.69 - length}`} strokeDashoffset={-currentOffset} transform="rotate(-90 90 90)" strokeLinecap="butt" />
        })}
      </svg>
      <div className="donut-center"><strong>{centerValue}</strong><span>{centerLabel}</span></div>
    </div>
    <div className="donut-legend">{segments.map(part => <div key={part.label}><span><i style={{ background: part.color }} />{part.label}</span><b>{part.value}</b></div>)}</div>
  </div>
}

export function StackedBars({ rows, colors }: {
  rows: { label: string; values: number[] }[]; colors: { name: string; color: string }[]
}) {
  const max = Math.max(1, ...rows.map(row => row.values.reduce((sum, value) => sum + value, 0)))
  return <div className="stacked-bars">
    {rows.map(row => <div className="stacked-bar-row" key={row.label}>
      <span className="stacked-bar-label">{row.label}</span>
      <div className="stacked-bar-track">{row.values.map((value, index) => <i key={colors[index].name} title={`${colors[index].name}: ${value}`} style={{ width: `${(value / max) * 100}%`, background: colors[index].color }} />)}</div>
      <b>{row.values.reduce((sum, value) => sum + value, 0)}</b>
    </div>)}
    <div className="chart-legend">{colors.map(item => <span key={item.name}><i style={{ background: item.color }} />{item.name}</span>)}</div>
  </div>
}

export function HorizontalBars({ rows, unit = 'h' }: { rows: { label: string; value: number; color?: string }[]; unit?: string }) {
  const max = Math.max(1, ...rows.map(row => row.value))
  return <div className="horizontal-bars">{rows.map(row => <div className="horizontal-bar-row" key={row.label}>
    <div className="horizontal-bar-heading"><span>{row.label}</span><b>{row.value.toLocaleString('pt-BR', { maximumFractionDigits: 1 })}{unit}</b></div>
    <div className="horizontal-bar-track"><i style={{ width: `${(row.value / max) * 100}%`, background: row.color || '#6c4bd4' }} /></div>
  </div>)}</div>
}

export function ChartCard({ title, subtitle, action, children, className = '' }: {
  title: string; subtitle?: string; action?: ReactNode; children: ReactNode; className?: string
}) {
  return <section className={`surface chart-card ${className}`}>
    <div className="card-heading"><div><h3>{title}</h3>{subtitle && <p>{subtitle}</p>}</div>{action}</div>
    {children}
  </section>
}
