import { useState } from 'react'
import { classColor, decimal, download } from './api.js'

const fuzzy = (value) => `(${value.map((vertex) => vertex.toFixed(3).replace('.', ',')).join('; ')})`

function Legend({ classes }) {
  return (
    <ul className="legend" aria-label="Legenda das classes">
      {classes.map((name, index) => (
        <li key={name}><span className="swatch" style={{ background: classColor(index) }} />{name}</li>
      ))}
    </ul>
  )
}

// Barras horizontais agrupadas: um grupo por alternativa, uma barra por classe.
function ClosenessChart({ classes, classification }) {
  const bar = 7
  const gap = 2
  const groupGap = 14
  const labelWidth = 92
  const width = 640
  const plot = width - labelWidth - 56
  const groupHeight = classes.length * (bar + gap) - gap
  const height = classification.length * (groupHeight + groupGap) + 24
  const ticks = [0, 0.25, 0.5, 0.75, 1]

  return (
    <figure className="chart">
      <figcaption>Coeficiente de proximidade (CC) de cada alternativa com cada classe</figcaption>
      <Legend classes={classes} />
      <div className="chart-scroll">
      <svg viewBox={`0 0 ${width} ${height}`} role="img"
        aria-label="Gráfico de barras com o coeficiente de proximidade por classe. Os mesmos valores estão na tabela abaixo.">
        {ticks.map((tick) => {
          const x = labelWidth + tick * plot
          return (
            <g key={tick}>
              <line x1={x} x2={x} y1={0} y2={height - 20} className="grid" />
              <text x={x} y={height - 4} className="tick" textAnchor="middle">{decimal.format(tick).replace(/0+$/, '').replace(/,$/, '')}</text>
            </g>
          )
        })}
        {classification.map((row, r) => {
          const top = r * (groupHeight + groupGap) + 4
          return (
            <g key={row.alternative}>
              <text x={labelWidth - 10} y={top + groupHeight / 2} className="label" textAnchor="end" dominantBaseline="middle">
                {row.alternative}
              </text>
              {classes.map((name, k) => {
                const value = row.scores[name].coefficient
                const chosen = name === row.class
                const y = top + k * (bar + gap)
                return (
                  <g key={name}>
                    <rect x={labelWidth} y={y} width={Math.max(value * plot, 1)} height={bar} rx={2}
                      fill={classColor(k)} opacity={chosen ? 1 : 0.45}>
                      <title>{`${row.alternative} · ${name}: CC ${decimal.format(value)}${chosen ? ' (classe atribuída)' : ''}`}</title>
                    </rect>
                    {chosen && (
                      <text x={labelWidth + value * plot + 6} y={y + bar / 2} className="value" dominantBaseline="middle">
                        {decimal.format(value)}
                      </text>
                    )}
                  </g>
                )
              })}
            </g>
          )
        })}
      </svg>
      </div>
      <p className="result-note">A barra cheia marca a classe atribuída, aquela com o maior CC.</p>
    </figure>
  )
}

function Summary({ classes, classification }) {
  return (
    <div className="summary">
      {classes.map((name, index) => {
        const members = classification.filter((row) => row.class === name).map((row) => row.alternative)
        return (
          <div className="summary-card" key={name} style={{ borderTopColor: classColor(index) }}>
            <h3>{name}</h3>
            <p className="count">{members.length}</p>
            <p>{members.length ? members.join(', ') : 'Nenhuma alternativa'}</p>
          </div>
        )
      })}
    </div>
  )
}

function Details({ problem, result }) {
  return (
    <details className="details">
      <summary>Ver cálculos intermediários</summary>
      <table>
        <caption>Pesos fuzzy agregados</caption>
        <thead><tr><th scope="col">Critério</th><th scope="col">Peso trapezoidal</th></tr></thead>
        <tbody>
          {problem.criteria.map(({ name }) => (
            <tr key={name}><th scope="row">{name}</th><td className="mono">{fuzzy(result.weights[name])}</td></tr>
          ))}
        </tbody>
      </table>
      <table>
        <caption>Soluções ideais de cada classe</caption>
        <thead><tr><th scope="col">Classe</th><th scope="col">Ideal positiva</th><th scope="col">Ideal negativa</th></tr></thead>
        <tbody>
          {problem.classes.map((name) => (
            <tr key={name}>
              <th scope="row">{name}</th>
              <td>Perfil de {name}</td>
              <td>Perfil de {result.ideals[name].negative_class} (o mais distante)</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="table-scroll">
        <table className="wide">
          <caption>Distâncias aos perfis (d* positiva / d⁻ negativa)</caption>
          <thead>
            <tr>
              <th scope="col">Alternativa</th>
              {problem.classes.map((name) => <th scope="col" key={name}>{name}</th>)}
            </tr>
          </thead>
          <tbody>
            {result.classification.map((row) => (
              <tr key={row.alternative}>
                <th scope="row">{row.alternative}</th>
                {problem.classes.map((name) => (
                  <td key={name} className="mono">
                    {decimal.format(row.scores[name].distance_positive)} / {decimal.format(row.scores[name].distance_negative)}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </details>
  )
}

export default function Results({ problem, result }) {
  const [error, setError] = useState('')
  const { classes } = problem
  const { classification } = result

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
      <Summary classes={classes} classification={classification} />
      <ClosenessChart classes={classes} classification={classification} />
      <div className="table-scroll">
        <table className="wide">
          <caption>Coeficientes de proximidade por classe</caption>
          <thead>
            <tr>
              <th scope="col">Alternativa</th>
              {classes.map((name) => <th scope="col" key={name}>{name}</th>)}
              <th scope="col">Classe atribuída</th>
            </tr>
          </thead>
          <tbody>
            {classification.map((row) => (
              <tr key={row.alternative}>
                <th scope="row">{row.alternative}</th>
                {classes.map((name) => (
                  <td key={name} className={`coefficient ${name === row.class ? 'chosen' : ''}`}>
                    {decimal.format(row.scores[name].coefficient)}
                  </td>
                ))}
                <td className="assigned">
                  <span className="swatch" style={{ background: classColor(classes.indexOf(row.class)) }} />
                  {row.class}
                  {row.tied_classes.length > 0 && <small> (empate: {row.tied_classes.join(', ')})</small>}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="result-note">CC vai de 0 a 1. Quanto mais perto de 1, mais a alternativa se parece com o perfil da classe e menos com o perfil oposto.</p>
      <div className="actions no-print">
        <button type="button" onClick={() => save('/api/export/result.csv', 'ftopsis-class-resultado.csv')}>Exportar resultado (CSV)</button>
        <button type="button" className="secondary" onClick={() => save('/api/export/problem.csv', 'ftopsis-class-problema.csv')}>Baixar dados do problema (CSV)</button>
        <button type="button" className="secondary" onClick={() => window.print()}>Imprimir ou salvar PDF</button>
      </div>
      {error && <p className="notice error" role="alert">{error}</p>}
      <Details problem={problem} result={result} />
    </div>
  )
}
