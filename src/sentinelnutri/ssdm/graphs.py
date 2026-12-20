"""Formato breve para Ollama. El grafo expandido pasa por el contrato habitual."""

import re
from collections import defaultdict
from copy import deepcopy
from difflib import SequenceMatcher
from typing import Annotated, Literal
from unicodedata import normalize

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


def _words(text):
    folded = normalize("NFC", text).casefold().translate(str.maketrans("áéíóúü", "aeiouu"))
    return re.findall(r"[^\W_]+", folded)


def _changed(left, right):
    """Filtra erratas por palabra para conservar cambios breves como añadir «no»."""
    if len(left) != len(right):
        return True
    for a, b in zip(left, right, strict=True):
        if a == b:
            continue
        # No equiparar cifras, códigos ni palabras cortas por semejanza.
        if not (a.isalpha() and b.isalpha()) or min(len(a), len(b)) < 4:
            return True
        if SequenceMatcher(None, a, b).ratio() < 0.8:
            return True
    return False


def _previous_ids(before, current):
    """Alinea actividades uno a uno en el espacio de IDs en que se emitieron los votos."""
    old_words = {key: _words(node["texto"]) for key, node in before.items()}
    matches = []
    for node in current:
        new = node["id"]
        words = _words(node["texto"])
        for old, previous in before.items():
            if previous["tipo"] != node["tipo"] or _changed(old_words[old], words):
                continue
            # Priorizar texto exacto antes que erratas. En empates conservar el ID.
            matches.append((old_words[old] != words, old != new, old, new))

    ids = {}
    used = set()
    for _, _, old, new in sorted(matches):
        if old not in used and new not in ids:
            ids[new] = old
            used.add(old)
    for node in current:
        key = node["id"]
        if key not in ids:
            # Una actividad nueva puede reutilizar el ID de otra que se desplazó.
            ids[key] = f"nuevo:{key}" if key in used else key
    return ids


def _ports(graph, field, ids):
    by_node = defaultdict(list)
    for port in graph[field]:
        by_node[ids[port["nodo"]]].append(_words(port["texto"]))
    return by_node


def revision_changes(previous, current):
    """Devuelve el resumen y los IDs afectados, sin contar orden, fuentes ni justificaciones."""
    before = {n["id"]: n for n in previous["nodes"]}
    old_ids = {key: key for key in before}
    new_ids = _previous_ids(before, current["nodes"])
    after = {new_ids[n["id"]]: n for n in current["nodes"]}
    changes = {}
    for key in sorted(before.keys() | after.keys()):
        old, new = before.get(key, {}), after.get(key, {})
        a, b = old.get("texto", "Ausente"), new.get("texto", "Ausente")
        if old.get("tipo") != new.get("tipo") or _changed(_words(a), _words(b)):
            changes[key] = {"antes": a, "despues": b}
    affected = set(changes)

    def links(graph, ids):
        return {(ids[e["origen"]], ids[e["destino"]], e["tipo"]) for e in graph["edges"]}

    changed_links = links(previous, old_ids) ^ links(current, new_ids)
    if changed_links:
        changes["dependencias"] = "Se modificaron relaciones entre actividades."
        for start, end, _ in changed_links:
            affected.update((start, end))
    for field, label in (("inputs", "entradas"), ("outputs", "salidas")):
        left, right = _ports(previous, field, old_ids), _ports(current, field, new_ids)
        for key in left.keys() | right.keys():
            a, b = sorted(left[key]), sorted(right[key])
            if len(a) != len(b) or any(_changed(x, y) for x, y in zip(a, b, strict=True)):
                changes[label] = f"Se modificaron las {label} del modelo."
                affected.add(key)
    return changes, affected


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


def revision_draft(ctx):
    """Solo decisiones y actividades objetadas. La API conserva el resto del candidato."""
    refs = ctx["observaciones"]
    elements = sorted({vote["elemento"] for vote in refs.values()})
    return create_model(
        "Conciliacion",
        __base__=Schema,
        decisiones=(keyed("Decisiones", dict.fromkeys(refs, Response)), ...),
        actividades=(keyed("Actividades", dict.fromkeys(elements, Activity)), ...),
    )


def revised_graph(draft, ctx):
    d = revision_draft(ctx).model_validate(draft)
    decisions = [{"referencia": actor, **answer.model_dump()} for actor, answer in d.decisiones]
    accepted = {
        ctx["observaciones"][item["referencia"]]["elemento"]
        for item in decisions
        if item["decision"] != "rechazar"
    }
    new = dict(d.actividades)
    graph = {
        key: deepcopy(ctx["modelo"][key])
        for key in ("descripcion", "nodes", "edges", "inputs", "outputs")
    }
    for item in graph["nodes"]:
        # Si todos los actores que objetaron la actividad son rechazados, queda como estaba.
        if item["id"] in accepted:
            activity = new[item["id"]]
            item.update(texto=f"{activity.verbo} {activity.objeto}", razon=activity.razon)
    graph["decisiones"] = decisions
    return graph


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
