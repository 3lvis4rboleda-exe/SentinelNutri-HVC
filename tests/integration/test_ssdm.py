"""Pruebas sin LLM, red externa, cuentas ni alertas."""

import json
import subprocess
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from io import BytesIO
from itertools import pairwise

import httpx
import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from openpyxl import load_workbook

from scripts.ssdm_fixture import advance, message
from scripts.ssdm_workflows import OUT, build
from sentinelnutri.ssdm.api import Result, install
from sentinelnutri.ssdm.contracts import ACTORS, dependencies
from sentinelnutri.ssdm.engine import context, index, profiles, request, validate
from sentinelnutri.ssdm.exports import export
from sentinelnutri.ssdm.graphs import revision_changes
from sentinelnutri.ssdm.store import Store, load, write_event


@pytest.fixture
def store(tmp_path):
    return Store("sqlite:///" + str(tmp_path / "ssdm.db"), "controlado")


def test_create_app_sqlite_ssdm_health(tmp_path, monkeypatch):
    from sentinelnutri.interfaces.api.main import create_app

    async def offline_probe(self, url):
        return httpx.Response(503)

    monkeypatch.setattr(httpx.AsyncClient, "get", offline_probe)
    monkeypatch.setenv("SSDM_USERS", json.dumps({"ensayo": "local"}))
    monkeypatch.setenv("SSDM_WORKER_KEY", "local" * 6)
    monkeypatch.setenv("SSDM_WORKER_CIDRS", "127.0.0.1/32")
    app = create_app("sqlite:///" + str(tmp_path / "msv.db"))
    url = "/api/ssdm/v1/health"
    with TestClient(app) as client:
        assert client.get(url).status_code == 401
        response = client.get(url, auth=("ensayo", "local"))
        assert response.status_code == 200
        assert response.json()["database"] == "SQLite"
        assert response.json()["replay"] is True


def test_access_and_actions(tmp_path, monkeypatch):
    monkeypatch.setenv("SSDM_USERS", json.dumps({"a": "uno", "b": "dos"}))
    monkeypatch.setenv("SSDM_WORKER_KEY", "local" * 6)
    app = FastAPI()
    install(app, "sqlite:///" + str(tmp_path / "test.db"))
    url = "/api/ssdm/v1/runs"
    with TestClient(app, client=("127.0.0.1", 3333)) as client:
        assert client.get(url).status_code == 401
        client.auth = ("a", "uno")

        def start():
            return client.post(url, json={}, headers={"Idempotency-Key": "nueva"})

        res = start()
        assert res.status_code == 202
        assert start().json() == res.json()
        path = url + "/" + res.json()["id"]
        assert client.post("/internal/ssdm/claim").status_code == 403
        head = {"X-SSDM-Key": "local" * 6}
        job = client.post("/internal/ssdm/claim", headers=head).json()
        msg = message(job).model_dump()
        assert client.post("/internal/ssdm/result", headers=head, json=msg).status_code == 200
        assert client.post("/internal/ssdm/result", headers=head, json=msg).json() == {
            "reused": True
        }
        assert len(client.get(path + "/actors").json()) == 10
        status = client.get(path).json()
        assert status["status"] == "waiting"
        assert len(client.get(path + "/replay?after=1").json()) == 2
        assert client.get(path).json() == status
        action = {"action": "next", "revision": status["revision"]}
        assert client.post(path + "/actions", json=action).status_code == 200
        assert client.post(path + "/actions", json=action).status_code == 409
        client.auth = ("b", "dos")
        assert client.get(url).json() == []
        for sub in (
            "",
            "/actors",
            "/events",
            "/replay",
            "/artifacts",
            "/reviews",
            "/exports/pdf",
            "/exports/svg",
        ):
            assert client.get(path + sub).status_code == 404


