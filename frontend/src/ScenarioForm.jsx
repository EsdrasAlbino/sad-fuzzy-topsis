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

function emptyState() {
  return {
    alternatives: [newItem(), newItem()],
    criteria: [newCriterion()],
    classes: [newItem(), newItem()],
    profiles: {},
    evaluators: [newEvaluator()],
  }
}

// Converte um problema da API (chaves por nome) para o estado do formulário (chaves por id).
export function stateFromProblem(problem) {
  if (!problem) return emptyState()
  const alternatives = problem.alternatives.map((name) => newItem(name))
  const criteria = problem.criteria.map(({ name, kind }) => newCriterion(name, kind))
  const classes = problem.classes.map((name) => newItem(name))
  const criterionId = Object.fromEntries(criteria.map(({ id, name }) => [name, id]))
  const byCriterion = (values) => Object.fromEntries(
    Object.entries(values).map(([name, value]) => [criterionId[name], value]),
  )
  return {
    alternatives,
    criteria,
    classes,
    profiles: Object.fromEntries(classes.map(({ id, name }) => [id, byCriterion(problem.profiles[name])])),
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

function ItemList({ title, hint, singular, items, minimum, create, update, criteria = false }) {
  function patch(id, changes) {
    update(items.map((item) => item.id === id ? { ...item, ...changes } : item))
  }

  return (
    <fieldset>
      <legend>{title}</legend>
      {hint && <p className="hint">{hint}</p>}
      {items.map((item, index) => (
        <div className="item-row" key={item.id}>
          <label>
            {singular} {index + 1}
            <input required pattern=".*\S.*" value={item.name} onChange={(event) => patch(item.id, { name: event.target.value })} />
          </label>
          {criteria && (
            <label>
              Sentido do critério {index + 1}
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
  const [state, setState] = useState(() => stateFromProblem(initial))
  const [error, setError] = useState('')
  const { alternatives, criteria, classes, profiles, evaluators } = state
  const set = (key) => (value) => setState((current) => ({ ...current, [key]: value }))

  function setProfile(classId, criterionId, value) {
    setState((current) => ({
      ...current,
      profiles: { ...current.profiles, [classId]: { ...current.profiles[classId], [criterionId]: value } },
    }))
  }

  function setAssessment(evaluatorId, criterionId, value, alternativeId) {
    setState((current) => ({
      ...current,
      evaluators: current.evaluators.map((evaluator) => {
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
      }),
    }))
  }

  function submit(event) {
    event.preventDefault()
    setError('')
    try {
      const alternativeNames = namesFor(alternatives, 'as alternativas')
      const criterionNames = namesFor(criteria, 'os critérios')
      const classNames = namesFor(classes, 'as classes')
      const evaluatorNames = namesFor(evaluators, 'os avaliadores')
      const byName = (values) => Object.fromEntries(criteria.map(({ id }, c) => [criterionNames[c], values?.[id]]))
      onCalculate({
        alternatives: alternativeNames,
        criteria: criteria.map(({ kind }, index) => ({ kind, name: criterionNames[index] })),
        classes: classNames,
        profiles: Object.fromEntries(classes.map(({ id }, k) => [classNames[k], byName(profiles[id])])),
        evaluators: evaluators.map(({ weights, ratings }, index) => ({
          name: evaluatorNames[index],
          weights: byName(weights),
          ratings: Object.fromEntries(alternatives.map(({ id }, a) => [alternativeNames[a], byName(ratings[id])])),
        })),
      })
    } catch (error) {
      setError(error.message)
    }
  }

  return (
    <form onSubmit={submit}>
      <fieldset className="scenario-fields" disabled={busy}>
        <ItemList title="Alternativas" singular="Alternativa" items={alternatives} minimum={1}
          create={() => newItem()} update={set('alternatives')}
          hint="O que será classificado: fundos, fornecedores, projetos…" />
        <ItemList title="Critérios" singular="Critério" items={criteria} minimum={1}
          create={() => newCriterion()} update={set('criteria')} criteria
          hint="Na classificação, o perfil de cada classe já diz o nível esperado. Use custo só quando nenhuma nota ou perfil do critério for “Muito baixo”." />
        <ItemList title="Classes" singular="Classe" items={classes} minimum={2}
          create={() => newItem()} update={set('classes')}
          hint="As categorias de destino, por exemplo Conservador, Moderado e Agressivo." />

        <fieldset>
          <legend>Perfis de referência das classes</legend>
          <p className="hint">Descreva a alternativa típica de cada classe. Cada alternativa irá para a classe cujo perfil mais se parece com ela.</p>
          {classes.map((item, k) => {
            const className = item.name.trim() || `Classe ${k + 1}`
            return (
              <div className="assessment" key={item.id}>
                <h3>{className}</h3>
                {criteria.map((criterion, c) => {
                  const criterionName = criterion.name.trim() || `Critério ${c + 1}`
                  return (
                    <label key={criterion.id}>
                      {criterionName}
                      <SelectLevel label={`Perfil de ${className} em ${criterionName}`}
                        value={profiles[item.id]?.[criterion.id]} options={ratingOptions}
                        onChange={(value) => setProfile(item.id, criterion.id, value)} />
                    </label>
                  )
                })}
              </div>
            )
          })}
        </fieldset>

        <ItemList title="Avaliadores" singular="Avaliador" items={evaluators} minimum={1}
          create={() => newEvaluator()} update={set('evaluators')}
          hint="Com mais de um avaliador, notas e pesos são combinados pela média dos números fuzzy." />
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
        <button type="submit">{busy ? 'Classificando…' : 'Classificar alternativas'}</button>
      </fieldset>
    </form>
  )
}
