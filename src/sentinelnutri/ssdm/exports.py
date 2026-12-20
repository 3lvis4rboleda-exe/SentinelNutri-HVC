"""Publicaciones reproducibles a partir del diario, sin red ni inferencia."""

from html import escape
from io import BytesIO
from textwrap import wrap

from fastapi import HTTPException

from .contracts import ACTORS, dependencies
from .engine import index, profiles

NOTICE = "Simulación con IA · Sin validez institucional ni aprobación humana"
COLORS = {"proceso": "#cfe6ff", "central": "#ffd687", "control": "#e1d5ff"}


def svg(item):
    g = item["content"]
    nodes = g["nodes"]
    height = 170 + max(len(nodes), len(g["inputs"]), len(g["outputs"])) * 148
    pos = {n["id"]: 154 + i * 148 for i, n in enumerate(nodes)}
    title = f"{item['key']} · v{item['number']} · " + (
        "Validado en simulación"
        if item["kind"] == "09"
        else "Candidato en revisión"
        if item["kind"] == "revision"
        else "Modelo académico"
    )
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="1360" height="{height}" viewBox="0 0 1360 {height}" font-family="sans-serif" font-size="16" text-anchor="middle"><title>{escape(title)}</title>',
        '<defs><marker id="a" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0 0L8 4L0 8Z" fill="#254164"/></marker></defs>',
        f'<rect width="100%" height="100%" fill="white"/><rect x="255" y="77" width="850" height="{height - 110}" stroke="#122842" stroke-width="3" fill="#f7fafc"/>',
        f'<text x="680" y="24" font-weight="bold">{escape(title)} · {NOTICE}</text>',
        '<text x="680" y="54">Azul · proceso    /    Ámbar · central    /    Morado · control    /    Turquesa · entrada    /    Coral · salida</text>',
    ]

    def arrow(d, label):
        out.append(
            f'<path d="{d}" stroke="#254164" stroke-width="2.5" fill="none" marker-end="url(#a)"><title>{escape(label)}</title></path>'
        )

    for i, e in enumerate(g["edges"]):
        a, b = pos[e["origen"]], pos[e["destino"]]
        sign = 1 if a > b else -1
        x = 680 + sign * 235
        bend = x + sign * (70 + 14 * (i % 10))
        if e["tipo"] == "control":
            d = (
                f"M{x} {a} L{bend} {a} "
                + " ".join(f"L{bend + (-1) ** j * 12} {a + (b - a) * j / 10}" for j in range(1, 10))
                + f" L{bend} {b} L{x} {b}"
            )
        else:
            d = f"M{x} {a} C{bend} {a} {bend} {b} {x} {b}"
        arrow(d, e["origen"] + " → " + e["destino"] + " · " + e["tipo"] + " · " + e["razon"])

    def lines(x, y, t):
        parts = wrap(t, 36 if x == 680 else 20)
        for i, p in enumerate(parts):
            out.append(
                f'<text x="{x}" y="{y + (i - (len(parts) - 1) / 2) * 18 + 5}">{escape(p)}</text>'
            )

    for i, n in enumerate(nodes, 1):
        y = pos[n["id"]]
        out.append(
            f'<ellipse cx="680" cy="{y}" rx="235" ry="63" stroke="#214365" stroke-width="{5 if n["tipo"] == "central" else 2}" fill="{COLORS[n["tipo"]]}"/>'
        )
        lines(680, y, f"{i} · {n['tipo']} · {n['texto']}")
    for field, x, fill in [("inputs", 125, "#90e6dc"), ("outputs", 1235, "#ffb4a1")]:
        for i, p in enumerate(g[field]):
            target = pos[p["nodo"]]
            y = target if len(g[field]) == 1 else 154 + 148 * i
            arrow(
                f"M235 {y} L445 {target - 12}" if x == 125 else f"M915 {target + 12} L1125 {y}",
                field + " " + p["nodo"],
            )
            out.append(
                f'<rect x="{x - 110}" y="{y - 62}" width="220" height="124" rx="10" fill="{fill}"/>'
            )
            lines(x, y, p["texto"])
    return "".join(out) + "</svg>"


def png(item):
    import resvg_py

    return resvg_py.svg_to_bytes(svg_string=svg(item))


