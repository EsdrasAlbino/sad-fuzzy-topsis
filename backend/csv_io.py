"""Importação e exportação CSV.

Formato do problema (uma linha por registro, separador ";" ou ","):

    tipo;nome;avaliador;C1;C2;C3
    sentido;;;beneficio;beneficio;custo
    perfil;Conservador;;VL;L;M
    perfil;Agressivo;;VH;VH;L
    peso;;Analista;I;VI;EI
    nota;Fundo A;Analista;L;M;H

- ``sentido`` (opcional): beneficio ou custo para cada critério.
- ``perfil``: um por classe, na ordem da melhor para a pior ou como preferir.
- ``peso``: um por avaliador.
- ``nota``: uma por alternativa e avaliador.

Os termos aceitam o código (VL, L, M, H, VH; U, MI, I, VI, EI) ou o rótulo em
português (Muito baixo, Importante...), sem diferenciar maiúsculas e acentos.
"""

import csv
import io
import unicodedata

from pydantic import ValidationError

from .ftopsis_class import RATING_LABELS, RATINGS, WEIGHT_LABELS, WEIGHTS, Problem

DEFAULT_EVALUATOR = "Avaliador 1"


class CSVError(ValueError):
    pass


def _key(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.strip().lower())
    return "".join(char for char in text if not unicodedata.combining(char))


RATING_TERMS = {**{_key(code): code for code in RATINGS}, **{_key(label): code for code, label in RATING_LABELS.items()}}
WEIGHT_TERMS = {**{_key(code): code for code in WEIGHTS}, **{_key(label): code for code, label in WEIGHT_LABELS.items()}}
KINDS = {"beneficio": "benefit", "benefit": "benefit", "custo": "cost", "cost": "cost"}
ROW_TYPES = {
    "sentido": "kind", "tipo": "kind", "criterio": "kind",
    "perfil": "profile", "classe": "profile",
    "peso": "weight", "pesos": "weight",
    "nota": "rating", "avaliacao": "rating",
}


def _term(value: str, terms: dict[str, str], line: int, column: str, what: str) -> str:
    code = terms.get(_key(value))
    if code is None:
        options = ", ".join(dict.fromkeys(terms.values()))
        raise CSVError(f"Linha {line}, coluna {column}: “{value}” não é {what}. Use {options}.")
    return code


