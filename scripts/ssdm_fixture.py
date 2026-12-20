"""Respuestas controladas para ensayos locales, nunca se usan en el servicio real."""

import json

from sentinelnutri.ssdm.api import Result
from sentinelnutri.ssdm.contracts import ACTORS
from sentinelnutri.ssdm.engine import SOURCES

BARRIERS = [
    (
        "Priorizar",
        "distritos con reportes completos",
        "la rendición de cuentas exige cifras comparables",
    ),
    (
        "Postergar",
        "acuerdos sin responsable definido",
        "un acuerdo sin responsable no se puede supervisar",
    ),
    (
        "Consolidar",
        "alertas fuera del plazo distrital",
        "verificar los registros evita decisiones precipitadas",
    ),
    ("Separar", "el seguimiento de agua de las alertas", "el presupuesto se rinde por obra"),
    ("Restringir", "la atención al padrón vigente", "la elegibilidad depende del padrón aprobado"),
    (
        "Condicionar",
        "el gasto a expedientes completos",
        "el control presupuestal requiere evidencia documental",
    ),
    (
        "Revisar",
        "solo predicciones con respaldo completo",
        "la trazabilidad es condición de confianza",
    ),
    (
        "Acumular",
        "reportes hasta recuperar conectividad",
        "una entrega incompleta puede ocultar distritos",
    ),
    ("Derivar", "alertas sin seguimiento municipal", "la ejecución recae en la unidad sectorial"),
    (
        "Recibir",
        "avisos sin devolución accesible",
        "participar requiere conocer las decisiones locales",
    ),
]
SYNTHESIS = "Tramitar alertas sin coordinar la respuesta territorial"
QUESTION = "¿Qué dificulta usar las alertas, qué haces, a quién beneficia o perjudica y cómo reaccionarías al cambio?"


def graph(central, belief, individual, refs, changed=False):
    labels = [
        "Recibir reportes distritales fragmentados",
        "Clasificar alertas por sector",
        "Asumir que " + belief,
        "Contrastar registros de periodos distintos",
        "Resolver vacíos sin consulta local",
        "Derivar expedientes por canales separados",
        "Registrar la derivación como cierre",
        central,
        "Controlar entregas sin medir la respuesta local",
    ]
    if changed:
        labels[5] = "Derivar expedientes sin confirmar recepción en comunidades"
    nodes = []
    for i, t in enumerate(labels[: 9 if individual else 8], 1):
        sources = ["O2" if i == 3 else "O4"] if individual else refs(i)
        nodes.append(
            {
                "id": f"N{i}",
                "tipo": "control" if i == 9 else "central" if i == 8 else "proceso",
                "texto": t,
                "fuentes": sources,
                "razon": "El registro sectorial condiciona el siguiente paso."
                if sources
                else "Conecta decisiones y registros sin equivalencia directa.",
            }
        )
    edges = [
        {
            "origen": f"N{i}",
            "destino": f"N{i + 1}",
            "tipo": "dependencia",
            "razon": "El paso siguiente usa el expediente anterior.",
        }
        for i in range(1, 8)
    ]
    edges.append(
        {
            "origen": "N7",
            "destino": "N2",
            "tipo": "refuerzo",
            "razon": "Los cierres por sector refuerzan esa clasificación.",
        }
    )
    if individual:
        edges.append(
            {
                "origen": "N9",
                "destino": "N7",
                "tipo": "control",
                "razon": "Se contabilizan derivaciones.",
            }
        )
    return {
        "nodes": nodes,
        "edges": edges,
        "inputs": [
            {"nodo": "N1", "texto": "Reportes locales"},
            {"nodo": "N8", "texto": "Alerta distrital"},
        ],
        "outputs": [{"nodo": "N8", "texto": "Decisión sin seguimiento"}],
        "descripcion": "El cierre administrativo puede dejar sin verificar la respuesta territorial.",
    }


