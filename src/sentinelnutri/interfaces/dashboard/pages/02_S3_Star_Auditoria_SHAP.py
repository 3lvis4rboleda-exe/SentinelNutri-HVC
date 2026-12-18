"""Sala 2 del Dashboard: Soporte a Auditoría S3* (Explicabilidad XAI mediante valores SHAP)."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from sentinelnutri.interfaces.dashboard.app import get_cached_evaluation_metrics, init_services
from sentinelnutri.interfaces.dashboard.ui import (
    DIVERGE_NEG,
    DIVERGE_POS,
    RIESGO_ETIQUETA,
    SERIES,
    chip,
    fmt_delta_pp,
    fmt_pct,
    page_header,
    riesgo_status,
    show_chart,
    style_figure,
)

repo, predictor, _, tool3, tool4, _, _ = init_services()

page_header(
    "Sala 2 · Auditoría S3*",
    "¿Por qué este distrito tiene este riesgo?",
    "Descompone la proyección del modelo en el aporte de cada determinante (valores SHAP, en puntos porcentuales). "
    "En rojo lo que aumenta el riesgo; en azul lo que lo reduce.",
)

preds = repo.get_latest_predictions()
if not preds:
    tool3.execute(anio_corte=2024)
    preds = repo.get_latest_predictions()
preds_sorted = sorted(preds, key=lambda p: p.dci_proyectada_pct, reverse=True)
options = {
    f"{p.distrito} ({p.provincia}) · {fmt_pct(p.dci_proyectada_pct)}": p.ubigeo for p in preds_sorted
}
choice = st.selectbox(
    "Distrito a auditar (ordenados de mayor a menor DCI proyectada)",
    list(options.keys()),
    index=0,
)
exp = tool4.execute(options[choice])

nivel = exp["nivel_riesgo"]
canal = "S5 · Algedónico" if exp["supera_umbral_algedonico"] else "S3 · Control"
st.markdown(
    f"**{exp['distrito']}** · {exp['provincia']} · ubigeo `{exp['ubigeo']}` &nbsp; "
    + chip(f"Riesgo {RIESGO_ETIQUETA.get(nivel, nivel).lower()}", riesgo_status(nivel))
    + chip(canal, "critical" if exp["supera_umbral_algedonico"] else None),
    unsafe_allow_html=True,
)
m1, m2, m3 = st.columns(3)
m1.metric("DCI actual (S3)", fmt_pct(exp["dci_actual_pct"]), border=True, height="stretch")
m2.metric(
    "DCI proyectada (S4)",
    fmt_pct(exp["dci_proyectada_pct"]),
    fmt_delta_pp(exp["dci_proyectada_pct"] - exp["dci_actual_pct"]),
    delta_color="inverse",
    border=True, height="stretch",
)
shap_items = exp.get("contribuciones_shap_ordenadas", [])
if shap_items:
    top_item = max(shap_items, key=lambda c: c["aporte_shap_puntos_pct"])
    with m3.container(border=True, height="stretch", key="kpi-factor"):
        st.caption("Factor que más eleva el riesgo")
        st.markdown(
            f"**{top_item['determinante'].split(' (')[0]}**  \n"
            + chip(fmt_delta_pp(top_item["aporte_shap_puntos_pct"], 2), "critical" if top_item["aporte_shap_puntos_pct"] > 0 else None),
            unsafe_allow_html=True,
        )

col_local, col_global = st.columns(2, gap="large")

with col_local:
    st.markdown("##### Aporte de cada determinante en este distrito")
    if shap_items:
        df_shap = pd.DataFrame(shap_items[:8]).iloc[::-1]
        vals = df_shap["aporte_shap_puntos_pct"]
        labels = df_shap["determinante"].str.split(" \\(").str[0]
        fig = go.Figure(
            go.Bar(
                y=labels,
                x=vals,
                orientation="h",
                marker=dict(color=[DIVERGE_POS if v > 0 else DIVERGE_NEG for v in vals], cornerradius=4),
                text=[fmt_delta_pp(v, 2) for v in vals],
                textposition="outside",
                textfont=dict(color="#191919", size=11),
                cliponaxis=False,
                customdata=df_shap[["determinante", "valor_distrital_observado"]].values,
                hovertemplate="<b>%{customdata[0]}</b><br>Valor observado: %{customdata[1]}<br>Aporte: %{x:+.2f} pp<extra></extra>",
            )
        )
        style_figure(fig, height=420, legend=False)
        span = max(abs(vals.min()), abs(vals.max()), 0.5)
        fig.update_xaxes(title="Aporte SHAP (pp)", range=[-span * 1.45, span * 1.45], showgrid=True, gridcolor="#e7e7e7",
                         zeroline=True, zerolinecolor="#c2c2c2", zerolinewidth=1)
        fig.update_yaxes(gridcolor="rgba(0,0,0,0)")
        show_chart(fig, key="s2_local")

with col_global:
    st.markdown("##### Importancia global en los 100 distritos (2014–2024)")
    metrics = get_cached_evaluation_metrics(repo, predictor)
    global_shap = sorted(metrics["importancia_global_shap"], key=lambda g: g["mean_abs_shap"])
    fig_g = go.Figure(
        go.Bar(
            y=[g["etiqueta"].split(" (")[0] for g in global_shap],
            x=[g["mean_abs_shap"] for g in global_shap],
            orientation="h",
            marker=dict(color=SERIES[0], cornerradius=4),
            text=[f"{g['mean_abs_shap']:.2f}".replace(".", ",") for g in global_shap],
            textposition="outside",
            textfont=dict(color="#191919", size=11),
            cliponaxis=False,
            customdata=[g["etiqueta"] for g in global_shap],
            hovertemplate="<b>%{customdata}</b><br>|SHAP| medio: %{x:.3f} pp<extra></extra>",
        )
    )
    style_figure(fig_g, height=420, legend=False)
    fig_g.update_xaxes(title="Impacto medio absoluto (pp)", showgrid=True, gridcolor="#e7e7e7")
    fig_g.update_yaxes(gridcolor="rgba(0,0,0,0)")
    show_chart(fig_g, key="s2_global")

st.markdown("##### Detalle de contribuciones")
df_det = pd.DataFrame(shap_items)
if not df_det.empty:
    df_det["efecto"] = df_det["efecto"].map({"INCREMENTA_RIESGO": "Aumenta el riesgo", "ATENUA_RIESGO": "Reduce el riesgo"}).fillna(df_det["efecto"])
    st.dataframe(
        df_det[["determinante", "valor_distrital_observado", "aporte_shap_puntos_pct", "efecto"]],
        hide_index=True,
        use_container_width=True,
        column_config={
            "determinante": st.column_config.TextColumn("Determinante", width="large"),
            "valor_distrital_observado": st.column_config.NumberColumn("Valor observado", format="%.2f"),
            "aporte_shap_puntos_pct": st.column_config.NumberColumn("Aporte SHAP (pp)", format="%+.3f"),
            "efecto": "Efecto",
        },
    )
