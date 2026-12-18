"""Portada del Dashboard: estado general, distritos en alerta S5 y acceso a las 5 Salas MSV."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from sentinelnutri.interfaces.dashboard.app import init_services
from sentinelnutri.interfaces.dashboard.ui import (
    RIESGO_COLOR,
    RIESGO_ETIQUETA,
    RIESGO_ORDEN,
    UMBRAL_S5_PCT,
    callout,
    fmt_delta_pp,
    fmt_pct,
    page_header,
    show_chart,
    style_figure,
)

repo, _, _, tool3, _, _, _ = init_services()

preds = repo.get_latest_predictions()
if not preds:
    tool3.execute(anio_corte=2024)
    preds = repo.get_latest_predictions()
alerts = repo.get_all_alerts()

page_header(
    "Sistema 4 del MSV · GORE Huancavelica",
    "Alerta temprana de desnutrición crónica infantil",
    "Proyección de la DCI en los 100 distritos de las 7 provincias con CatBoost + SHAP. "
    f"Cuando un distrito supera el {fmt_pct(UMBRAL_S5_PCT)} proyectado, la alerta va directo al Consejo Regional (S5); "
    "el resto pasa por aprobación humana en la Gerencia de Desarrollo Social (S3).",
)

df = pd.DataFrame(
    [
        {
            "ubigeo": p.ubigeo,
            "provincia": p.provincia,
            "distrito": p.distrito,
            "dci_actual": p.dci_actual_pct,
            "dci_proyectada": p.dci_proyectada_pct,
            "riesgo": p.nivel_riesgo.value,
            "s5": p.supera_umbral_algedonico,
        }
        for p in preds
    ]
)
criticos = df[df["s5"]].sort_values("dci_proyectada", ascending=False)
pendientes = sum(1 for a in alerts if a.get("estado_aprobacion_humana") == "PENDIENTE_APROBACION")

if not criticos.empty:
    prov_txt = ", ".join(f"{p} ({n})" for p, n in criticos["provincia"].value_counts().items())
    callout(
        f"<b>{len(criticos)} distritos superan el umbral algedónico</b> y se notifican directo al Consejo Regional (S5). "
        f"Provincias afectadas: {prov_txt}.",
        status="critical",
    )
else:
    callout("<b>Ningún distrito supera el umbral algedónico.</b> Las alertas siguen el canal de control S3.", status="good")

dci_act = float(df["dci_actual"].mean()) if not df.empty else 0.0
dci_proj = float(df["dci_proyectada"].mean()) if not df.empty else 0.0
k1, k2, k3, k4 = st.columns(4)
k1.metric("Distritos monitoreados", f"{len(df)}", help="100 distritos de las 7 provincias de Huancavelica.", border=True, height="stretch")
k2.metric(
    "DCI proyectada promedio (S4)",
    fmt_pct(dci_proj),
    fmt_delta_pp(dci_proj - dci_act) + " vs. actual",
    delta_color="inverse",
    help=f"DCI actual promedio (S3): {fmt_pct(dci_act)}. Referencia nacional: 12,1 %.",
    border=True, height="stretch",
)
k3.metric("Alertas S5 (> 25 %)", f"{len(criticos)}", help="Regla Fija 2: el canal algedónico se activa siempre sobre el umbral.", border=True, height="stretch")
k4.metric("Pendientes de aprobación S3", f"{pendientes}", help="Regla Fija 3: requieren aprobación humana (Telegram/Gmail).", border=True, height="stretch")

col_tab, col_dist = st.columns([1.35, 1], gap="large")

with col_tab:
    st.markdown("##### Distritos en alerta S5")
    if criticos.empty:
        st.caption("Sin distritos sobre el umbral.")
    else:
        top = criticos[["distrito", "provincia", "dci_actual", "dci_proyectada"]]
        st.dataframe(
            top,
            hide_index=True,
            use_container_width=True,
            height=min(38 + 35 * len(top), 320),
            column_config={
                "distrito": st.column_config.TextColumn("Distrito"),
                "provincia": st.column_config.TextColumn("Provincia"),
                "dci_actual": st.column_config.NumberColumn("DCI actual", format="%.1f %%"),
                "dci_proyectada": st.column_config.ProgressColumn(
                    "DCI proyectada", format="%.1f %%", min_value=0.0, max_value=max(40.0, float(top["dci_proyectada"].max()))
                ),
            },
        )

with col_dist:
    st.markdown("##### Distritos por nivel de riesgo")
    counts = df["riesgo"].value_counts().reindex(RIESGO_ORDEN, fill_value=0)
    fig = go.Figure(
        go.Bar(
            y=[RIESGO_ETIQUETA[k] for k in counts.index],
            x=counts.values,
            orientation="h",
            marker=dict(color=[RIESGO_COLOR[k] for k in counts.index], cornerradius=4),
            text=[f"{v}" for v in counts.values],
            textposition="outside",
            textfont=dict(color="#191919"),
            hovertemplate="%{y}: %{x} distritos<extra></extra>",
            cliponaxis=False,
        )
    )
    style_figure(fig, height=250, legend=False)
    fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)")
    fig.update_xaxes(title="Distritos", showgrid=True, gridcolor="#e7e7e7")
    show_chart(fig, key="home_riesgo")

st.markdown("##### Salas del Modelo de Sistema Viable")
salas = [
    ("pages/01_S4_S3_Homeostato.py", "1 · Homeostato S3–S4", ":material/monitoring:",
     "Situación actual frente a la proyección por provincia y distrito, con mapa territorial."),
    ("pages/02_S3_Star_Auditoria_SHAP.py", "2 · Auditoría S3* (SHAP)", ":material/fact_check:",
     "Por qué el modelo asigna cada nivel de riesgo: aporte de cada determinante."),
    ("pages/03_S2_Coordinacion_Redes.py", "3 · Coordinación S2", ":material/hub:",
     "Evolución 2014–2024 de las redes de salud, presupuesto PAN y recomendaciones sectoriales."),
    ("pages/04_S5_Canal_Algedonico_ODS.py", "4 · Canal S5 y gobernanza", ":material/campaign:",
     "Desempeño del modelo, aprobaciones HITL, reentrenamiento y registro de cargas."),
    ("pages/05_S4_Modelo_Axiologico_Parra_Luna.py", "5 · Modelo axiológico", ":material/balance:",
     "Índice ISDH-HVC de Parra Luna y Regla Fija 4 por distrito y provincia."),
]
for fila in (salas[:3], salas[3:]):
    cols = st.columns(3)
    for col, (path, title, icon, desc) in zip(cols, fila):
        with col.container(border=True, height="stretch"):
            st.page_link(path, label=title, icon=icon)
            st.caption(desc)

with st.expander("Cómo leer este tablero"):
    st.markdown(
        "- **DCI:** desnutrición crónica infantil en menores de 5 años (%).\n"
        "- **S3 · Control:** situación actual que gestiona la Gerencia Regional de Desarrollo Social.\n"
        "- **S4 · Inteligencia:** proyección del modelo CatBoost para el siguiente año.\n"
        f"- **S5 · Canal algedónico:** alerta directa al Consejo Regional cuando la DCI proyectada supera {fmt_pct(UMBRAL_S5_PCT)}.\n"
        "- **S3\\* · Auditoría:** explicación SHAP de cada predicción (qué variables suben o bajan el riesgo).\n"
        "- **HITL:** aprobación humana obligatoria antes de publicar una alerta en el canal S3.\n"
        "- El riesgo numérico lo calcula siempre el modelo, nunca el LLM (Regla Fija 1)."
    )
