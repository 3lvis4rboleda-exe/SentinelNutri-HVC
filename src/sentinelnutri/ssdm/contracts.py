"""Contratos JSON compartidos por FastAPI, los agentes y el evaluador."""

import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=1500)]
Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=90)]
Id = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{1,24}$")]
Refs = Annotated[list[Text], Field(min_length=1, max_length=60)]
ACTORS = [f"STK-{i:02}" for i in range(1, 11)]
LENSES = ["Institucional", "Organizacional", "Tecnológica", "Social"]
TOPICS = ["causas", "rol", "beneficiarios", "víctimas", "restricciones", "cambio"]


class Schema(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Selection(Schema):
    candidato: Id
    motivo: Text


class Preparation(Schema):
    pregunta: Text
    elegidos: list[Selection] = Field(min_length=10, max_length=10)
    descartes: list[Selection] = Field(min_length=2, max_length=2)


class Interview(Schema):
    respuesta: Text
    sintesis: Text
    faltantes: list[
        Literal["causas", "rol", "beneficiarios", "víctimas", "restricciones", "cambio"]
    ]
    repregunta: str = Field(max_length=450)


class Belief(Schema):
    creencia: Text
    turnos: Refs


class System(Schema):
    sistema: Text
    verbo: Label
    objeto: Label


class Definition(Schema):
    definicion: Text
    responsables: Text
    afectados: Text
    motivo: Text
    condiciones: Text


class Catwoe(Schema):
    C_beneficiarios: Text
    C_victimas: Text
    A: Text
    T_entrada: Text
    T_salida: Text
    W: Text
    O: Text
    E: Text


class Node(Schema):
    id: Id
    tipo: Literal["proceso", "central", "control"]
    texto: Label
    fuentes: list[Text] = Field(max_length=60)
    razon: Text


class Edge(Schema):
    origen: Id
    destino: Id
    tipo: Literal["dependencia", "refuerzo", "control"]
    razon: Text


class Port(Schema):
    nodo: Id
    texto: Label


class Graph(Schema):
    descripcion: Text
    nodes: list[Node] = Field(min_length=2, max_length=24)
    edges: list[Edge] = Field(min_length=1, max_length=64)
    inputs: list[Port] = Field(min_length=1, max_length=8)
    outputs: list[Port] = Field(min_length=1, max_length=8)


class Tentative(Graph):
    sintesis: Text


class Basis(Schema):
    definicion: Text
    catwoe: Catwoe


class Decision(Schema):
    referencia: Text
    decision: Literal["aceptar", "fusionar", "descartar", "aceptar parcialmente", "rechazar"]
    razon: Text


class Resolution(Graph):
    decisiones: list[Decision] = Field(min_length=1, max_length=200)


class Vote(Schema):
    veredicto: Literal["Valida", "Valida con cambios", "No valida"]
    elemento: Id
    justificacion: Text
    observacion: str = Field(max_length=800)
    propuesta: str = Field(max_length=800)


class Evaluation(Schema):
    acepta: bool
    motivo: Text


CONTRACTS = {
    "00": Preparation,
    "01": Interview,
    "02": Belief,
    "03": System,
    "04": Definition,
    "05": Catwoe,
    "06": Graph,
    "07": Tentative,
    "base": Basis,
    "analista": Graph,
    "independiente": Resolution,
    "08": Resolution,
    "voto": Vote,
    "revision": Resolution,
}


def check(condition, path):
    if not condition:
        raise ValueError(path)


def infinitive(text):
    text = text.lower().removeprefix("no ")
    return re.fullmatch(r"[a-záéíóúüñ]+[aei]r(se)?", text.lower().split()[0])


def dependencies(graph, node):
    return [e["origen"] for e in graph["edges"] if e["destino"] == node]


def check_graph(g, kind, allowed, central=""):
    nodes = g["nodes"]
    ids = [n["id"] for n in nodes]
    check(len(set(ids)) == len(ids), "nodes.id repetido")
    types = [n["tipo"] for n in nodes]
    if kind == "06":
        check(
            types == ["proceso"] * 7 + ["central", "control"],
            "nodes: faltan siete procesos, central o control",
        )
        check(
            central.casefold() in nodes[7]["texto"].casefold(),
            "nodes.7.texto debe conservar verbo y objeto O3",
        )
        check(
            any(i["nodo"] == ids[0] for i in g["inputs"]),
            "inputs: asociar insumo al primer proceso",
        )
        for field in ("inputs", "outputs"):
            check(any(i["nodo"] == ids[7] for i in g[field]), field + ": asociar actividad central")
    else:
        check(
            "control" not in types and types.count("central") == 1,
            "nodes.tipo: una central, sin control individual",
        )
    for i, n in enumerate(nodes):
        check(infinitive(n["texto"]), f"nodes.{i}.texto: iniciar con infinitivo")
        check(set(n["fuentes"]) <= allowed, f"nodes.{i}.fuentes: referencia desconocida")
        if kind == "06":
            check(n["fuentes"], f"nodes.{i}.fuentes: falta evidencia")
    if kind == "06":
        check(any("O2" in n["fuentes"] for n in nodes), "nodes.fuentes: fundamentar O2")
    if kind == "07":
        origins = {s.split("/")[0] for n in nodes for s in n["fuentes"]}
        check(origins == set(ACTORS), "nodes.fuentes: cubrir diez actores")
    for field in ("inputs", "outputs"):
        for i, item in enumerate(g[field]):
            check(item["nodo"] in ids, f"{field}.{i}.nodo inexistente")
    reach = {n: set() for n in ids}
    seen = set()
    for i, e in enumerate(g["edges"]):
        a, b = e["origen"], e["destino"]
        check(
            a in ids and b in ids and a != b and (a, b) not in seen,
            f"edges.{i}: extremos inválidos o repetidos",
        )
        seen.add((a, b))
        control = kind == "06" and ids[-1] in (a, b)
        check((e["tipo"] == "control") == control, f"edges.{i}.tipo: revisar control")
        if not control:
            reach[a].add(b)
    for k in ids:
        for a in ids:
            if k in reach[a]:
                reach[a].update(reach[k])
    main = ids[types.index("central")]
    check(
        all(
            a == main or main in reach[a] or a in reach[main]
            for a in ids
            if a != ids[-1] or kind != "06"
        ),
        "edges: actividades desconectadas de la central",
    )
    if kind == "06":
        check(any(e["tipo"] == "control" for e in g["edges"]), "edges: falta control")
        check(
            any(e["tipo"] == "refuerzo" and e["origen"] in reach[e["destino"]] for e in g["edges"]),
            "edges: falta un ciclo de refuerzo",
        )
