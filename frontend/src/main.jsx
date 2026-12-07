import { useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import ScenarioForm from './ScenarioForm.jsx'
import './styles.css'

const format = new Intl.NumberFormat('pt-BR', {
  minimumFractionDigits: 4,
  maximumFractionDigits: 4,
})

function App() {
  const [view, setView] = useState({ status: 'idle' })

  async function calculate(source, customProblem) {
    setView({ status: 'loading', source })
    try {
      let problem = customProblem
      if (source === 'chen') {
        const example = await fetch('/api/examples/chen')
        if (!example.ok) throw new Error()
        problem = await example.json()
      }
      const response = await fetch('/api/rank', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(problem),
      })
      if (response.status === 422) {
        const { detail } = await response.json()
        throw new Error(typeof detail === 'string' ? detail : 'Confira as avaliações e os pesos informados.')
      }
      if (!response.ok) throw new Error()
      const { ranking } = await response.json()
      setView({ status: 'success', source, problem, ranking })
    } catch (error) {
      setView({
        status: 'error',
        source,
        message: error.message || 'Falha ao calcular o ranking. Verifique se a API está em execução e tente novamente.',
      })
    }
  }

  const busy = view.status === 'loading'
  const resultRef = useRef(null)

  useEffect(() => {
    if (view.status === 'success' || view.status === 'error') {
      resultRef.current?.focus()
    }
  }, [view.status])

  return (
    <main>
      <header>
        <p className="course">CIN0192 · Sistemas de Apoio à Decisão</p>
        <h1>Fuzzy TOPSIS</h1>
        <p>Compare alternativas quando os avaliadores expressam suas preferências em palavras.</p>
      </header>

      <section className="panel" aria-labelledby="example-heading">
        <div className="panel-top">
          <div>
            <h2 id="example-heading">Caso de Chen (2000)</h2>
            <p>Carregue as avaliações do artigo e calcule o ranking.</p>
          </div>
          <button type="button" onClick={() => calculate('chen')} disabled={busy}>
            {busy && view.source === 'chen' ? 'Calculando…' : 'Carregar exemplo'}
          </button>
        </div>
      </section>

      <section className="panel" aria-labelledby="scenario-heading">
        <h2 id="scenario-heading">Seu cenário</h2>
        <ScenarioForm busy={busy} onCalculate={(problem) => calculate('custom', problem)} />
      </section>

      {view.status !== 'idle' && (
        <section className="panel" aria-label="Resultado" ref={resultRef} tabIndex={-1}>
          <div role="status">
            {view.status === 'loading' && <p className="notice">Consultando a API.</p>}
            {view.status === 'success' && (
              <p className="notice">
                {view.source === 'chen' ? 'Caso de Chen · ' : 'Cenário próprio · '}
                {view.problem.alternatives.length} alternativas · {view.problem.criteria.length} critérios
                {' · '}{view.problem.evaluators.length} avaliadores
              </p>
            )}
          </div>
          {view.status === 'error' && (
            <p className="notice error" role="alert">
              {view.message}
            </p>
          )}
          {view.status === 'success' && (
            <div className="results">
              <table>
                <caption>Ranking calculado</caption>
                <thead>
                  <tr>
                    <th scope="col">Posição</th>
                    <th scope="col">Alternativa</th>
                    <th scope="col">Coeficiente de proximidade</th>
                  </tr>
                </thead>
                <tbody>
                  {view.ranking.map(({ alternative, position, coefficient }) => (
                    <tr key={alternative}>
                      <td>{position}º</td>
                      <th scope="row">{alternative}</th>
                      <td className="coefficient">{format.format(coefficient)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <p className="result-note">Quanto mais próximo de 1, melhor a posição da alternativa.</p>
            </div>
          )}
        </section>
      )}

      <footer><a href="https://doi.org/10.1016/S0165-0114(97)00377-1">Consultar o artigo de referência</a></footer>
    </main>
  )
}

createRoot(document.getElementById('root')).render(<App />)
