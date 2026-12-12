# CIN0192 — Fuzzy TOPSIS

Aplicação web para **ordenar alternativas** com o Fuzzy TOPSIS de Chen (2000). Um ou mais avaliadores dão a importância de cada critério e a nota de cada alternativa com termos como “alta” ou “bom”. O sistema transforma essas palavras em números fuzzy triangulares e calcula o ranking. Também mostra os cálculos intermediários e compara cenários de pesos.

Projeto da Fase 2 da disciplina Sistemas de Apoio à Decisão (CIn/UFPE), método 08 — Fuzzy TOPSIS.

- Aplicação: https://sad-fuzzy-topsis.onrender.com
- Repositório: https://github.com/EsdrasAlbino/sad-fuzzy-topsis

## Autores

| Nome | GitHub |
| --- | --- |
| Esdras Albino | [@EsdrasAlbino](https://github.com/EsdrasAlbino) |
| Cezar Galvão | [@Cezar8910](https://github.com/Cezar8910) |
| Igor Dário  | [@igordario-hub](https://github.com/igordario-hub) |
## Artigo base

Chen, C.-T. (2000). Extensions of the TOPSIS for group decision-making under fuzzy environment. *Fuzzy Sets and Systems*, 114(1), 1–9. [doi:10.1016/S0165-0114(97)00377-1](https://doi.org/10.1016/S0165-0114(97)00377-1)

## Como o método funciona

A implementação está em [`backend/topsis.py`](backend/topsis.py) e segue as equações do artigo, sem arredondamento intermediário.

1. **Escalas linguísticas (tabelas 1 e 2).** Pesos e notas viram números fuzzy triangulares.

   | Peso | Número fuzzy | Nota | Número fuzzy |
   | --- | --- | --- | --- |
   | Muito baixa (VL) | (0; 0; 0,1) | Muito ruim (VP) | (0; 0; 1) |
   | Baixa (L) | (0; 0,1; 0,3) | Ruim (P) | (0; 1; 3) |
   | Média-baixa (ML) | (0,1; 0,3; 0,5) | Regular para baixo (MP) | (1; 3; 5) |
   | Média (M) | (0,3; 0,5; 0,7) | Regular (F) | (3; 5; 7) |
   | Média-alta (MH) | (0,5; 0,7; 0,9) | Regular para cima (MG) | (5; 7; 9) |
   | Alta (H) | (0,7; 0,9; 1) | Bom (G) | (7; 9; 10) |
   | Muito alta (VH) | (0,9; 1; 1) | Muito bom (VG) | (9; 10; 10) |

2. **Agregação do grupo.** Notas e pesos dos avaliadores são combinados pela média de cada vértice.
3. **Normalização.** Em critérios de benefício, cada vértice é dividido por `c*_j = max_i c_ij`. Em critérios de custo, `a⁻_j = min_i a_ij` é dividido por cada vértice, em ordem invertida.
4. **Ponderação.** `v_ij = r_ij ⊗ w_j`, com produto vértice a vértice.
5. **Soluções ideais.** A positiva é `(1; 1; 1)` e a negativa é `(0; 0; 0)` em todos os critérios.
6. **Distâncias e coeficiente.** `d*_i = Σ_j d(v_ij, 1)` e `d⁻_i = Σ_j d(v_ij, 0)`, com a distância do vértice `d(a, b) = √(⅓ Σ_k (a_k − b_k)²)`. O coeficiente de proximidade é `CC_i = d⁻_i / (d*_i + d⁻_i)`. Quanto maior o CC, melhor a posição.

Se algum limite inferior agregado de um critério de custo for zero, a divisão da fórmula de Chen fica indefinida. Nesse caso, o sistema aplica uma normalização linear decrescente à coluna inteira. Para uma nota triangular (a, b, c) e C igual ao maior limite superior da coluna, o resultado é (1 − c/C, 1 − b/C, 1 − a/C). Assim, custos menores continuam recebendo valores normalizados maiores, e os três vértices permanecem ordenados no intervalo de 0 a 1.

## Reprodução do artigo

A API usa as escalas das tabelas 1 e 2 e as entradas das tabelas 3 e 4 de Chen (2000).

| Posição | Alternativa | Coeficiente calculado | Coeficiente publicado |
| --- | --- | --- | --- |
| 1 | A2 | 0,765332 | 0,77 |
| 2 | A3 | 0,701821 | 0,71 |
| 3 | A1 | 0,638032 | 0,62 |

A ordem coincide. Uma diferença já aparece na matriz agregada da tabela 5. Para A1 no critério C2, as notas G, MG e F têm limites superiores 10, 9 e 7. Pela média da equação 14, o limite superior agregado é 26/3 ≈ 8,67, enquanto a tabela mostra 9. A API preserva o valor calculado. O teste verifica essa célula e os coeficientes resultantes das equações. A origem das demais diferenças ainda precisa ser conferida.

## Como usar

1. **Comece por aqui.** Escolha uma opção:
   - **Carregar exemplo** abre o caso de Chen (2000): 3 alternativas, 5 critérios e 3 avaliadores.
   - **Importar CSV** lê um arquivo no formato descrito abaixo.
   - **Baixar modelo CSV** traz o exemplo em CSV para servir de ponto de partida.
   - **Começar do zero** limpa o formulário.
2. **Dados do problema.** Cadastre alternativas, critérios e avaliadores. Indique se cada critério é de benefício (maior é melhor) ou de custo (menor é melhor). Preencha a importância dos critérios e as notas das alternativas para cada avaliador. Depois selecione **Calcular ranking**.
3. **Ranking.** O resultado traz o gráfico de barras do CC, a tabela com posição e distâncias e os cálculos intermediários: pesos agregados e matrizes agregada, normalizada e ponderada. Os botões exportam o ranking em CSV, baixam os dados do problema em CSV ou abrem a impressão, onde é possível salvar em PDF.
4. **Comparar cenários de pesos.** Crie até 10 cenários. Em cada um, troque a importância de um ou mais critérios. Os demais critérios mantêm o peso agregado atual. O sistema recalcula o ranking, lista as alternativas que mudaram de posição e mostra quanto o CC de cada uma subiu ou caiu. A comparação também pode ser exportada em CSV.

## Formato do CSV

A primeira linha traz `tipo;nome;avaliador` seguido dos nomes dos critérios. Cada linha seguinte começa com um tipo:

| Tipo | Uso | Coluna `nome` | Coluna `avaliador` |
| --- | --- | --- | --- |
| `sentido` | Opcional. `beneficio` ou `custo` em cada critério. Sem essa linha, todos são de benefício. | vazia | vazia |
| `peso` | Uma linha por avaliador, com a importância de cada critério. | vazia | nome do avaliador |
| `nota` | Uma linha por alternativa e avaliador. | alternativa | nome do avaliador |

- Pesos: `VL`, `L`, `ML`, `M`, `MH`, `H`, `VH` ou os rótulos *Muito baixa*, *Baixa*, *Média-baixa*, *Média*, *Média-alta*, *Alta*, *Muito alta*.
- Notas: `VP`, `P`, `MP`, `F`, `MG`, `G`, `VG` ou os rótulos *Muito ruim*, *Ruim*, *Regular para baixo*, *Regular*, *Regular para cima*, *Bom*, *Muito bom*.
- Maiúsculas e acentos são ignorados. O separador pode ser ponto e vírgula, vírgula ou tabulação.
- Com um só avaliador, a coluna `avaliador` pode ficar vazia.
- Erros apontam a linha e a coluna, por exemplo: `Linha 4, coluna C1: “XX” não é uma nota válida.`

```csv
tipo;nome;avaliador;Preço;Qualidade
sentido;;;custo;beneficio
peso;;Ana;H;VH
peso;;Bruno;MH;VH
nota;Fornecedor A;Ana;G;MG
nota;Fornecedor A;Bruno;MG;G
nota;Fornecedor B;Ana;F;VG
nota;Fornecedor B;Bruno;MP;VG
```

Os arquivos exportados usam ponto e vírgula, vírgula decimal e UTF-8 com BOM, para abrir direto no Excel.

## API

| Método | Rota | Descrição |
| --- | --- | --- |
| GET | `/health` | Verificação de saúde usada pelo Render. |
| GET | `/api/scales` | Escalas linguísticas, números fuzzy e rótulos. |
| GET | `/api/examples/chen` | Caso de Chen (2000) em JSON. |
| GET | `/api/examples/chen.csv` | O mesmo caso em CSV, usado como modelo. |
| POST | `/api/rank` | Calcula o ranking e os valores intermediários. |
| POST | `/api/compare` | Recalcula o ranking para cenários de pesos (`{"problem": …, "scenarios": [{"name": …, "weights": {"C1": "VH"}}]}`). |
| POST | `/api/import/csv` | Lê um CSV enviado como `multipart/form-data` (campo `file`, até 1 MB) e devolve o problema em JSON. |
| POST | `/api/export/problem.csv` | Exporta os dados do problema. |
| POST | `/api/export/result.csv` | Exporta o ranking com posição, CC e distâncias. |
| POST | `/api/export/comparison.csv` | Exporta posição e CC de cada cenário. |

A documentação interativa fica em `/docs`.

## Executar localmente

Na raiz do projeto, com Python 3.10 ou superior:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest backend.test_api
python -m uvicorn backend.main:app --reload
```

Com a API rodando, abra outro terminal na raiz do projeto e execute:

```sh
cd frontend
npm ci
npm run dev
```

Abra [localhost:5173](http://localhost:5173). O Vite encaminha as chamadas da interface para a API na porta 8000. Use `npm run build` para compilar a interface. Com a pasta `frontend/dist` gerada, o próprio FastAPI serve a interface em [localhost:8000](http://localhost:8000).

## Produção no Render

O Dockerfile compila o React e inclui o resultado na imagem do FastAPI. A interface e a API usam o mesmo endereço. O servidor escuta em `0.0.0.0` e usa a porta definida pelo Render em `PORT`.

1. No Render, crie um **Web Service** e conecte o repositório do projeto.
2. Selecione a branch com a configuração de produção, o runtime **Docker** e a instância **Free**. O Dockerfile fica na raiz do repositório.
3. Em **Advanced**, configure o **Health Check Path** como `/health`.
4. Conclua o deploy e abra a URL pública. Teste **Carregar exemplo**, a importação de CSV e a comparação de cenários.

Para testar o contêiner localmente, execute estes comandos na raiz do projeto:

```sh
docker build -t sad-fuzzy-topsis .
docker run --rm -p 127.0.0.1:10000:10000 sad-fuzzy-topsis
```

Abra [localhost:10000](http://localhost:10000).

## Estrutura

```text
backend/
  topsis.py      método de Chen (2000) e comparação de cenários
  csv_io.py      importação e exportação CSV
  example.py     caso das tabelas 3 e 4 de Chen (2000)
  main.py        rotas FastAPI
  test_api.py    testes
frontend/src/
  main.jsx         página principal
  ScenarioForm.jsx formulário do problema
  Results.jsx      gráfico, ranking, exportação e cálculos intermediários
  Comparison.jsx   comparação de cenários de pesos
  api.js           chamadas à API e rótulos
Dockerfile       imagem usada no Render
```
