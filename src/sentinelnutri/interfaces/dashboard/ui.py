"""
Capa de presentación compartida del Dashboard SentinelNutri-HVC (Streamlit + Plotly).

Centraliza la paleta validada (categórica, secuencial y de estado), el estilo de los gráficos
interactivos, los encabezados de las Salas y el formato de tablas, para que las 6 vistas
se lean como un solo sistema.
"""

from typing import Dict, Iterable, List, Optional

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from sentinelnutri.domain.rules.fixed_thresholds import ALGEDONIC_DCI_THRESHOLD_PCT

UMBRAL_S5_PCT: float = float(ALGEDONIC_DCI_THRESHOLD_PCT)

# --- Paleta -----------------------------------------------------------------------------
# Categórica en orden fijo (validada para daltonismo en pares adyacentes). El color sigue a la
# entidad: cada provincia conserva su color aunque se filtre.
SERIES: List[str] = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
# Secuencial (un solo tono, claro -> oscuro) para magnitudes continuas.
SEQUENTIAL_BLUE: List[List[object]] = [[0.0, "#cce3fd"], [0.5, "#519ced"], [1.0, "#0e3d7e"]]
# Divergente (polaridad SHAP): azul atenúa el riesgo, rojo lo incrementa.
DIVERGE_NEG: str = "#257de0"
DIVERGE_POS: str = "#ec4647"

# Estado (reservado): solo para niveles de riesgo y canales; siempre acompañado de etiqueta.
STATUS: Dict[str, str] = {"good": "#0aac23", "warning": "#fbb315", "serious": "#f18a59", "critical": "#dc3c3d"}
RIESGO_ORDEN: List[str] = ["BAJO", "MODERADO", "ALTO", "CRITICO"]
RIESGO_COLOR: Dict[str, str] = {
    "BAJO": STATUS["good"],
    "MODERADO": STATUS["warning"],
    "ALTO": STATUS["serious"],
    "CRITICO": STATUS["critical"],
}
RIESGO_ETIQUETA: Dict[str, str] = {"BAJO": "Bajo", "MODERADO": "Moderado", "ALTO": "Alto", "CRITICO": "Crítico"}

INK: str = "#191919"
INK_2: str = "#666666"
GRID: str = "#e7e7e7"
AXIS: str = "#c2c2c2"
NEUTRAL: str = "#9c9c9c"

ESTADO_HITL_ETIQUETA: Dict[str, str] = {
    "ALGEDONICO_DIRECTO_S5": "Directo a S5",
    "APROBADO_S3": "Aprobada S3",
    "PENDIENTE_APROBACION": "Pendiente S3",
    "RECHAZADO": "Rechazada",
}
CANAL_ETIQUETA: Dict[str, str] = {"S5_ALGEDONICO": "S5 · Algedónico", "S3_CONTROL": "S3 · Control"}

