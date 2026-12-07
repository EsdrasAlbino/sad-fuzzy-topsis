from .topsis import Problem


def chen_example() -> Problem:
    """Caso publicado por Chen (2000), tabelas 3 e 4."""
    criteria = ["C1", "C2", "C3", "C4", "C5"]
    weights = [
        ("H", "VH", "VH", "VH", "M"),
        ("VH", "VH", "H", "VH", "MH"),
        ("MH", "VH", "H", "VH", "MH"),
    ]
    ratings = {
        "A1": [("MG", "G", "MG"), ("G", "MG", "F"), ("F", "G", "G"),
               ("VG", "G", "VG"), ("F", "F", "F")],
        "A2": [("G", "G", "MG"), ("VG", "VG", "VG"), ("VG", "VG", "G"),
               ("VG", "VG", "VG"), ("VG", "MG", "G")],
        "A3": [("VG", "G", "F"), ("MG", "G", "VG"), ("G", "MG", "VG"),
               ("G", "VG", "MG"), ("G", "G", "MG")],
    }
    return Problem.model_validate({
        "criteria": [{"name": criterion} for criterion in criteria],
        "alternatives": list(ratings),
        "evaluators": [
            {
                "name": f"D{index + 1}",
                "weights": dict(zip(criteria, evaluator_weights)),
                "ratings": {
                    alternative: dict(zip(criteria, (scores[index] for scores in rows)))
                    for alternative, rows in ratings.items()
                },
            }
            for index, evaluator_weights in enumerate(weights)
        ],
    })