def test_recovery(store, monkeypatch):
    run = store.create("a", "x", "auto")
    with ThreadPoolExecutor(4) as pool:
        jobs = [j for j in pool.map(lambda _: store.claim(), range(4)) if j]
    assert len(jobs) == 1
    import time

    now = time.time()
    monkeypatch.setattr(time, "time", lambda: now + 901)
    new = Store(str(store.db.url))
    job = new.claim()
    assert job["key"] == jobs[0]["key"] and job["lease"] != jobs[0]["lease"]
    with pytest.raises(HTTPException):
        new.result(message(jobs[0]))
    msg = message(job)
    msg.failed = True
    state = new.result(msg)
    assert state["status"] == "error"
    new.action(run["id"], "a", "retry", state["revision"])
    job = new.claim()
    new.action(run["id"], "a", "pause", new.read(run["id"], "a")["revision"])
    state = new.result(message(job))
    assert state["status"] == "paused" and not new.claim()
    state = new.action(run["id"], "a", "resume", state["revision"])
    new.priority()
    assert not new.claim()
    assert new.action(run["id"], "a", "cancel", state["revision"])["status"] == "cancelled"


def test_insufficient(store):
    r = store.create("a", "1", "auto")
    for _ in range(4):
        store.result(message(store.claim(), "insuficiente"))
    s, items = store.read(r["id"], "a", True)
    assert s["status"] == "running" and s["key"] == "01:STK-02:1"
    assert s["gaps"] == {"STK-01": ["cambio"]}
    assert len(items) == 4 and s["count"] == 1
    assert items[1]["content"]["pregunta"] == items[0]["content"]["pregunta"]
    assert items[2]["content"]["pregunta"] == items[1]["content"]["repregunta"]
    for _ in range(27):
        store.result(message(store.claim(), "insuficiente"))
    s, items = store.read(r["id"], "a", True)
    assert s["key"] == "02:STK-01:1" and s["count"] == 10
    assert set(s["gaps"]) == set(ACTORS) and len(items) == 31
    ctx = json.loads(store.claim()["body"]["prompt"])
    assert ctx["turnos"]["T3"]["faltantes"] == ["cambio"]


def test_legacy_insufficient_resume(store):
    rid = store.create("a", "legacy", "auto")["id"]
    for _ in range(4):
        store.result(message(store.claim(), "insuficiente"))
    with store.lock() as conn:
        state = load(conn, rid)
        state.pop("gaps")
        state.update(
            status="insufficient",
            actor="STK-01",
            key="01:STK-01:3",
            number=3,
            count=0,
            completed=0,
            error="Información insuficiente",
        )
        write_event(conn, state, "saved")
    resumed = store.action(rid, "a", "resume", state["revision"])
    assert resumed["count"] == 1 and "error" not in resumed
    assert resumed["gaps"] == {"STK-01": ["cambio"]}
    assert store.claim()["key"] == "01:STK-02:1"


def test_interviewer_fills_question_but_never_actor_evidence(store):
    rid = store.create("a", "question", "auto")["id"]
    store.result(message(store.claim()))
    first = message(store.claim())
    first.content.update(faltantes=["cambio", "cambio"], repregunta="")
    store.result(first)
    _, items = store.read(rid, "a", True)
    saved = items[-1]["content"]
    assert saved["respuesta"] == first.content["respuesta"]
    assert saved["faltantes"] == ["cambio"]
    following = store.claim()
    assert following["key"] == "01:STK-01:2"
    question = json.loads(following["body"]["prompt"])["pregunta"]
    assert question == saved["repregunta"] and "cambio" in question
    assert following["body"]["options"]["num_predict"] == 800
    assert following["body"]["keep_alive"] == "15m"


def test_activity_is_shared_by_system_and_definition(store):
    rid = store.create("a", "activity", "auto")["id"]
    while (job := store.claim())["kind"] != "03":
        store.result(message(job))
    fields = job["body"]["format"]["properties"]
    assert "canalizar" in fields["verbo"]["enum"] and "participa" not in fields["verbo"]["enum"]
    answer = message(job)
    answer.content = {
        "verbo": "canalizar",
        "objeto": "alertas distritales",
        "contexto": "En la GRDS",
    }
    assert store.result(answer)["count"] == 21
    while (job := store.claim())["kind"] != "04":
        store.result(message(job))
    answer = message(job)
    answer.content.pop("definicion")
    answer.content["consecuencia"] = "La decisión se demora."
    assert store.result(answer)["count"] == 31
    data = index(store.read(rid, "a", True)[1])
    assert "canalizar alertas distritales" in data["03:STK-01:1"]["sistema"]
    assert "canalizar alertas distritales" in data["04:STK-01:1"]["definicion"]
    assert "La decisión se demora." in data["04:STK-01:1"]["definicion"]