_CSS = """
<style>
.block-container {padding-top: 3.6rem; padding-bottom: 3rem; max-width: 1400px;}
h1, h2, h3 {letter-spacing: -0.01em;}
.sn-eyebrow {color: #2370cd; font-size: 0.78rem; font-weight: 600; letter-spacing: .06em;
  text-transform: uppercase; margin-bottom: .15rem;}
.sn-title {font-size: 1.75rem; font-weight: 700; line-height: 1.2; margin: 0 0 .3rem 0;}
.sn-subtitle {color: #666666; font-size: .95rem; margin: 0 0 1.1rem 0; max-width: 62rem;}
.sn-callout {border-radius: .6rem; padding: .85rem 1rem; margin: .2rem 0 1.1rem 0;
  border: 1px solid rgba(11,11,11,.10); display: flex; gap: .75rem; align-items: flex-start;}
.sn-callout b {font-weight: 650;}
.sn-callout .sn-dot {width: .7rem; height: .7rem; border-radius: 50%; margin-top: .35rem; flex: none;}
.sn-chip {display: inline-block; padding: .08rem .55rem; border-radius: 999px; font-size: .78rem;
  font-weight: 600; color: #191919; border: 1px solid rgba(11,11,11,.12); margin-right: .3rem;}
.sn-muted {color: #666666; font-size: .85rem;}
div[data-testid="stMetric"] label p {font-size: .82rem;}
/* Responsive: las columnas pasan a la fila siguiente cuando su espacio real (no el de la
   ventana) es menor que el mínimo legible. Tarjetas >= 10 rem; gráficos y tablas >= 22 rem. */
div[data-testid="stHorizontalBlock"] {flex-wrap: wrap; row-gap: 1rem;}
div[data-testid="stColumn"] {min-width: min(10rem, 100%);}
div[data-testid="stColumn"]:has(.js-plotly-plot),
div[data-testid="stColumn"]:has([data-testid="stDataFrame"]) {min-width: min(22rem, 100%);}
@media (max-width: 640px) {
  .block-container {padding-left: 1rem; padding-right: 1rem;}
  .sn-title {font-size: 1.4rem;}
}
/* Tarjetas de indicadores simétricas en todas las vistas (con o sin delta). */
div[data-testid="stMetric"], div[class*="st-key-kpi-"] {min-height: 8.45rem; box-sizing: border-box;}
@media (max-width: 1100px) {
  /* En pantallas angostas las etiquetas pueden ocupar 2 líneas: misma altura para todas las filas. */
  div[data-testid="stMetric"], div[class*="st-key-kpi-"] {min-height: 9.65rem;}
}
/* Etiquetas y deltas de las tarjetas: en dos líneas antes que truncadas con "…". */
[data-testid="stMetricLabel"], [data-testid="stMetricLabel"] *,
div[data-testid="stMetricDelta"], div[data-testid="stMetricDelta"] * {
  white-space: normal !important; overflow: visible !important; text-overflow: clip !important; height: auto;}
/* Logotipo de la barra lateral: más alto que el límite por defecto de st.logo (~2 rem). */
[data-testid="stSidebarHeader"] {height: auto; padding-top: 1.1rem; padding-bottom: .4rem;}
[data-testid="stSidebarLogo"], [data-testid="stLogo"] {height: 3.6rem !important; max-width: 100%; width: auto;}
/* Logotipo del encabezado superior (visible cuando el menú lateral está oculto: celular y tablet). */
[data-testid="stHeaderLogo"] {height: 2.9rem !important; width: auto !important; max-width: 70vw;}
</style>
"""


def apply_page_style() -> None:
    """Inyecta el CSS común (márgenes, tipografía de encabezados, avisos y etiquetas)."""
    st.markdown(_CSS, unsafe_allow_html=True)


def page_header(eyebrow: str, title: str, subtitle: Optional[str] = None) -> None:
    """Encabezado uniforme de cada vista: sala/sistema MSV, título corto y una línea de contexto."""
    apply_page_style()
    st.markdown(f'<div class="sn-eyebrow">{eyebrow}</div><div class="sn-title">{title}</div>', unsafe_allow_html=True)
    if subtitle:
        st.markdown(f'<p class="sn-subtitle">{subtitle}</p>', unsafe_allow_html=True)


def callout(text_html: str, status: str = "critical") -> None:
    """Aviso de estado con punto de color + texto (el color nunca va solo)."""
    color = STATUS.get(status, NEUTRAL)
    st.markdown(
        f'<div class="sn-callout" style="background:{color}14;">'
        f'<span class="sn-dot" style="background:{color};"></span><div>{text_html}</div></div>',
        unsafe_allow_html=True,
    )


def chip(text: str, status: Optional[str] = None) -> str:
    """Etiqueta en línea (HTML) con fondo tenue del color de estado."""
    bg = f"{STATUS[status]}26" if status in STATUS else "#f2f2f2"
    return f'<span class="sn-chip" style="background:{bg};">{text}</span>'


