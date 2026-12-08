export const ratingOptions = {
  VL: 'Muito baixo', L: 'Baixo', M: 'Médio', H: 'Alto', VH: 'Muito alto',
}
export const weightOptions = {
  U: 'Sem importância', MI: 'Moderadamente importante', I: 'Importante',
  VI: 'Muito importante', EI: 'Extremamente importante',
}

// Paleta categórica de referência (ordem fixa, nunca reciclada).
const SERIES = ['#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac', '#008a17', '#6a4ce2', '#ec4647']
export function classColor(index) {
  return SERIES[index] ?? '#8a8a8a'
}

export const decimal = new Intl.NumberFormat('pt-BR', { minimumFractionDigits: 4, maximumFractionDigits: 4 })

async function failure(response, fallback) {
  if (response.status === 422 || response.status === 413) {
    const { detail } = await response.json()
    if (typeof detail === 'string') return new Error(detail)
    if (Array.isArray(detail) && detail[0]?.msg) return new Error(detail[0].msg.replace(/^Value error, /, ''))
  }
  return new Error(fallback)
}

export async function postJSON(url, body, fallback = 'Falha ao consultar a API. Verifique se ela está em execução.') {
  let response
  try {
    response = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    })
  } catch {
    throw new Error(fallback)
  }
  if (!response.ok) throw await failure(response, fallback)
  return response
}

export async function getJSON(url) {
  const response = await fetch(url).catch(() => null)
  if (!response?.ok) throw new Error('Falha ao carregar o exemplo. Verifique se a API está em execução.')
  return response.json()
}

export async function importCSV(file) {
  const form = new FormData()
  form.append('file', file)
  const response = await fetch('/api/import/csv', { method: 'POST', body: form }).catch(() => null)
  if (!response) throw new Error('Falha ao enviar o arquivo. Verifique se a API está em execução.')
  if (!response.ok) throw await failure(response, 'Não foi possível ler o arquivo CSV.')
  return response.json()
}

export async function download(url, body, filename) {
  const response = await postJSON(url, body, 'Falha ao gerar o arquivo CSV.')
  const href = URL.createObjectURL(await response.blob())
  const link = document.createElement('a')
  link.href = href
  link.download = filename
  document.body.append(link)
  link.click()
  link.remove()
  setTimeout(() => URL.revokeObjectURL(href), 1000)
}
