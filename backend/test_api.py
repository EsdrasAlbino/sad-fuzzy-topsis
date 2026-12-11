import unittest

from fastapi.testclient import TestClient

from .main import app


class RankingTest(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.problem = self.client.get("/api/examples/chen").json()

    def test_chen_ranking_and_intermediate_values(self):
        response = self.client.post("/api/rank", json=self.problem)
        self.assertEqual(response.status_code, 200)
        result = response.json()
        ranking = result["ranking"]
        self.assertEqual([row["alternative"] for row in ranking], ["A2", "A3", "A1"])
        self.assertEqual([row["position"] for row in ranking], [1, 2, 3])
        for row, expected in zip(ranking, (0.765332, 0.701821, 0.638032)):
            self.assertAlmostEqual(row["coefficient"], expected, places=6)
        self.assertAlmostEqual(result["aggregated"]["A1"]["C2"][2], 26 / 3)
        self.assertAlmostEqual(result["normalized"]["A1"]["C2"][2], 13 / 15)
        self.assertAlmostEqual(result["weighted"]["A1"]["C2"][2], 13 / 15)

    def test_rejects_missing_rating(self):
        del self.problem["evaluators"][0]["ratings"]["A1"]["C1"]
        self.assertEqual(self.client.post("/api/rank", json=self.problem).status_code, 422)

    def test_cost_with_zero_lower_bound_ranks_cheaper_alternative_first(self):
        problem = {
            "criteria": [{"name": "Custo produção", "kind": "cost"}],
            "alternatives": ["A", "B", "C"],
            "evaluators": [{
                "name": "Compras",
                "weights": {"Custo produção": "VH"},
                "ratings": {
                    "A": {"Custo produção": "VP"},
                    "B": {"Custo produção": "P"},
                    "C": {"Custo produção": "G"},
                },
            }],
        }
        response = self.client.post("/api/rank", json=problem)
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        self.assertEqual([row["alternative"] for row in result["ranking"]], ["A", "B", "C"])
        self.assertEqual(result["normalized"]["A"]["Custo produção"], [0.9, 1, 1])
        self.assertEqual(result["normalized"]["B"]["Custo produção"], [0.7, 0.9, 1])
        self.assertEqual(result["normalized"]["C"]["Custo produção"], [0, 1 - 9 / 10, 1 - 7 / 10])

        comparison = self.client.post("/api/compare", json={
            "problem": problem,
            "scenarios": [{"name": "Menor peso", "weights": {"Custo produção": "M"}}],
        })
        self.assertEqual(comparison.status_code, 200, comparison.text)
        exported = self.client.post("/api/export/result.csv", json=problem)
        self.assertEqual(exported.status_code, 200, exported.text)

    def test_cost_with_positive_lower_bounds_keeps_reciprocal_normalization(self):
        problem = {
            "criteria": [{"name": "Custo", "kind": "cost"}],
            "alternatives": ["A", "B"],
            "evaluators": [{
                "name": "Compras",
                "weights": {"Custo": "VH"},
                "ratings": {"A": {"Custo": "MP"}, "B": {"Custo": "F"}},
            }],
        }
        response = self.client.post("/api/rank", json=problem)
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json()["normalized"]["A"]["Custo"], [1 / 5, 1 / 3, 1])


