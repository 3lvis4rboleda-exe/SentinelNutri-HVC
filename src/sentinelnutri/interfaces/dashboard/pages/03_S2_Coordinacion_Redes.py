"""Sala 3 del Dashboard: Coordinación S2 de las 7 Redes de Salud Provinciales y recomendaciones sectoriales."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from sentinelnutri.interfaces.dashboard.app import init_services
from sentinelnutri.interfaces.dashboard.ui import (
    CANAL_ETIQUETA,
    ESTADO_HITL_ETIQUETA,
    SEQUENTIAL_BLUE,
    add_threshold,
    chip,
    fmt_pct,
    page_header,
    provincia_colors,
    show_chart,
    style_figure,
)

repo, _, _, tool3, tool4, tool5, tool6 = init_services()

page_header(
    "Sala 3 · Coordinación S2",
    "Redes de salud provinciales y acción sectorial",
    "Evolución 2014–2024 de la DCI por red de salud, relación entre ejecución del presupuesto PAN 0001 y DCI, "
    "y recomendaciones diferenciadas para Salud, Agua y Agricultura/MIDIS alineadas al PEI 2020–2027.",
)

all_series = repo.get_historical_series(anio_inicio=2014, anio_fin=2024)
if all_series:
    df_series = pd.DataFrame(
        [
            {
                "anio": r.anio,
                "provincia": r.provincia,
                "distrito": r.distrito,
                "dci_pct": r.tasa_dci_pct,
                "ejecucion_pan": r.ejecucion_pan_mef_pct,
                "agua_cloro": r.agua_cloro_adecuado_pct,
                "heladas": r.dias_heladas_anual,
            }
            for r in all_series
        ]
    )
    colors = provincia_colors(df_series["provincia"])
    TODAS = "Todas las provincias"
    sel_prov = st.selectbox("Provincia (red de salud)", [TODAS] + sorted(colors), index=0)
    df_view = df_series if sel_prov == TODAS else df_series[df_series["provincia"] == sel_prov]

    col1, col2 = st.columns(2, gap="large")
    with col1:
        st.markdown("##### Evolución de la DCI por red provincial")
        fig_t = go.Figure()
        for prov, grp in df_view.groupby("provincia"):
            yearly = grp.groupby("anio")["dci_pct"].mean()
            fig_t.add_scatter(
                x=yearly.index, y=yearly.values, mode="lines+markers", name=prov,
                line=dict(color=colors[prov], width=2), marker=dict(size=7, line=dict(color="white", width=1.5)),
                hovertemplate=f"<b>{prov}</b><br>%{{x}}: %{{y:.1f}} %<extra></extra>",
            )
        add_threshold(fig_t)
        style_figure(fig_t, height=400)
        fig_t.update_layout(hovermode="x unified")
        fig_t.update_xaxes(title=None, dtick=1)
        fig_t.update_yaxes(title="DCI promedio (%)")
        show_chart(fig_t, key="s3_time")

    with col2:
        st.markdown("##### Ejecución PAN 0001 vs. DCI distrital (2024)")
        df_2024 = df_view[df_view["anio"] == 2024]
        fig_s = go.Figure(
            go.Scatter(
                x=df_2024["ejecucion_pan"], y=df_2024["dci_pct"], mode="markers",
                marker=dict(size=10, color=df_2024["agua_cloro"], colorscale=SEQUENTIAL_BLUE,
                            line=dict(color="white", width=1.5),
                            colorbar=dict(title=dict(text="Agua con<br>cloro (%)", font=dict(size=11)), thickness=12)),
                customdata=df_2024[["distrito", "provincia", "agua_cloro"]].values,
                hovertemplate="<b>%{customdata[0]}</b> · %{customdata[1]}<br>Ejecución PAN: %{x:.1f} %<br>"
                "DCI: %{y:.1f} %<br>Agua con cloro: %{customdata[2]:.1f} %<extra></extra>",
            )
        )
        add_threshold(fig_s)
        style_figure(fig_s, height=400, legend=False)
        fig_s.update_xaxes(title="Ejecución presupuestal PAN (%)", showgrid=True, gridcolor="#e7e7e7")
        fig_s.update_yaxes(title="DCI (%)")
        show_chart(fig_s, key="s3_scatter")
        st.caption("Más ejecución presupuestal no garantiza menos DCI: los distritos sobre la línea roja exigen acción intersectorial.")

st.divider()
st.markdown("##### Generar recomendación sectorial")
preds = repo.get_latest_predictions()
if not preds:
    tool3.execute(anio_corte=2024)
    preds = repo.get_latest_predictions()
preds_sorted = sorted(preds, key=lambda p: p.dci_proyectada_pct, reverse=True)
opts = {f"{p.distrito} ({p.provincia}) · {fmt_pct(p.dci_proyectada_pct)}": p.ubigeo for p in preds_sorted}
g1, g2 = st.columns([3, 1], vertical_alignment="bottom")
sel_label = g1.selectbox("Distrito", list(opts.keys()), index=0)
if g2.button("Generar y enrutar", icon=":material/send:", type="primary", use_container_width=True):
    with st.spinner("Redactando informe S4 y aplicando las reglas fijas de enrutamiento..."):
        exp_sel = tool4.execute(opts[sel_label])
        rep_sel = tool5.execute(exp_sel)
        tool6.execute_dispatch(rep_sel["informe"])
    canal = rep_sel["informe"]["canal_destino"]
    st.success(f"Informe generado para {exp_sel['distrito']} y enrutado a {CANAL_ETIQUETA.get(canal, canal)}.")
st.caption(
    "Si la DCI proyectada supera el 25 %, la alerta va directo al Consejo Regional (S5). "
    "Si no, queda pendiente de aprobación humana en S3 antes de publicarse."
)

st.markdown("##### Alertas y recomendaciones recientes")
alerts = repo.get_all_alerts()
if not alerts:
    st.info("Aún no hay alertas generadas.")
for a in alerts[:8]:
    canal = a.get("canal_destino", "")
    estado = a.get("estado_aprobacion_humana", "")
    estado_status = {"ALGEDONICO_DIRECTO_S5": "critical", "PENDIENTE_APROBACION": "warning", "APROBADO_S3": "good"}.get(estado)
    with st.expander(f"{a['distrito']} ({a['provincia']}) · {CANAL_ETIQUETA.get(canal, canal)} · {ESTADO_HITL_ETIQUETA.get(estado, estado)}"):
        st.markdown(chip(CANAL_ETIQUETA.get(canal, canal)) + chip(ESTADO_HITL_ETIQUETA.get(estado, estado), estado_status),
                    unsafe_allow_html=True)
        st.markdown(f"**Síntesis S4.** {a['sintesis_narrativa_s4']}")
        r1, r2, r3 = st.columns(3)
        r1.markdown(f"**Salud (DIRESA)**  \n{a['recomendacion_salud']}")
        r2.markdown(f"**Agua y saneamiento (DRVCS)**  \n{a['recomendacion_agua_saneamiento']}")
        r3.markdown(f"**Agricultura y MIDIS**  \n{a['recomendacion_agricultura_midis']}")
        st.caption(f"Alineación: {a['oei_pei_vinculados']} · {a['ods_vinculados']}")

if alerts:
    with st.expander("Ver todas las alertas en tabla"):
        st.dataframe(pd.DataFrame(alerts), hide_index=True, use_container_width=True)
