from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles

from .csv_io import CSVError, comparison_to_csv, parse_problem, problem_to_csv, result_to_csv
from .example import funds_example
from .ftopsis_class import (
    RATING_LABELS, RATINGS, WEIGHT_LABELS, WEIGHTS, Comparison, Problem, classify, compare,
)

app = FastAPI(title="CIN0192 · FTOPSIS-Class")
MAX_CSV_BYTES = 1_000_000


def csv_response(content: str, filename: str) -> Response:
    return Response(
        content=content.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def run(function, *args):
    try:
        return function(*args)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/scales")
def scales():
    return {
        "ratings": {code: {"label": RATING_LABELS[code], "fuzzy": value} for code, value in RATINGS.items()},
        "weights": {code: {"label": WEIGHT_LABELS[code], "fuzzy": value} for code, value in WEIGHTS.items()},
    }


@app.get("/api/examples/funds", response_model=Problem)
def example() -> Problem:
    return funds_example()


@app.get("/api/examples/funds.csv")
def example_csv():
    return csv_response(problem_to_csv(funds_example()), "ftopsis-class-exemplo.csv")


@app.post("/api/classify")
def classify_problem(problem: Problem):
    return run(classify, problem)


@app.post("/api/compare")
def compare_scenarios(comparison: Comparison):
    return run(compare, comparison)


@app.post("/api/import/csv", response_model=Problem)
async def import_csv(file: UploadFile) -> Problem:
    raw = await file.read(MAX_CSV_BYTES + 1)
    if len(raw) > MAX_CSV_BYTES:
        raise HTTPException(status_code=413, detail="O arquivo CSV deve ter até 1 MB.")
    try:
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        content = raw.decode("latin-1")
    return run(parse_problem, content)


@app.post("/api/export/problem.csv")
def export_problem(problem: Problem):
    return csv_response(problem_to_csv(problem), "ftopsis-class-problema.csv")


@app.post("/api/export/result.csv")
def export_result(problem: Problem):
    return csv_response(result_to_csv(problem, run(classify, problem)), "ftopsis-class-resultado.csv")


@app.post("/api/export/comparison.csv")
def export_comparison(comparison: Comparison):
    return csv_response(comparison_to_csv(run(compare, comparison)), "ftopsis-class-cenarios.csv")


frontend_build = Path(__file__).resolve().parents[1] / "frontend" / "dist"
if (frontend_build / "index.html").is_file():
    app.mount("/", StaticFiles(directory=frontend_build, html=True), name="frontend")