def parse_problem(content: str) -> Problem:
    content = content.lstrip("﻿")
    if not content.strip():
        raise CSVError("O arquivo CSV está vazio.")
    for delimiter in ";,\t":
        reader = csv.reader(io.StringIO(content), delimiter=delimiter, strict=True)
        try:
            header = [cell.strip() for cell in next(reader, [])]
        except csv.Error:
            continue
        if len(header) >= 4 and [_key(cell) for cell in header[:3]] == ["tipo", "nome", "avaliador"]:
            break
    else:
        raise CSVError("O cabeçalho deve começar com tipo, nome e avaliador, seguidos dos critérios.")

    try:
        rows = list(reader)
    except csv.Error as error:
        raise CSVError(f"Linha {reader.line_num}: CSV inválido. Confira as aspas e o tamanho dos campos.") from error

    criteria = header[3:]
    if any(not name for name in criteria) or len(set(criteria)) != len(criteria):
        raise CSVError("Os nomes dos critérios no cabeçalho devem ser únicos e preenchidos.")

    kinds = {name: "benefit" for name in criteria}
    classes, profiles = [], {}
    alternatives, evaluators = [], {}

    for line, row in enumerate(rows, start=2):
        row = [cell.strip() for cell in row]
        if not any(row):
            continue
        row += [""] * (len(header) - len(row))
        if len(row) > len(header) and any(row[len(header):]):
            raise CSVError(f"Linha {line}: há mais valores do que critérios no cabeçalho.")
        row_type = ROW_TYPES.get(_key(row[0]))
        if row_type is None:
            raise CSVError(f"Linha {line}: tipo “{row[0]}” desconhecido. Use sentido, perfil, peso ou nota.")
        name, evaluator = row[1], row[2] or DEFAULT_EVALUATOR
        values = dict(zip(criteria, row[3:len(header)]))
        missing = [criterion for criterion, value in values.items() if not value]
        if missing:
            raise CSVError(f"Linha {line}: preencha {', '.join(missing)}.")

        if row_type == "kind":
            for criterion, value in values.items():
                kind = KINDS.get(_key(value))
                if kind is None:
                    raise CSVError(f"Linha {line}, coluna {criterion}: use beneficio ou custo.")
                kinds[criterion] = kind
        elif row_type == "profile":
            if not name:
                raise CSVError(f"Linha {line}: informe o nome da classe na coluna nome.")
            if name in profiles:
                raise CSVError(f"Linha {line}: a classe {name} já tem perfil.")
            classes.append(name)
            profiles[name] = {c: _term(v, RATING_TERMS, line, c, "uma nota válida") for c, v in values.items()}
        elif row_type == "weight":
            entry = evaluators.setdefault(evaluator, {"weights": None, "ratings": {}})
            if entry["weights"] is not None:
                raise CSVError(f"Linha {line}: o avaliador {evaluator} já tem pesos.")
            entry["weights"] = {c: _term(v, WEIGHT_TERMS, line, c, "um peso válido") for c, v in values.items()}
        else:
            if not name:
                raise CSVError(f"Linha {line}: informe o nome da alternativa na coluna nome.")
            entry = evaluators.setdefault(evaluator, {"weights": None, "ratings": {}})
            if name in entry["ratings"]:
                raise CSVError(f"Linha {line}: {evaluator} já avaliou {name}.")
            if name not in alternatives:
                alternatives.append(name)
            entry["ratings"][name] = {c: _term(v, RATING_TERMS, line, c, "uma nota válida") for c, v in values.items()}

    for evaluator, entry in evaluators.items():
        if entry["weights"] is None:
            raise CSVError(f"Inclua uma linha de peso para o avaliador {evaluator}.")
        absent = [alternative for alternative in alternatives if alternative not in entry["ratings"]]
        if absent:
            raise CSVError(f"O avaliador {evaluator} não avaliou: {', '.join(absent)}.")
    if not evaluators:
        raise CSVError("Inclua ao menos uma linha de peso e uma de nota.")
    if len(classes) < 2:
        raise CSVError("Inclua ao menos duas linhas de perfil, uma para cada classe.")
    if not alternatives:
        raise CSVError("Inclua ao menos uma linha de nota.")

    try:
        return Problem.model_validate({
            "criteria": [{"name": name, "kind": kinds[name]} for name in criteria],
            "alternatives": alternatives,
            "classes": classes,
            "profiles": profiles,
            "evaluators": [{"name": name, **entry} for name, entry in evaluators.items()],
        })
    except ValidationError as error:
        raise CSVError(error.errors()[0]["msg"].removeprefix("Value error, ")) from error


def _write(rows: list[list]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";", lineterminator="\r\n")
    writer.writerows(rows)
    return "﻿" + buffer.getvalue()


def _number(value: float) -> str:
    return f"{value:.6f}".replace(".", ",")


def problem_to_csv(problem: Problem) -> str:
    criteria = [criterion.name for criterion in problem.criteria]
    rows = [["tipo", "nome", "avaliador", *criteria]]
    rows.append(["sentido", "", "", *("custo" if c.kind == "cost" else "beneficio" for c in problem.criteria)])
    for class_name in problem.classes:
        rows.append(["perfil", class_name, "", *(problem.profiles[class_name][c] for c in criteria)])
    for evaluator in problem.evaluators:
        rows.append(["peso", "", evaluator.name, *(evaluator.weights[c] for c in criteria)])
    for evaluator in problem.evaluators:
        for alternative in problem.alternatives:
            rows.append(["nota", alternative, evaluator.name, *(evaluator.ratings[alternative][c] for c in criteria)])
    return _write(rows)


def result_to_csv(problem: Problem, result: dict) -> str:
    classes = problem.classes
    rows = [[
        "alternativa", "classe_atribuida", "cc_classe_atribuida", "empate",
        *(f"CC {name}" for name in classes),
        *(f"d+ {name}" for name in classes),
        *(f"d- {name}" for name in classes),
    ]]
    for row in result["classification"]:
        scores = row["scores"]
        rows.append([
            row["alternative"], row["class"], _number(row["coefficient"]), " | ".join(row["tied_classes"]),
            *(_number(scores[name]["coefficient"]) for name in classes),
            *(_number(scores[name]["distance_positive"]) for name in classes),
            *(_number(scores[name]["distance_negative"]) for name in classes),
        ])
    return _write(rows)


def comparison_to_csv(comparison: dict) -> str:
    runs = [comparison["base"], *comparison["scenarios"]]
    rows = [["alternativa", *(f"{part} {run['name']}" for run in runs for part in ("classe", "CC"))]]
    by_run = [{row["alternative"]: row for row in run["classification"]} for run in runs]
    for alternative in by_run[0]:
        line = [alternative]
        for results in by_run:
            line += [results[alternative]["class"], _number(results[alternative]["coefficient"])]
        rows.append(line)
    return _write(rows)
