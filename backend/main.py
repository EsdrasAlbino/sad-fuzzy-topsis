from fastapi import FastAPI, HTTPException

from .example import chen_example
from .topsis import RATINGS, WEIGHTS, Problem, rank

app = FastAPI(title="CIN0192 · Fuzzy TOPSIS")


@app.get("/api/examples/chen", response_model=Problem)
def example() -> Problem:
    return chen_example()


@app.get("/api/scales")
def scales():
    return {"weights": WEIGHTS, "ratings": RATINGS}


@app.post("/api/rank")
def calculate(problem: Problem):
    try:
        return rank(problem)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