class ComparisonTest(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.problem = self.client.get("/api/examples/chen").json()

    def test_scenario_overrides_only_chosen_weights(self):
        body = {"problem": self.problem, "scenarios": [{"name": "Só C1", "weights": {"C1": "VH"}}]}
        response = self.client.post("/api/compare", json=body)
        self.assertEqual(response.status_code, 200, response.text)
        result = response.json()
        self.assertEqual([row["alternative"] for row in result["base"]["ranking"]], ["A2", "A3", "A1"])
        scenario = result["scenarios"][0]
        self.assertEqual(scenario["weights"]["C1"], [0.9, 1, 1])
        self.assertEqual(scenario["weights"]["C2"], result["base"]["weights"]["C2"])

    def test_reports_position_changes(self):
        problem = {
            "criteria": [{"name": "Preço"}, {"name": "Qualidade"}],
            "alternatives": ["A", "B"],
            "evaluators": [{
                "name": "Ana",
                "weights": {"Preço": "VH", "Qualidade": "VL"},
                "ratings": {"A": {"Preço": "VG", "Qualidade": "P"}, "B": {"Preço": "P", "Qualidade": "VG"}},
            }],
        }
        body = {"problem": problem, "scenarios": [{"name": "Qualidade", "weights": {"Preço": "VL", "Qualidade": "VH"}}]}
        result = self.client.post("/api/compare", json=body).json()
        self.assertEqual([row["alternative"] for row in result["base"]["ranking"]], ["A", "B"])
        self.assertEqual(result["scenarios"][0]["changes"], [
            {"alternative": "B", "from": 2, "to": 1},
            {"alternative": "A", "from": 1, "to": 2},
        ])

    def test_rejects_unknown_criterion_and_reserved_name(self):
        for scenario in ({"name": "X", "weights": {"C9": "H"}}, {"name": "Base", "weights": {"C1": "H"}}):
            with self.subTest(scenario=scenario):
                body = {"problem": self.problem, "scenarios": [scenario]}
                self.assertEqual(self.client.post("/api/compare", json=body).status_code, 422)


class CSVTest(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.problem = self.client.get("/api/examples/chen").json()

    def upload(self, content: str):
        return self.client.post("/api/import/csv", files={"file": ("p.csv", content.encode(), "text/csv")})

    def test_template_round_trip(self):
        template = self.client.get("/api/examples/chen.csv")
        self.assertEqual(template.status_code, 200)
        self.assertTrue(template.text.startswith("﻿tipo;nome;avaliador;C1;C2;C3;C4;C5"))
        imported = self.client.post("/api/import/csv", files={"file": ("chen.csv", template.content, "text/csv")})
        self.assertEqual(imported.status_code, 200, imported.text)
        self.assertEqual(imported.json(), self.problem)

    def test_exports_names_as_text_and_preserves_original_names_on_import(self):
        content = (
            "tipo;nome;avaliador;@Qualidade\n"
            "peso;;+Ana;H\n"
            "nota;=Fornecedor A;+Ana;VG\n"
            "nota;'Fornecedor B;+Ana;G"
        )
        imported = self.upload(content)
        self.assertEqual(imported.status_code, 200, imported.text)
        problem = imported.json()
        self.assertEqual(problem["alternatives"], ["=Fornecedor A", "'Fornecedor B"])

        exported = self.client.post("/api/export/problem.csv", json=problem)
        self.assertEqual(exported.status_code, 200, exported.text)
        for value in ("'@Qualidade", "'+Ana", "'=Fornecedor A", "''Fornecedor B"):
            self.assertIn(value, exported.text)
        reimported = self.upload(exported.text)
        self.assertEqual(reimported.status_code, 200, reimported.text)
        self.assertEqual(reimported.json(), problem)

        ranking = self.client.post("/api/export/result.csv", json=problem)
        self.assertEqual(ranking.status_code, 200)
        self.assertIn(";'=Fornecedor A;", ranking.text)
        comparison = self.client.post("/api/export/comparison.csv", json={
            "problem": problem,
            "scenarios": [{"name": "Teste", "weights": {"@Qualidade": "VH"}}],
        })
        self.assertEqual(comparison.status_code, 200)
        self.assertIn("\r\n'=Fornecedor A;", comparison.text)

    def test_accepts_labels_comma_and_default_evaluator(self):
        content = "\n".join([
            "Tipo,Nome,Avaliador,Preço,Qualidade",
            "sentido,,,custo,benefício",
            "peso,,,alta,MUITO ALTA",
            "nota,Fornecedor A,,Bom,regular",
            "nota,Fornecedor B,,ruim,Muito bom",
        ])
        response = self.upload(content)
        self.assertEqual(response.status_code, 200, response.text)
        problem = response.json()
        self.assertEqual(problem["criteria"], [{"name": "Preço", "kind": "cost"}, {"name": "Qualidade", "kind": "benefit"}])
        self.assertEqual(problem["evaluators"][0]["name"], "Avaliador 1")
        self.assertEqual(problem["evaluators"][0]["ratings"]["Fornecedor A"], {"Preço": "G", "Qualidade": "F"})

    def test_accepts_delimiters_inside_quoted_header_cells(self):
        for delimiter, criterion in ((",", "Preço;;;;"), (";", "Preço,,,,")):
            with self.subTest(delimiter=delimiter):
                content = "\n".join(delimiter.join(row) for row in [
                    ["tipo", "nome", "avaliador", f'"{criterion}"'],
                    ["peso", "", "Ana", "H"],
                    ["nota", "A", "Ana", "G"],
                    ["nota", "B", "Ana", "F"],
                ])
                response = self.upload(content)
                self.assertEqual(response.status_code, 200, response.text)
                self.assertEqual(response.json()["criteria"][0]["name"], criterion)

    def test_invalid_csv_returns_422_instead_of_server_error(self):
        for field in ("x" * 140_000, '"sem fechamento'):
            with self.subTest(field_length=len(field)):
                response = self.upload(f"tipo;nome;avaliador;C1\nnota;{field};;G")
                self.assertEqual(response.status_code, 422, response.text)
                self.assertIn("Linha 2: CSV inválido", response.json()["detail"])

    def test_reports_line_of_invalid_term(self):
        response = self.upload("tipo;nome;avaliador;C1\npeso;;;H\nnota;A;;G\nnota;B;;XX")
        self.assertEqual(response.status_code, 422)
        self.assertIn("Linha 4, coluna C1", response.json()["detail"])

    def test_reports_missing_rating_and_weight(self):
        cases = {
            "tipo;nome;avaliador;C1\npeso;;Ana;H\npeso;;Bia;H\nnota;A;Ana;G\nnota;B;Ana;F\nnota;A;Bia;G": "Bia não avaliou: B",
            "tipo;nome;avaliador;C1\nnota;A;;G\nnota;B;;F": "linha de peso",
        }
        for content, message in cases.items():
            with self.subTest(message=message):
                response = self.upload(content)
                self.assertEqual(response.status_code, 422)
                self.assertIn(message, response.json()["detail"])

    def test_exports_ranking_and_comparison(self):
        ranking = self.client.post("/api/export/result.csv", json=self.problem)
        self.assertEqual(ranking.status_code, 200)
        lines = ranking.text.lstrip("﻿").splitlines()
        self.assertEqual(lines[0], "posicao;alternativa;coeficiente_proximidade;distancia_ideal_positiva;distancia_ideal_negativa")
        self.assertTrue(lines[1].startswith("1;A2;0,765332;"))
        body = {"problem": self.problem, "scenarios": [{"name": "S1", "weights": {"C1": "VL"}}]}
        comparison = self.client.post("/api/export/comparison.csv", json=body)
        self.assertEqual(comparison.text.lstrip("﻿").splitlines()[0], "alternativa;posicao Base;CC Base;posicao S1;CC S1")