@pytest.mark.parametrize(
    "users,secret,cidrs",
    [
        ("{incompleto", "x" * 30, "127.0.0.1/32"),
        ('["usuario"]', "x" * 30, "127.0.0.1/32"),
        ('{"a":42}', "x" * 30, "127.0.0.1/32"),
        ('{"a":"reservada"}', None, "127.0.0.1/32"),
        ('{"a":"reservada"}', "breve", "127.0.0.1/32"),
        ('{"a":"reservada"}', "x" * 30, "red-no-valida"),
    ],
)
def test_invalid_config_keeps_msv_alive(monkeypatch, tmp_path, caplog, users, secret, cidrs):
    from sentinelnutri.interfaces.api.main import create_app

    monkeypatch.setenv("SSDM_USERS", users)
    monkeypatch.delenv("SSDM_WORKER_KEY", raising=False)
    if secret is not None:
        monkeypatch.setenv("SSDM_WORKER_KEY", secret)
    monkeypatch.setenv("SSDM_WORKER_CIDRS", cidrs)
    app = create_app("sqlite:///" + str(tmp_path / "msv.db"))
    assert not hasattr(app.state, "ssdm")
    with TestClient(app) as client:
        assert client.get("/health").json()["status"] == "OK"
        assert client.get("/api/ssdm/v1/health").status_code == 404
        assert client.post("/internal/ssdm/claim").status_code == 404
        assert client.get("/sala6/").status_code == 404
    assert "Sala 6 desactivada" in caplog.text
    assert "reservada" not in caplog.text and cidrs not in caplog.text


def test_n8n_evaluation_budget(store):
    store.create("a", "limits", "auto")
    store.result(message(store.claim()))
    job = store.claim()
    flow = json.loads((OUT / "10_ssdm_00.json").read_text(encoding="utf8"))
    node = next(n for n in flow["nodes"] if n["name"] == "Preparar evaluación")
    js = """
const {expr, job}=JSON.parse(require('fs').readFileSync(0,'utf8'));
const result=new Function('$','$json','return ('+expr+')')(
    ()=>({first:()=>({json:job})}),{response:'{}'});
console.log(JSON.stringify(result.body.options));
"""
    args = json.dumps({"expr": node["parameters"]["jsonOutput"][3:-2], "job": job})
    options = json.loads(subprocess.check_output(["node", "-e", js], input=args.encode()))
    assert options == {**job["body"]["options"], "num_predict": 600}


def test_n8n_invalid_json_consumes_attempt(tmp_path, monkeypatch):
    """Ejecutar el JS exportado de SSDM-00 y enviar su cuerpo real a FastAPI."""
    monkeypatch.setenv("SSDM_USERS", json.dumps({"a": "uno"}))
    monkeypatch.setenv("SSDM_WORKER_KEY", "local" * 6)
    app = FastAPI()
    install(app, "sqlite:///" + str(tmp_path / "jobs.db"))
    store = app.state.ssdm
    rid = store.create("a", "new", "auto")["id"]
    flow = json.loads((OUT / "10_ssdm_00.json").read_text(encoding="utf8"))
    nodes = {n["name"]: n["parameters"] for n in flow["nodes"]}
    js = """
const {nodes,job,agent,review}=JSON.parse(require('fs').readFileSync(0,'utf8'));
const parse=(name,input)=>new Function('$input',nodes[name].jsCode)({first:()=>({json:input})})[0].json;
const p=parse("Leer producto",agent);
const r=p.content ? parse("Leer evaluación",review) : p;
const expr=nodes.Confirmar.jsonBody.slice(3,-2);
const out=new Function('$','$json','$execution','return ('+expr+')')(
  name=>({first:()=>({json:name==='Reservar'?job:p})}),r,{id:123});
console.log(JSON.stringify(out));
"""
    assert flow["connections"]["Hay respuesta"]["main"][1][0]["node"] == "Confirmar"
    with TestClient(app, client=("127.0.0.1", 1234)) as client:
        client.headers["X-SSDM-Key"] = "local" * 6
        for attempt, (agent, review, source) in enumerate(
            [
                ('{"truncado":', "{}", "content"),
                ('{"ok":true}', "sin JSON", "evaluation"),
                ("[]", "{}", "content"),
            ],
            1,
        ):
            job = client.post("/internal/ssdm/claim").json()
            body = json.dumps(
                {
                    "nodes": nodes,
                    "job": job,
                    "agent": {"response": agent},
                    "review": {"response": review},
                }
            )
            value = json.loads(subprocess.check_output(["node", "-e", js], input=body.encode()))
            assert value["invalid_json"] == source and not value["failed"]
            res = client.post("/internal/ssdm/result", json=value)
            assert res.status_code == 422 and "JSON inválido" in res.json()["detail"]
            state = store.read(rid, "a")
            assert state["attempt"] == attempt and not state["busy"]
            assert state["status"] == ("review" if attempt == 3 else "running")
        assert not store.claim()


