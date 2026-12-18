"""Sala 4 del Dashboard: Canal Algedónico S5, gobernanza HITL, MLOps y registro de cargas."""

import json
import os
import urllib.request

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from sentinelnutri.application.retrain_model_service import RetrainModelUseCase
from sentinelnutri.interfaces.dashboard.app import (
    clear_dashboard_caches,
    get_cached_evaluation_metrics,
    init_services,
)
from sentinelnutri.interfaces.dashboard.ui import (
    CANAL_ETIQUETA,
    ESTADO_HITL_ETIQUETA,
    NEUTRAL,
    SERIES,
    STATUS,
    page_header,
    show_chart,
    style_figure,
)

repo, predictor, _, _, _, _, _ = init_services()

page_header(
    "Sala 4 · Canal algedónico S5 y gobernanza",
    "Desempeño del modelo y control de las alertas",
    "Métricas de validación del motor CatBoost frente a la meta AUC-ROC ≥ 0,90, aprobaciones humanas (HITL), "
    "reentrenamiento MLOps y trazabilidad SHA-256 de cada carga de datos (ODS 2, 3 y 6).",
)
metrics = get_cached_evaluation_metrics(repo, predictor)
m_glob = metrics["metricas_globales"]


def _num(v: float) -> str:
    return f"{v:.4f}".replace(".", ",")


c1, c2, c3, c4 = st.columns(4)
c1.metric("AUC-ROC", _num(m_glob["auc_roc"]), "Cumple meta ≥ 0,90" if m_glob["auc_roc"] >= 0.90 else "Bajo la meta 0,90",
          delta_color="normal" if m_glob["auc_roc"] >= 0.90 else "inverse", border=True, height="stretch")
c2.metric("F1-Score", _num(m_glob["f1_score"]), border=True, height="stretch")
c3.metric("Precisión", _num(m_glob["precision"]), border=True, height="stretch")
c4.metric("Sensibilidad (recall)", _num(m_glob["recall"]), help="Proporción de distritos críticos reales que el modelo detecta.", border=True, height="stretch")

col_roc, col_prov = st.columns(2, gap="large")

with col_roc:
    st.markdown("##### Curva ROC (serie 2014–2024)")
    roc = metrics.get("curva_roc")
    fig_roc = go.Figure()
    fig_roc.add_scatter(x=[0, 1], y=[0, 1], mode="lines", name="Azar (AUC = 0,5)",
                        line=dict(color=NEUTRAL, width=1.5, dash="dot"), hoverinfo="skip")
    if roc:
        fig_roc.add_scatter(
            x=roc["fpr"], y=roc["tpr"], mode="lines", name=f"CatBoost + SHAP (AUC = {_num(m_glob['auc_roc'])})",
            line=dict(color=SERIES[0], width=2.5), fill="tozeroy", fillcolor="rgba(37,125,224,0.10)",
            hovertemplate="Falsos positivos: %{x:.1%}<br>Verdaderos positivos: %{y:.1%}<extra></extra>",
        )
    style_figure(fig_roc, height=380)
    fig_roc.update_xaxes(title="Tasa de falsos positivos", range=[0, 1], tickformat=".0%", showgrid=True, gridcolor="#e7e7e7")
    fig_roc.update_yaxes(title="Tasa de verdaderos positivos", range=[0, 1.02], tickformat=".0%")
    show_chart(fig_roc, key="s4_roc")
    cm = metrics.get("matriz_confusion", {})
    if cm:
        st.caption(
            f"Matriz de confusión (N = {sum(cm.values())}): VP {cm['tp']} · VN {cm['tn']} · FP {cm['fp']} · FN {cm['fn']}. "
            "La curva se calcula con las mismas probabilidades que el AUC."
        )

