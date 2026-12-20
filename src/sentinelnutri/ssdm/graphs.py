"""Formato breve para Ollama. El grafo expandido pasa por el contrato habitual."""

from typing import Annotated, Literal

from pydantic import Field, create_model

from .contracts import ACTORS, Label, Schema, Text, check

VERBS = [
    "recibir",
    "registrar",
    "consolidar",
    "clasificar",
    "contrastar",
    "verificar",
    "procesar",
    "priorizar",
    "aprobar",
    "evaluar",
    "derivar",
    "canalizar",
    "comunicar",
    "coordinar",
    "distribuir",
    "financiar",
    "atender",
    "supervisar",
    "monitorear",
    "gestionar",
    "demorar",
    "limitar",
    "fragmentar",
    "restringir",
    "postergar",
    "interrumpir",
    "no lograr",
    "obtener",
    "considerar",
    "asumir",
    "observar",
    "omitir",
    "revisar",
    "transmitir",
    "acumular",
    "reportar",
]


class Activity(Schema):
    verbo: Literal[*VERBS]
    objeto: Annotated[Label, Field(max_length=74)]
    razon: Text


class Individual(Schema):
    descripcion: Text
    insumo: Label
    entrada: Label
    salida: Label
    razon_central: Text
    mide: Annotated[Label, Field(max_length=30)]
    omite: Annotated[Label, Field(max_length=30)]
    controla: Literal["N1", "N2", "N3", "N4", "N5", "N6", "N7", "N8"]
    fuente_control: Literal["O2", "O3", "O4", "O5"]
    razon_control: Text
    refuerza: Literal["N1", "N2", "N3", "N4", "N5", "N6", "N7"]
    razon_refuerzo: Text


def process(i):
    # El modelo elige una dependencia hacia un proceso posterior o la central.
    targets = [f"N{j}" for j in range(i + 1, 9)]
    return create_model(
        f"Proceso{i}",
        __base__=Activity,
        fuente=(Literal["O2"] if i == 3 else Literal["O2", "O3", "O4", "O5"], ...),
        alimenta=(Literal[*targets], ...),
    )


IndividualDraft = create_model(
    "BorradorIndividual",
    __base__=Individual,
    **{f"N{i}": (process(i), ...) for i in range(1, 8)},
)


def node(key, kind, text, sources, reason):
    return {"id": key, "tipo": kind, "texto": text, "fuentes": sources, "razon": reason}


def edge(start, end, kind, reason):
    return {"origen": start, "destino": end, "tipo": kind, "razon": reason}


def individual_graph(draft, system):
    d = IndividualDraft.model_validate(draft)
    nodes, edges = [], []
    for i in range(1, 8):
        key = f"N{i}"
        p = getattr(d, key)
        nodes.append(node(key, "proceso", f"{p.verbo} {p.objeto}", [p.fuente], p.razon))
        edges.append(edge(key, p.alimenta, "dependencia", p.razon))
    title = f"{system['verbo']} {system['objeto']}"
    nodes.append(node("N8", "central", title, ["O3", "O4"], d.razon_central))
    control = f"Medir {d.mide} sin medir {d.omite}"
    nodes.append(node("N9", "control", control, [d.fuente_control], d.razon_control))
    edges.append(edge("N9", d.controla, "control", d.razon_control))
    edges.append(edge("N8", d.refuerza, "refuerzo", d.razon_refuerzo))
    return {
        "descripcion": d.descripcion,
        "nodes": nodes,
        "edges": edges,
        "inputs": [{"nodo": "N1", "texto": d.insumo}, {"nodo": "N8", "texto": d.entrada}],
        "outputs": [{"nodo": "N8", "texto": d.salida}],
    }


class Integration(Schema):
    descripcion: Text
    entrada: Label
    salida: Label


class Comparison(Schema):
    decision: Literal["aceptar", "fusionar", "descartar"]
    razon: Text


class Response(Schema):
    decision: Literal["aceptar", "aceptar parcialmente", "rechazar"]
    razon: Text


def keyed(name, models):
    """Una respuesta por cada clave del contexto, incluso sin apoyo mayoritario."""
    return create_model(name, __base__=Schema, **{k: (m, ...) for k, m in models.items()})


def integrated_draft(kind, ctx, sources):
    fields = {}
    central = Activity
    if kind == "07":
        fields["sintesis"] = (Text, ...)
        contributions = {}
        for actor in ACTORS:
            contributions[actor] = create_model(
                actor.replace("-", ""),
                __base__=Schema,
                origen=(Literal[*ctx[actor]["O6"]], ...),
                destino=(Literal["P1", "P2", "P3", "P4", "P5", "P6", "P7", "P8", "C"], ...),
            )
        fields["aportes"] = (keyed("Aportes", contributions), ...)
        source = {}
    else:
        source = {"fuente": (Literal[*sources], ...)}
        # En O8 y la revisión se conserva una referencia explícita al tentativo.
        origins = [s for s in sources if s.startswith("O7/")] or sources
        central = create_model("Central", __base__=Activity, fuente=(Literal[*origins], ...))
    process_type = create_model(
        "Proceso", __base__=Activity, alimenta=(Literal["siguiente", "central"], ...), **source
    )
    refs = ctx.get("observaciones") if kind == "revision" else ctx.get("referencias")
    if refs:
        verdict = Response if kind == "revision" else Comparison
        fields["decisiones"] = (keyed("Decisiones", dict.fromkeys(refs, verdict)), ...)
    return create_model(
        "Integracion",
        __base__=Integration,
        procesos=(list[process_type], Field(min_length=3, max_length=8)),
        central=(central, ...),
        **fields,
    )


def integrated_graph(draft, kind, ctx, sources):
    d = integrated_draft(kind, ctx, sources).model_validate(draft)
    keys = [f"P{i + 1}" for i in range(len(d.procesos))] + ["C"]
    by_key = {key: [] for key in keys}
    graph = {
        "descripcion": d.descripcion,
        "nodes": [],
        "edges": [],
        "inputs": [{"nodo": "P1", "texto": d.entrada}],
        "outputs": [{"nodo": "C", "texto": d.salida}],
    }
    if kind == "07":
        graph["sintesis"] = d.sintesis
        for actor, link in d.aportes:
            check(link.destino in by_key, f"aportes.{actor}: proceso inexistente {link.destino}")
            by_key[link.destino].append(link.origen)
    for i, p in enumerate([*d.procesos, d.central]):
        key = keys[i]
        refs = by_key[key] if kind == "07" else [p.fuente]
        role = "central" if key == "C" else "proceso"
        graph["nodes"].append(node(key, role, f"{p.verbo} {p.objeto}", refs, p.razon))
        if key != "C":
            target = keys[i + 1] if p.alimenta == "siguiente" else "C"
            graph["edges"].append(edge(key, target, "dependencia", p.razon))
    if hasattr(d, "decisiones"):
        graph["decisiones"] = [
            {"referencia": key, **answer.model_dump()} for key, answer in d.decisiones
        ]
    return graph
