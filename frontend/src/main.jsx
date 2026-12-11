import { useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import Comparison from './Comparison.jsx'
import Results from './Results.jsx'
import ScenarioForm from './ScenarioForm.jsx'
import { getJSON, importCSV, postJSON } from './api.js'
import './styles.css'

const SOURCES = { example: 'Caso de Chen (2000)', csv: 'Arquivo CSV', custom: 'Cenário próprio' }

function App() {
  const [draft, setDraft] = useState({ key: 0, problem: null })
  const [view, setView] = useState({ status: 'idle' })
  const [loadError, setLoadError] = useState('')
  const [loadingProblem, setLoadingProblem] = useState(false)
  const resultRef = useRef(null)
  const fileRef = useRef(null)
  const busy = loadingProblem || view.status === 'loading'

  useEffect(() => {
    if (view.status === 'success' || view.status === 'error') resultRef.current?.focus()
  }, [view.status])

  async function calculate(problem, source) {
    setView({ status: 'loading', source })
    try {
      const response = await postJSON('/api/rank', problem, 'Falha ao calcular o ranking. Verifique se a API está em execução e tente novamente.')
      setView({ status: 'success', source, problem, result: await response.json() })
    } catch (error) {
      setView({ status: 'error', source, message: error.message })
    }
  }

  async function load(source, getProblem) {
    if (busy) return
    setLoadingProblem(true)
    setLoadError('')
    try {
      const problem = await getProblem()
      setDraft((current) => ({ key: current.key + 1, problem }))
      await calculate(problem, source)
    } catch (error) {
      setLoadError(error.message)
    } finally {
      setLoadingProblem(false)
    }
  }

  function chooseFile(event) {
    const [file] = event.target.files
    event.target.value = ''
    if (file) load('csv', () => importCSV(file))
  }

  return (
    <main>
      <header>
        <p className="course">CIN0192 · Sistemas de Apoio à Decisão</p>
        <h1>Fuzzy TOPSIS</h1>
        <p>Compare alternativas quando os avaliadores expressam suas preferências em palavras, como “bom” ou “importância alta”.</p>
      </header>

      <section className="panel no-print" aria-labelledby="start-heading">
        <h2 id="start-heading">Comece por aqui</h2>
        <p>Carregue o caso publicado por Chen (2000), importe seus dados em CSV ou preencha o formulário abaixo.</p>
        <div className="actions">
          <button type="button" disabled={busy}
            onClick={() => load('example', () => getJSON('/api/examples/chen'))}>Carregar exemplo</button>
          <button type="button" className="secondary" disabled={busy} onClick={() => fileRef.current?.click()}>Importar CSV</button>
          <input ref={fileRef} type="file" accept=".csv,text/csv" disabled={busy} hidden onChange={chooseFile} aria-label="Arquivo CSV do problema" />
          <a className="button-link" href="/api/examples/chen.csv" download>Baixar modelo CSV</a>
          <button type="button" className="secondary" disabled={busy}
            onClick={() => { setDraft((current) => ({ key: current.key + 1, problem: null })); setView({ status: 'idle' }) }}>Começar do zero</button>
        </div>
        {loadingProblem && view.status !== 'loading' && <p className="notice" role="status">Carregando dados…</p>}
        {loadError && <p className="notice error" role="alert">{loadError}</p>}
        <details className="details">
          <summary>Como montar o CSV</summary>
          <p>A primeira linha traz <code>tipo;nome;avaliador</code> seguido dos nomes dos critérios. Cada linha seguinte começa com um tipo:</p>
          <ul>
            <li><code>sentido</code>: opcional, <code>beneficio</code> ou <code>custo</code> para cada critério.</li>
            <li><code>peso</code>: uma linha por avaliador, com a importância de cada critério.</li>
            <li><code>nota</code>: uma linha por alternativa e avaliador.</li>
          </ul>
          <p>Pesos: VL, L, ML, M, MH, H, VH (ou Muito baixa, Baixa, Média-baixa, Média, Média-alta, Alta, Muito alta). Notas: VP, P, MP, F, MG, G, VG (ou Muito ruim, Ruim, Regular para baixo, Regular, Regular para cima, Bom, Muito bom). O separador pode ser ponto e vírgula, vírgula ou tabulação. A coluna avaliador pode ficar vazia quando há um só avaliador.</p>
          <pre>{`tipo;nome;avaliador;Preço;Qualidade
sentido;;;custo;beneficio
peso;;Ana;H;VH
peso;;Bruno;MH;VH
nota;Fornecedor A;Ana;G;MG
nota;Fornecedor A;Bruno;MG;G
nota;Fornecedor B;Ana;F;VG
nota;Fornecedor B;Bruno;MP;VG`}</pre>
        </details>
      </section>

      <section className="panel no-print" aria-labelledby="scenario-heading">
        <h2 id="scenario-heading">Dados do problema</h2>
        <ScenarioForm key={draft.key} initial={draft.problem} busy={busy}
          onCalculate={(problem) => calculate(problem, 'custom')} />
      </section>

      {view.status !== 'idle' && (
        <section className="panel" aria-labelledby="result-heading" ref={resultRef} tabIndex={-1}>
          <h2 id="result-heading">Ranking</h2>
          <div role="status">
            {view.status === 'loading' && <p className="notice">Consultando a API.</p>}
            {view.status === 'success' && (
              <p className="notice">
                {SOURCES[view.source]} · {view.problem.alternatives.length} alternativas · {view.problem.criteria.length} critérios
                {' · '}{view.problem.evaluators.length} {view.problem.evaluators.length === 1 ? 'avaliador' : 'avaliadores'}
              </p>
            )}
          </div>
          {view.status === 'error' && <p className="notice error" role="alert">{view.message}</p>}
          {view.status === 'success' && <Results problem={view.problem} result={view.result} />}
        </section>
      )}

      {view.status === 'success' && (
        <section className="panel" aria-labelledby="compare-heading">
          <h2 id="compare-heading">Comparar cenários de pesos</h2>
          <p>Mude a importância de um ou mais critérios e veja como o ranking se altera. As notas das alternativas continuam as mesmas.</p>
          <Comparison key={JSON.stringify(view.problem)} problem={view.problem} />
        </section>
      )}

      <footer>
        Método e caso de exemplo:{' '}
        <a href="https://doi.org/10.1016/S0165-0114(97)00377-1">Chen, C.-T. (2000). Extensions of the TOPSIS for group decision-making under fuzzy environment. Fuzzy Sets and Systems, 114(1), 1–9</a>.
      </footer>
    </main>
  )
}

createRoot(document.getElementById('root')).render(<App />)
