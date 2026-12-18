"""Vista 5 del Dashboard Streamlit: Modelo Axiológico de Parra Luna (PRVU, ISDH-HVC y Regla Fija 4)."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from sentinelnutri.domain.rules.parra_luna_axiological import (
    EXCLUDED_PRVU_DIMENSIONS,
    PRVU_DIMENSIONS,
    evaluate_axiological_governance_rule,
)
from sentinelnutri.interfaces.dashboard.app import get_cached_parra_luna_bundle, init_services
from sentinelnutri.interfaces.dashboard.ui import (
    CANAL_ETIQUETA,
    NEUTRAL,
    SERIES,
    callout,
    fmt_delta_pp,
    page_header,
    show_chart,
    style_figure,
)

repo, _, _, tool3, _, _, _ = init_services()

page_header(
    "Sala 5 · Modelo axiológico de Parra Luna",
    "Desarrollo sistémico nutricional (ISDH-HVC)",
    "Mide qué tan equilibrado es el desarrollo de cada distrito en 6 valores del PRVU (salud, riqueza, seguridad, "
    "conocimiento, justicia distributiva y adaptación a la naturaleza), penalizado por la inejecución del PAN 0001: "
    "ISDH-HVC = Y / X. La Regla Fija 4 clasifica el equilibrio y sugiere la acción para S3.",
)

pl_bundle = get_cached_parra_luna_bundle(repo, tool3)
summary = pl_bundle["summary"]
s5_ubigeos = pl_bundle["s5_ubigeos"]
score_obj_2024_by_ubigeo = pl_bundle["score_obj_2024_by_ubigeo"]

g2014 = summary["progreso_longitudinal"]["anio_2014"]
g2024 = summary["progreso_longitudinal"]["anio_2024"]
gs5 = summary["comparativo_2024_s5_vs_s3"]["distritos_s5_algedonicos"]
corr = summary["correlaciones_isdh_vs_dci"]
gov_ax = summary["reglas_axiologicas_gobernanza_2024"]["resumen_estados_2024"]

def _p(v: float, d: int = 2) -> str:
    return f"{v:.{d}f} %".replace(".", ",")


def _n(v: float, d: int = 4) -> str:
    return f"{v:.{d}f}".replace(".", ",")


c1, c2, c3, c4 = st.columns(4)
c1.metric("ISDH-HVC aritmético 2024", _p(g2024["ISDH_HVC_arit"] * 100),
          fmt_delta_pp((g2024["ISDH_HVC_arit"] - g2014["ISDH_HVC_arit"]) * 100, 2) + " vs. 2014", border=True, height="stretch")
c2.metric("ISDH-HVC geométrico 2024", _p(g2024["ISDH_HVC_geom"] * 100),
          fmt_delta_pp((g2024["ISDH_HVC_geom"] - g2014["ISDH_HVC_geom"]) * 100, 2) + " vs. 2014", border=True, height="stretch")
_ds = g2024["sigma_Y"] - g2014["sigma_Y"]
c3.metric("Desequilibrio axiológico (σ_Y)", _n(g2024["sigma_Y"]),
          ("+" if _ds >= 0 else "-") + _n(abs(_ds)) + " vs. 2014", delta_color="inverse",
          help="Dispersión entre las 6 dimensiones: más alto = desarrollo menos equilibrado.", border=True, height="stretch")
c4.metric("Correlación ISDH–DCI", _n(corr["corte_2024_spearman_rho"]),
          help=f"Spearman ρ (2024). Pearson r = {_n(corr['corte_2024_pearson_r'])}. Negativa: a mayor ISDH, menor DCI.", border=True, height="stretch")

st.markdown("##### Regla Fija 4 · Estado de equilibrio axiológico (2024)")
r1, r2, r3, r4 = st.columns(4)
r1.metric("Desequilibrio crítico", f"{gov_ax['desequilibrio_critico']}", help="ISDH geométrico < 45 % o σ_Y ≥ 0,22.", border=True, height="stretch")
r2.metric("Espejismo asistencial", f"{gov_ax['espejismo_asistencial_count']}", help="Seguridad ≥ 85 % con justicia distributiva < 40 % o adaptación < 35 %.", border=True, height="stretch")
r3.metric("Alerta pre-algedónica", f"{gov_ax['alerta_pre_algedonica_count']}", help="Colapso axiológico antes de que la DCI supere el 25 %.", border=True, height="stretch")
r4.metric("Ejecución PAN < 75 %", f"{gov_ax['alerta_inejecucion_pan_count']}", help="Ejecución MEF del PAN 0001 menor a 75 % (X > 1,25).", border=True, height="stretch")
st.caption("Número de distritos en cada condición.")

scores_2024 = summary["scores_2024"]
df_2024 = pd.DataFrame(scores_2024)
s5_set = set(s5_ubigeos)
df_2024["canal_msv"] = df_2024["ubigeo"].apply(lambda u: "S5_ALGEDONICO" if u in s5_set else "S3_CONTROL")

_estado_txt = {
    "DESEQUILIBRIO_CRITICO_AXIOLOGICO": "desequilibrio crítico",
    "DESEQUILIBRIO_MODERADO": "desequilibrio moderado",
}
dist_options = {
    f"{r['distrito']} ({r['provincia']}) · ISDH {_p(r['isdh_hvc_geom_pct'], 1)} · "
    f"{_estado_txt.get(r['estado_equilibrio_axiologico'], 'equilibrado')}": r
    for r in sorted(scores_2024, key=lambda r: r["isdh_hvc_geom_pct"])
}
st.divider()
selected_label = st.selectbox(
    "Distrito a comparar con el perfil regional (ordenados de menor a mayor ISDH)",
    options=list(dist_options.keys()),
    index=0,
)
selected_row = dist_options[selected_label]
selected_dec = evaluate_axiological_governance_rule(score_obj_2024_by_ubigeo[selected_row["ubigeo"]])

_estado = selected_dec.estado_equilibrio_axiologico
_status = {"DESEQUILIBRIO_CRITICO_AXIOLOGICO": "critical", "DESEQUILIBRIO_MODERADO": "warning"}.get(_estado, "good")
_detalle = (
    f"<b>{selected_dec.distrito}</b> ({selected_dec.provincia}) · <b>{_estado_txt.get(_estado, 'equilibrado').capitalize()}</b><br>"
    f"Dimensión más baja: <b>{selected_dec.cuello_de_botella_label}</b> ({_p(selected_dec.cuello_de_botella_valor * 100, 1)}) · "
    f"Brecha de horizontalización: <b>{_p(selected_dec.brecha_horizontalizacion * 100, 1).replace(' %', ' pp')}</b>"
)
if _status != "good":
    _detalle += f" · Prioridad: <b>{selected_dec.oei_prioritario}</b>"
    if _status == "critical":
        _detalle += f" ({selected_dec.sector_prioritario})"
    _detalle += f"<br><b>Acción equilibradora para S3:</b> {selected_dec.accion_equilibradora_s3}"
callout(_detalle, status=_status)

col_left, col_right = st.columns(2, gap="large")
dim_labels = ["Salud", "Riqueza", "Seguridad", "Conocimiento", "Justicia distrib.", "Adaptación nat."]

with col_left:
    st.markdown("##### Perfil PRVU comparado")
    v_sel = [
        selected_row["y1_salud_S"] * 100.0,
        selected_row["y2_riqueza_RM"] * 100.0,
        selected_row["y3_seguridad_Se"] * 100.0,
        selected_row["y4_conocimiento_CO"] * 100.0,
        selected_row["y6_justicia_distributiva_JD"] * 100.0,
        selected_row["y7_adaptacion_natural_CN"] * 100.0,
    ]
    series = [
        (f"Línea base 2014 ({_p(g2014['ISDH_HVC_arit'] * 100, 1)})", [g2014[d] * 100.0 for d in PRVU_DIMENSIONS], NEUTRAL, "dot", "diamond"),
        (f"Promedio regional 2024 ({_p(g2024['ISDH_HVC_arit'] * 100, 1)})", [g2024[d] * 100.0 for d in PRVU_DIMENSIONS], SERIES[0], "solid", "circle"),
        (f"Distritos S5 (n = {gs5['n']}, {_p(gs5['ISDH_HVC_arit'] * 100, 1)})", [gs5[d] * 100.0 for d in PRVU_DIMENSIONS], SERIES[2], "dash", "square"),
        (f"{selected_row['distrito']} ({_p(selected_row['isdh_hvc_arit_pct'], 1)})", v_sel, SERIES[1], "solid", "triangle-up"),
    ]
    fig1 = go.Figure()
    for name, vals, color, dash, symbol in series:
        fig1.add_scatter(
            x=dim_labels, y=vals, mode="lines+markers", name=name,
            line=dict(color=color, width=2, dash=dash),
            marker=dict(size=9, symbol=symbol, color=color, line=dict(color="white", width=1.5)),
            hovertemplate="%{x}: %{y:.1f} %<extra>" + name.split(" (")[0] + "</extra>",
        )
    style_figure(fig1, height=420)
    fig1.update_layout(legend=dict(orientation="h", y=-0.18, yanchor="top"), margin=dict(t=12))
    fig1.update_yaxes(title="Realización axiológica (%)", range=[0, 105])
    show_chart(fig1, key="s5_prvu")

with col_right:
    st.markdown("##### ISDH-HVC por provincia (2024)")
    provs = sorted(summary["provincias_2024"].keys(), key=lambda p: summary["provincias_2024"][p]["ISDH_HVC_geom"])
    fig2 = go.Figure()
    fig2.add_bar(x=provs, y=[summary["provincias_2024"][p]["ISDH_HVC_arit"] * 100.0 for p in provs], name="Aritmético (Y_arit / X)",
                 marker=dict(color=SERIES[0], cornerradius=4), hovertemplate="%{x}<br>Aritmético: %{y:.1f} %<extra></extra>")
    fig2.add_bar(x=provs, y=[summary["provincias_2024"][p]["ISDH_HVC_geom"] * 100.0 for p in provs], name="Geométrico (Y_geom / X)",
                 marker=dict(color=SERIES[1], cornerradius=4), hovertemplate="%{x}<br>Geométrico: %{y:.1f} %<extra></extra>")
    style_figure(fig2, height=420)
    fig2.update_layout(barmode="group")

    fig2.update_yaxes(title="ISDH-HVC (%)", rangemode="tozero")
    show_chart(fig2, key="s5_prov")

st.markdown("##### Ranking distrital 2024 (Regla Fija 4)")
tabla = df_2024[
    [
        "provincia", "distrito", "canal_msv", "estado_equilibrio_axiologico", "cuello_de_botella_prvu",
        "espejismo_asistencial", "alerta_pre_algedonica", "tasa_dci_pct", "ejecucion_pan_mef_pct",
        "desequilibrio_axiologico_sigma", "brecha_horizontalizacion", "denominador_X_inejecucion_pan",
        "isdh_hvc_arit_pct", "isdh_hvc_geom_pct",
    ]
].sort_values("isdh_hvc_geom_pct").copy()
tabla["canal_msv"] = tabla["canal_msv"].map(lambda v: CANAL_ETIQUETA.get(v, v))
tabla["estado_equilibrio_axiologico"] = tabla["estado_equilibrio_axiologico"].map(lambda v: _estado_txt.get(v, "equilibrado").capitalize())
st.dataframe(
    tabla,
    hide_index=True,
    use_container_width=True,
    height=440,
    column_config={
        "provincia": "Provincia",
        "distrito": "Distrito",
        "canal_msv": "Canal",
        "estado_equilibrio_axiologico": "Equilibrio",
        "cuello_de_botella_prvu": "Dimensión más baja",
        "espejismo_asistencial": st.column_config.CheckboxColumn("Espejismo asistencial"),
        "alerta_pre_algedonica": st.column_config.CheckboxColumn("Alerta pre-algedónica"),
        "tasa_dci_pct": st.column_config.NumberColumn("DCI (%)", format="%.1f"),
        "ejecucion_pan_mef_pct": st.column_config.NumberColumn("Ejec. PAN (%)", format="%.1f"),
        "desequilibrio_axiologico_sigma": st.column_config.NumberColumn("σ_Y", format="%.3f"),
        "brecha_horizontalizacion": st.column_config.NumberColumn("Brecha horiz.", format="%.3f"),
        "denominador_X_inejecucion_pan": st.column_config.NumberColumn("X", format="%.3f"),
        "isdh_hvc_arit_pct": st.column_config.NumberColumn("ISDH arit. (%)", format="%.1f"),
        "isdh_hvc_geom_pct": st.column_config.ProgressColumn("ISDH geom. (%)", format="%.1f", min_value=0.0, max_value=100.0),
    },
)

with st.expander("Dimensiones del PRVU excluidas y por qué"):
    for dim_name, reason in EXCLUDED_PRVU_DIMENSIONS.items():
        st.markdown(f"- **{dim_name}:** {reason}")
