"""FTOPSIS-Class: Fuzzy TOPSIS para classificação nominal.

Implementa o Algoritmo 1 (passos 1 a 5) de Oliveira Filho et al. (2023),
que descreve o FTOPSIS-Class proposto por Ferreira et al. (2018):

1. Avaliações e pesos linguísticos viram números fuzzy trapezoidais (Tabela 1).
2. A matriz de decisão é normalizada por critério (benefício: divide por
   max d_ij; custo: a_j^- / valor, com a_j^- = min a_ij).
3. A matriz normalizada é ponderada vértice a vértice pelos pesos fuzzy.
4. Para cada classe p, a solução ideal positiva é o perfil de referência da
   própria classe e a negativa é o perfil da classe mais distante de p.
5. Distâncias pelo método do vértice e coeficiente CC_ip = d- / (d* + d-).
   A alternativa é atribuída à classe de maior CC_ip.

Os perfis de referência passam pela mesma normalização e ponderação da matriz
de decisão, para que alternativas e perfis fiquem no mesmo espaço. Com vários
avaliadores, notas e pesos são agregados pela média dos vértices, como em
Chen (2000).
"""

from math import isclose, sqrt
from statistics import mean
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Rating = Literal["VL", "L", "M", "H", "VH"]
Weight = Literal["U", "MI", "I", "VI", "EI"]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Trapezoid = tuple[float, float, float, float]

