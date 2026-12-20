"""
Dashboard Cibernético de Alertas Priorizadas — SentinelNutri-HVC (Streamlit).

Punto de entrada: arma el menú lateral (`st.navigation`) con la portada `pages/00_Inicio.py` y las
5 Salas MSV en `pages/`, y expone los servicios y cachés compartidos que usan todas las vistas
(`init_services`, `get_cached_evaluation_metrics`, `get_cached_parra_luna_bundle`) y el resumen
determinista `build_dashboard_rooms_snapshot` que auditan las pruebas Red-Team.
"""

from dataclasses import asdict
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple
from pathlib import Path
import os
import time

import streamlit as st

from sentinelnutri.application import (
    Tool1ExtraerFuentesUseCase,
    Tool3PredecirRiesgoUseCase,
    Tool4ExplicarRiesgoUseCase,
    Tool5RedactarInformeUseCase,
    Tool6NotificarUseCase,
)
from sentinelnutri.domain.rules.parra_luna_axiological import (
    compute_parra_luna_scores,
    summarize_parra_luna_panel,
)
from sentinelnutri.infrastructure.ml_xai import CatBoostShapPredictor
from sentinelnutri.infrastructure.persistence import (
    SqlAlchemyRepository,
    create_db_engine_and_session,
)
from sentinelnutri.infrastructure.scrapers import MultiSourceScraperOrchestrator
from sentinelnutri.interfaces.dashboard.ui import apply_page_style

DASHBOARD_CACHE_TTL_SECONDS: float = 300.0
_EVAL_METRICS_CACHE: Dict[str, Tuple[float, Dict[str, Any]]] = {}
_PARRA_LUNA_CACHE: Dict[str, Tuple[float, Dict[str, Any]]] = {}


def clear_dashboard_caches() -> None:
    """Invalida manualmente las cachés en memoria (CV-5 y Parra Luna) para recargar desde PostgreSQL."""
    _EVAL_METRICS_CACHE.clear()
    _PARRA_LUNA_CACHE.clear()


def render_refresh_sidebar() -> None:
    """Muestra en la barra lateral el control de refresco inmediato y la hora de consulta (UTC-5 Lima)."""
    lima_now = datetime.now(timezone(timedelta(hours=-5))).strftime("%d/%m/%Y %H:%M")
    with st.sidebar:
        st.divider()
        if st.button("Actualizar datos ahora", icon=":material/refresh:", use_container_width=True):
            clear_dashboard_caches()
            st.rerun()
        st.caption(f"Última lectura: {lima_now} (hora de Lima). Las métricas se recalculan cada 5 min.")


def init_services(database_url: Optional[str] = None):
    _, session_factory = create_db_engine_and_session(database_url)
    repo = SqlAlchemyRepository(session_factory)
    scraper = MultiSourceScraperOrchestrator(repository=repo)
    predictor = CatBoostShapPredictor()

    tool1 = Tool1ExtraerFuentesUseCase(repo, scraper)
    tool3 = Tool3PredecirRiesgoUseCase(repo, predictor)
    tool4 = Tool4ExplicarRiesgoUseCase(repo, predictor)
    tool5 = Tool5RedactarInformeUseCase()
    tool6 = Tool6NotificarUseCase(repo)

    if not repo.get_historical_series(anio_inicio=2014, anio_fin=2024):
        tool1.execute(mode="backfill", start_year=2014, end_year=2024, force_rebuild=True)
        tool3.execute(anio_corte=2024)

    return repo, predictor, tool1, tool3, tool4, tool5, tool6


def get_cached_evaluation_metrics(
    repo: SqlAlchemyRepository,
    predictor: CatBoostShapPredictor,
    cache_key: str = "default",
    ttl_seconds: float = DASHBOARD_CACHE_TTL_SECONDS,
) -> Dict[str, Any]:
    """Obtiene y almacena en caché con TTL las métricas de validación cruzada."""
    now = time.monotonic()
    cached = _EVAL_METRICS_CACHE.get(cache_key)
    if cached is None or (now - cached[0]) >= ttl_seconds:
        series = repo.get_historical_series(anio_inicio=2014, anio_fin=2024)
        _EVAL_METRICS_CACHE[cache_key] = (now, predictor.train_and_evaluate(series))
    return _EVAL_METRICS_CACHE[cache_key][1]


