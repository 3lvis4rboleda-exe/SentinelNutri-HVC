"""Sala 1 del Dashboard: Homeostato S3-S4 (situación actual vs. proyección del Sistema 4)."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from sentinelnutri.interfaces.dashboard.app import init_services
from sentinelnutri.interfaces.dashboard.ui import (
    RIESGO_COLOR,
    RIESGO_ETIQUETA,
    RIESGO_ORDEN,
    SERIES,
    UMBRAL_S5_PCT,
    add_threshold,
    download_csv,
    fmt_delta_pp,
    fmt_pct,
    page_header,
    riesgo_table_style,
    show_chart,
    style_figure,
)

repo, _, _, tool3, _, _, _ = init_services()

page_header(
    "Sala 1 · Homeostato S3–S4",
    "Situación actual frente a la proyección",
    "Compara la DCI actual (S3, control) con la proyectada por el modelo (S4, inteligencia) "
    f"y marca los distritos que cruzan el umbral algedónico de {fmt_pct(UMBRAL_S5_PCT)}.",
)

preds = repo.get_latest_predictions()
if not preds:
    tool3.execute(anio_corte=2024)
    preds = repo.get_latest_predictions()

districts_meta = {d.ubigeo: d for d in repo.get_all_districts()}
df_preds = pd.DataFrame(
    [
        {
            "ubigeo": p.ubigeo,
            "provincia": p.provincia,
            "distrito": p.distrito,
            "red_salud": p.red_salud,
            "dci_actual": p.dci_actual_pct,
            "dci_proyectada": p.dci_proyectada_pct,
            "riesgo": p.nivel_riesgo.value,
            "algedonico": p.supera_umbral_algedonico,
            "lat": districts_meta[p.ubigeo].latitud if p.ubigeo in districts_meta else -12.78,
            "lon": districts_meta[p.ubigeo].longitud if p.ubigeo in districts_meta else -74.97,
            "altitud": districts_meta[p.ubigeo].altitud_msnm if p.ubigeo in districts_meta else 3500,
        }
        for p in preds
    ]
)

# --- Filtro único que gobierna toda la vista -------------------------------------------
TODAS = "Todas las provincias"
provincias = sorted(df_preds["provincia"].unique().tolist())
f1, f2 = st.columns([1, 2])
selected_prov = f1.selectbox("Provincia (red de salud)", [TODAS] + provincias, index=0)
solo_s5 = f2.toggle("Mostrar solo distritos en alerta S5", value=False)

df_view = df_preds if selected_prov == TODAS else df_preds[df_preds["provincia"] == selected_prov]
if solo_s5:
    df_view = df_view[df_view["algedonico"]]

n = len(df_view)
act = float(df_view["dci_actual"].mean()) if n else 0.0
proj = float(df_view["dci_proyectada"].mean()) if n else 0.0
k1, k2, k3, k4 = st.columns(4)
k1.metric("Distritos en la vista", f"{n}", border=True, height="stretch")
k2.metric("DCI actual promedio (S3)", fmt_pct(act), border=True, height="stretch")
k3.metric("DCI proyectada promedio (S4)", fmt_pct(proj), fmt_delta_pp(proj - act), delta_color="inverse", border=True, height="stretch")
k4.metric("En alerta S5", f"{int(df_view['algedonico'].sum())}", border=True, height="stretch")

if df_view.empty:
    st.info("No hay distritos que cumplan el filtro.")
    st.stop()

col_bar, col_map = st.columns([1.35, 1], gap="large")

with col_bar:
    if selected_prov == TODAS and not solo_s5:
        st.markdown("##### DCI por provincia")
        agg = (
            df_view.groupby("provincia")
            .agg(actual=("dci_actual", "mean"), proyectada=("dci_proyectada", "mean"), maximo=("dci_proyectada", "max"))
            .reset_index()
            .sort_values("proyectada", ascending=False)
        )
        x = agg["provincia"]
        custom, extra_tpl = agg["maximo"], "Máximo distrital: %{customdata:.1f} %"
    else:
        st.markdown(f"##### DCI por distrito · {selected_prov if selected_prov != TODAS else 'alerta S5'}")
        agg = df_view.sort_values("dci_proyectada", ascending=False).rename(
            columns={"dci_actual": "actual", "dci_proyectada": "proyectada"}
        )
        x = agg["distrito"]
        custom, extra_tpl = agg["provincia"], "Provincia: %{customdata}"

    fig = go.Figure()
    fig.add_bar(x=x, y=agg["actual"], name="Actual (S3)", marker=dict(color=SERIES[0], cornerradius=4),
                hovertemplate="%{x}<br>Actual: %{y:.1f} %<extra></extra>")
    fig.add_bar(x=x, y=agg["proyectada"], name="Proyectada (S4)", marker=dict(color=SERIES[1], cornerradius=4),
                customdata=custom, hovertemplate="%{x}<br>Proyectada: %{y:.1f} %<br>" + extra_tpl + "<extra></extra>")
    if selected_prov == TODAS and not solo_s5:
        fig.add_scatter(x=x, y=agg["maximo"], mode="markers", name="Máximo distrital (S4)",
                        marker=dict(symbol="diamond", size=10, color=SERIES[2], line=dict(color="white", width=2)),
                        hovertemplate="%{x}<br>Máximo distrital: %{y:.1f} %<extra></extra>")
    add_threshold(fig)
    style_figure(fig, height=400)
    fig.update_layout(barmode="group", bargap=0.7 if len(agg) <= 2 else 0.5 if len(agg) <= 4 else 0.28)
    fig.update_yaxes(title="DCI (%)", rangemode="tozero")
    show_chart(fig, key="s1_bar")

with col_map:
    st.markdown("##### Mapa de riesgo")
    fig_map = go.Figure()
    for nivel in RIESGO_ORDEN:
        sub = df_view[df_view["riesgo"] == nivel]
        if sub.empty:
            continue
        fig_map.add_trace(
            go.Scattermap(
                lat=sub["lat"], lon=sub["lon"], mode="markers", name=RIESGO_ETIQUETA[nivel],
                marker=dict(size=(8 + (sub["dci_proyectada"] - 10).clip(lower=0) * 0.7).tolist(),
                            color=RIESGO_COLOR[nivel], opacity=0.9),
                customdata=sub[["distrito", "provincia", "dci_actual", "dci_proyectada"]].values,
                hovertemplate="<b>%{customdata[0]}</b> · %{customdata[1]}<br>"
                "Actual: %{customdata[2]:.1f} %<br>Proyectada: %{customdata[3]:.1f} %<extra>"
                + RIESGO_ETIQUETA[nivel] + "</extra>",
            )
        )
    fig_map.update_layout(
        map=dict(style="carto-positron", center=dict(lat=float(df_view["lat"].mean()), lon=float(df_view["lon"].mean())),
                 zoom=7.2 if selected_prov == TODAS and not solo_s5 else 8.2),
    )
    style_figure(fig_map, height=400)
    fig_map.update_layout(margin=dict(l=0, r=0, t=36, b=0))
    show_chart(fig_map, key="s1_map")
    st.caption("Tamaño del punto: DCI proyectada. Color: nivel de riesgo.")

st.markdown("##### Detalle por distrito")
tabla = df_view.sort_values("dci_proyectada", ascending=False)[
    ["ubigeo", "provincia", "distrito", "red_salud", "altitud", "dci_actual", "dci_proyectada", "riesgo", "algedonico"]
].copy()
tabla["riesgo"] = tabla["riesgo"].map(RIESGO_ETIQUETA)
st.dataframe(
    riesgo_table_style(tabla, "riesgo"),
    hide_index=True,
    use_container_width=True,
    height=min(420, 38 + 35 * len(tabla)),
    column_config={
        "ubigeo": st.column_config.TextColumn("Ubigeo", width="small"),
        "provincia": "Provincia",
        "distrito": "Distrito",
        "red_salud": "Red de salud",
        "altitud": st.column_config.NumberColumn("Altitud (msnm)", format="%d"),
        "dci_actual": st.column_config.NumberColumn("DCI actual (S3)", format="%.1f %%"),
        "dci_proyectada": st.column_config.ProgressColumn(
            "DCI proyectada (S4)", format="%.1f %%", min_value=0.0, max_value=max(40.0, float(tabla["dci_proyectada"].max()))
        ),
        "riesgo": "Nivel de riesgo",
        "algedonico": st.column_config.CheckboxColumn("Alerta S5"),
    },
)
download_csv(tabla, "homeostato_s3_s4.csv")
