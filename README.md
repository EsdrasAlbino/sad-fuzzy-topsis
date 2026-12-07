# CIN0192 — Fuzzy TOPSIS

Protótipo do projeto de Sistemas de Apoio à Decisão. A interface React carrega o caso de Chen e apresenta o ranking calculado pelo backend FastAPI.

## Executar

Na pasta Projeto-SAD, com Python 3.10 ou superior:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest backend.test_api
python -m uvicorn backend.main:app --reload
```

Em [localhost:8000/docs](http://localhost:8000/docs), execute `GET /api/examples/chen` e use o JSON retornado no `POST /api/rank`. O endpoint `GET /api/scales` fornece os códigos linguísticos e seus números fuzzy triangulares.

Com a API rodando, abra outro terminal na pasta Projeto-SAD e execute:

```sh
cd frontend
npm ci
npm run dev
```

Abra [localhost:5173](http://localhost:5173) e selecione **Carregar exemplo**. O Vite encaminha as chamadas da interface para a API na porta 8000. Use `npm run build` para compilar a interface.

## Reprodução do artigo

A API usa as escalas das tabelas 1 e 2, as entradas das tabelas 3 e 4 e as equações de [Chen (2000)](https://doi.org/10.1016/S0165-0114(97)00377-1), sem arredondamento intermediário.

| Posição | Alternativa | Coeficiente calculado | Coeficiente publicado |
| --- | --- | --- | --- |
| 1 | A2 | 0,765332 | 0,77 |
| 2 | A3 | 0,701821 | 0,71 |
| 3 | A1 | 0,638032 | 0,62 |

A ordem coincide. Uma diferença já aparece na matriz agregada da tabela 5. Para A1 no critério C2, as notas G, MG e F têm limites superiores 10, 9 e 7. Pela média da equação 14, o limite superior agregado é 26/3 ≈ 8,67, enquanto a tabela mostra 9. A API preserva o valor calculado. O teste verifica essa célula e os coeficientes resultantes das equações. A origem das demais diferenças ainda precisa ser conferida.

Em **Seu cenário**, cadastre alternativas, critérios e avaliadores. Indique se cada critério é de benefício ou de custo, preencha todos os pesos e notas e selecione **Calcular ranking**. A importação e exportação CSV, a comparação de cenários e o deploy fazem parte da entrega final.