def test_graph_repair_and_isolation(store):
    r = store.create("a", "2", "auto")
    while (j := store.claim())["kind"] != "06":
        if j["key"] == "02:STK-02:1":
            assert "STK-01" not in j["body"]["prompt"]
        store.result(message(j))
    ctx = json.loads(j["body"]["prompt"])
    assert ctx["perfil"]["actor"] == "STK-01"
    assert set(ctx) == {"perfil", "O2", "O3", "O4", "O5", "fuentes_permitidas"}
    for attempt in range(3):
        m = message(j)
        if attempt == 0:
            m.content["nodes"][2]["fuentes"] = ["STK-07"]
        elif attempt == 1:
            m.content["nodes"].pop()
        else:
            m.content["edges"][0]["origen"] = "desconocido"
        assert "detail" in store.result(m)
        j = store.claim()
        if j and attempt == 0:
            assert "elemento" in json.loads(j["body"]["prompt"])["correccion"]
    assert not j and store.read(r["id"], "a")["status"] == "review"
    assert store.events(r["id"], "a", 0, 500)[-1]["draft"]["nodes"]


@pytest.fixture
def revision_p1():
    labels = [
        "Recibir alertas",
        "Revisar datos",
        "Cotejar registros",
        "Derivar casos",
        "Evaluar estategias",
        "Archivar evidencias",
        "Coordinar alertas",
    ]
    keys = ["P1", "P2", "P3", "P4", "P5", "P6", "C"]
    model = {
        "descripcion": "Trámite de alertas",
        "nodes": [
            {
                "id": key,
                "tipo": "central" if key == "C" else "proceso",
                "texto": label,
                "fuentes": ["O7/" + key],
                "razon": "Trámite sectorial",
            }
            for key, label in zip(keys, labels, strict=True)
        ],
        "edges": [
            {"origen": a, "destino": b, "tipo": "dependencia", "razon": "Entrega del registro"}
            for a, b in pairwise(keys)
        ],
        "inputs": [{"nodo": "P1", "texto": "Alertas distritales"}],
        "outputs": [{"nodo": "C", "texto": "Casos derivados"}],
    }
    data = {"08::1": model, **{f"voto:{actor}:1": {"veredicto": "Valida"} for actor in ACTORS}}
    data["voto:STK-02:1"] = {"veredicto": "No valida", "elemento": "P1"}
    draft = deepcopy(model)
    draft["decisiones"] = [
        {"referencia": "STK-02", "decision": "aceptar", "razon": "Cambiar recepción"}
    ]

    def submit():
        return validate(
            {"kind": "revision", "actor": "", "number": 1},
            data,
            draft,
            {"acepta": True, "motivo": "Evaluación favorable"},
        )

    return data, draft, submit