def reply(job, scenario="consenso"):
    k, a, n = job["key"].split(":")
    n = int(n)
    ctx = json.loads(job["body"]["prompt"])
    verb, obj, belief = BARRIERS[ACTORS.index(a) if a else 0]
    role = ctx.get("perfil", {}).get("rol", "Comité multisectorial")
    central = verb + " " + obj
    cat = {
        "C_beneficiarios": "Equipos con registros al día",
        "C_victimas": "Familias de zonas sin cobertura",
        "A": role,
        "T_entrada": "Alertas por distrito",
        "T_salida": central if a else SYNTHESIS,
        "W": "O2 · " + belief if a else "Prima el cierre documental",
        "O": "Dirección de la entidad y GORE",
        "E": "Conectividad discontinua y plazos sectoriales",
    }
    if k == "00":
        pool = [
            {
                "candidato": c,
                "motivo": "Aporta la perspectiva de " + v["rol"]
                if i < 10
                else "Se prioriza otra voz del mismo ámbito.",
            }
            for i, (c, v) in enumerate(SOURCES.items())
        ]
        return {"pregunta": QUESTION, "elegidos": pool[:10], "descartes": pool[10:]}
    if k == "01":
        gaps = scenario == "insuficiente" or (a == "STK-01" and n == 1)
        return {
            "respuesta": f"Desde {role} veo que {belief}. Los plazos y la conectividad nos llevan a {central.lower()}. Se favorece a equipos conectados y se relega a comunidades aisladas."
            + ("" if gaps else " Aceptaría cambios si contamos con soporte local."),
            "sintesis": central + ". La conectividad limita el seguimiento.",
            "faltantes": ["cambio"] if gaps else [],
            "repregunta": "¿Qué necesitarías para cambiar?" if gaps else "",
        }
    if k == "02":
        return {"creencia": belief.capitalize() + ".", "turnos": ["T1"]}
    if k == "03":
        return {"sistema": "Sistema para " + central.lower(), "verbo": verb, "objeto": obj}
    if k == "04":
        return {
            "definicion": f"Sistema a cargo de {role} para {central.lower()}, condicionado por plazos y cobertura, porque {belief}. Afecta a comunidades aisladas.",
            "responsables": role,
            "afectados": "Comunidades aisladas",
            "motivo": belief,
            "condiciones": "Plazos y cobertura",
        }
    if k == "05":
        return cat
    if k == "06":
        return graph(central, belief, True, None)
    if k == "07":
        return dict(
            **graph(SYNTHESIS, belief, False, lambda i: [f"{a}/N{i}" for a in ACTORS]),
            sintesis="Cada sector cierra su trámite sin contar con una confirmación territorial común.",
        )
    if k == "base":
        return {
            "definicion": SYNTHESIS + " por metas independientes de cada sector.",
            "catwoe": cat,
        }
    if k == "voto":
        objection = a == "STK-10" and (scenario == "pendiente" or n == 1)
        return {
            "veredicto": "Valida con cambios" if objection else "Valida",
            "elemento": "N6",
            "justificacion": "La voz local depende de la confirmación de recepción."
            if objection
            else "Reconozco mi perspectiva en la cadena de derivaciones.",
            "observacion": "Falta visibilizar la recepción comunitaria." if objection else "",
            "propuesta": "Precisar la ausencia de confirmación." if objection else "",
        }
    g = graph(SYNTHESIS, "prima el cierre documental", False, lambda i: ["base"], k == "revision")
    if k == "analista":
        g["nodes"][3]["texto"] = (
            "Contrastar registros desde la perspectiva " + ctx["perspectiva"].lower()
        )
    else:
        if k == "08":
            for node in g["nodes"]:
                node["fuentes"] = ["O7/" + node["id"]]
        g["decisiones"] = [
            {
                "referencia": x,
                "decision": "aceptar" if k == "revision" else "fusionar",
                "razon": "El vínculo explica la falta de seguimiento territorial.",
            }
            for x in ctx.get("referencias", ctx.get("observaciones"))
        ]
        if k == "revision":
            if n > 1:
                for decision in g["decisiones"]:
                    decision.update(
                        decision="rechazar",
                        razon="La versión ya indica que falta confirmar la recepción comunitaria.",
                    )
            for node in g["nodes"]:
                node["fuentes"] = ctx["modelo"]["nodes"][int(node["id"][1:]) - 1]["fuentes"]
    return g


def message(job, scenario="consenso"):
    return Result(
        run_id=job["run_id"],
        key=job["key"],
        lease=job["lease"],
        execution="ensayo-" + job["key"],
        content=reply(job, scenario),
        evaluation={"acepta": True, "motivo": "Respuesta de prueba controlada."},
    )


def advance(store, scenario="consenso"):
    while job := store.claim():
        result = store.result(message(job, scenario))
        if "detail" in result:
            raise ValueError((job["key"], result))
