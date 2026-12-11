import { useState } from 'react'
import { decimal, download, postJSON, weightOptions } from './api.js'

function newScenario(index) {
  return { id: crypto.randomUUID(), name: `Cenário ${index}`, weights: {} }
}

export default function Comparison({ problem }) {
  const [scenarios, setScenarios] = useState(() => [newScenario(1)])
  const [view, setView] = useState({ status: 'idle' })
  const busy = view.status === 'loading'
  const criteria = problem.criteria.map(({ name }) => name)

  function updateScenarios(update) {
    setScenarios(update)
    setView({ status: 'idle' })
  }

  function addScenario() {
    const names = new Set(scenarios.map(({ name }) => name.trim()))
    let index = 1
    while (names.has('Cenário ' + index)) index += 1
    updateScenarios((current) => [...current, newScenario(index)])
  }

  function patch(id, changes) {
    updateScenarios((current) => current.map((scenario) => scenario.id === id ? { ...scenario, ...changes } : scenario))
  }

  function payload() {
    return {
      problem,
      scenarios: scenarios.map(({ name, weights }) => ({
        name: name.trim(),
        weights: Object.fromEntries(Object.entries(weights).filter(([, value]) => value)),
      })),
    }
  }

  async function submit(event) {
    event.preventDefault()
    const body = payload()
    const empty = body.scenarios.find((scenario) => !Object.keys(scenario.weights).length)
    if (empty) {
      setView({ status: 'error', message: `Altere ao menos um peso em ${empty.name || 'cada cenário'}.` })
      return
    }
    setView({ status: 'loading' })
    try {
      const response = await postJSON('/api/compare', body)
      setView({ status: 'success', comparison: await response.json(), body })
    } catch (error) {
      setView({ status: 'error', message: error.message })
    }
  }

  async function exportCSV() {
    try {
      await download('/api/export/comparison.csv', view.body, 'fuzzy-topsis-cenarios.csv')
    } catch (error) {
      setView((current) => current.body === view.body
        ? { ...current, exportError: error.message }
        : current)
    }
  }

  const runs = view.status === 'success' ? [view.comparison.base, ...view.comparison.scenarios] : []
  const lookup = runs.map((run) => Object.fromEntries(run.ranking.map((row) => [row.alternative, row])))

  return (
    <div>
      <form onSubmit={submit}>
        <fieldset className="scenario-fields" disabled={busy}>
          {scenarios.map((scenario, index) => (
            <fieldset key={scenario.id}>
              <legend>{scenario.name.trim() || `Cenário ${index + 1}`}</legend>
              <div className="item-row">
                <label>
                  Nome do cenário
                  <input required pattern=".*\S.*" value={scenario.name} onChange={(event) => patch(scenario.id, { name: event.target.value })} />
                </label>
                {scenarios.length > 1 && (
                  <button type="button" className="secondary" aria-label={`Remover ${scenario.name}`}
                    onClick={() => updateScenarios((current) => current.filter(({ id }) => id !== scenario.id))}>Remover</button>
                )}
              </div>
              <div className="assessment">
                {criteria.map((name) => (
                  <label key={name}>
                    {name}
                    <select aria-label={`Peso de ${name} em ${scenario.name}`} value={scenario.weights[name] ?? ''}
                      onChange={(event) => patch(scenario.id, { weights: { ...scenario.weights, [name]: event.target.value } })}>
                      <option value="">Manter o peso atual</option>
                      {Object.entries(weightOptions).map(([code, text]) => <option key={code} value={code}>{text}</option>)}
                    </select>
                  </label>
                ))}
              </div>
            </fieldset>
          ))}
          <div className="actions">
            {scenarios.length < 10 && (
              <button type="button" className="secondary"
                onClick={addScenario}>Adicionar cenário</button>
            )}
            <button type="submit">{busy ? 'Comparando…' : 'Comparar cenários'}</button>
          </div>
        </fieldset>
      </form>

      {view.status === 'error' && <p className="notice error" role="alert">{view.message}</p>}
      {view.status === 'success' && (
        <div className="results" role="status">
          <ul className="changes">
            {view.comparison.scenarios.map((scenario) => (
              <li key={scenario.name}>
                <strong>{scenario.name}:</strong>{' '}
                {scenario.changes.length === 0
                  ? 'o ranking não mudou.'
                  : `${scenario.changes.length} ${scenario.changes.length === 1 ? 'alternativa mudou' : 'alternativas mudaram'} de posição (${scenario.changes.map((c) => `${c.alternative}: ${c.from}º → ${c.to}º`).join('; ')}).`}
                {' '}Melhor: {scenario.ranking.filter((row) => row.position === 1).map((row) => row.alternative).join(', ')}.
              </li>
            ))}
          </ul>
          <div className="table-scroll">
            <table className="wide">
              <caption>Posição e CC em cada cenário</caption>
              <thead>
                <tr>
                  <th scope="col">Alternativa</th>
                  {runs.map((run) => <th scope="col" key={run.name}>{run.name === 'Base' ? 'Pesos atuais' : run.name}</th>)}
                </tr>
              </thead>
              <tbody>
                {view.comparison.base.ranking.map(({ alternative }) => (
                  <tr key={alternative}>
                    <th scope="row">{alternative}</th>
                    {lookup.map((rows, index) => {
                      const row = rows[alternative]
                      const base = lookup[0][alternative]
                      const changed = index > 0 && row.position !== base.position
                      const delta = row.coefficient - base.coefficient
                      return (
                        <td key={runs[index].name} className={changed ? 'changed' : ''}>
                          {row.position}º{changed && <span className="sr-only"> (antes {base.position}º)</span>}
                          <small className="mono"> {decimal.format(row.coefficient)}</small>
                          {index > 0 && Math.abs(delta) >= 0.00005 && (
                            <small className={`delta ${delta > 0 ? 'up' : 'down'}`}> {delta > 0 ? '▲' : '▼'} {decimal.format(Math.abs(delta))}</small>
                          )}
                        </td>
                      )
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="result-note">Células destacadas indicam mudança de posição em relação aos pesos atuais. As setas mostram quanto o CC subiu ou caiu.</p>
          <div className="actions no-print">
            <button type="button" className="secondary" onClick={exportCSV}>Exportar comparação (CSV)</button>
          </div>
          {view.exportError && <p className="notice error" role="alert">{view.exportError}</p>}
        </div>
      )}
    </div>
  )
}