# Tabela 1 de Oliveira Filho et al. (2023), seguindo Ferreira et al. (2018).
RATINGS: dict[str, Trapezoid] = {
    "VL": (0.0, 0.0, 0.1, 0.2),
    "L": (0.1, 0.2, 0.3, 0.4),
    "M": (0.3, 0.4, 0.5, 0.6),
    "H": (0.5, 0.6, 0.7, 0.8),
    "VH": (0.7, 0.8, 0.9, 1.0),
}
WEIGHTS: dict[str, Trapezoid] = {
    "U": (0.0, 0.0, 0.1, 0.2),
    "MI": (0.1, 0.2, 0.3, 0.4),
    "I": (0.3, 0.4, 0.5, 0.6),
    "VI": (0.5, 0.6, 0.7, 0.8),
    "EI": (0.7, 0.8, 0.9, 1.0),
}
RATING_LABELS = {
    "VL": "Muito baixo", "L": "Baixo", "M": "Médio", "H": "Alto", "VH": "Muito alto",
}
WEIGHT_LABELS = {
    "U": "Sem importância", "MI": "Moderadamente importante", "I": "Importante",
    "VI": "Muito importante", "EI": "Extremamente importante",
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
    alternatives: list[Name] = Field(min_length=1)
    classes: list[Name] = Field(min_length=2)
    profiles: dict[str, dict[str, Rating]]
    evaluators: list[Evaluation] = Field(min_length=1)

    @model_validator(mode="after")
    def validate_matrix(self):
        criteria = {criterion.name for criterion in self.criteria}
        alternatives = set(self.alternatives)
        classes = set(self.classes)
        evaluators = {evaluation.name for evaluation in self.evaluators}
        if (len(criteria), len(alternatives), len(classes), len(evaluators)) != (
            len(self.criteria), len(self.alternatives), len(self.classes), len(self.evaluators)
        ):
            raise ValueError("Use nomes únicos em cada lista.")
        if self.profiles.keys() != classes:
            raise ValueError("Defina um perfil de referência para cada classe.")
        for name, profile in self.profiles.items():
            if profile.keys() != criteria:
                raise ValueError(f"Confira os critérios do perfil da classe {name}.")
        for evaluation in self.evaluators:
            if evaluation.weights.keys() != criteria:
                raise ValueError(f"Confira os critérios nos pesos de {evaluation.name}.")
            if evaluation.ratings.keys() != alternatives:
                raise ValueError(f"Confira as alternativas avaliadas por {evaluation.name}.")
            for alternative, ratings in evaluation.ratings.items():
                if ratings.keys() != criteria:
                    raise ValueError(f"Confira os critérios de {alternative} para {evaluation.name}.")
        return self


class Scenario(BaseModel):
    """Cenário de pesos: substitui o peso agregado dos critérios informados."""
    model_config = ConfigDict(extra="forbid")
    name: Name
    weights: dict[str, Weight] = Field(min_length=1)


class Comparison(BaseModel):
    model_config = ConfigDict(extra="forbid")
    problem: Problem
    scenarios: list[Scenario] = Field(min_length=1, max_length=10)

    @model_validator(mode="after")
    def validate_scenarios(self):
        criteria = {criterion.name for criterion in self.problem.criteria}
        names = [scenario.name for scenario in self.scenarios]
        if len(set(names)) != len(names) or "Base" in names:
            raise ValueError("Use nomes únicos nos cenários, diferentes de Base.")
        for scenario in self.scenarios:
            unknown = scenario.weights.keys() - criteria
            if unknown:
                raise ValueError(f"O cenário {scenario.name} cita critérios inexistentes: {', '.join(sorted(unknown))}.")
        return self


def aggregate(values: list[Trapezoid]) -> Trapezoid:
    return tuple(mean(vertex) for vertex in zip(*values))


def multiply(value: Trapezoid, weight: Trapezoid) -> Trapezoid:
    return tuple(a * b for a, b in zip(value, weight))


def distance(a: Trapezoid, b: Trapezoid) -> float:
    """Distância do vértice entre dois números fuzzy trapezoidais (Chen, 2000)."""
    return sqrt(sum((x - y) ** 2 for x, y in zip(a, b)) / 4)


def normalize(value: Trapezoid, reference: float, kind: str) -> Trapezoid:
    a, b, c, d = value
    if kind == "cost":
        return reference / d, reference / c, reference / b, reference / a
    return a / reference, b / reference, c / reference, d / reference


def aggregated_weights(problem: Problem) -> dict[str, Trapezoid]:
    return {
        criterion.name: aggregate([WEIGHTS[e.weights[criterion.name]] for e in problem.evaluators])
        for criterion in problem.criteria
    }


def classify(problem: Problem, weights: dict[str, Trapezoid] | None = None) -> dict:
    weights = weights or aggregated_weights(problem)
    criteria = [criterion.name for criterion in problem.criteria]

    aggregated = {
        alternative: {
            name: aggregate([RATINGS[e.ratings[alternative][name]] for e in problem.evaluators])
            for name in criteria
        }
        for alternative in problem.alternatives
    }
    profiles = {
        class_name: {name: RATINGS[problem.profiles[class_name][name]] for name in criteria}
        for class_name in problem.classes
    }

    normalized = {alternative: {} for alternative in problem.alternatives}
    weighted = {alternative: {} for alternative in problem.alternatives}
    weighted_profiles = {class_name: {} for class_name in problem.classes}
    references = {}
    for criterion in problem.criteria:
        name = criterion.name
        column = [aggregated[alternative][name] for alternative in problem.alternatives]
        if criterion.kind == "cost":
            reference = min(value[0] for value in column)
            lowest = min(value[0] for value in [*column, *(p[name] for p in profiles.values())])
            if reference <= 0 or lowest <= 0:
                raise ValueError(
                    f"O critério de custo {name} tem avaliação com limite inferior zero "
                    "(Muito baixo), e a normalização de custo divide por esse valor. "
                    "Trate-o como benefício, já que os perfis de cada classe indicam o nível esperado."
                )
        else:
            reference = max(value[3] for value in column)
            if reference <= 0:
                raise ValueError(f"Não foi possível normalizar o critério {name}: referência igual a zero.")
        references[name] = reference

        for alternative in problem.alternatives:
            value = normalize(aggregated[alternative][name], reference, criterion.kind)
            normalized[alternative][name] = value
            weighted[alternative][name] = multiply(value, weights[name])
        for class_name in problem.classes:
            value = normalize(profiles[class_name][name], reference, criterion.kind)
            weighted_profiles[class_name][name] = multiply(value, weights[name])

    def profile_distance(first: str, second: str) -> float:
        return sum(distance(weighted_profiles[first][n], weighted_profiles[second][n]) for n in criteria)

    ideals = {}
    for class_name in problem.classes:
        others = [other for other in problem.classes if other != class_name]
        # Em caso de empate, vale a primeira classe na ordem informada.
        farthest = max(others, key=lambda other: profile_distance(class_name, other))
        ideals[class_name] = {
            "positive": weighted_profiles[class_name],
            "negative_class": farthest,
            "negative": weighted_profiles[farthest],
        }

    results = []
    for alternative in problem.alternatives:
        row = weighted[alternative]
        scores = {}
        for class_name, ideal in ideals.items():
            positive = sum(distance(row[n], ideal["positive"][n]) for n in criteria)
            negative = sum(distance(row[n], ideal["negative"][n]) for n in criteria)
            total = positive + negative
            scores[class_name] = {
                "distance_positive": positive,
                "distance_negative": negative,
                "coefficient": negative / total if total else 0.0,
            }
        best = max(score["coefficient"] for score in scores.values())
        tied = [name for name, score in scores.items() if isclose(score["coefficient"], best, abs_tol=1e-12)]
        results.append({
            "alternative": alternative,
            "class": tied[0],
            "coefficient": best,
            "tied_classes": tied if len(tied) > 1 else [],
            "scores": scores,
        })

    return {
        "classification": results,
        "weights": weights,
        "references": references,
        "aggregated": aggregated,
        "normalized": normalized,
        "weighted": weighted,
        "ideals": ideals,
    }


def compare(comparison: Comparison) -> dict:
    problem = comparison.problem
    base_weights = aggregated_weights(problem)
    base = classify(problem, base_weights)
    base_classes = {row["alternative"]: row["class"] for row in base["classification"]}

    scenarios = []
    for scenario in comparison.scenarios:
        weights = {**base_weights, **{name: WEIGHTS[term] for name, term in scenario.weights.items()}}
        result = classify(problem, weights)
        changes = [
            {"alternative": row["alternative"], "from": base_classes[row["alternative"]], "to": row["class"]}
            for row in result["classification"]
            if row["class"] != base_classes[row["alternative"]]
        ]
        scenarios.append({
            "name": scenario.name,
            "weights": scenario.weights,
            "classification": result["classification"],
            "changes": changes,
        })

    return {
        "base": {"name": "Base", "classification": base["classification"], "weights": base_weights},
        "scenarios": scenarios,
    }