def test_revision_guidance_and_retry_temperature(revision_p1):
    data, _, _ = revision_p1
    job = {"kind": "revision", "actor": "", "number": 1}
    targets = {
        "STK-02": ("C", "Coordinar alertas", "Incluir la coordinación distrital"),
        "STK-03": ("P2", "Revisar datos", "Contrastar dos fuentes"),
        "STK-04": ("C", "Coordinar alertas", "Precisar quién recibe la alerta"),
    }
    for actor, (element, _, proposal) in targets.items():
        data[f"voto:{actor}:1"] = {
            "veredicto": "No valida" if actor == "STK-02" else "Valida con cambios",
            "elemento": element,
            "propuesta": proposal,
        }
    original = deepcopy(data)
    repair = {"fallo": "decisiones.STK-02: modificar C o sus conexiones"}
    initial = request(job, data, "llama3.2")
    retry = request(job, data, "llama3.2", repair)
    for body in (initial, retry):
        objections = json.loads(body["prompt"])["observaciones"]
        assert objections.keys() == targets.keys()
        for actor, (element, text, proposal) in targets.items():
            assert objections[actor]["elemento"] == element
            assert element in initial["format"]["$defs"]["Actividades"]["required"]
            assert objections[actor]["actividad_actual"] == text
            assert objections[actor]["propuesta"] == proposal
    assert data == original
    assert json.loads(retry["prompt"])["correccion"]["fallo"] == repair["fallo"]
    assert "rechazar" in retry["system"] and "razón" in retry["system"]
    assert initial["options"]["temperature"] == 0.15
    assert retry["options"] == {**initial["options"], "temperature": 0.6}
    other = request({**job, "kind": "00"}, {}, "llama3.2", repair)
    assert other["options"]["temperature"] == 0.15


def test_revision_brief_keeps_rest_of_graph(revision_p1):
    data, _, _ = revision_p1
    data["voto:STK-03:1"] = {"veredicto": "No valida", "elemento": "P2"}
    job = {"kind": "revision", "actor": "", "number": 1}
    before = data["08::1"]
    brief = {
        "decisiones": {
            "STK-02": {"decision": "aceptar", "razon": "Precisar la recepción"},
            "STK-03": {"decision": "rechazar", "razon": "La entrevista no lo respalda"},
        },
        "actividades": {
            "P1": {"verbo": "derivar", "objeto": "alertas sin responsable", "razon": "Falta turno"},
            "P2": {"verbo": "omitir", "objeto": "otro dato", "razon": "Sin respaldo"},
        },
    }
    evaluation = {"acepta": True, "motivo": "Evaluación favorable"}
    result = validate(job, data, brief, evaluation)
    assert result["nodes"][0]["texto"] == "derivar alertas sin responsable"
    assert result["nodes"][0]["fuentes"] == before["nodes"][0]["fuentes"]
    assert result["nodes"][1:] == before["nodes"][1:]
    assert result["edges"] == before["edges"]
    assert result["cambios"].keys() == {"P1"}
    # Aceptar y copiar la actividad actual sigue siendo inválido.
    brief["decisiones"]["STK-03"]["decision"] = "aceptar"
    brief["actividades"]["P2"] = {"verbo": "revisar", "objeto": "datos", "razon": "Igual"}
    with pytest.raises(ValueError, match="STK-03.*P2"):
        validate(job, data, brief, evaluation)


def test_revision_removing_p2_and_renumbering_does_not_resolve_p6(revision_p1):
    data, draft, submit = revision_p1
    data["voto:STK-02:1"]["elemento"] = "P6"
    # P3…P6 pasan a P2…P5 y la cadena sigue terminando en la central.
    draft["nodes"].pop(1)
    for i, node in enumerate(draft["nodes"][:-1], 1):
        node["id"] = f"P{i}"
    draft["edges"].pop()
    draft["edges"][-1]["destino"] = "C"
    with pytest.raises(ValueError, match="STK-02.*P6"):
        submit()
    changes, affected = revision_changes(data["08::1"], draft)
    assert affected == {"P1", "P2", "P3"}
    assert changes["P2"]["despues"] == "Ausente"
    # La nueva P5 es la antigua P6. Una dependencia adicional sí la afecta.
    draft["edges"][0]["destino"] = "P5"
    assert "dependencias" in submit()["cambios"]


def test_revision_id_permutation_preserves_edges_and_ports(revision_p1):
    data, draft, _ = revision_p1
    ids = {"P1": "P6", "P6": "P1", "C": "Principal"}
    for field, keys in (
        ("nodes", ["id"]),
        ("edges", ["origen", "destino"]),
        ("inputs", ["nodo"]),
        ("outputs", ["nodo"]),
    ):
        for item in draft[field]:
            for key in keys:
                item[key] = ids.get(item[key], item[key])
    assert revision_changes(data["08::1"], draft) == ({}, set())


@pytest.mark.parametrize("decision", ["aceptar", "aceptar parcialmente"])
def test_revision_p1_rejects_only_changing_p5(revision_p1, decision):
    _, draft, submit = revision_p1
    draft["decisiones"][0]["decision"] = decision
    for text in ("Evaluar estrategias", "Analizar los retrasos de la red"):
        draft["nodes"][4]["texto"] = text
        with pytest.raises(ValueError, match="STK-02.*P1"):
            submit()


