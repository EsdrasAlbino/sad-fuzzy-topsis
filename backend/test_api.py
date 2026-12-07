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

    def test_rejects_zero_cost_reference(self):
        self.problem["criteria"][0]["kind"] = "cost"
        for evaluator in self.problem["evaluators"]:
            evaluator["ratings"]["A1"]["C1"] = "VP"
        response = self.client.post("/api/rank", json=self.problem)
        self.assertEqual(response.status_code, 422)
        self.assertIn("referência igual a zero", response.json()["detail"])
