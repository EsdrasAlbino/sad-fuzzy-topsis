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


def normalize(value: Triangle, reference: float, kind: str) -> Triangle:
    lower, middle, upper = value
    if kind == "cost":
        return reference / upper, reference / middle, reference / lower
    return lower / reference, middle / reference, upper / reference


def distance(value: Triangle, ideal: float) -> float:
    return sqrt(sum((vertex - ideal) ** 2 for vertex in value) / 3)


def rank(problem: Problem) -> dict:
    weights = {}
    aggregated = {alternative: {} for alternative in problem.alternatives}
    normalized = {alternative: {} for alternative in problem.alternatives}
    weighted = {alternative: {} for alternative in problem.alternatives}

    for criterion in problem.criteria:
        name = criterion.name
        weights[name] = aggregate([WEIGHTS[e.weights[name]] for e in problem.evaluators])
        column = {
            alternative: aggregate([RATINGS[e.ratings[alternative][name]] for e in problem.evaluators])
            for alternative in problem.alternatives
        }
        if criterion.kind == "cost":
            reference = min(value[0] for value in column.values())
        else:
            reference = max(value[2] for value in column.values())
        if reference == 0:
            raise ValueError(f"Não foi possível normalizar o critério {name}: referência igual a zero.")

        for alternative, value in column.items():
            aggregated[alternative][name] = value
            normalized_value = normalize(value, reference, criterion.kind)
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
