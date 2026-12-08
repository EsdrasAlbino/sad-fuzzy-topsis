# CIN0192 — FTOPSIS-Class

Aplicação web para **classificar alternativas em categorias** com o método FTOPSIS-Class, a variante do Fuzzy TOPSIS para classificação nominal. O usuário define as classes e o perfil típico de cada uma. Depois avalia as alternativas com termos como “baixo” ou “muito alto”. O sistema indica a classe de cada alternativa e mostra o quanto ela se parece com cada perfil.

Projeto da Fase 2 da disciplina Sistemas de Apoio à Decisão (CIn/UFPE), método 09 — FTOPSIS-Class.

- Aplicação: https://sad-fuzzy-topsis.onrender.com
- Repositório: https://github.com/EsdrasAlbino/sad-fuzzy-topsis

## Autores

| Nome | GitHub |
| --- | --- |
| Esdras Albino | [@EsdrasAlbino](https://github.com/EsdrasAlbino) |
| Cezar Galvão | |

## Artigo base

- **Ferreira, L., Borenstein, D., Righi, M. B., & de Almeida Filho, A. T. (2018).** A fuzzy hybrid integrated framework for portfolio optimization in private banking. *Expert Systems with Applications*, 92, 350–362. [ScienceDirect](https://www.sciencedirect.com/science/article/abs/pii/S0957417417306619). Propõe o FTOPSIS-Class.
- **Oliveira Filho, D. M., de Almeida Filho, A. T., Ferreira, L., Righi, M. B., & Borenstein, D. (2023).** Fuzzy-based decision support system for private banking. *Pesquisa Operacional*, 43, e264857. [doi:10.1590/0101-7438.2023.043.00264857](https://doi.org/10.1590/0101-7438.2023.043.00264857). Artigo aberto que descreve o método passo a passo (Algoritmo 1) e a escala da Tabela 1. É a referência usada na implementação.
- Chen, C.-T. (2000). Extensions of the TOPSIS for group decision-making under fuzzy environment. *Fuzzy Sets and Systems*, 114(1), 1–9. [doi:10.1016/S0165-0114(97)00377-1](https://doi.org/10.1016/S0165-0114(97)00377-1). Fonte da distância do vértice e da agregação em grupo.

## Como o método funciona

O FTOPSIS-Class adapta o Fuzzy TOPSIS de Chen (2000). Em vez de ordenar as alternativas, ele as atribui a classes predefinidas. A implementação está em [`backend/ftopsis_class.py`](backend/ftopsis_class.py) e segue os passos 2 a 5 do Algoritmo 1 de Oliveira Filho et al. (2023):

1. **Escala linguística (Tabela 1).** Notas e pesos viram números fuzzy trapezoidais.

   | Nota | Número fuzzy | Peso | Número fuzzy |
   | --- | --- | --- | --- |
   | Muito baixo (VL) | (0; 0; 0,1; 0,2) | Sem importância (U) | (0; 0; 0,1; 0,2) |
   | Baixo (L) | (0,1; 0,2; 0,3; 0,4) | Moderadamente importante (MI) | (0,1; 0,2; 0,3; 0,4) |
   | Médio (M) | (0,3; 0,4; 0,5; 0,6) | Importante (I) | (0,3; 0,4; 0,5; 0,6) |
   | Alto (H) | (0,5; 0,6; 0,7; 0,8) | Muito importante (VI) | (0,5; 0,6; 0,7; 0,8) |
   | Muito alto (VH) | (0,7; 0,8; 0,9; 1,0) | Extremamente importante (EI) | (0,7; 0,8; 0,9; 1,0) |

2. **Normalização.** Em critérios de benefício, cada vértice é dividido por `d*_j = max_i d_ij`. Em critérios de custo, `a⁻_j = min_i a_ij` é dividido por cada vértice, em ordem invertida.
3. **Ponderação.** `v_ij = r_ij ⊗ w_j`, com produto vértice a vértice.
4. **Soluções ideais por classe.** Para cada classe `p`, a solução ideal positiva é o perfil de referência de `p`. A negativa é o perfil da classe mais distante de `p`.
5. **Distâncias e coeficiente.** `d*_ip = Σ_j δ(v_ij, v*_pj)` e `d⁻_ip = Σ_j δ(v_ij, v⁻_pj)`, com a distância do vértice `δ(a, b) = √(¼ Σ_k (a_k − b_k)²)`. O coeficiente é `CC_ip = d⁻_ip / (d*_ip + d⁻_ip)`. A alternativa vai para a classe de maior `CC_ip`. Se houver empate, o sistema escolhe a primeira classe da lista e avisa.

Decisões de implementação onde o artigo não detalha:

- **Perfis no mesmo espaço das alternativas.** Os perfis passam pela mesma normalização e ponderação da matriz de decisão, com as referências `d*_j` e `a⁻_j` calculadas sobre as alternativas.
- **Vários avaliadores.** O artigo usa um analista. Aqui notas e pesos de vários avaliadores são agregados pela média dos vértices, como em Chen (2000). Com um só avaliador, o cálculo é o do artigo.
- **Critérios de custo.** A normalização de custo divide pelo limite inferior, que vale zero em “Muito baixo”. Nesses casos a API recusa o cálculo e explica o motivo. Na classificação, o perfil de cada classe já informa o nível esperado, então o caso do artigo usa só critérios de benefício.
- O **passo 6** (regulação em private banking: o cliente redefine o próprio coeficiente) é específico do domínio bancário e não foi implementado.

## Reprodução do caso dos fundos de investimento

O botão **Carregar exemplo** classifica dez fundos (F1 a F10) em quatro perfis de investidor: Conservador, Moderado, Arrojado e Agressivo. São sete critérios, todos com peso “Importante”. A estrutura é a do caso de private banking dos artigos: escala da Tabela 1, quatro perfis de risco e sete critérios (C1 a C4 e C51 a C53 na Tabela 5 de Oliveira Filho et al.). O artigo apresenta as avaliações dos fundos apenas em figura. Por isso, as notas e os perfis vêm do conjunto de dados de FTOPSIS-Class do [repositório da disciplina](https://github.com/adielfilho/SAD/tree/main/2024.2/FTOPSIS-Class).

| Fundo | Classe | CC | Fundo | Classe | CC |
| --- | --- | --- | --- | --- | --- |
| F1 | Conservador | 0,7925 | F6 | Moderado | 0,6297 |
| F2 | Conservador | 0,7503 | F7 | Arrojado | 0,7301 |
| F3 | Moderado | 0,7884 | F8 | Arrojado | 0,6674 |
| F4 | Moderado | 0,7355 | F9 | Agressivo | 0,8643 |
| F5 | Moderado | 0,6297 | F10 | Agressivo | 0,6557 |

O resultado confirma o que o artigo relata: o fundo F1 fica no perfil conservador e o F8 no arrojado. Os testes conferem todas as classes e coeficientes, a escolha da solução ideal negativa e a normalização de custo.

## Como usar

1. **Informe o problema.** Use uma destas opções:
   - carregue o exemplo;
   - importe um CSV;
   - preencha o formulário com alternativas, critérios, classes, perfis de referência e avaliações.
2. Selecione **Classificar alternativas**. O resultado traz:
   - quantas alternativas caíram em cada classe;
   - um gráfico com o CC de cada alternativa em cada classe;
   - a tabela de coeficientes;
   - os cálculos intermediários.
3. **Exporte** o resultado ou os dados do problema em CSV. Use **Imprimir ou salvar PDF** para gerar um relatório.
4. Em **Comparar cenários de pesos**, mude a importância de um ou mais critérios. Você pode criar até dez cenários. A tabela destaca as alternativas que mudam de classe em relação aos pesos atuais e pode ser exportada em CSV.

### Formato do CSV

Separador `;` ou `,`, em UTF-8. A primeira linha traz `tipo;nome;avaliador` e os nomes dos critérios. Cada linha seguinte começa com um tipo:

| tipo | nome | avaliador | valores por critério |
| --- | --- | --- | --- |
| `sentido` (opcional) | — | — | `beneficio` ou `custo` |
| `perfil` | nome da classe | — | nota típica da classe |
| `peso` | — | nome do avaliador | importância do critério |
| `nota` | nome da alternativa | nome do avaliador | nota da alternativa |

As notas aceitam `VL`, `L`, `M`, `H`, `VH` ou os rótulos em português (Muito baixo, Baixo, Médio, Alto, Muito alto). Os pesos aceitam `U`, `MI`, `I`, `VI`, `EI` ou os rótulos (Sem importância, Moderadamente importante, Importante, Muito importante, Extremamente importante). A ordem das linhas `perfil` define a ordem das classes. Se o arquivo tiver um erro, a mensagem informa a linha e a coluna.

```csv
tipo;nome;avaliador;Preço;Qualidade
perfil;Preferível;;VH;VH
perfil;Inaceitável;;L;VL
peso;;Ana;I;EI
nota;Fornecedor A;Ana;H;VH
nota;Fornecedor B;Ana;L;M
```

O modelo completo do exemplo pode ser baixado em `/api/examples/funds.csv`.

## API

| Método | Rota | Descrição |
| --- | --- | --- |
| GET | `/api/scales` | Termos linguísticos e números fuzzy |
| GET | `/api/examples/funds` | Exemplo dos fundos em JSON |
| GET | `/api/examples/funds.csv` | Exemplo dos fundos em CSV (modelo) |
| POST | `/api/classify` | Classifica um problema e devolve os cálculos intermediários |
| POST | `/api/compare` | Compara a classificação com cenários de pesos |
| POST | `/api/import/csv` | Converte um arquivo CSV (multipart, campo `file`) em problema |
| POST | `/api/export/result.csv` | Resultado em CSV (`;` e vírgula decimal) |
| POST | `/api/export/problem.csv` | Dados do problema em CSV |
| POST | `/api/export/comparison.csv` | Comparação de cenários em CSV |

A documentação interativa fica em `/docs`.

## Executar localmente

Com Python 3.10 ou superior, na raiz do repositório:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest backend.test_api
python -m uvicorn backend.main:app --reload
```

Em outro terminal:

```sh
cd frontend
npm ci
npm run dev
```

Abra [localhost:5173](http://localhost:5173). O Vite encaminha `/api` para a porta 8000. Use `npm run build` para compilar a interface. Depois do build, o FastAPI serve a interface compilada em [localhost:8000](http://localhost:8000).

## Produção no Render

O Dockerfile compila o React e inclui o resultado na imagem do FastAPI. Interface e API usam o mesmo endereço. O servidor escuta em `0.0.0.0` e usa a porta definida pelo Render em `PORT`.

1. No Render, crie um **Web Service** e conecte o repositório.
2. Escolha a branch de produção, o runtime **Docker** e a instância **Free**.
3. Em **Advanced**, configure o **Health Check Path** como `/health`.
4. Conclua o deploy e teste **Carregar exemplo**, a importação de CSV e a comparação de cenários.

Para testar o contêiner localmente:

```sh
docker build -t sad-ftopsis-class .
docker run --rm -p 127.0.0.1:10000:10000 sad-ftopsis-class
```

## Estrutura

```
backend/
  ftopsis_class.py   método FTOPSIS-Class e comparação de cenários
  csv_io.py          importação e exportação CSV
  example.py         exemplo dos fundos
  main.py            rotas FastAPI
  test_api.py        testes
frontend/src/
  main.jsx           página principal
  ScenarioForm.jsx   formulário do problema
  Results.jsx        resultado, gráfico e exportação
  Comparison.jsx     comparação de cenários de pesos
  api.js             chamadas à API e escalas
```
