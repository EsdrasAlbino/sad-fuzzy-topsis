# Relatório de Revisão — CIN0192 Fuzzy TOPSIS

## 1. Identificação

**Projeto:** CIN0192 — Fuzzy TOPSIS  
**Repositório original:** https://github.com/EsdrasAlbino/sad-fuzzy-topsis  
**Repositório do colaborador:** https://github.com/igordario-hub/sad-fuzzy-topsis  
**Responsável pela revisão:** Igor Dário Barbosa da Silva

## 2. Objetivo

Realizar uma revisão funcional da aplicação Fuzzy TOPSIS, verificando o funcionamento do backend, frontend, API, cálculos e funcionalidades disponíveis na interface.

## 3. Ambiente utilizado

- Sistema operacional: Windows.
- Linguagem do backend: Python.
- Framework do backend: FastAPI.
- Tecnologia do frontend: JavaScript e Vite.
- Ferramentas: Visual Studio Code, PowerShell e navegador.

## 4. Testes realizados

### 4.1. Backend

- Instalação das dependências.
- Execução dos testes automatizados.
- Verificação do endpoint de saúde.
- Consulta ao exemplo de Chen.
- Envio de dados para o endpoint de cálculo do ranking.

**Resultado:** 15 testes automatizados executados com sucesso.

### 4.2. Frontend

- Instalação das dependências com `npm ci`.
- Compilação de produção com `npm run build`.
- Inicialização do servidor de desenvolvimento.
- Abertura da aplicação no navegador.
- Carregamento do exemplo de Chen.
- Cálculo do ranking pela interface.

**Resultado:** frontend compilado e executado corretamente.

### 4.3. Cálculo do exemplo de Chen

O ranking obtido foi:

| Posição | Alternativa | Coeficiente |
|---|---|---:|
| 1º | A2 | 0,765332 |
| 2º | A3 | 0,701821 |
| 3º | A1 | 0,638032 |

O resultado da interface coincidiu com o resultado obtido pela API.

### 4.4. Funcionalidades da interface

O teste manual documentado neste relatório é o carregamento do exemplo de Chen e o cálculo do seu ranking na interface. A ordem e os coeficientes coincidiram com a resposta da API, conforme a seção 4.3.

As verificações abaixo estão pendentes de registro manual neste relatório:

- Download do modelo CSV.
- Importação de arquivo CSV.
- Exportação dos resultados.
- Comparação de cenários.
- Edição dos dados após comparação.
- Impressão ou geração de PDF.
- Tratamento de critérios de custo e benefício.
- Validação de dados incorretos.
- Visualização em telas menores.

## 5. Conclusão

Com base nos testes realizados e nos resultados considerados neste relatório, a aplicação apresentou funcionamento satisfatório nos principais recursos avaliados.

O backend executou os testes automatizados com sucesso, o frontend foi compilado corretamente e o exemplo de Chen apresentou resultados compatíveis entre a API e a interface.

A revisão contribuiu para verificar o funcionamento da aplicação e documentar os resultados obtidos.

## 6. Considerações finais

Este relatório registra os procedimentos e resultados da revisão funcional do projeto CIN0192 — Fuzzy TOPSIS.