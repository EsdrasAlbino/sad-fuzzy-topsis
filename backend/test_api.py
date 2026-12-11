import unittest
from math import sqrt

from fastapi.testclient import TestClient

from .csv_io import CSVError, parse_problem, problem_to_csv
from .example import funds_example
from .ftopsis_class import distance
from .main import app

# Maior CC de cada fundo, obtido com um script independente do Algoritmo 1
# (pesos "Importante", referência de benefício igual a 1 em todos os critérios).
EXPECTED = {
    "F1": ("Conservador", 0.792500),
    "F2": ("Conservador", 0.750300),
    "F3": ("Moderado", 0.788400),
    "F4": ("Moderado", 0.735500),
    "F5": ("Moderado", 0.629700),
    "F6": ("Moderado", 0.629700),
    "F7": ("Arrojado", 0.730100),
    "F8": ("Arrojado", 0.667400),
    "F9": ("Agressivo", 0.864300),
    "F10": ("Agressivo", 0.655700),
}


class ClassificationTest(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.problem = self.client.get("/api/examples/funds").json()

    def classify(self, problem=None):
        response = self.client.post("/api/classify", json=problem or self.problem)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def test_vertex_distance(self):
        self.assertAlmostEqual(distance((0, 0, .1, .2), (.7, .8, .9, 1)), sqrt((.49 + .64 + .64 + .64) / 4))

    def test_funds_example_classes(self):
        result = self.classify()
        got = {row["alternative"]: (row["class"], row["coefficient"]) for row in result["classification"]}
        self.assertEqual(list(got), list(EXPECTED))
        for fund, (class_name, coefficient) in EXPECTED.items():
            self.assertEqual(got[fund][0], class_name, fund)
            self.assertAlmostEqual(got[fund][1], coefficient, places=4, msg=fund)
        # O artigo destaca F1 como conservador e F8 como arrojado.
        self.assertEqual(got["F1"][0], "Conservador")
        self.assertEqual(got["F8"][0], "Arrojado")

    def test_negative_ideal_is_farthest_profile(self):
        ideals = self.classify()["ideals"]
        self.assertEqual({name: ideal["negative_class"] for name, ideal in ideals.items()}, {
            "Conservador": "Agressivo", "Moderado": "Agressivo",
            "Arrojado": "Conservador", "Agressivo": "Conservador",
        })

    def test_closeness_is_between_zero_and_one(self):
        for row in self.classify()["classification"]:
            for score in row["scores"].values():
                self.assertGreaterEqual(score["coefficient"], 0)
                self.assertLessEqual(score["coefficient"], 1)

    def test_group_aggregation_with_identical_evaluators_keeps_result(self):
        single = self.classify()
        clone = dict(self.problem["evaluators"][0], name="Analista 2")
        self.problem["evaluators"].append(clone)
        double = self.classify()
        self.assertEqual(single["classification"], double["classification"])

    def test_cost_criterion_normalization(self):
        self.problem["criteria"][1]["kind"] = "cost"
        response = self.client.post("/api/classify", json=self.problem)
        self.assertEqual(response.status_code, 422)
        self.assertIn("custo", response.json()["detail"])
        for profile in self.problem["profiles"].values():
            profile["C2"] = "M"
        for ratings in self.problem["evaluators"][0]["ratings"].values():
            ratings["C2"] = "H"
        result = self.classify()
        self.assertAlmostEqual(result["references"]["C2"], .5)
        self.assertAlmostEqual(result["normalized"]["F1"]["C2"][0], .5 / .8)

    def test_rejects_missing_profile(self):
        del self.problem["profiles"]["Moderado"]
        self.assertEqual(self.client.post("/api/classify", json=self.problem).status_code, 422)

    def test_rejects_missing_rating(self):
        del self.problem["evaluators"][0]["ratings"]["F1"]["C1"]
        self.assertEqual(self.client.post("/api/classify", json=self.problem).status_code, 422)


class ScenarioTest(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.problem = self.client.get("/api/examples/funds").json()

    def test_same_weights_change_nothing(self):
        response = self.client.post("/api/compare", json={
            "problem": self.problem,
            "scenarios": [{"name": "Igual", "weights": {"C1": "I"}}],
        })
        self.assertEqual(response.status_code, 200, response.text)
        body = response.json()
        self.assertEqual(body["scenarios"][0]["changes"], [])
        self.assertEqual(body["scenarios"][0]["classification"], body["base"]["classification"])

    def test_weight_change_reports_class_changes(self):
        response = self.client.post("/api/compare", json={
            "problem": self.problem,
            "scenarios": [
                {"name": "Foco em C7", "weights": {"C7": "EI", "C1": "U"}},
                {"name": "Foco em C3", "weights": {"C3": "EI"}},
            ],
        })
        self.assertEqual(response.status_code, 200, response.text)
        scenarios = response.json()["scenarios"]
        self.assertEqual([s["name"] for s in scenarios], ["Foco em C7", "Foco em C3"])
        for scenario in scenarios:
            classes = {row["alternative"]: row["class"] for row in scenario["classification"]}
            for change in scenario["changes"]:
                self.assertNotEqual(change["from"], change["to"])
                self.assertEqual(classes[change["alternative"]], change["to"])
        self.assertTrue(any(s["changes"] for s in scenarios))

    def test_rejects_unknown_criterion(self):
        response = self.client.post("/api/compare", json={
            "problem": self.problem, "scenarios": [{"name": "X", "weights": {"C9": "I"}}],
        })
        self.assertEqual(response.status_code, 422)


class CSVTest(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_example_round_trip(self):
        exported = self.client.get("/api/examples/funds.csv")
        self.assertEqual(exported.status_code, 200)
        self.assertIn("text/csv", exported.headers["content-type"])
        response = self.client.post("/api/import/csv", files={"file": ("p.csv", exported.content, "text/csv")})
        self.assertEqual(response.status_code, 200, response.text)
        self.assertEqual(response.json(), funds_example().model_dump())

    def test_accepts_comma_labels_and_multiple_evaluators(self):
        content = "\n".join([
            "tipo,nome,avaliador,Preço,Qualidade",
            "sentido,,,custo,benefício",
            "perfil,Bom,,Baixo,Muito alto",
            "perfil,Ruim,,Alto,Baixo",
            "peso,,Ana,Importante,muito importante",
            "peso,,Bia,EI,I",
            "nota,Fornecedor A,Ana,L,VH",
            "nota,Fornecedor B,Ana,H,L",
            "nota,Fornecedor A,Bia,M,H",
            "nota,Fornecedor B,Bia,VH,M",
        ])
        problem = parse_problem(content)
        self.assertEqual(problem.classes, ["Bom", "Ruim"])
        self.assertEqual([c.kind for c in problem.criteria], ["cost", "benefit"])
        self.assertEqual(problem.evaluators[0].weights, {"Preço": "I", "Qualidade": "VI"})
        result = self.client.post("/api/classify", json=problem.model_dump()).json()
        classes = {row["alternative"]: row["class"] for row in result["classification"]}
        self.assertEqual(classes, {"Fornecedor A": "Bom", "Fornecedor B": "Ruim"})
        self.assertEqual(parse_problem(problem_to_csv(problem)), problem)

    def test_accepts_delimiters_inside_quoted_header_cells(self):
        cases = [
            (',', 'Preço;;;;'),
            (';', 'Preço,,,,'),
        ]
        for delimiter, criterion in cases:
            with self.subTest(delimiter=delimiter):
                content = "\n".join(delimiter.join(row) for row in [
                    ["tipo", "nome", "avaliador", f'"{criterion}"'],
                    ["perfil", "A", "", "H"],
                    ["perfil", "B", "", "L"],
                    ["peso", "", "Ana", "I"],
                    ["nota", "Item", "Ana", "H"],
                ])
                response = self.client.post("/api/import/csv", files={"file": ("p.csv", content.encode(), "text/csv")})
                self.assertEqual(response.status_code, 200, response.text)
                self.assertEqual(response.json()["criteria"][0]["name"], criterion)

    def test_invalid_csv_returns_422_instead_of_server_error(self):
        for field in ("x" * 140_000, '"sem fechamento'):
            with self.subTest(field_length=len(field)):
                content = f"tipo;nome;avaliador;C1\nperfil;{field};;H"
                response = self.client.post("/api/import/csv", files={"file": ("p.csv", content.encode(), "text/csv")})
                self.assertEqual(response.status_code, 422, response.text)
                self.assertIn("Linha 2: CSV inválido", response.json()["detail"])

    def test_reports_line_of_invalid_term(self):
        content = "tipo;nome;avaliador;C1\nperfil;A;;VL\nperfil;B;;XX\npeso;;;I\nnota;F;;L"
        with self.assertRaisesRegex(CSVError, "Linha 3, coluna C1"):
            parse_problem(content)
        response = self.client.post("/api/import/csv", files={"file": ("p.csv", content.encode(), "text/csv")})
        self.assertEqual(response.status_code, 422)
        self.assertIn("Linha 3", response.json()["detail"])

    def test_requires_every_alternative_per_evaluator(self):
        content = "tipo;nome;avaliador;C1\nperfil;A;;VL\nperfil;B;;H\npeso;;X;I\npeso;;Y;I\nnota;F;X;L\nnota;G;Y;L"
        with self.assertRaisesRegex(CSVError, "não avaliou"):
            parse_problem(content)

    def test_export_result_csv(self):
        problem = self.client.get("/api/examples/funds").json()
        response = self.client.post("/api/export/result.csv", json=problem)
        self.assertEqual(response.status_code, 200)
        lines = response.content.decode("utf-8-sig").splitlines()
        self.assertTrue(lines[0].startswith("alternativa;classe_atribuida;cc_classe_atribuida"))
        self.assertTrue(lines[1].startswith("F1;Conservador;0,792478;;"))
        self.assertEqual(len(lines), 11)

    def test_export_comparison_csv(self):
        problem = self.client.get("/api/examples/funds").json()
        response = self.client.post("/api/export/comparison.csv", json={
            "problem": problem, "scenarios": [{"name": "S1", "weights": {"C1": "EI"}}],
        })
        self.assertEqual(response.status_code, 200)
        header = response.content.decode("utf-8-sig").splitlines()[0]
        self.assertEqual(header, "alternativa;classe Base;CC Base;classe S1;CC S1")


if __name__ == "__main__":
    unittest.main()
