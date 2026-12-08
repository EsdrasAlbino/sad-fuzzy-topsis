from .ftopsis_class import Problem

CRITERIA = ["C1", "C2", "C3", "C4", "C5", "C6", "C7"]
CLASSES = ["Conservador", "Moderado", "Arrojado", "Agressivo"]

# Perfis de referência de cada classe (matriz R do Algoritmo 1).
PROFILES = {
    "Conservador": ("L", "VL", "VL", "VL", "VH", "VL", "H"),
    "Moderado": ("M", "VL", "L", "L", "H", "L", "H"),
    "Arrojado": ("H", "VL", "H", "H", "L", "H", "L"),
    "Agressivo": ("VH", "VL", "VH", "VH", "VL", "VH", "VL"),
}

# Avaliação de cada fundo nos critérios C1 a C7.
RATINGS = {
    "F1": ("VL", "VL", "H", "VL", "VH", "VL", "M"),
    "F2": ("VL", "VL", "VH", "VL", "VH", "VL", "M"),
    "F3": ("L", "VL", "H", "L", "H", "L", "M"),
    "F4": ("L", "VL", "VH", "L", "H", "L", "M"),
    "F5": ("M", "VL", "VH", "M", "M", "M", "VH"),
    "F6": ("M", "VL", "VH", "M", "M", "M", "VH"),
    "F7": ("H", "H", "VH", "H", "L", "H", "VH"),
    "F8": ("H", "L", "VL", "H", "L", "H", "H"),
    "F9": ("VH", "VL", "VH", "VH", "VL", "VH", "H"),
    "F10": ("VH", "VH", "L", "VH", "VL", "VH", "VH"),
}


def funds_example() -> Problem:
    """Classificação de dez fundos em quatro perfis de investidor.

    Reproduz a estrutura do caso de private banking de Ferreira et al. (2018)
    e Oliveira Filho et al. (2023): escala trapezoidal da Tabela 1, sete
    critérios, pesos "Importante" e as classes Conservador, Moderado,
    Arrojado e Agressivo. As notas e os perfis vêm do conjunto de dados de
    FTOPSIS-Class do repositório da disciplina (2024.2/FTOPSIS-Class), porque
    a matriz de avaliações do artigo só aparece em figura.
    """
    return Problem.model_validate({
        "criteria": [{"name": name, "kind": "benefit"} for name in CRITERIA],
        "alternatives": list(RATINGS),
        "classes": CLASSES,
        "profiles": {
            class_name: dict(zip(CRITERIA, terms)) for class_name, terms in PROFILES.items()
        },
        "evaluators": [{
            "name": "Analista",
            "weights": {name: "I" for name in CRITERIA},
            "ratings": {fund: dict(zip(CRITERIA, terms)) for fund, terms in RATINGS.items()},
        }],
    })
