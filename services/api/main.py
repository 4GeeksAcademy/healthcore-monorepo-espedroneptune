"""FastAPI endpoints for JWT-protected incident CSV analysis."""

from __future__ import annotations

import io
import time
from typing import Annotated

from fastapi import APIRouter, Depends, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from services.api.incident_analysis import IncidentCsvError, analyze_text, write_export
from services.healthcore_api.auth_dependencies import get_current_user

router = APIRouter()
app = FastAPI(title="HealthCore Incident Analysis API", version="1.0.0")
USER_RESULTS: dict[int, tuple[float, dict[str, object]]] = {}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
SESSION_TTL_SECONDS = 60 * 60


def prune_expired_sessions(now: float | None = None) -> None:
    """Bound temporary aggregate storage by deleting expired user results."""
    cutoff = (time.time() if now is None else now) - SESSION_TTL_SECONDS
    for key, (updated_at, _) in list(USER_RESULTS.items()):
        if updated_at < cutoff:
            USER_RESULTS.pop(key, None)


@router.post("/api/incidents/analyze")
async def analyze_incidents(
    file: Annotated[UploadFile, File(...)],
    current_user: Annotated[dict, Depends(get_current_user)],
) -> dict[str, object]:
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Upload a file with a .csv extension.")
    try:
        content = await file.read(MAX_UPLOAD_BYTES + 1)
    finally:
        await file.close()
    if not content:
        raise HTTPException(status_code=400, detail="The uploaded CSV is empty.")
    if len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="CSV file exceeds the 10 MB upload limit.")
    try:
        text = content.decode("utf-8-sig")
        analysis = analyze_text(text)
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="CSV must use UTF-8 encoding.") from exc
    except IncidentCsvError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="CSV could not be processed.") from exc

    prune_expired_sessions()
    USER_RESULTS[current_user["id"]] = (time.time(), analysis.to_dict())
    return analysis.to_dict()


@router.get("/api/incidents/results/export")
def export_latest_results(
    current_user: Annotated[dict, Depends(get_current_user)],
) -> StreamingResponse:
    prune_expired_sessions()
    cached = USER_RESULTS.get(current_user["id"])
    if cached is None:
        raise HTTPException(status_code=404, detail="No analysis is available for this user.")
    _, results = cached

    # Reconstruct the small aggregate object from the JSON-safe cached result.
    from services.api.incident_analysis import Analysis

    analysis = Analysis(
        total_records=int(results["total_records"]),
        valid_records=int(results["valid_records"]),
        invalid_records=int(results["invalid_records"]),
        invalid_reasons={str(k): int(v) for k, v in dict(results["invalid_reasons"]).items()},
        by_category={str(k): int(v) for k, v in dict(results["by_category"]).items()},
        by_status={str(k): int(v) for k, v in dict(results["by_status"]).items()},
        by_country={str(k): int(v) for k, v in dict(results["by_country"]).items()},
        satisfaction_distribution={int(k): int(v) for k, v in dict(results["satisfaction_distribution"]).items()},
        scored_closed_cases=int(results["scored_closed_cases"]),
        closed_cases=int(results["closed_cases"]),
        average_satisfaction=(float(results["average_satisfaction"]) if results["average_satisfaction"] is not None else None),
    )
    output = io.StringIO(newline="")
    write_export(analysis, output)
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="incident-analysis-results.csv"'},
    )


app.include_router(router)