def workbook(state, items):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    book = Workbook()
    book.remove(book.active)

    def sheet(name, headers, rows):
        tab = book.create_sheet(name)
        for i, row in enumerate([headers, *rows], 1):
            for j, value in enumerate(row, 1):
                c = tab.cell(i, j, str(value))
                c.data_type = "s"
                c.alignment = Alignment(wrap_text=True, vertical="top")
                if i == 1:
                    c.font = Font(color="FFFFFF", bold=True)
                    c.fill = PatternFill("solid", fgColor="164777")
                    tab.column_dimensions[get_column_letter(j)].width = 38
            tab.row_dimensions[i].height = 32 if i == 1 else 96
        tab.auto_filter.ref = tab.dimensions
        tab.freeze_panes = "B2"

    sheet("Alcance", ["Condición", "Estado", "Ejecución"], [[NOTICE, state["status"], state["id"]]])
    fields = ["C_beneficiarios", "C_victimas", "A", "T_entrada", "T_salida", "W", "O", "E"]
    sheet(
        "CATWOE",
        ["Actor", *fields],
        [[r["actor"], *[r["content"][k] for k in fields]] for r in items if r["kind"] == "05"],
    )
    sheet(
        "Observaciones",
        ["Ronda", "Actor", "Veredicto", "Elemento", "Justificación", "Observación", "Propuesta"],
        [
            [
                r["number"],
                r["actor"],
                *[
                    r["content"][k]
                    for k in ("veredicto", "elemento", "justificacion", "observacion", "propuesta")
                ],
            ]
            for r in items
            if r["kind"] == "voto"
        ],
    )
    sheet(
        "Decisiones",
        ["Modelo", "Referencia", "Decisión", "Razón"],
        [
            [r["key"], d["referencia"], d["decision"], d["razon"]]
            for r in items
            if r["kind"] != "09"
            for d in r["content"].get("decisiones", [])
        ],
    )
    buf = BytesIO()
    book.save(buf)
    return buf.getvalue()


def report(state, items):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate

    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        topMargin=40,
        bottomMargin=45,
        leftMargin=42,
        rightMargin=42,
        title="SentinelNutri · SSDM",
    )
    styles = getSampleStyleSheet()
    flow = []

    def line(t, style="BodyText"):
        flow.append(Paragraph(escape(str(t)).replace("→", "->"), styles[style]))

    def section(r):
        g = r["content"]
        line(r["key"], "Heading2")
        line(f"SSDM-{r['agent']:02} · {r['execution']} · {r['model']} · {r['version']}")
        line("Fuentes · " + ", ".join(r["inputs"]))

        def describe(k, v):
            if isinstance(v, dict):
                for a, b in v.items():
                    describe(k + " / " + a, b)
            elif isinstance(v, list):
                for a in v:
                    describe(k, a)
            else:
                line(k + " · " + str(v))

        for k, v in g.items():
            if k not in ("nodes", "edges"):
                describe(k, v)
        if "nodes" in g:
            im = Image(BytesIO(png(r)))
            scale = min(500 / im.imageWidth, 690 / im.imageHeight)
            im.drawWidth = im.imageWidth * scale
            im.drawHeight = im.imageHeight * scale
            flow.append(im)
            for p in g["nodes"]:
                line(
                    f"{p['id']} · {p['texto']} | Depende de {', '.join(dependencies(g, p['id'])) or 'insumos'} | {', '.join(p['fuentes'])} · {p['razon']}"
                )
            for e in g["edges"]:
                line(f"{e['origen']} → {e['destino']} · {e['tipo']} · {e['razon']}")

    line("SentinelNutri-HVC · Sala 6", "Title")
    line(NOTICE, "Heading2")
    line(state["case"])
    line(state["id"])
    line(
        {"pending": "Validación pendiente", "validated": "Validado en simulación"}.get(
            state["status"], state["status"]
        )
        + f" · {state['count']} productos",
        "Heading2",
    )
    if state.get("error"):
        line(state["error"])
    for actor, missing in state.get("gaps", {}).items():
        line(f"{actor} · Información insuficiente tras tres turnos · {', '.join(missing)}")
    line("Índice · Preparación, fichas por actor, integración, confirmación y rondas", "Heading2")
    for p in profiles(index(items)):
        line(p["actor"] + " · " + p["rol"] + " / " + p["institucion"])
    for r in items:
        if r["kind"] == "00":
            section(r)
    for a in ACTORS:
        group = [r for r in items if r["actor"] == a and r["kind"] != "voto"]
        if group:
            flow.append(PageBreak())
            line("Ficha " + a, "Heading1")
            for r in group:
                section(r)
    for r in items:
        if r["stage"] >= "07":
            if r["kind"] != "voto":
                flow.append(PageBreak())
            section(r)

    def footer(canvas, doc):
        canvas.setFont("Helvetica", 9)
        canvas.drawString(42, 22, NOTICE + " · " + str(doc.page))

    doc.build(flow, onFirstPage=footer, onLaterPages=footer)
    return buf.getvalue()


def export(state, items, fmt, model):
    if fmt == "pdf":
        return report(state, items), "application/pdf"
    if fmt == "xlsx":
        return workbook(
            state, items
        ), "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    item = next((r for r in items if r["key"] == model and "nodes" in r["content"]), None)
    if not item:
        raise HTTPException(404, "Modelo no disponible")
    if fmt == "svg":
        return svg(item), "image/svg+xml"
    return png(item), "image/png"
