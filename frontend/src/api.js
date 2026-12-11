export const weightOptions = {
  VL: 'Muito baixa', L: 'Baixa', ML: 'Média-baixa', M: 'Média',
  MH: 'Média-alta', H: 'Alta', VH: 'Muito alta',
}
export const ratingOptions = {
  VP: 'Muito ruim', P: 'Ruim', MP: 'Regular para baixo', F: 'Regular',
  MG: 'Regular para cima', G: 'Bom', VG: 'Muito bom',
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