with col_prov:
    st.markdown("##### Exactitud por provincia")
    exact_prov = sorted(metrics["exactitud_por_provincia"].items(), key=lambda kv: kv[1])
    provs = [k for k, _ in exact_prov]
    accs = [v * 100.0 for _, v in exact_prov]
    fig_ep = go.Figure(
        go.Bar(
            y=provs, x=accs, orientation="h", marker=dict(color=SERIES[0], cornerradius=4),
            text=[f"{a:.1f} %".replace(".", ",") for a in accs], textposition="outside",
            textfont=dict(color="#191919", size=11), cliponaxis=False,
            hovertemplate="%{y}: %{x:.1f} %<extra></extra>",
        )
    )
    fig_ep.add_vline(x=90, line=dict(color=STATUS["critical"], width=1.5, dash="dash"),
                     annotation_text="Referencia 90 %", annotation_position="top",
                     annotation_font=dict(color=STATUS["critical"], size=11))
    style_figure(fig_ep, height=380, legend=False)
    fig_ep.update_xaxes(title="Exactitud (%)", range=[0, 108], showgrid=True, gridcolor="#e7e7e7")
    fig_ep.update_yaxes(gridcolor="rgba(0,0,0,0)")
    show_chart(fig_ep, key="s4_prov")

st.divider()
st.markdown("##### Gobernanza HITL (Reglas Fijas 2 y 3 · Ley N.° 29733)")
alerts_all = repo.get_all_alerts()
g1, g2, g3, g4 = st.columns(4)
g1.metric("Alertas auditadas", len(alerts_all), border=True, height="stretch")
g2.metric("Directas a S5", sum(1 for a in alerts_all if a.get("estado_aprobacion_humana") == "ALGEDONICO_DIRECTO_S5"), border=True, height="stretch")
g3.metric("Aprobadas en S3", sum(1 for a in alerts_all if a.get("estado_aprobacion_humana") == "APROBADO_S3"), border=True, height="stretch")
g4.metric("Pendientes de aprobación", sum(1 for a in alerts_all if a.get("estado_aprobacion_humana") == "PENDIENTE_APROBACION"), border=True, height="stretch")

if alerts_all:
    df_alerts = pd.DataFrame(alerts_all)
    cols_show = [
        c
        for c in (
            "id", "provincia", "distrito", "canal_destino", "estado_aprobacion_humana", "aprobado_por",
            "huella_auditoria_sha256", "huella_resolucion_sha256", "fecha_creacion",
        )
        if c in df_alerts.columns
    ]
    df_alerts = df_alerts[cols_show].head(15).astype(object).where(lambda d: d.notna(), "—")
    if "canal_destino" in df_alerts:
        df_alerts["canal_destino"] = df_alerts["canal_destino"].map(lambda v: CANAL_ETIQUETA.get(v, v))
    if "estado_aprobacion_humana" in df_alerts:
        df_alerts["estado_aprobacion_humana"] = df_alerts["estado_aprobacion_humana"].map(lambda v: ESTADO_HITL_ETIQUETA.get(v, v))
    st.dataframe(
        df_alerts,
        hide_index=True,
        use_container_width=True,
        column_config={
            "id": st.column_config.NumberColumn("ID", format="%d", width="small"),
            "provincia": "Provincia",
            "distrito": "Distrito",
            "canal_destino": "Canal",
            "estado_aprobacion_humana": "Estado",
            "aprobado_por": "Aprobado por",
            "huella_auditoria_sha256": st.column_config.TextColumn("Huella de auditoría (SHA-256)", width="medium"),
            "huella_resolucion_sha256": st.column_config.TextColumn("Huella de resolución (SHA-256)", width="medium"),
            "fecha_creacion": "Fecha",
        },
    )

st.divider()
st.markdown("##### Reentrenamiento del modelo (MLOps)")
st.caption("Automático cada periodo desde n8n o manual desde aquí. El nuevo modelo solo se promueve si su AUC-ROC supera la compuerta.")
api_base_url = os.getenv("API_ENGINE_URL", "http://127.0.0.1:8000").rstrip("/")
model_status = None
try:
    with urllib.request.urlopen(f"{api_base_url}/model/status", timeout=5) as resp:
        model_status = json.loads(resp.read().decode("utf-8"))
except Exception:
    model_status = RetrainModelUseCase(repository=repo, predictor=predictor).get_model_status()

