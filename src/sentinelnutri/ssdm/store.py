"""Transacciones cortas. Ninguna conexión permanece abierta durante una inferencia."""

import json
import time
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4

from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import create_engine, text

from .contracts import ACTORS, Evaluation
from .engine import CASE, VERSION, candidate, index, request, schedule, validate


def decode(x):
    return json.loads(x) if isinstance(x, str) else x


def actions(s):
    if s.get("stop"):
        return []
    return {
        "running": ["pause", "cancel"],
        "waiting": ["next", "cancel"],
        "paused": ["resume", "cancel"],
        "error": ["retry", "cancel"],
        "review": ["retry", "cancel"],
        "insufficient": ["resume", "cancel"],  # Ejecuciones anteriores a la continuidad de O1.
    }.get(s["status"], [])


def snapshot(s):
    public = {k: v for k, v in s.items() if k not in {"lease", "until", "repair", "stop"}}
    public.update(actions=actions(s), busy=bool(s.get("lease")), stopping=s.get("stop"))
    return public


def write_event(c, s, event, **details):
    s["revision"] += 1
    payload = dict(seq=s["revision"], type=event, snapshot=snapshot(s), **details)
    c.execute(
        text("UPDATE ssdm.runs SET state=:state WHERE id=:id"),
        {"state": json.dumps(s), "id": s["id"]},
    )
    c.execute(
        text("INSERT INTO ssdm.events VALUES (:id,:n,:p)"),
        {"id": s["id"], "n": s["revision"], "p": json.dumps(payload)},
    )


def load(c, rid, owner=None):
    sql = "SELECT state FROM ssdm.runs WHERE id=:id"
    if owner is not None:
        sql += " AND owner_id=:owner"
    state = c.scalar(text(sql), {"id": rid, "owner": owner})
    if not state:
        raise HTTPException(404, "Simulación no encontrada")
    return decode(state)


def records(c, rid):
    return [
        decode(x)
        for x in c.scalars(
            text("SELECT result FROM ssdm.operations WHERE run_id=:id ORDER BY seq"), {"id": rid}
        )
    ]


def save(c, s, item):
    c.execute(
        text("INSERT INTO ssdm.operations VALUES (:id,:key,:n,:item)"),
        {"id": s["id"], "key": item["key"], "n": item["seq"], "item": json.dumps(item)},
    )


def finish_stop(s):
    if (stop := s.pop("stop", None)) and (
        s["status"] not in ("validated", "pending", "review", "error") or stop == "cancelled"
    ):
        s["status"] = stop


