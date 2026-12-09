"""FastAPI endpoints for session-scoped incident CSV analysis."""

from __future__ import annotations

import io
import secrets
import time
from typing import Annotated

from fastapi import FastAPI, File, HTTPException, Request, Response, UploadFile
from fastapi.responses import StreamingResponse

from services.api.incident_analysis import IncidentCsvError, analyze_text, write_export

app = FastAPI(title="HealthCore Incident Analysis API", version="1.0.0")
SESSION_COOKIE = "healthcore_analysis_session"
SESSION_RESULTS: dict[str, tuple[float, dict[str, object]]] = {}
MAX_UPLOAD_BYTES = 10 * 1024 * 1024
SESSION_TTL_SECONDS = 60 * 60


def session_key(request: Request) -> str:
    """Return current browser session key or create an unpredictable key."""
    return request.cookies.get(SESSION_COOKIE) or secrets.token_urlsafe(32)


def prune_expired_sessions(now: float | None = None) -> None:
    """Bound the process-local cache by deleting sessions older than the cookie TTL."""
    cutoff = (time.time() if now is None else now) - SESSION_TTL_SECONDS
    for key, (updated_at, _) in list(SESSION_RESULTS.items()):
        if updated_at < cutoff:
            SESSION_RESULTS.pop(key, None)


@app.post("/api/incidents/analyze")
async def analyze_incidents(
    request: Request,
    response: Response,
    file: Annotated[UploadFile, File(...)],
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

    key = session_key(request)
    prune_expired_sessions()
    SESSION_RESULTS[key] = (time.time(), analysis.to_dict())
    response.set_cookie(
        SESSION_COOKIE,
        key,
        httponly=True,
        samesite="lax",
        secure=request.url.scheme == "https",
        max_age=SESSION_TTL_SECONDS,
    )
    return analysis.to_dict()


@app.get("/api/incidents/results/export")
def export_latest_results(request: Request) -> StreamingResponse:
    prune_expired_sessions()
    key = request.cookies.get(SESSION_COOKIE)
    cached = SESSION_RESULTS.get(key or "")
    if cached is None:
        raise HTTPException(status_code=404, detail="No analysis is available for this browser session.")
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
