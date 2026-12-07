import os
from pathlib import Path
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles

from . import __version__
from .ai import model_status
from .redaction import redact
from .reports import text_report
from .schemas import Analysis, AnalyzeRequest, ResolutionRequest
from .service import analyze_log
from .store import Store

PACKAGE = Path(__file__).parent


def create_app(db_path: Path | None = None) -> FastAPI:
    app = FastAPI(
        title="LogLens",
        version=__version__,
        description="Evidence-first Python log triage",
        docs_url=None,
        redoc_url=None,
    )
    store = Store(db_path or Path(os.environ.get("LOGLENS_DB", ".local/loglens.db")))

    @app.middleware("http")
    async def local_boundary(request: Request, call_next):
        # A local tool, not a hosted multi-user service. Restrict Host headers to resist DNS rebinding.
        try:
            host = urlsplit("//" + request.headers.get("host", "")).hostname
        except ValueError:
            host = None
        if host not in {"localhost", "127.0.0.1", "::1"}:
            return Response("Use localhost or 127.0.0.1", status_code=400)
        length = request.headers.get("content-length")
        if length and (not length.isdigit() or int(length) > 1_500_000):
            return Response("Request too large", status_code=413)
        # Enforce the limit for streamed/chunked bodies as well as Content-Length requests.
        if request.method in {"POST", "PUT", "PATCH"}:
            body = bytearray()
            async for chunk in request.stream():
                body.extend(chunk)
                if len(body) > 1_500_000:
                    return Response("Request too large", status_code=413)
            request._body = bytes(body)
            origin = request.headers.get("origin")
            if origin and origin != f"{request.url.scheme}://{request.headers.get('host')}":
                return Response("Cross-origin writes are not allowed", status_code=403)
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'"
        )
        return response

    @app.get("/api/health")
    def health():
        status = model_status()
        return {
            "status": "ok",
            "version": __version__,
            "ai_configured": status["available"],
            "ai": status,
            "mode": "Local pattern analysis + TF-IDF incident retrieval",
        }

    @app.get("/api/samples")
    def samples():
        import json

        return json.loads((PACKAGE / "data" / "samples.json").read_text())

    @app.post("/api/analyses", response_model=Analysis, status_code=201)
    def analyze(payload: AnalyzeRequest):
        try:
            return analyze_log(payload, store)
        except ValueError as error:
            raise HTTPException(422, str(error)) from error

    @app.get("/api/analyses")
    def history():
        return store.history()

    @app.get("/api/analyses/{analysis_id}", response_model=Analysis)
    def get_analysis(analysis_id: str):
        analysis = store.get(analysis_id)
        if analysis is None:
            raise HTTPException(404, "Analysis not found.")
        return analysis

    @app.get("/api/analyses/{analysis_id}/export")
    def export_analysis(analysis_id: str, format: str = "text"):
        analysis = store.get(analysis_id)
        if analysis is None:
            raise HTTPException(404, "Analysis not found.")
        if format not in {"text", "json"}:
            raise HTTPException(422, "Choose text or json export.")
        extension = "json" if format == "json" else "txt"
        content = analysis.model_dump_json(indent=2) if format == "json" else text_report(analysis)
        return Response(
            content,
            media_type="application/json" if format == "json" else "text/plain",
            headers={
                "Content-Disposition": f'attachment; filename="loglens-{analysis.id[:8]}.{extension}"'
            },
        )

    @app.post(
        "/api/analyses/{analysis_id}/incidents/{incident_id}/resolution", response_model=Analysis
    )
    def resolve(analysis_id: str, incident_id: str, payload: ResolutionRequest):
        resolution, _ = redact(payload.resolution.strip())
        if len(resolution) < 10:
            raise HTTPException(422, "Describe the verified fix in at least 10 characters.")
        analysis = store.resolve(analysis_id, incident_id, resolution)
        if analysis is None:
            raise HTTPException(404, "Analysis or incident not found.")
        return analysis

    @app.get("/api/cases")
    def cases(q: str = ""):
        if len(q) > 2000:
            raise HTTPException(422, "Search is limited to 2000 characters.")
        return store.search(q, limit=15) if q.strip() else store.cases()

    @app.get("/")
    def index():
        return FileResponse(PACKAGE / "static" / "index.html")

    @app.get("/docs", include_in_schema=False)
    def docs():
        # Self-contained API reference: no CDN requests or inline scripts required.
        return FileResponse(PACKAGE / "static" / "docs.html")

    app.mount("/static", StaticFiles(directory=PACKAGE / "static"), name="static")
    return app


app = create_app()
