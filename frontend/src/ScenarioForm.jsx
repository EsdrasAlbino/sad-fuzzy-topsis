import { useState } from 'react'
import { ratingOptions, weightOptions } from './api.js'

function newItem(name = '') {
  return { id: crypto.randomUUID(), name }
}

function newCriterion(name = '', kind = 'benefit') {
  return { ...newItem(name), kind }
}

function newEvaluator(name = '') {
  return { ...newItem(name), weights: {}, ratings: {} }
}

// Converte um problema da API (chaves por nome) para o estado do formulário (chaves por id).
function stateFromProblem(problem) {
  if (!problem) {
    return { alternatives: [newItem(), newItem()], criteria: [newCriterion()], evaluators: [newEvaluator()] }
  }
  const alternatives = problem.alternatives.map((name) => newItem(name))
  const criteria = problem.criteria.map(({ name, kind }) => newCriterion(name, kind))
  const criterionId = Object.fromEntries(criteria.map(({ id, name }) => [name, id]))
  const byCriterion = (values) => Object.fromEntries(
    Object.entries(values).map(([name, value]) => [criterionId[name], value]),
  )
  return {
    alternatives,
    criteria,
    evaluators: problem.evaluators.map((evaluator) => ({
      ...newEvaluator(evaluator.name),
      weights: byCriterion(evaluator.weights),
      ratings: Object.fromEntries(alternatives.map(({ id, name }) => [id, byCriterion(evaluator.ratings[name])])),
    })),
  }
}

function namesFor(items, label) {
  const names = items.map(({ name }) => name.trim())
  if (new Set(names).size !== names.length) {
    throw new Error(`Use nomes distintos para ${label}.`)
  }
  return names
}

function SelectLevel({ label, value, options, onChange }) {
  return (
    <select aria-label={label} required value={value ?? ''} onChange={(event) => onChange(event.target.value)}>
      <option value="">Selecione</option>
      {Object.entries(options).map(([code, text]) => <option key={code} value={code}>{text}</option>)}
    </select>
  )
}

function ItemList({ title, singular, items, minimum, create, update, criteria = false }) {
  function patch(id, changes) {
    update(items.map((item) => item.id === id ? { ...item, ...changes } : item))
  }

  return (
    <fieldset>
      <legend>{title}</legend>
      {items.map((item, index) => (
        <div className="item-row" key={item.id}>
          <label>
            {singular} {index + 1}
            <input required pattern=".*\S.*" value={item.name} onChange={(event) => patch(item.id, { name: event.target.value })} />
          </label>
          {criteria && (
            <label>
              Tipo do critério {index + 1}
              <select value={item.kind} onChange={(event) => patch(item.id, { kind: event.target.value })}>
                <option value="benefit">Benefício · maior é melhor</option>
                <option value="cost">Custo · menor é melhor</option>
              </select>
            </label>
          )}
          {items.length > minimum && (
            <button className="secondary" type="button" aria-label={`Remover ${singular.toLowerCase()} ${index + 1}`}
              onClick={() => update(items.filter(({ id }) => id !== item.id))}>Remover</button>
          )}
        </div>
      ))}
      <button className="secondary" type="button" onClick={() => update([...items, create()])}>
        Adicionar {singular.toLowerCase()}
      </button>
    </fieldset>
  )
}

export default function ScenarioForm({ initial, onCalculate, busy }) {
  const [start] = useState(() => stateFromProblem(initial))
  const [alternatives, setAlternatives] = useState(start.alternatives)
  const [criteria, setCriteria] = useState(start.criteria)
  const [evaluators, setEvaluators] = useState(start.evaluators)
  const [error, setError] = useState('')

  function setAssessment(evaluatorId, criterionId, value, alternativeId) {
    setEvaluators((current) => current.map((evaluator) => {
      if (evaluator.id !== evaluatorId) return evaluator
      if (alternativeId === undefined) {
        return { ...evaluator, weights: { ...evaluator.weights, [criterionId]: value } }
      }
      return {
        ...evaluator,
        ratings: {
          ...evaluator.ratings,
          [alternativeId]: { ...evaluator.ratings[alternativeId], [criterionId]: value },
        },
      }
    }))
  }

  function submit(event) {
    event.preventDefault()
    setError('')
    try {
      const alternativeNames = namesFor(alternatives, 'as alternativas')
      const criterionNames = namesFor(criteria, 'os critérios')
      const evaluatorNames = namesFor(evaluators, 'os avaliadores')
      onCalculate({
        alternatives: alternativeNames,
        criteria: criteria.map(({ kind }, index) => ({ kind, name: criterionNames[index] })),
        evaluators: evaluators.map(({ weights, ratings }, index) => ({
          name: evaluatorNames[index],
          weights: Object.fromEntries(criteria.map(({ id }, c) => [criterionNames[c], weights[id]])),
          ratings: Object.fromEntries(alternatives.map(({ id: alternativeId }, a) => [
            alternativeNames[a],
            Object.fromEntries(criteria.map(({ id }, c) => [criterionNames[c], ratings[alternativeId]?.[id]])),
          ])),
        })),
      })
    } catch (error) {
      setError(error.message)
    }
  }

  return (
    <form onSubmit={submit}>
      <fieldset className="scenario-fields" disabled={busy}>
        <ItemList title="Alternativas" singular="Alternativa" items={alternatives} minimum={2} create={() => newItem()} update={setAlternatives} />
        <ItemList title="Critérios" singular="Critério" items={criteria} minimum={1} create={() => newCriterion()} update={setCriteria} criteria />
        <ItemList title="Avaliadores" singular="Avaliador" items={evaluators} minimum={1} create={() => newEvaluator()} update={setEvaluators} />
        {evaluators.map((evaluator, index) => {
          const name = evaluator.name.trim() || `Avaliador ${index + 1}`
          return (
            <fieldset key={evaluator.id}>
              <legend>Avaliações de {name}</legend>
              {criteria.map((criterion, c) => {
                const criterionName = criterion.name.trim() || `Critério ${c + 1}`
                return (
                  <div className="assessment" key={criterion.id}>
                    <h3>{criterionName}</h3>
                    <label>
                      Importância do critério
                      <SelectLevel label={`Importância de ${criterionName} para ${name}`}
                        value={evaluator.weights[criterion.id]} options={weightOptions}
                        onChange={(value) => setAssessment(evaluator.id, criterion.id, value)} />
                    </label>
                    {alternatives.map((alternative, a) => {
                      const alternativeName = alternative.name.trim() || `Alternativa ${a + 1}`
                      return (
                        <label key={alternative.id}>
                          {alternativeName}
                          <SelectLevel label={`Nota de ${alternativeName} em ${criterionName} por ${name}`}
                            value={evaluator.ratings[alternative.id]?.[criterion.id]} options={ratingOptions}
                            onChange={(value) => setAssessment(evaluator.id, criterion.id, value, alternative.id)} />
                        </label>
                      )
                    })}
                  </div>
                )
              })}
            </fieldset>
          )
        })}
        {error && <p className="notice error" role="alert">{error}</p>}
        <button type="submit">{busy ? 'Calculando…' : 'Calcular ranking'}</button>
      </fieldset>
    </form>
  )
}
