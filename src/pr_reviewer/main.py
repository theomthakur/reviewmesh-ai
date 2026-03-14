from fastapi import FastAPI, HTTPException

from .models import ReviewRequest, ReviewResponse
from .services.orchestrator import run_review

app = FastAPI(title="ReviewMesh AI", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/review", response_model=ReviewResponse)
async def review_pull_request(request: ReviewRequest) -> ReviewResponse:
    try:
        return await run_review(request)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=f"Review failed: {exc}") from exc