def riesgo_status(nivel: str) -> str:
    return {"BAJO": "good", "MODERADO": "warning", "ALTO": "serious", "CRITICO": "critical"}.get(nivel, "")


def fmt_pct(value: float, decimals: int = 1) -> str:
    """Formato de porcentaje con coma decimal (es-PE)."""
    return f"{value:.{decimals}f} %".replace(".", ",")


def fmt_delta_pp(value: float, decimals: int = 1) -> str:
    """Delta en puntos porcentuales con signo explícito (+/-).

    Usa el guion ASCII: `st.metric` decide la dirección de la flecha por el carácter "-" inicial.
    """
    sign = "+" if value >= 0 else "-"
    return f"{sign}{abs(value):.{decimals}f} pp".replace(".", ",")


def provincia_colors(provincias: Iterable[str]) -> Dict[str, str]:
    """Color fijo por provincia (orden alfabético estable), independiente de los filtros."""
    return {p: SERIES[i % len(SERIES)] for i, p in enumerate(sorted(set(provincias)))}


def style_figure(fig: go.Figure, height: int = 380, legend: bool = True) -> go.Figure:
    """Estilo común Plotly: fondo limpio, grilla en línea fina, ejes recesivos y leyenda arriba."""
    fig.update_layout(
        height=height,
        margin=dict(l=12, r=16, t=40 if legend else 16, b=12, pad=4),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family='system-ui, -apple-system, "Segoe UI", sans-serif', size=12, color=INK),
        hoverlabel=dict(bgcolor="white", font_size=12, bordercolor=AXIS),
        showlegend=legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title=None, font=dict(color=INK_2)),
        bargap=0.28,
        bargroupgap=0.08,
    )
    fig.update_xaxes(automargin=True, showgrid=False, linecolor=AXIS, tickfont=dict(color=INK_2), title_font=dict(color=INK_2), zeroline=False)
    fig.update_yaxes(automargin=True, gridcolor=GRID, gridwidth=1, linecolor=AXIS, tickfont=dict(color=INK_2), title_font=dict(color=INK_2), zeroline=False)
    return fig


def add_threshold(fig: go.Figure, value: float = UMBRAL_S5_PCT, axis: str = "y", label: Optional[str] = None) -> None:
    """Línea de referencia del umbral algedónico (25 %) con su etiqueta directa."""
    text = label or f"Umbral S5 · {fmt_pct(value)}"
    if axis == "y":
        fig.add_hline(y=value, line=dict(color=STATUS["critical"], width=1.5, dash="dash"),
                      annotation_text=text, annotation_position="top left",
                      annotation_font=dict(color=STATUS["critical"], size=11))
    else:
        fig.add_vline(x=value, line=dict(color=STATUS["critical"], width=1.5, dash="dash"),
                      annotation_text=text, annotation_position="top",
                      annotation_font=dict(color=STATUS["critical"], size=11))


def show_chart(fig: go.Figure, key: Optional[str] = None) -> None:
    # Sin barra de herramientas de Plotly: en pantallas táctiles tapaba la leyenda. El zoom sigue
    # disponible arrastrando (doble clic restablece) y Streamlit ofrece pantalla completa.
    st.plotly_chart(fig, use_container_width=True, theme=None, key=key,
                    config={"displayModeBar": False, "responsive": True})


def riesgo_table_style(df: pd.DataFrame, column: str):
    """Tinte de estado en la columna de riesgo (texto en tinta principal, color + etiqueta)."""
    def _bg(val: object) -> str:
        key = next((k for k, v in RIESGO_ETIQUETA.items() if v == val), str(val))
        color = RIESGO_COLOR.get(key)
        return f"background-color: {color}33; color: {INK}; font-weight: 600" if color else ""

    return df.style.map(_bg, subset=[column])


def download_csv(df: pd.DataFrame, filename: str, label: str = "Descargar CSV") -> None:
    st.download_button(label, df.to_csv(index=False).encode("utf-8-sig"), file_name=filename,
                       mime="text/csv", icon=":material/download:")
