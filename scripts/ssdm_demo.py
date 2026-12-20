"""Demostrador local sin credenciales reales. Solo escucha en loopback."""

import asyncio
import base64
import json
import os
import secrets
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from scripts.ssdm_fixture import advance, message
from sentinelnutri.ssdm.api import install


def create_demo():
    password = secrets.token_urlsafe()
    os.environ.update(
        SSDM_USERS=json.dumps({"demo": password}),
        SSDM_WORKER_KEY=secrets.token_urlsafe(36),
        SSDM_MODEL="Ensayo controlado",
    )

    @asynccontextmanager
    async def lifespan(app):
        async def poll():
            while True:
                job = await asyncio.to_thread(store.claim)
                if job:
                    await asyncio.sleep(0.65)
                    await asyncio.to_thread(store.result, message(job))
                else:
                    await asyncio.sleep(1)

        task = asyncio.create_task(poll())
        try:
            yield
        finally:
            task.cancel()

    app = FastAPI(lifespan=lifespan)
    install(app, "sqlite:///data/ssdm_preview.db")
    store = app.state.ssdm
    if not store.history("demo", 0, 1):
        for scenario in ("pendiente", "consenso"):
            store.create("demo", scenario, "auto")
            advance(store, scenario)

    @app.middleware("http")
    async def local(request: Request, call_next):
        if (
            request.url.path.startswith("/internal")
            or request.headers.get("sec-fetch-site") == "cross-site"
            and request.method != "GET"
        ):
            return Response(status_code=403)
        if request.url.path == "/api/ssdm/v1/health":
            return JSONResponse(
                {
                    "api": True,
                    "replay": True,
                    "database": "SQLite",
                    "generate": True,
                    "n8n": False,
                    "ollama": False,
                    "supervisor": False,
                    "fixture": True,
                    "dashboard": "http://127.0.0.1:8501",
                }
            )
        request.scope["headers"] = [
            (k, v) for k, v in request.scope["headers"] if k != b"authorization"
        ] + [(b"authorization", b"Basic " + base64.b64encode(("demo:" + password).encode()))]
        return await call_next(request)

    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])
    return app


if __name__ == "__main__":
    if not Path("sala6/dist/index.html").exists():
        raise SystemExit("Compila sala6 con npm run build")
    uvicorn.run(create_demo(), host="127.0.0.1", port=8066)