last_rt = model_status.get("last_retrain") or {}
m1, m2, m3, m4 = st.columns(4)
with m1.container(border=True, height="stretch", key="kpi-version"):
    st.caption("Versión activa")
    st.code(str(model_status.get("active_version", "catboost_shap_v1_hvc")), language=None, wrap_lines=True)
m2.metric("Reentrenamientos promovidos", int(model_status.get("retrain_count", 0)), border=True, height="stretch")
m3.metric(
    "Último AUC-ROC (CV-5)",
    _num(last_rt.get("metricas_cv5", {}).get("auc_roc", m_glob["auc_roc"])),
    border=True, height="stretch",
)
sha_disp = (model_status.get("cbm_sha256") or last_rt.get("artifact_sha256") or "N/D")[:16]
with m4.container(border=True, height="stretch", key="kpi-sha"):
    st.caption("Huella del modelo (SHA-256)")
    st.code(f"{sha_disp}…", language=None)

with st.form("form_retrain_catboost"):
    fc1, fc2 = st.columns([2, 1])
    actor_name = fc1.text_input(
        "Responsable que autoriza el reentrenamiento (queda registrado para S3*)",
        value="Responsable Técnico S4 (Dashboard Streamlit)",
    )
    min_auc_val = fc2.number_input(
        "AUC-ROC mínimo para promover",
        min_value=0.70,
        max_value=0.99,
        value=0.90,
        step=0.01,
    )
    retrain_clicked = st.form_submit_button("Reentrenar modelo ahora", icon=":material/model_training:", type="primary", use_container_width=True)

if retrain_clicked:
    with st.spinner("Ejecutando validación cruzada estratificada (k=5) y compuerta de calidad MLOps..."):
        payload = {
            "triggered_by": actor_name,
            "trigger_source": "USER_DASHBOARD",
            "min_auc_threshold": float(min_auc_val),
            "refresh_predictions": True,
        }
        try:
            req = urllib.request.Request(
                f"{api_base_url}/model/retrain",
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=120) as resp:
                rt_res = json.loads(resp.read().decode("utf-8"))
        except Exception:
            rt_res = RetrainModelUseCase(repository=repo, predictor=predictor).execute(**payload)

        clear_dashboard_caches()
        if rt_res.get("promoted"):
            st.success(
                f"Modelo promovido: **{rt_res['version_candidata']}** | Backend: `{rt_res['backend_utilizado']}` | "
                f"AUC-ROC CV-5 = **{rt_res['metricas_cv5']['auc_roc']:.4f}** | "
                f"SHA-256 = `{rt_res['artifact_sha256'][:16]}...` ({rt_res['duracion_segundos']} s)."
            )
        else:
            st.warning(
                f"Promoción rechazada por compuerta de calidad: AUC-ROC={rt_res['metricas_cv5']['auc_roc']:.4f} "
                f"< {rt_res['min_auc_threshold']:.2f}. El modelo activo anterior permanece intacto."
            )

st.divider()
st.markdown("##### Registro de cargas de datos")
st.caption("Cada descarga de las fuentes oficiales queda fechada y con su huella SHA-256 para detectar cambios.")
loads = repo.get_recent_loads(limit=20)
if loads:
    st.dataframe(
        pd.DataFrame(loads),
        hide_index=True,
        use_container_width=True,
        column_config={
            "id": st.column_config.NumberColumn("ID", format="%d", width="small"),
            "fuente": "Fuente",
            "url_origen": st.column_config.LinkColumn("Origen", width="medium"),
            "fecha_consulta": "Fecha de consulta",
            "hash_sha256": "SHA-256",
            "hubo_cambio": st.column_config.CheckboxColumn("¿Cambió?"),
            "ruta_archivo_crudo": None,
            "registros_procesados": st.column_config.NumberColumn("Registros", format="%d"),
            "estado": "Estado",
            "detalle_mensaje": st.column_config.TextColumn("Detalle", width="large"),
        },
    )
else:
    st.info("Aún no hay cargas registradas.")
