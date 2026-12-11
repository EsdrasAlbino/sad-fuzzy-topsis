from math import sqrt
from statistics import mean
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Weight = Literal["VL", "L", "ML", "M", "MH", "H", "VH"]
Rating = Literal["VP", "P", "MP", "F", "MG", "G", "VG"]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Triangle = tuple[float, float, float]

WEIGHTS = {
    "VL": (0, 0, .1), "L": (0, .1, .3), "ML": (.1, .3, .5),
    "M": (.3, .5, .7), "MH": (.5, .7, .9), "H": (.7, .9, 1),
    "VH": (.9, 1, 1),
}
RATINGS = {
    "VP": (0, 0, 1), "P": (0, 1, 3), "MP": (1, 3, 5),
    "F": (3, 5, 7), "MG": (5, 7, 9), "G": (7, 9, 10),
    "VG": (9, 10, 10),
}
WEIGHT_LABELS = {
    "VL": "Muito baixa", "L": "Baixa", "ML": "Média-baixa", "M": "Média",
    "MH": "Média-alta", "H": "Alta", "VH": "Muito alta",
}
RATING_LABELS = {
    "VP": "Muito ruim", "P": "Ruim", "MP": "Regular para baixo", "F": "Regular",
    "MG": "Regular para cima", "G": "Bom", "VG": "Muito bom",
}


class Criterion(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Name
    kind: Literal["benefit", "cost"] = "benefit"


class Evaluation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Name
    weights: dict[str, Weight]
    ratings: dict[str, dict[str, Rating]]


class Problem(BaseModel):
    model_config = ConfigDict(extra="forbid")
    criteria: list[Criterion] = Field(min_length=1)
    alternatives: list[Name] = Field(min_length=2)
    evaluators: list[Evaluation] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_matrix(self):
        criteria = {criterion.name for criterion in self.criteria}
        alternatives = set(self.alternatives)
        evaluators = {evaluation.name for evaluation in self.evaluators}
        if (len(criteria), len(alternatives), len(evaluators)) != (
            len(self.criteria), len(self.alternatives), len(self.evaluators)
        ):
            raise ValueError("Use nomes únicos em cada lista.")
        for evaluation in self.evaluators:
            if evaluation.weights.keys() != criteria:
                raise ValueError(f"Confira os critérios nos pesos de {evaluation.name}.")
            if evaluation.ratings.keys() != alternatives:
                raise ValueError(f"Confira as alternativas avaliadas por {evaluation.name}.")
            for alternative, ratings in evaluation.ratings.items():
                if ratings.keys() != criteria:
                    raise ValueError(f"Confira os critérios de {alternative} para {evaluation.name}.")
        return self


def aggregate(values: list[Triangle]) -> Triangle:
    lower, middle, upper = zip(*values)
    return mean(lower), mean(middle), mean(upper)


def normalize(value: Triangle, reference: float, method: str) -> Triangle:
    lower, middle, upper = value
    if method == "cost":
        return reference / upper, reference / middle, reference / lower
    if method == "cost_linear":
        return 1 - upper / reference, 1 - middle / reference, 1 - lower / reference
    return lower / reference, middle / reference, upper / reference


def distance(value: Triangle, ideal: float) -> float:
    return sqrt(sum((vertex - ideal) ** 2 for vertex in value) / 3)


class Scenario(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Name
    weights: dict[str, Weight] = Field(min_length=1)


class Comparison(BaseModel):
    model_config = ConfigDict(extra="forbid")
    problem: Problem
    scenarios: list[Scenario] = Field(min_length=1, max_length=10)

    @model_validator(mode="after")
    def validate_scenarios(self):
        names = [scenario.name for scenario in self.scenarios]
        if len(set(names)) != len(names):
            raise ValueError("Use nomes distintos para os cenários.")
        if "Base" in names:
            raise ValueError("O nome Base é reservado para os pesos atuais.")
        criteria = {criterion.name for criterion in self.problem.criteria}
        for scenario in self.scenarios:
            unknown = sorted(scenario.weights.keys() - criteria)
            if unknown:
                raise ValueError(f"O cenário {scenario.name} cita critérios inexistentes: {', '.join(unknown)}.")
        return self


def rank(problem: Problem, overrides: dict[str, Weight] | None = None) -> dict:
    """Calcula o ranking. ``overrides`` troca o peso agregado de critérios escolhidos por um termo linguístico."""
    overrides = overrides or {}
    weights = {}
    aggregated = {alternative: {} for alternative in problem.alternatives}
    normalized = {alternative: {} for alternative in problem.alternatives}
    weighted = {alternative: {} for alternative in problem.alternatives}

    for criterion in problem.criteria:
        name = criterion.name
        if name in overrides:
            weights[name] = WEIGHTS[overrides[name]]
        else:
            weights[name] = aggregate([WEIGHTS[e.weights[name]] for e in problem.evaluators])
        column = {
            alternative: aggregate([RATINGS[e.ratings[alternative][name]] for e in problem.evaluators])
            for alternative in problem.alternatives
        }
        method = criterion.kind
        if method == "cost":
            reference = min(value[0] for value in column.values())
            if reference == 0:
                # Apply one scale to the entire cost column when reciprocals are undefined.
                method = "cost_linear"
                reference = max(value[2] for value in column.values())
        else:
            reference = max(value[2] for value in column.values())
        if reference == 0:
            raise ValueError(f"Não foi possível normalizar o critério {name}: referência igual a zero.")

        for alternative, value in column.items():
            aggregated[alternative][name] = value
            normalized_value = normalize(value, reference, method)
            normalized[alternative][name] = normalized_value
            weighted[alternative][name] = tuple(
                vertex * weight for vertex, weight in zip(normalized_value, weights[name])
            )

    results = []
    for alternative, row in weighted.items():
        positive = sum(distance(value, 1) for value in row.values())
        negative = sum(distance(value, 0) for value in row.values())
        results.append({
            "alternative": alternative,
            "distance_positive": positive,
            "distance_negative": negative,
            "coefficient": negative / (positive + negative),
        })

    results.sort(key=lambda result: result["coefficient"], reverse=True)
    previous = None
    position = 0
    for index, result in enumerate(results, start=1):
        if result["coefficient"] != previous:
            position = index
        result["position"] = position
        previous = result["coefficient"]

    return {
        "ranking": results,
        "weights": weights,
        "aggregated": aggregated,
        "normalized": normalized,
        "weighted": weighted,
    }


def _summary(result: dict) -> list[dict]:
    return [
        {key: row[key] for key in ("alternative", "position", "coefficient")}
        for row in result["ranking"]
    ]


def compare(comparison: Comparison) -> dict:
    """Recalcula o ranking para cada cenário de pesos e aponta quem mudou de posição."""
    base = rank(comparison.problem)
    base_positions = {row["alternative"]: row["position"] for row in base["ranking"]}
    scenarios = []
    for scenario in comparison.scenarios:
        result = rank(comparison.problem, scenario.weights)
        changes = [
            {"alternative": row["alternative"], "from": base_positions[row["alternative"]], "to": row["position"]}
            for row in result["ranking"]
            if row["position"] != base_positions[row["alternative"]]
        ]
        scenarios.append({
            "name": scenario.name,
            "weights": result["weights"],
            "overrides": scenario.weights,
            "ranking": _summary(result),
            "changes": changes,
        })
    return {
        "base": {"name": "Base", "weights": base["weights"], "ranking": _summary(base)},
        "scenarios": scenarios,
    }