def test_revision_checks_each_vote_and_incident_edges(revision_p1):
    data, draft, submit = revision_p1
    data["voto:STK-03:1"] = {"veredicto": "Valida con cambios", "elemento": "P5"}
    draft["decisiones"].append(
        {"referencia": "STK-03", "decision": "aceptar parcialmente", "razon": "Incluir retrasos"}
    )
    draft["nodes"][4]["texto"] = "Evaluar estrategias"
    draft["edges"][0]["destino"] = "P3"
    with pytest.raises(ValueError, match="STK-03.*P5"):
        submit()
    draft["nodes"][4]["texto"] = "Evaluar retrasos de las alertas"
    assert "dependencias" in submit()["cambios"]


def test_revision_ignores_metadata_and_unrelated_connections(revision_p1):
    _, draft, submit = revision_p1
    draft["nodes"][0].update(texto="RECIBIR  alértas.", razon="Otra explicación", fuentes=["O7/P2"])
    draft["edges"][0]["razon"] = "Explicación distinta"
    draft["edges"][3]["destino"] = "C"
    draft["edges"].reverse()
    draft["outputs"][0]["texto"] = "Casos pendientes"
    with pytest.raises(ValueError, match="STK-02.*P1"):
        submit()
    draft["inputs"][0]["texto"] = "Alertas sin responsable"
    assert "entradas" in submit()["cambios"]


def test_compact_graphs_keep_sources_and_require_real_decisions(store):
    run = store.create("a", "compact", "auto")
    reason = "La demora de la recepción retrasa el siguiente paso."
    activity = {"verbo": "recibir", "objeto": "alertas distritales", "razon": reason}
    while job := store.claim():
        k = job["kind"]
        ctx = json.loads(job["body"]["prompt"])
        if k in ("06", "07", "analista", "independiente", "08", "revision"):
            answer = Result(
                **{key: job[key] for key in ("key", "run_id", "lease")},
                execution="prueba",
                evaluation={"acepta": True, "motivo": reason},
            )
        else:
            answer = message(job)
        if k == "05":
            assert job["body"]["options"]["num_predict"] == 800
            answer.content["W_justificacion_de_O2"] = answer.content.pop("W").split(" · ")[1]
        if k == "06":
            answer.content = {
                "descripcion": reason,
                "insumo": "Reportes",
                "entrada": "Alertas",
                "salida": "Alertas pendientes",
                "razon_central": reason,
                "mide": "recepción",
                "omite": "demoras",
                "controla": "N1",
                "fuente_control": "O5",
                "razon_control": reason,
                "refuerza": "N2",
                "razon_refuerzo": reason,
                **{
                    f"N{i}": {**activity, "fuente": "O2", "alimenta": f"N{i + 1}"}
                    for i in range(1, 8)
                },
            }
        if k in ("07", "analista", "independiente", "08", "revision"):
            source = {} if k == "07" else {"fuente": "O7/C" if k in ("08", "revision") else "base"}
            draft = {
                "descripcion": reason,
                "entrada": "Reportes",
                "salida": "Alertas pendientes",
                "procesos": [{**activity, **source, "alimenta": "siguiente"} for _ in range(3)],
                "central": {**activity, **source},
            }
            if k == "07":
                draft["sintesis"] = reason
                draft["aportes"] = {a: {"origen": f"{a}/N1", "destino": "C"} for a in ACTORS}
            if k in ("independiente", "08", "revision"):
                draft["decisiones"] = {
                    r: {"decision": "aceptar", "razon": reason}
                    for r in ctx.get("referencias", ctx.get("observaciones"))
                }
            if k == "revision":
                answer.content = {**draft, "decisiones": {}}
                assert "decisiones.STK-10" in store.result(answer)["detail"]
                answer.lease = store.claim()["lease"]
                answer.content = draft
                assert "STK-10" in store.result(answer)["detail"]
                answer.lease = store.claim()["lease"]
                draft["central"]["objeto"] = "alertas sin confirmación comunitaria"
            answer.content = draft
        if k == "voto":
            assert job["body"]["options"]["num_predict"] == 600
            valid, objection = job["body"]["format"]["anyOf"]
            assert valid["properties"]["veredicto"]["const"] == "Valida"
            assert objection["properties"]["veredicto"]["enum"] == [
                "Valida con cambios",
                "No valida",
            ]
            for field in ("observacion", "propuesta"):
                assert valid["properties"][field]["const"] == ""
                assert objection["properties"][field]["minLength"] > 0
            assert "C" in objection["properties"]["elemento"]["enum"]
            assert "decisiones" not in ctx["modelo"]
            if "anterior" in ctx:
                if ctx["perfil"]["actor"] == "STK-10":
                    assert ctx["respuesta"]["referencia"] == "STK-10"
                else:
                    assert ctx["respuesta"] is None
            answer.content["elemento"] = "C"
        assert "detail" not in store.result(answer)
    state, items = store.read(run["id"], "a", True)
    data = index(items)
    assert state["status"] == "validated"
    assert data["06:STK-01:1"]["nodes"][7]["texto"] == "Priorizar distritos con reportes completos"
    assert data["07::1"]["nodes"][-1]["fuentes"] == [f"{a}/N1" for a in ACTORS]
    assert data["revision::1"]["decisiones"][0]["referencia"] == "STK-10"


