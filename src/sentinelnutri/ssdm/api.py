"""Frontera de usuario y canal privado del supervisor SSDM."""

import asyncio
import json
import os
import secrets
import time
from ipaddress import ip_address, ip_network
from pathlib import Path
from typing import Literal
from uuid import UUID

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException, Query, Request, Response
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool

from .engine import index, profiles
from .exports import export
from .store import Store


class Start(BaseModel):
    mode: Literal["demo", "auto"] = "demo"


class Action(BaseModel):
    action: Literal["next", "pause", "resume", "cancel", "retry"]
    revision: int


class Result(BaseModel):
    run_id: str
    key: str
    lease: str
    execution: str = Field(min_length=1, max_length=120)
    content: dict = Field(default_factory=dict)
    evaluation: dict = Field(default_factory=dict)
    failed: bool = False
    invalid_json: Literal["content", "evaluation"] | None = None

    @field_validator("run_id", "lease")
    @classmethod
    def valid_uuid(cls, value):
        return str(UUID(value))


def install(api, database_url):
    users = json.loads(os.environ["SSDM_USERS"])
    secret = os.getenv("SSDM_WORKER_KEY", "")
    if (
        len(secret.strip()) < 24
        or not secret.isascii()
        or not secret.isprintable()
        or not isinstance(users, dict)
        or not users
        or any(
            not name.strip()
            or ":" in name
            or not name.isascii()
            or not name.isprintable()
            or not isinstance(password, str)
            or not password.strip()
            or not password.isascii()
            or password == secret
            for name, password in users.items()
        )
    ):
        raise ValueError("Configura credenciales independientes para SSDM")
    nets = [
        ip_network(x.strip())
        for x in os.getenv("SSDM_WORKER_CIDRS", "127.0.0.1/32,::1/128").split(",")
    ]
    store = Store(database_url, os.getenv("SSDM_MODEL", "llama3.2"))
    api.state.ssdm = store
    auth = HTTPBasic()

    basic = Depends(auth)

    def user(creds: HTTPBasicCredentials = basic):
        if creds.username not in users or not secrets.compare_digest(
            users[creds.username].encode(), creds.password.encode()
        ):
            raise HTTPException(401, "Acceso denegado", headers={"WWW-Authenticate": "Basic"})
        return creds.username

    def worker(request: Request, x_ssdm_key: str = Header(default="")):
        try:
            local = any(ip_address(request.client.host) in net for net in nets)
        except ValueError:
            local = False
        if not local or not secrets.compare_digest(secret.encode(), x_ssdm_key.encode()):
            raise HTTPException(403, "Canal privado")

    internal = APIRouter(
        prefix="/internal/ssdm", dependencies=[Depends(worker)], include_in_schema=False
    )
    router = APIRouter(prefix="/api/ssdm/v1", tags=["Sala 6"])
    last_claim = 0.0

    @internal.post("/claim")
    def claim():
        nonlocal last_claim
        last_claim = time.monotonic()
        return store.claim()

    @internal.post("/result")
    def result(msg: Result):
        value = store.result(msg)
        if "detail" in value:
            raise HTTPException(422, value["detail"])
        return value

    current_user = Depends(user)

    @router.get("/health")
    async def health(owner=current_user):
        async def probe(url, model=False):
            try:
                async with httpx.AsyncClient(timeout=2, trust_env=False) as client:
                    response = await client.get(url)
                    if not response.is_success:
                        return False
                    if not model:
                        return True
                    return any(
                        i["name"] in {store.model, store.model + ":latest"}
                        for i in response.json()["models"]
                    )
            except (httpx.HTTPError, ValueError, KeyError):
                return False

        n8n, ollama = await asyncio.gather(
            probe(os.getenv("SSDM_N8N_URL", "http://n8n:5678") + "/healthz"),
            probe(
                os.getenv("OLLAMA_BASE_URL", "http://host.docker.internal:11434") + "/api/tags",
                True,
            ),
        )
        try:
            with store.db.connect() as c:
                c.execute(text("SELECT 1 FROM ssdm.queue"))
            db = True
        except SQLAlchemyError:
            db = False
        active = bool(last_claim and time.monotonic() - last_claim < 90)
        return {
            "api": True,
            "database": "PostgreSQL" if store.pg else "SQLite",
            "replay": db,
            "n8n": n8n,
            "ollama": ollama,
            "supervisor": active,
            "generate": db and n8n and ollama and active,
            "dashboard": os.getenv("SSDM_DASHBOARD_URL", "http://localhost:8501"),
        }

    @router.post("/runs", status_code=202)
    def create(
        req: Start, idempotency_key: str = Header(min_length=1, max_length=120), owner=current_user
    ):
        return store.create(owner, idempotency_key, req.mode)

    @router.get("/runs")
    def history(
        offset: int = Query(0, ge=0), limit: int = Query(25, ge=1, le=100), owner=current_user
    ):
        return store.history(owner, offset, limit)

    def rid(id: UUID):
        return str(id)

    run_id = Depends(rid)

    @router.get("/runs/{id}")
    def get(run=run_id, owner=current_user):
        return store.read(run, owner)

    @router.post("/runs/{id}/actions")
    def action(req: Action, run=run_id, owner=current_user):
        return store.action(run, owner, req.action, req.revision)

    @router.get("/runs/{id}/events")
    def events(
        request: Request,
        run=run_id,
        owner=current_user,
        after: int = 0,
        last_event_id: int = Header(default=0),
    ):
        store.read(run, owner)

        async def generate():
            pos = max(after, last_event_id)
            while not await request.is_disconnected():
                batch = await run_in_threadpool(store.events, run, owner, pos, 100)
                for item in batch:
                    pos = item["seq"]
                    yield f"id: {pos}\ndata: {json.dumps(item)}\n\n"
                if not batch:
                    yield ": keepalive\n\n"
                    await asyncio.sleep(2)

        return StreamingResponse(
            generate(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
        )

    @router.get("/runs/{id}/replay")
    def replay(
        run=run_id, owner=current_user, after: int = 0, limit: int = Query(100, ge=1, le=500)
    ):
        return store.events(run, owner, after, limit)

    @router.get("/runs/{id}/actors")
    def actors(run=run_id, owner=current_user):
        return profiles(index(store.read(run, owner, True)[1]))

    @router.get("/runs/{id}/artifacts")
    def artifacts(
        run=run_id, owner=current_user, kind: str = "", actor: str = "", version: int = 0
    ):
        return [
            x
            for x in store.read(run, owner, True)[1]
            if (not kind or kind == x["kind"])
            and (not actor or actor == x["actor"])
            and (not version or version == x["number"])
        ]

    @router.get("/runs/{id}/reviews")
    def reviews(run=run_id, owner=current_user):
        state, items = store.read(run, owner, True)
        return [
            dict(x, current=x["kind"] == "voto" and x["number"] == state["number"])
            for x in items
            if x["kind"] in ("voto", "revision")
        ]

    @router.get("/runs/{id}/exports/{fmt}")
    def download(
        fmt: Literal["pdf", "xlsx", "svg", "png"],
        model: str = "",
        run=run_id,
        owner=current_user,
    ):
        state, items = store.read(run, owner, True)
        content, mime = export(state, items, fmt, model)
        suffix = model.replace(":", "-") if fmt in ("svg", "png") else "informe"
        return Response(
            content,
            media_type=mime,
            headers={
                "Content-Disposition": f'attachment; filename="SSDM-{run}-{suffix}.{fmt}"',
                "Cache-Control": "no-store",
            },
        )

    api.include_router(internal)
    api.include_router(router)
    path = Path(__file__).resolve().parents[3] / "sala6/dist"
    if path.is_dir():
        api.mount("/sala6", StaticFiles(directory=path, html=True), name="sala6")
