"""FastAPI entrypoint. The Spring Boot backend is the only intended caller."""
from __future__ import annotations

import logging
import secrets
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Header, HTTPException

from .config import Settings
from .graph import analyze, build_graph
from .llm import build_gateway
from .models import AnalyzeRequest, AnalyzeResponse
from .rag import PolicyIndex

log = logging.getLogger("agent")
logging.basicConfig(level=logging.INFO)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.index = PolicyIndex(settings.data_dir / "policies", settings.data_dir / "criteria")
        app.state.gateway = build_gateway(settings)
        app.state.graph = build_graph(app.state.index, app.state.gateway, settings)
        log.info("agent ready: %d policy chunks, provider=%s", len(app.state.index.chunks), app.state.gateway.info["provider"])
        yield

    app = FastAPI(title="PolicyPilot Agent", version="1.0.0", lifespan=lifespan)

    def require_key(x_api_key: str = Header(default="")):
        if not secrets.compare_digest(x_api_key, settings.api_key):
            raise HTTPException(status_code=401, detail="invalid api key")

    @app.get("/health")
    def health():
        return {"status": "ok", "provider": app.state.gateway.info, "policies": len(app.state.index.policies),
                "chunks": len(app.state.index.chunks)}

    @app.post("/v1/analyze", response_model=AnalyzeResponse, dependencies=[Depends(require_key)])
    def analyze_endpoint(req: AnalyzeRequest):
        # Log ids and outcomes only. Clinical notes are never written to logs.
        result = analyze(req, app.state.index, app.state.gateway, app.state.graph)
        log.info("analyzed request=%s cpt=%s rec=%s guardrails_passed=%s", req.requestId, req.cpt,
                 result.recommendation, result.guardrails.passed)
        return result

    return app


app = create_app()
