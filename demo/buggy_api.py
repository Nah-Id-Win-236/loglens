"""Six reproducible API failures with verified corrected paths; no external services."""

import json
import logging
import sqlite3
import tempfile
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse

logger = logging.getLogger("loglens.demo")

SCENARIOS = {
    "checkout": {
        "kind": "KeyError",
        "cause": "The checkout payload omits user_id, but the code indexes it directly.",
        "fix": "Validate required user_id at the input boundary and return a validation error.",
    },
    "quantity": {
        "kind": "ValueError",
        "cause": "A CSV quantity contains 'unknown', which int() cannot parse.",
        "fix": "Reject nonnumeric quantities with a clear input validation response.",
    },
    "metrics": {
        "kind": "ZeroDivisionError",
        "cause": "The metrics window is empty, so len(values) is zero.",
        "fix": "Return an explicit no-data result when the metrics window is empty.",
    },
    "profile": {
        "kind": "AttributeError",
        "cause": "A missing profile is represented by None; the code accesses its name.",
        "fix": "Handle a missing profile before reading its attributes; return not found.",
    },
    "upstream": {
        "kind": "JSONDecodeError",
        "cause": "An upstream response contains an HTML error page rather than JSON.",
        "fix": "Check status and content type before decoding; handle an invalid response.",
    },
    "inventory": {
        "kind": "OperationalError",
        "cause": "A second SQLite writer runs while another connection holds a write lock.",
        "fix": "Finish the first transaction before the second write; keep transactions short.",
    },
}


def inventory(fixed: bool):
    with tempfile.TemporaryDirectory(prefix="loglens-demo-") as directory:
        path = Path(directory) / "inventory.db"
        first = sqlite3.connect(path, timeout=0)
        second = sqlite3.connect(path, timeout=0)
        try:
            first.execute("CREATE TABLE stock (quantity INTEGER)")
            first.execute("INSERT INTO stock VALUES (5)")
            first.commit()
            first.execute("BEGIN IMMEDIATE")
            first.execute("UPDATE stock SET quantity = 4")
            if fixed:
                first.commit()
            second.execute("UPDATE stock SET quantity = 3")
            second.commit()
            return {"quantity": second.execute("SELECT quantity FROM stock").fetchone()[0]}
        finally:
            first.rollback()
            second.close()
            first.close()


def run_scenario(name: str, fixed: bool):
    if name == "checkout":
        payload = {"quantity": 2}
        if fixed and "user_id" not in payload:
            return JSONResponse({"detail": "user_id is required"}, status_code=422)
        return {"user_id": payload["user_id"]}
    if name == "quantity":
        raw = "unknown"
        if fixed and not raw.isdecimal():
            return JSONResponse(
                {"detail": "quantity must be a nonnegative integer"}, status_code=422
            )
        return {"quantity": int(raw)}
    if name == "metrics":
        values = []
        if fixed and not values:
            return {"average": None, "detail": "No observations in this window"}
        return {"average": sum(values) / len(values)}
    if name == "profile":
        profile = None
        if fixed and profile is None:
            return JSONResponse({"detail": "Profile not found"}, status_code=404)
        return {"name": profile.name}
    if name == "upstream":
        status, content_type, body = 502, "text/html", "<html>Bad gateway</html>"
        if fixed and (status != 200 or content_type != "application/json"):
            return JSONResponse(
                {"detail": "Upstream returned an invalid response"}, status_code=502
            )
        return json.loads(body)
    if name == "inventory":
        return inventory(fixed)
    raise HTTPException(404, "Unknown demonstration scenario")


def create_app(fixed: bool = False):
    application = FastAPI(title="LogLens fault demonstration API")

    @application.get("/health")
    def health():
        return {"ok": True, "deliberately_faulty": not fixed}

    @application.get("/run/{scenario}")
    def run(scenario: str):
        if scenario not in SCENARIOS:
            raise HTTPException(404, "Unknown demonstration scenario")
        try:
            return run_scenario(scenario, fixed)
        except Exception:
            logger.exception("scenario=%s request failed", scenario)
            return JSONResponse({"detail": "Deliberate demo failure", "scenario": scenario}, 500)

    return application


app = create_app()
