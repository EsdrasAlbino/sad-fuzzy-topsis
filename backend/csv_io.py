"""Importação e exportação CSV.

Formato do problema (uma linha por registro, separador ";", "," ou tabulação):

    tipo;nome;avaliador;C1;C2;C3
    sentido;;;beneficio;beneficio;custo
    peso;;D1;H;VH;M
    peso;;D2;VH;VH;MH
    nota;A1;D1;MG;G;F
    nota;A1;D2;G;MG;F

- ``sentido`` (opcional): beneficio ou custo para cada critério.
- ``peso``: um por avaliador, com a importância de cada critério.
- ``nota``: uma por alternativa e avaliador.

Os termos aceitam o código (VL, L, ML, M, MH, H, VH para pesos; VP, P, MP, F,
MG, G, VG para notas) ou o rótulo em português (Muito alta, Bom...), sem
diferenciar maiúsculas e acentos.
"""

import csv
import io
import unicodedata

from pydantic import ValidationError

from .topsis import RATING_LABELS, RATINGS, WEIGHT_LABELS, WEIGHTS, Problem

DEFAULT_EVALUATOR = "Avaliador 1"
TEXT_ESCAPE_MARKER = "fuzzy-topsis:text-v1"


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
    "peso": "weight", "pesos": "weight", "importancia": "weight",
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

    # A coluna nome de "sentido" é reservada e ignorada na importação.
    escaped = bool(rows and rows[0][:3] == ["sentido", TEXT_ESCAPE_MARKER, ""])
    if escaped:
        header = [_decode_text(cell) for cell in header]

    criteria = header[3:]
    if any(not name for name in criteria) or len(set(criteria)) != len(criteria):
        raise CSVError("Os nomes dos critérios no cabeçalho devem ser únicos e preenchidos.")

    kinds = {name: "benefit" for name in criteria}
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
            raise CSVError(f"Linha {line}: tipo “{row[0]}” desconhecido. Use sentido, peso ou nota.")
        name, evaluator = row[1], row[2]
        if escaped:
            name, evaluator = _decode_text(name), _decode_text(evaluator)
        evaluator = evaluator or DEFAULT_EVALUATOR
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

    if not evaluators:
        raise CSVError("Inclua ao menos uma linha de peso e uma de nota.")
    for evaluator, entry in evaluators.items():
        if entry["weights"] is None:
            raise CSVError(f"Inclua uma linha de peso para o avaliador {evaluator}.")
        absent = [alternative for alternative in alternatives if alternative not in entry["ratings"]]
        if absent:
            raise CSVError(f"O avaliador {evaluator} não avaliou: {', '.join(absent)}.")
    if len(alternatives) < 2:
        raise CSVError("Inclua notas para ao menos duas alternativas.")

    try:
        return Problem.model_validate({
            "criteria": [{"name": name, "kind": kinds[name]} for name in criteria],
            "alternatives": alternatives,
            "evaluators": [{"name": name, **entry} for name, entry in evaluators.items()],
        })
    except ValidationError as error:
        raise CSVError(error.errors()[0]["msg"].removeprefix("Value error, ")) from error


def _encode_text(value):
    if isinstance(value, str) and (
        value.startswith(("'", "\t", "\r", "\n"))
        or value.lstrip().startswith(("=", "+", "-", "@"))
    ):
        return "'" + value
    return value


def _decode_text(value: str) -> str:
    return value.removeprefix("'")


def _write(rows: list[list]) -> str:
    buffer = io.StringIO()
    writer = csv.writer(buffer, delimiter=";", lineterminator="\r\n")
    writer.writerows([_encode_text(cell) for cell in row] for row in rows)
    return "﻿" + buffer.getvalue()


def _number(value: float) -> str:
    return f"{value:.6f}".replace(".", ",")


def problem_to_csv(problem: Problem) -> str:
    criteria = [criterion.name for criterion in problem.criteria]
    rows = [["tipo", "nome", "avaliador", *criteria]]
    rows.append(["sentido", TEXT_ESCAPE_MARKER, "", *("custo" if c.kind == "cost" else "beneficio" for c in problem.criteria)])
    for evaluator in problem.evaluators:
        rows.append(["peso", "", evaluator.name, *(evaluator.weights[c] for c in criteria)])
    for evaluator in problem.evaluators:
        for alternative in problem.alternatives:
            rows.append(["nota", alternative, evaluator.name, *(evaluator.ratings[alternative][c] for c in criteria)])
    return _write(rows)


def result_to_csv(result: dict) -> str:
    rows = [["posicao", "alternativa", "coeficiente_proximidade", "distancia_ideal_positiva", "distancia_ideal_negativa"]]
    for row in result["ranking"]:
        rows.append([
            row["position"], row["alternative"], _number(row["coefficient"]),
            _number(row["distance_positive"]), _number(row["distance_negative"]),
        ])
    return _write(rows)


def comparison_to_csv(comparison: dict) -> str:
    runs = [comparison["base"], *comparison["scenarios"]]
    rows = [["alternativa", *(f"{part} {run['name']}" for run in runs for part in ("posicao", "CC"))]]
    by_run = [{row["alternative"]: row for row in run["ranking"]} for run in runs]
    for alternative in by_run[0]:
        line = [alternative]
        for results in by_run:
            line += [results[alternative]["position"], _number(results[alternative]["coefficient"])]
        rows.append(line)
    return _write(rows)
