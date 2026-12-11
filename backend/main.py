from pathlib import Path

from fastapi import FastAPI, HTTPException, UploadFile
from fastapi.responses import Response
from fastapi.staticfiles import StaticFiles

from .csv_io import CSVError, comparison_to_csv, parse_problem, problem_to_csv, result_to_csv
from .example import chen_example
from .topsis import RATING_LABELS, RATINGS, WEIGHT_LABELS, WEIGHTS, Comparison, Problem, compare, rank

MAX_UPLOAD = 1_000_000

app = FastAPI(title="CIN0192 · Fuzzy TOPSIS")


def _rank(problem: Problem, overrides=None) -> dict:
    try:
        return rank(problem, overrides)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


def _csv(content: str, filename: str) -> Response:
    return Response(
        content=content.encode("utf-8"),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/api/examples/chen", response_model=Problem)
def example() -> Problem:
    return chen_example()


@app.get("/api/examples/chen.csv")
def example_csv():
    return _csv(problem_to_csv(chen_example()), "fuzzy-topsis-modelo.csv")


@app.get("/api/scales")
def scales():
    return {
        "weights": WEIGHTS,
        "ratings": RATINGS,
        "weight_labels": WEIGHT_LABELS,
        "rating_labels": RATING_LABELS,
    }


@app.post("/api/rank")
def calculate(problem: Problem):
    return _rank(problem)


@app.post("/api/compare")
def compare_scenarios(comparison: Comparison):
    try:
        return compare(comparison)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.post("/api/import/csv", response_model=Problem)
async def import_csv(file: UploadFile) -> Problem:
    raw = await file.read(MAX_UPLOAD + 1)
    if len(raw) > MAX_UPLOAD:
        raise HTTPException(status_code=413, detail="O arquivo passa de 1 MB.")
    try:
        content = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        content = raw.decode("latin-1")
    try:
        return parse_problem(content)
    except CSVError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error


@app.post("/api/export/problem.csv")
def export_problem(problem: Problem):
    return _csv(problem_to_csv(problem), "fuzzy-topsis-problema.csv")


@app.post("/api/export/result.csv")
def export_result(problem: Problem):
    return _csv(result_to_csv(_rank(problem)), "fuzzy-topsis-ranking.csv")


@app.post("/api/export/comparison.csv")
def export_comparison(comparison: Comparison):
    return _csv(comparison_to_csv(compare_scenarios(comparison)), "fuzzy-topsis-cenarios.csv")


frontend_build = Path(__file__).resolve().parents[1] / "frontend" / "dist"
if (frontend_build / "index.html").is_file():
    app.mount("/", StaticFiles(directory=frontend_build, html=True), name="frontend")