def get_cached_parra_luna_bundle(
    repo: SqlAlchemyRepository,
    tool3: Tool3PredecirRiesgoUseCase,
    cache_key: str = "default",
    ttl_seconds: float = DASHBOARD_CACHE_TTL_SECONDS,
) -> Dict[str, Any]:
    """Calcula y almacena en caché con TTL el resumen axiológico de Parra Luna (1 100 filas)."""
    now = time.monotonic()
    cached = _PARRA_LUNA_CACHE.get(cache_key)
    if cached is None or (now - cached[0]) >= ttl_seconds:
        series = repo.get_historical_series(anio_inicio=2014, anio_fin=2024)
        preds = repo.get_latest_predictions()
        if not preds:
            tool3.execute(anio_corte=2024)
            preds = repo.get_latest_predictions()
        s5_ubigeos = [p.ubigeo for p in preds if p.supera_umbral_algedonico]
        rows = [asdict(r) if not isinstance(r, dict) else r for r in series]
        summary = summarize_parra_luna_panel(rows, s5_ubigeos=s5_ubigeos)
        scores_all_objs = compute_parra_luna_scores(rows, reference_rows=rows)
        score_obj_2024_by_ubigeo = {s.ubigeo: s for s in scores_all_objs if s.anio == 2024}
        _PARRA_LUNA_CACHE[cache_key] = (
            now,
            {
                "summary": summary,
                "s5_ubigeos": s5_ubigeos,
                "score_obj_2024_by_ubigeo": score_obj_2024_by_ubigeo,
            },
        )
    return _PARRA_LUNA_CACHE[cache_key][1]


def build_dashboard_rooms_snapshot(database_url: Optional[str] = None) -> Dict[str, Any]:
    """Construye de forma determinista el estado de las 4 salas MSV para pruebas e inspección rápida."""
    key = database_url or os.getenv("DATABASE_URL", "default")
    repo, predictor, _, tool3, tool4, _, _ = init_services(database_url)
    preds = repo.get_latest_predictions()
    if not preds:
        tool3.execute(anio_corte=2024)
        preds = repo.get_latest_predictions()

    options = {f"{p.ubigeo} - {p.distrito} ({p.provincia})": p.ubigeo for p in preds}
    first_ubigeo = next(iter(options.values())) if options else "090101"
    shap_audit = tool4.execute(first_ubigeo)
    alerts = repo.get_all_alerts()
    metrics = get_cached_evaluation_metrics(repo, predictor, cache_key=key)

    return {
        "sala_1_homeostato_count": len(preds),
        "sala_1_criticos_s5_count": sum(1 for p in preds if p.supera_umbral_algedonico),
        "sala_2_shap_options_count": len(options),
        "sala_2_sample_explanation": shap_audit,
        "sala_3_alerts_count": len(alerts),
        "sala_4_metrics_globales": metrics["metricas_globales"],
        "sala_4_loads_count": len(repo.get_recent_loads(limit=20)),
    }


PAGES_DIR = Path(__file__).resolve().parent / "pages"


def build_navigation():
    """Menú lateral con nombres legibles agrupados por función MSV (sin depender del nombre de archivo)."""
    return st.navigation(
        {
            "Resumen": [
                st.Page(PAGES_DIR / "00_Inicio.py", title="Inicio", icon=":material/home:", default=True),
            ],
            "Salas MSV": [
                st.Page(PAGES_DIR / "01_S4_S3_Homeostato.py", title="1 · Homeostato S3–S4", icon=":material/monitoring:"),
                st.Page(PAGES_DIR / "02_S3_Star_Auditoria_SHAP.py", title="2 · Auditoría S3* (SHAP)", icon=":material/fact_check:"),
                st.Page(PAGES_DIR / "03_S2_Coordinacion_Redes.py", title="3 · Coordinación S2", icon=":material/hub:"),
                st.Page(PAGES_DIR / "04_S5_Canal_Algedonico_ODS.py", title="4 · Canal S5 y gobernanza", icon=":material/campaign:"),
                st.Page(PAGES_DIR / "05_S4_Modelo_Axiologico_Parra_Luna.py", title="5 · Modelo axiológico", icon=":material/balance:"),
            ],
        }
    )


def main() -> None:
    st.set_page_config(
        page_title="SentinelNutri-HVC · Alerta temprana DCI Huancavelica",
        page_icon=":material/shield:",
        layout="wide",
        initial_sidebar_state="auto",
    )
    st.logo(str(Path(__file__).resolve().parent / "assets" / "logo_sentinelnutri.svg"), size="large")
    apply_page_style()
    nav = build_navigation()
    if url := os.getenv("SSDM_PUBLIC_URL"):
        st.sidebar.link_button("Sala 6 · SSDM Agéntico", url, icon=":material/account_tree:")
    render_refresh_sidebar()
    nav.run()


if __name__ == "__main__":
    main()
