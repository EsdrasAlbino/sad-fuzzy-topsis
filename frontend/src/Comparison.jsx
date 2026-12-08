import { useState } from 'react'
import { classColor, decimal, download, postJSON, weightOptions } from './api.js'

function newScenario(index) {
  return { id: crypto.randomUUID(), name: `Cenário ${index}`, weights: {} }
}

export default function Comparison({ problem }) {
  const [scenarios, setScenarios] = useState(() => [newScenario(1)])
  const [view, setView] = useState({ status: 'idle' })
  const busy = view.status === 'loading'
  const criteria = problem.criteria.map(({ name }) => name)

  function patch(id, changes) {
    setScenarios((current) => current.map((scenario) => scenario.id === id ? { ...scenario, ...changes } : scenario))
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
      await download('/api/export/comparison.csv', view.body, 'ftopsis-class-cenarios.csv')
    } catch (error) {
      setView((current) => ({ ...current, exportError: error.message }))
    }
  }

  const runs = view.status === 'success' ? [view.comparison.base, ...view.comparison.scenarios] : []
  const lookup = runs.map((run) => Object.fromEntries(run.classification.map((row) => [row.alternative, row])))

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
                    onClick={() => setScenarios((current) => current.filter(({ id }) => id !== scenario.id))}>Remover</button>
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
                onClick={() => setScenarios((current) => [...current, newScenario(current.length + 1)])}>Adicionar cenário</button>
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
                  ? 'nenhuma alternativa mudou de classe.'
                  : `${scenario.changes.length} ${scenario.changes.length === 1 ? 'alternativa mudou' : 'alternativas mudaram'} de classe (${scenario.changes.map((c) => `${c.alternative}: ${c.from} → ${c.to}`).join('; ')}).`}
              </li>
            ))}
          </ul>
          <div className="table-scroll">
            <table className="wide">
              <caption>Classe atribuída e CC em cada cenário</caption>
              <thead>
                <tr>
                  <th scope="col">Alternativa</th>
                  {runs.map((run) => <th scope="col" key={run.name}>{run.name === 'Base' ? 'Pesos atuais' : run.name}</th>)}
                </tr>
              </thead>
              <tbody>
                {problem.alternatives.map((alternative) => (
                  <tr key={alternative}>
                    <th scope="row">{alternative}</th>
                    {lookup.map((rows, index) => {
                      const row = rows[alternative]
                      const changed = index > 0 && row.class !== lookup[0][alternative].class
                      return (
                        <td key={runs[index].name} className={changed ? 'changed' : ''}>
                          <span className="swatch" style={{ background: classColor(problem.classes.indexOf(row.class)) }} />
                          {row.class}{changed && <span className="sr-only"> (mudou)</span>}
                          <small className="mono"> {decimal.format(row.coefficient)}</small>
                        </td>
                      )
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p className="result-note">Células destacadas indicam mudança de classe em relação aos pesos atuais.</p>
          <div className="actions no-print">
            <button type="button" className="secondary" onClick={exportCSV}>Exportar comparação (CSV)</button>
          </div>
          {view.exportError && <p className="notice error" role="alert">{view.exportError}</p>}
        </div>
      )}
    </div>
  )
}
