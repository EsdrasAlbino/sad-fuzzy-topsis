import { useState } from 'react'
import { decimal, download } from './api.js'

const BAR_COLOR = '#257de0'
const fuzzy = (value) => `(${value.map((vertex) => vertex.toFixed(3).replace('.', ',')).join('; ')})`

// Barras horizontais com o coeficiente de proximidade de cada alternativa, na ordem do ranking.
function RankingChart({ ranking }) {
  const bar = 18
  const gap = 10
  const labelWidth = 120
  const width = 640
  const plot = width - labelWidth - 64
  const height = ranking.length * (bar + gap) + 24
  const ticks = [0, 0.25, 0.5, 0.75, 1]

  return (
    <figure className="chart">
      <figcaption>Coeficiente de proximidade (CC) de cada alternativa</figcaption>
      <div className="chart-scroll">
        <svg viewBox={`0 0 ${width} ${height}`} role="img"
          aria-label="Gráfico de barras com o coeficiente de proximidade de cada alternativa. Os mesmos valores estão na tabela abaixo.">
          {ticks.map((tick) => {
            const x = labelWidth + tick * plot
            return (
              <g key={tick}>
                <line x1={x} x2={x} y1={0} y2={height - 20} className="grid" />
                <text x={x} y={height - 4} className="tick" textAnchor="middle">{String(tick).replace('.', ',')}</text>
              </g>
            )
          })}
          {ranking.map((row, index) => {
            const y = index * (bar + gap) + 4
            return (
              <g key={row.alternative}>
                <text x={labelWidth - 10} y={y + bar / 2} className="label" textAnchor="end" dominantBaseline="middle">
                  {row.position}º {row.alternative}
                </text>
                <rect x={labelWidth} y={y} width={Math.max(row.coefficient * plot, 1)} height={bar} rx={4} fill={BAR_COLOR}>
                  <title>{`${row.position}º ${row.alternative}: CC ${decimal.format(row.coefficient)}`}</title>
                </rect>
                <text x={labelWidth + row.coefficient * plot + 6} y={y + bar / 2} className="value" dominantBaseline="middle">
                  {decimal.format(row.coefficient)}
                </text>
              </g>
            )
          })}
        </svg>
      </div>
    </figure>
  )
}

function Details({ problem, result }) {
  const criteria = problem.criteria.map(({ name }) => name)
  return (
    <details className="details">
      <summary>Ver cálculos intermediários</summary>
      <table>
        <caption>Pesos fuzzy agregados</caption>
        <thead><tr><th scope="col">Critério</th><th scope="col">Tipo</th><th scope="col">Peso triangular</th></tr></thead>
        <tbody>
          {problem.criteria.map(({ name, kind }) => (
            <tr key={name}>
              <th scope="row">{name}</th>
              <td>{kind === 'cost' ? 'Custo' : 'Benefício'}</td>
              <td className="mono">{fuzzy(result.weights[name])}</td>
            </tr>
          ))}
        </tbody>
      </table>
      {[
        ['aggregated', 'Matriz de decisão fuzzy agregada'],
        ['normalized', 'Matriz normalizada'],
        ['weighted', 'Matriz normalizada ponderada'],
      ].map(([key, caption]) => (
        <div className="table-scroll" key={key}>
          <table className="wide">
            <caption>{caption}</caption>
            <thead>
              <tr>
                <th scope="col">Alternativa</th>
                {criteria.map((name) => <th scope="col" key={name}>{name}</th>)}
              </tr>
            </thead>
            <tbody>
              {problem.alternatives.map((alternative) => (
                <tr key={alternative}>
                  <th scope="row">{alternative}</th>
                  {criteria.map((name) => <td key={name} className="mono">{fuzzy(result[key][alternative][name])}</td>)}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ))}
    </details>
  )
}

export default function Results({ problem, result }) {
  const [error, setError] = useState('')
  const { ranking } = result

  async function save(url, filename) {
    setError('')
    try {
      await download(url, problem, filename)
    } catch (failure) {
      setError(failure.message)
    }
  }

  return (
    <div className="results">
      <p className="lead">
        Melhor alternativa: <strong>{ranking.filter((row) => row.position === 1).map((row) => row.alternative).join(', ')}</strong>
        {' '}(CC {decimal.format(ranking[0].coefficient)}).
      </p>
      <RankingChart ranking={ranking} />
      <div className="table-scroll">
        <table className="wide">
          <caption>Ranking calculado</caption>
          <thead>
            <tr>
              <th scope="col">Posição</th>
              <th scope="col">Alternativa</th>
              <th scope="col" className="number">Distância à ideal positiva (d*)</th>
              <th scope="col" className="number">Distância à ideal negativa (d⁻)</th>
              <th scope="col" className="number">Coeficiente de proximidade</th>
            </tr>
          </thead>
          <tbody>
            {ranking.map((row) => (
              <tr key={row.alternative}>
                <td>{row.position}º</td>
                <th scope="row">{row.alternative}</th>
                <td className="coefficient">{decimal.format(row.distance_positive)}</td>
                <td className="coefficient">{decimal.format(row.distance_negative)}</td>
                <td className="coefficient strong">{decimal.format(row.coefficient)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="result-note">CC = d⁻ / (d* + d⁻). Quanto mais próximo de 1, melhor a posição da alternativa.</p>
      <div className="actions no-print">
        <button type="button" onClick={() => save('/api/export/result.csv', 'fuzzy-topsis-ranking.csv')}>Exportar ranking (CSV)</button>
        <button type="button" className="secondary" onClick={() => save('/api/export/problem.csv', 'fuzzy-topsis-problema.csv')}>Baixar dados do problema (CSV)</button>
        <button type="button" className="secondary" onClick={() => window.print()}>Imprimir ou salvar PDF</button>
      </div>
      {error && <p className="notice error" role="alert">{error}</p>}
      <Details problem={problem} result={result} />
    </div>
  )
}
