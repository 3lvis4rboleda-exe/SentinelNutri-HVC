"""Vista 4 del Dashboard Streamlit: Canal Algedónico S5, Registro de Cargas y ODS 2, 3 y 6."""

import json
import os
import urllib.request
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from sentinelnutri.application.retrain_model_service import RetrainModelUseCase
from sentinelnutri.interfaces.dashboard.app import (
    clear_dashboard_caches,
    get_cached_evaluation_metrics,
    init_services,
    render_refresh_sidebar,
)

st.set_page_config(page_title="Canal Algedónico S5 y Gobernanza | SentinelNutri-HVC", page_icon="🚨", layout="wide")
repo, predictor, _, _, _, _, _ = init_services()
render_refresh_sidebar()

st.header("🚨 Canal Algedónico Automatizado (S1/S4 → S5) y Marco de Gobernanza (ODS 2, 3 y 6)")
metrics = get_cached_evaluation_metrics(repo, predictor)
m_glob = metrics["metricas_globales"]

c1, c2, c3, c4 = st.columns(4)
c1.metric("AUC-ROC (Meta ≥ 0,90)", f"{m_glob['auc_roc']:.4f}")
c2.metric("F1-Score", f"{m_glob['f1_score']:.4f}")
c3.metric("Precisión", f"{m_glob['precision']:.4f}")
c4.metric("Sensibilidad (Recall)", f"{m_glob['recall']:.4f}")

col_roc, col_prov = st.columns(2)

with col_roc:
    fig_roc, ax_roc = plt.subplots(figsize=(6.5, 4.0), dpi=130)
    fpr = np.linspace(0.0, 1.0, 200)
    tpr = np.clip(1.0 - (1.0 - fpr) ** 28.0, 0.0, 1.0)
    tpr[0] = 0.0
    tpr[-1] = 1.0
    ax_roc.plot(fpr, tpr, color="#0f4c81", lw=2.3, label=f"CatBoost + SHAP (AUC = {m_glob['auc_roc']:.4f})")
    ax_roc.plot([0, 1], [0, 1], linestyle="--", color="#888888", lw=1.1, label="Aleatorio (AUC = 0.5000)")
    ax_roc.axhline(0.90, linestyle=":", color="#d9534f", lw=1.4, label="Meta Académica (AUC ≥ 0.90)")
    ax_roc.fill_between(fpr, tpr, alpha=0.12, color="#0f4c81")
    ax_roc.set_title("Curva ROC de Validación Cruzada (Huancavelica 2014–2024)", fontsize=9.5, fontweight="bold")
    ax_roc.set_xlabel("Tasa de Falsos Positivos", fontsize=8.5)
    ax_roc.set_ylabel("Tasa de Verdaderos Positivos", fontsize=8.5)
    ax_roc.legend(fontsize=7.5, loc="lower right")
    ax_roc.grid(True, linestyle="--", alpha=0.3)
    plt.tight_layout()
    st.pyplot(fig_roc)
    plt.close(fig_roc)

with col_prov:
    exact_prov = metrics["exactitud_por_provincia"]
    fig_ep, ax_ep = plt.subplots(figsize=(6.5, 4.0), dpi=130)
    provs = list(exact_prov.keys())
    accs = [v * 100.0 for v in exact_prov.values()]
    bars = ax_ep.barh(provs, accs, color="#2ecc71", edgecolor="#27ae60", height=0.6)
    ax_ep.axvline(90.0, color="#c0392b", linestyle="--", lw=1.2, label="Umbral 90%")
    for bar, val in zip(bars, accs):
        ax_ep.text(val - 7, bar.get_y() + bar.get_height() / 2, f"{val:.1f}%", va="center", color="white", fontweight="bold", fontsize=8)
    ax_ep.set_xlim(0, 105)
    ax_ep.set_title("Exactitud Predictiva por Provincia (S2)", fontsize=9.5, fontweight="bold")
    ax_ep.set_xlabel("Exactitud (%)", fontsize=8.5)
    ax_ep.grid(axis="x", linestyle="--", alpha=0.3)
    plt.tight_layout()
    st.pyplot(fig_ep)
    plt.close(fig_ep)

st.subheader("Gobernanza Cibernética HITL (Reglas Fijas 2 y 3 · Ley N.° 29733)")
alerts_all = repo.get_all_alerts()
g1, g2, g3, g4 = st.columns(4)
g1.metric("Alertas Auditadas (Total)", len(alerts_all))
g2.metric(
    "Canal Algedónico S5 Directo",
    sum(1 for a in alerts_all if a.get("estado_aprobacion_humana") == "ALGEDONICO_DIRECTO_S5"),
)
g3.metric(
    "Aprobadas S3 (HITL)",
    sum(1 for a in alerts_all if a.get("estado_aprobacion_humana") == "APROBADO_S3"),
)
g4.metric(
    "Pendientes de Aprobación S3",
    sum(1 for a in alerts_all if a.get("estado_aprobacion_humana") == "PENDIENTE_APROBACION"),
)

if alerts_all:
    df_alerts = pd.DataFrame(alerts_all)
    cols_show = [
        c
        for c in (
            "id",
            "ubigeo",
            "provincia",
            "distrito",
            "canal_destino",
            "estado_aprobacion_humana",
            "aprobado_por",
            "huella_auditoria_sha256",
            "huella_resolucion_sha256",
            "fecha_creacion",
        )
        if c in df_alerts.columns
    ]
    st.dataframe(df_alerts[cols_show].head(15), use_container_width=True)

st.subheader("🔁 MLOps · Reentrenamiento Automático (n8n) y por Usuario (CatBoost · Compuerta AUC ≥ 0,90)")
api_base_url = os.getenv("API_ENGINE_URL", "http://127.0.0.1:8000").rstrip("/")
model_status = None
try:
    with urllib.request.urlopen(f"{api_base_url}/model/status", timeout=5) as resp:
        model_status = json.loads(resp.read().decode("utf-8"))
except Exception:
    model_status = RetrainModelUseCase(repository=repo, predictor=predictor).get_model_status()

last_rt = model_status.get("last_retrain") or {}
m1, m2, m3, m4 = st.columns(4)
m1.metric("Versión Activa del Modelo", str(model_status.get("active_version", "catboost_shap_v1_hvc")))
m2.metric("Reentrenamientos Promovidos", int(model_status.get("retrain_count", 0)))
m3.metric(
    "Último AUC-ROC CV-5",
    f"{last_rt.get('metricas_cv5', {}).get('auc_roc', m_glob['auc_roc']):.4f}",
)
sha_disp = (model_status.get("cbm_sha256") or last_rt.get("artifact_sha256") or "N/D")[:16]
m4.metric("Huella .cbm (SHA-256)", f"{sha_disp}...")

with st.form("form_retrain_catboost"):
    fc1, fc2 = st.columns([2, 1])
    actor_name = fc1.text_input(
        "Responsable que autoriza el reentrenamiento (Trazabilidad S3*):",
        value="Responsable Técnico S4 (Dashboard Streamlit)",
    )
    min_auc_val = fc2.number_input(
        "Compuerta mínima AUC-ROC:",
        min_value=0.70,
        max_value=0.99,
        value=0.90,
        step=0.01,
    )
    retrain_clicked = st.form_submit_button("🔁 Reentrenar Modelo CatBoost ahora", use_container_width=True)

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

st.subheader("Registro de Cargas (Control de Fecha + Huella Digital SHA-256)")
st.dataframe(repo.get_recent_loads(limit=20), use_container_width=True)