@pytest.mark.parametrize("scenario,count", [("consenso", 63), ("pendiente", 62)])
def test_complete(store, scenario, count):
    r = store.create("a", "3", "auto")
    advance(store, scenario)
    s, items = store.read(r["id"], "a", True)
    data = index(items)
    assert s["count"] == count and len(profiles(data)) == 10
    assert len(data) == len(items)
    for a in ACTORS:
        assert all(
            any(i["actor"] == a and i["kind"] == f"{k:02}" for i in items) for k in range(1, 7)
        )
        assert "O" in data[f"05:{a}:1"]
        for ref in data[f"02:{a}:1"]["turnos"]:
            assert f"01:{a}:{ref[1:]}" in data
    for item in items:
        if item["kind"] == "analista":
            assert context(item, data).keys() == {"definicion", "perspectiva"}
        if item["kind"] == "07":
            for p in item["content"]["nodes"]:
                for source in p["fuentes"]:
                    a, node = source.split("/")
                    assert (
                        any(x["id"] == node for x in data[f"06:{a}:1"]["nodes"])
                        and f"04:{a}:1" in data
                    )
    graphs = [i for i in items if i["kind"] in ("06", "07", "08", "09")]
    assert len(graphs) == count - 50
    graph = graphs[0]
    svg, _ = export(s, items, "svg", graph["key"])
    for e in graph["content"]["edges"]:
        assert e["origen"] in dependencies(graph["content"], e["destino"])
        assert e["origen"] + " → " + e["destino"] in svg
    assert export(s, items, "png", graph["key"])[0].startswith(b"\x89PNG")
    if scenario == "consenso":
        assert s["status"] == "validated" and s["number"] == 2
        assert data["09::1"] == data["revision::1"] != data["08::1"]
        assert all(data[f"voto:{a}:2"]["veredicto"] == "Valida" for a in ACTORS)
    else:
        assert s["number"] == 4 and s["status"] == "pending" and "09::1" not in data
        with pytest.raises(HTTPException):
            export(s, items, "svg", "09::1")
    assert export(s, items, "pdf", "")[0].startswith(b"%PDF")
    data["05:STK-01:1"]["E"] = "=1+1"
    book = load_workbook(BytesIO(export(s, items, "xlsx", "")[0]))
    assert book["CATWOE"].max_row == 11 and book["CATWOE"]["I2"].data_type == "s"
    assert store.read(r["id"], "a") == s


def test_workflow_exports():
    files = sorted(OUT.glob("*_ssdm_*.json"))
    assert len(files) == 11
    for i, p in enumerate(files):
        flow = json.loads(p.read_text(encoding="utf8"))
        assert flow == build(i, {j: f"SSDM{j:02}" for j in range(11)}, "SSDM_HEADER")
        names = {n["name"] for n in flow["nodes"]}
        for source, conn in flow["connections"].items():
            assert source in names and all(
                d["node"] in names for output in conn["main"] for d in output
            )
        assert "telegram" not in json.dumps(flow).lower()