class Store:
    def __init__(self, url, model="llama3.2"):
        self.model = model
        self.db = create_engine(url, pool_pre_ping=True)
        self.pg = self.db.dialect.name == "postgresql"
        sql = (Path(__file__).resolve().parents[3] / "database/migrations/V4__ssdm.sql").read_text(
            encoding="utf8"
        )
        if not self.pg:
            # SQLite mantiene el mismo SQL mediante una base adjunta por conexión.
            from sqlalchemy import event

            file = self.db.url.database
            if not file or file == ":memory:":
                raise ValueError("SSDM requiere SQLite en archivo o PostgreSQL")

            @event.listens_for(self.db, "connect")
            def attach(dbapi, rec):
                dbapi.execute("ATTACH DATABASE ? AS ssdm", (file + ".ssdm.db",))
                dbapi.execute("PRAGMA busy_timeout=10000")
                dbapi.execute("PRAGMA foreign_keys=ON")

            sql = sql.replace("REFERENCES ssdm.runs", "REFERENCES runs")
            sql = (
                sql.replace("CREATE SCHEMA IF NOT EXISTS ssdm;", "")
                .replace("UUID", "TEXT")
                .replace("JSONB", "TEXT")
            )
        with self.db.begin() as c:
            for stmt in sql.split(";"):
                if stmt.strip():
                    c.execute(text(stmt))

    @contextmanager
    def lock(self):
        with self.db.begin() as c:
            c.execute(text("UPDATE ssdm.queue SET busy_until=busy_until WHERE id=1"))
            yield c

    def create(self, owner, idem, mode):
        with self.lock() as c:
            old = c.scalar(
                text("SELECT state FROM ssdm.runs WHERE owner_id=:o AND idem=:i"),
                {"o": owner, "i": idem},
            )
            if old:
                s = decode(old)
                if mode != s["mode"]:
                    raise HTTPException(409, "Clave reutilizada con otro modo")
                return snapshot(s)
            s = dict(
                id=str(uuid4()),
                mode=mode,
                status="running",
                created=time.time(),
                case=CASE,
                revision=0,
                simulated=True,
                version=VERSION,
                model=self.model,
                count=0,
                attempt=0,
                **schedule([]),
            )
            c.execute(
                text("INSERT INTO ssdm.runs VALUES (:id,:o,:i,:t,'{}')"),
                {"id": s["id"], "o": owner, "i": idem, "t": s["created"]},
            )
            write_event(c, s, "created")
            return snapshot(s)

    def history(self, owner, offset, limit):
        with self.db.connect() as c:
            return [
                snapshot(decode(x))
                for x in c.scalars(
                    text(
                        "SELECT state FROM ssdm.runs WHERE owner_id=:o ORDER BY created DESC LIMIT :l OFFSET :p"
                    ),
                    {"o": owner, "p": offset, "l": limit},
                )
            ]

    def read(self, rid, owner, with_records=False):
        with self.db.connect() as c:
            state = snapshot(load(c, rid, owner))
            return (state, records(c, rid)) if with_records else state

    def events(self, rid, owner, after, limit):
        with self.db.connect() as c:
            load(c, rid, owner)
            return [
                decode(x)
                for x in c.scalars(
                    text(
                        "SELECT payload FROM ssdm.events WHERE run_id=:id AND seq>:n ORDER BY seq LIMIT :l"
                    ),
                    {"id": rid, "n": after, "l": limit},
                )
            ]

    def action(self, rid, owner, action, revision):
        with self.lock() as c:
            s = load(c, rid, owner)
            if revision != s["revision"] or action not in actions(s):
                raise HTTPException(409, "Acción inválida o revisión desactualizada")
            goal = {"cancel": "cancelled", "pause": "paused"}.get(action, "running")
            if s["status"] == "insufficient" and action == "resume":
                # El tercer turno ya está confirmado. No volver a reclamar su clave.
                items = records(c, rid)
                s.setdefault("gaps", {})[s["actor"]] = index(items)[s["key"]]["faltantes"]
                s["count"] += 1
                s.pop("error", None)
                nxt = schedule(items)
                if s["mode"] == "demo" and nxt["stage"] != s["stage"]:
                    goal = "waiting"
                s.update(nxt)
            if s.get("lease"):
                s["stop"] = goal
            else:
                s["status"] = goal
            if action == "retry":
                s["attempt"] = 0
                s.pop("error", None)
            write_event(c, s, action)
            return snapshot(s)

    def priority(self):
        with self.lock() as c:
            c.execute(
                text("UPDATE ssdm.queue SET busy_until=:t WHERE id=1"), {"t": time.time() + 90}
            )

    def claim(self):
        with self.lock() as c:
            now = time.time()
            if c.scalar(text("SELECT busy_until FROM ssdm.queue")) > now:
                return {}
            states = [
                decode(x) for x in c.scalars(text("SELECT state FROM ssdm.runs ORDER BY created"))
            ]
            if any(s.get("until", 0) > now for s in states):
                return {}
            for s in states:
                if s["status"] != "running":
                    continue
                if s.pop("lease", None):
                    s.pop("until", None)
                    finish_stop(s)
                    write_event(c, s, "lease.expired")
                    if s["status"] != "running":
                        continue
                data = index(records(c, s["id"]))
                s.update(lease=str(uuid4()), until=now + 900)
                write_event(c, s, "claimed")
                evaluation = Evaluation.model_json_schema()
                evaluation["properties"]["motivo"]["maxLength"] = 160
                return {
                    "run_id": s["id"],
                    "key": s["key"],
                    "lease": s["lease"],
                    "agent": s["agent"],
                    "kind": s["kind"],
                    "body": request(s, data, s["model"], s.get("repair")),
                    "evaluation": evaluation,
                }
            return {}

    def result(self, msg):
        with self.lock() as c:
            s = load(c, msg.run_id)
            items = records(c, msg.run_id)
            if msg.key in index(items):
                return {"reused": True}
            if msg.key != s["key"] or msg.lease != s.get("lease"):
                raise HTTPException(409, "Reserva vencida")
            s.pop("lease")
            s.pop("until")
            if msg.failed and not msg.invalid_json:
                s.update(
                    status="error", error="Inferencia interrumpida. Verifica Ollama y reintenta."
                )
                finish_stop(s)
                write_event(c, s, "failed")
                return snapshot(s)
            data = index(items)
            try:
                if msg.invalid_json:
                    raise ValueError(f"{msg.invalid_json}: JSON inválido, se requiere un objeto")
                content = validate(s, data, msg.content, msg.evaluation)
            except (ValueError, ValidationError) as exc:
                if isinstance(exc, ValidationError):
                    error = " | ".join(
                        ".".join(map(str, e["loc"])) + " " + e["type"] for e in exc.errors()[:6]
                    )
                else:
                    error = str(exc)[:1000]
                s["attempt"] += 1
                s["error"] = error
                s["repair"] = {"fallo": error}
                # Solo se remite el elemento afectado, nunca otros borradores.
                path = error.split(".")
                if (
                    len(path) > 1
                    and path[0] in ("nodes", "edges")
                    and path[1].split(":")[0].isdigit()
                ):
                    i = int(path[1].split(":")[0])
                    part = msg.content.get(path[0], [])
                    if isinstance(part, list) and i < len(part):
                        s["repair"]["elemento"] = part[i]
                if s["attempt"] >= 3:
                    s["status"] = "review"
                finish_stop(s)
                write_event(
                    c, s, "rejected", error=error, draft=msg.content, execution=msg.execution
                )
                return {"detail": error, "status": s["status"]}
            meta = {
                k: s[k]
                for k in ("key", "stage", "kind", "actor", "number", "agent", "version", "model")
            }
            obj = dict(
                **meta,
                content=content,
                seq=s["revision"] + 1,
                execution=msg.execution,
                evaluator=msg.evaluation["motivo"],
                inputs=origins(s, items),
            )
            save(c, s, obj)
            items.append(obj)
            for field in ("error", "repair"):
                s.pop(field, None)
            s["attempt"] = 0
            if s["kind"] == "01" and s["number"] == 3 and content["faltantes"]:
                s.setdefault("gaps", {})[s["actor"]] = content["faltantes"]
            if s["kind"] in ("02", "03", "04", "05", "06", "07", "08") or (
                s["kind"] == "01" and (not content["faltantes"] or s["number"] == 3)
            ):
                s["count"] += 1
            nxt = schedule(items)
            if isinstance(nxt, str):
                s.update(status=nxt, completed=10)
                if s.get("stop") == "cancelled":
                    s["status"] = "cancelled"
                elif nxt == "validated":
                    final = dict(
                        obj,
                        key="09::1",
                        kind="09",
                        actor="",
                        agent=8,
                        seq=obj["seq"] + 1,
                        inputs=[f"voto:{a}:{s['number']}" for a in ACTORS]
                        + [model_key(s["number"])],
                        evaluator="Diez conformidades vigentes, cero observaciones.",
                        content=candidate(data, s["number"]),
                    )
                    s["status"] = "running"
                    write_event(c, s, "vote.saved", key=obj["key"])
                    s.update(
                        count=s["count"] + 1, status="validated", kind="09", actor="", key="09::1"
                    )
                    save(c, s, final)
                    obj = final
            else:
                if s["mode"] == "demo" and nxt["stage"] != s["stage"]:
                    s["status"] = "waiting"
                s.update(nxt)
            finish_stop(s)
            write_event(c, s, "saved", key=obj["key"])
            return snapshot(s)


def model_key(n):
    return "08::1" if n == 1 else f"revision::{n - 1}"


def origins(s, items):
    k = s["kind"]
    if k == "00":
        return ["catálogo v1"]
    if k == "analista":
        return ["base::1"]
    if k == "voto":
        return [model_key(s["number"])] + [
            r["key"] for r in items if r["actor"] == s["actor"] and r["kind"] in ("01", "voto")
        ]
    if s["actor"]:
        return ["00::1"] + [r["key"] for r in items if r["actor"] == s["actor"]]
    deps = {
        "07": ["04", "06"],
        "base": ["07"],
        "independiente": ["analista", "base"],
        "08": ["07", "base", "independiente"],
    }
    if k in deps:
        return [r["key"] for r in items if r["kind"] in deps[k]]
    return [model_key(s["number"])] + [
        r["key"] for r in items if r["kind"] == "voto" and r["number"] == s["number"]
    ]
