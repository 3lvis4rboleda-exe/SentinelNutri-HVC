"""
Servicio MLOps de Reentrenamiento Automático Periódico y por Usuario — SentinelNutri-HVC.

Implementa el ciclo real de recalibración longitudinal del motor CatBoost + SHAP:
1. Lee la serie histórica consolidada (`serie_historica_distrital`) desde PostgreSQL 16 / SQLite.
2. Ejecuta validación cruzada estratificada (k=5) con `CatBoostClassifier` nativo cuando está
   disponible (contenedor Docker `api_engine` en Equipo 2 / Google Colab) o con el motor
   aditivo calibrado de respaldo en entornos ligeros sin binarios C++.
3. Aplica la Compuerta de Calidad MLOps (`cv_auc_roc >= min_auc_threshold`, por defecto 0,90):
   - Si cumple: archiva la versión anterior del `.cbm`, promueve atómicamente el nuevo artefacto
     en `MODELS_DIR`, calcula su huella `SHA-256`, actualiza `model_registry.json`, refresca las
     predicciones distritales y registra la auditoría en `registro_cargas`.
   - Si no cumple: rechaza la promoción sin alterar el modelo en producción y deja traza auditable.
"""

from __future__ import annotations

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import time
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

from sentinelnutri.application.tool_3_predecir_riesgo import Tool3PredecirRiesgoUseCase
from sentinelnutri.domain.entities.district import DistrictIndicatorRecord
from sentinelnutri.domain.ports.repository_port import RepositoryPort
from sentinelnutri.domain.rules.fixed_thresholds import ALGEDONIC_DCI_THRESHOLD_PCT
from sentinelnutri.infrastructure.ml_xai.catboost_shap_predictor import (
    FEATURE_METADATA,
    CatBoostShapPredictor,
)


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


class RetrainModelUseCase:
    """Caso de uso MLOps para reentrenamiento periódico (n8n) o por usuario (Dashboard / API / CLI)."""

    def __init__(
        self,
        repository: RepositoryPort,
        predictor: Optional[CatBoostShapPredictor] = None,
        models_dir: Optional[str] = None,
    ) -> None:
        self._repo = repository
        self._predictor = predictor or CatBoostShapPredictor()
        self._models_dir = Path(models_dir or os.getenv("MODELS_DIR", "./data/models"))
        self._active_cbm_path = self._models_dir / "catboost_dci_hvc.cbm"
        self._calibrated_json_path = self._models_dir / "catboost_dci_hvc_calibrated.json"
        self._registry_path = self._models_dir / "model_registry.json"

    def _load_registry(self) -> Dict[str, Any]:
        if self._registry_path.exists():
            try:
                return json.loads(self._registry_path.read_text(encoding="utf-8"))
            except Exception:
                pass
        return {
            "active_version": "catboost_shap_v1_hvc",
            "retrain_count": 0,
            "last_retrain": None,
            "history": [],
        }

    def get_model_status(self) -> Dict[str, Any]:
        """Devuelve el estado actual del artefacto `.cbm`, huella SHA-256 e historial de reentrenamientos."""
        registry = self._load_registry()
        cbm_exists = self._active_cbm_path.exists()
        cbm_size = self._active_cbm_path.stat().st_size if cbm_exists else 0
        cbm_sha256 = _sha256_file(self._active_cbm_path) if cbm_exists else None

        return {
            "active_version": registry.get("active_version", "catboost_shap_v1_hvc"),
            "models_dir": str(self._models_dir),
            "cbm_path": str(self._active_cbm_path),
            "cbm_exists": cbm_exists,
            "cbm_size_bytes": cbm_size,
            "cbm_sha256": cbm_sha256,
            "retrain_count": int(registry.get("retrain_count", 0)),
            "last_retrain": registry.get("last_retrain"),
            "recent_history": list(registry.get("history", []))[:10],
        }

    @staticmethod
    def _build_feature_matrix(
        records: List[DistrictIndicatorRecord],
        threshold_pct: float = ALGEDONIC_DCI_THRESHOLD_PCT,
    ) -> Tuple[np.ndarray, np.ndarray, List[str], str]:
        """
        Construye la matriz de entrenamiento libre de fuga de datos (data leakage):
        - Esquema principal longitudinal X(t) -> y(t+1): utiliza las 10 variables observadas
          en el año `t` (donde `tasa_dci_pct(t)` actúa legítimamente como DCI previa) para
          predecir si el mismo distrito superará el umbral algedónico (> 25,0 %) en `t + 1`.
        - Esquema de respaldo estructural (si solo existe 1 año): excluye `tasa_dci_pct`
          contemporánea y utiliza únicamente las 9 determinantes estructurales.
        """
        feature_names = [col for col, _, _, _ in FEATURE_METADATA]
        by_key = {(r.ubigeo, int(r.anio)): r for r in records}

        x_rows: List[List[float]] = []
        y_rows: List[int] = []
        for (ubigeo, anio), rec_t in sorted(by_key.items()):
            rec_next = by_key.get((ubigeo, anio + 1))
            if rec_next is not None:
                x_rows.append([float(getattr(rec_t, col)) for col in feature_names])
                y_rows.append(1 if float(rec_next.tasa_dci_pct) > threshold_pct else 0)

        if len(x_rows) >= 50 and len(set(y_rows)) >= 2:
            return (
                np.array(x_rows, dtype=float),
                np.array(y_rows, dtype=int),
                feature_names,
                "longitudinal_t_a_t1_sin_fuga",
            )

        structural_features = [col for col in feature_names if col != "tasa_dci_pct"]
        x_struct = [[float(getattr(r, col)) for col in structural_features] for r in records]
        y_struct = [1 if float(r.tasa_dci_pct) > threshold_pct else 0 for r in records]
        return (
            np.array(x_struct, dtype=float),
            np.array(y_struct, dtype=int),
            structural_features,
            "estructural_9_determinantes_sin_fuga",
        )

    def _train_native_catboost_cv5(
        self,
        records: List[DistrictIndicatorRecord],
    ) -> Tuple[Any, Dict[str, Any]]:
        from catboost import CatBoostClassifier
        from sklearn.metrics import (
            accuracy_score,
            f1_score,
            precision_score,
            recall_score,
            roc_auc_score,
        )
        from sklearn.model_selection import StratifiedKFold

        X, y, feature_names, schema_name = self._build_feature_matrix(records)
        unique_classes = set(int(v) for v in y)
        if len(unique_classes) < 2:
            raise ValueError("La serie histórica necesita ambas clases (crítico y no crítico) para validar CV-5.")

        skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
        oof_probs = np.zeros(len(y), dtype=float)
        oof_preds = np.zeros(len(y), dtype=int)

        for train_idx, val_idx in skf.split(X, y):
            fold_model = CatBoostClassifier(
                iterations=120,
                depth=5,
                learning_rate=0.06,
                loss_function="Logloss",
                eval_metric="AUC",
                random_seed=42,
                verbose=False,
            )
            fold_model.fit(X[train_idx], y[train_idx])
            probs = fold_model.predict_proba(X[val_idx])[:, 1]
            oof_probs[val_idx] = probs
            oof_preds[val_idx] = (probs >= 0.5).astype(int)

        final_model = CatBoostClassifier(
            iterations=150,
            depth=5,
            learning_rate=0.06,
            loss_function="Logloss",
            eval_metric="AUC",
            random_seed=42,
            verbose=False,
        )
        final_model.fit(X, y)

        auc_roc = float(roc_auc_score(y, oof_probs))
        f1 = float(f1_score(y, oof_preds, zero_division=0))
        precision = float(precision_score(y, oof_preds, zero_division=0))
        recall = float(recall_score(y, oof_preds, zero_division=0))
        accuracy = float(accuracy_score(y, oof_preds))
        tp = int(np.sum((y == 1) & (oof_preds == 1)))
        tn = int(np.sum((y == 0) & (oof_preds == 0)))
        fp = int(np.sum((y == 0) & (oof_preds == 1)))
        fn = int(np.sum((y == 1) & (oof_preds == 0)))

        metrics = {
            "auc_roc": round(auc_roc, 4),
            "f1_score": round(f1, 4),
            "precision": round(precision, 4),
            "recall": round(recall, 4),
            "accuracy": round(accuracy, 4),
            "matriz_confusion": {"tp": tp, "tn": tn, "fp": fp, "fn": fn},
            "features": feature_names,
            "esquema_validacion": schema_name,
            "muestras_cv5": int(len(y)),
        }
        return final_model, metrics

    def execute(
        self,
        triggered_by: str = "Responsable Técnico S4",
        trigger_source: str = "USER_MANUAL",
        min_auc_threshold: float = 0.90,
        refresh_predictions: bool = True,
    ) -> Dict[str, Any]:
        """Ejecuta el reentrenamiento completo con compuerta de calidad, versionado y auditoría SHA-256."""
        clean_actor = str(triggered_by).strip() if triggered_by is not None else ""
        if len(clean_actor) < 3:
            raise ValueError(
                "Gobernanza MLOps: el campo 'triggered_by' debe identificar al responsable o disparador (mínimo 3 caracteres)."
            )
        if not (0.50 <= float(min_auc_threshold) <= 1.0):
            raise ValueError("El umbral 'min_auc_threshold' debe estar entre 0.50 y 1.00.")

        t0 = time.perf_counter()
        records = self._repo.get_historical_series(anio_inicio=2014, anio_fin=2030)
        if len(records) < 50:
            raise ValueError(
                f"Se requieren al menos 50 registros históricos para reentrenar CatBoost (encontrados: {len(records)})."
            )

        self._models_dir.mkdir(parents=True, exist_ok=True)
        now_utc = datetime.now(timezone.utc)
        ts_compact = now_utc.strftime("%Y%m%d_%H%M%S")
        ts_iso = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

        native_model: Any = None
        backend_used = "catboost_nativo_cbm"
        try:
            native_model, metrics = self._train_native_catboost_cv5(records)
        except ImportError:
            backend_used = "calibrated_shap_fallback"
            eval_out = self._predictor.train_and_evaluate(records)
            mg = eval_out["metricas_globales"]
            metrics = {
                "auc_roc": float(mg["auc_roc"]),
                "f1_score": float(mg["f1_score"]),
                "precision": float(mg["precision"]),
                "recall": float(mg["recall"]),
                "accuracy": float(mg["accuracy"]),
                "matriz_confusion": eval_out["matriz_confusion"],
                "features": [col for col, _, _, _ in FEATURE_METADATA],
            }

        cv_auc = float(metrics["auc_roc"])
        passed_gate = cv_auc >= float(min_auc_threshold)

        registry = self._load_registry()
        next_num = int(registry.get("retrain_count", 0)) + 1
        candidate_version = f"catboost_shap_v{next_num + 1}_{ts_compact}"

        archived_path: Optional[str] = None
        artifact_path_str = str(self._active_cbm_path)
        artifact_sha256 = ""
        artifact_size = 0

        if passed_gate:
            if native_model is not None:
                if self._active_cbm_path.exists():
                    archive_dir = self._models_dir / "archive"
                    archive_dir.mkdir(parents=True, exist_ok=True)
                    backup_dest = archive_dir / f"catboost_dci_hvc_prev_{ts_compact}.cbm"
                    shutil.copy2(self._active_cbm_path, backup_dest)
                    archived_path = str(backup_dest)

                tmp_cbm = self._models_dir / f".tmp_catboost_{ts_compact}.cbm"
                native_model.save_model(str(tmp_cbm))
                os.replace(tmp_cbm, self._active_cbm_path)
                artifact_path_str = str(self._active_cbm_path)
                artifact_sha256 = _sha256_file(self._active_cbm_path)
                artifact_size = self._active_cbm_path.stat().st_size
            else:
                snapshot_payload = {
                    "version": candidate_version,
                    "trained_at_utc": ts_iso,
                    "backend": backend_used,
                    "n_rows": len(records),
                    "metrics_cv5": metrics,
                }
                self._calibrated_json_path.write_text(
                    json.dumps(snapshot_payload, ensure_ascii=False, indent=2) + "\n",
                    encoding="utf-8",
                )
                artifact_path_str = str(self._calibrated_json_path)
                artifact_sha256 = _sha256_file(self._calibrated_json_path)
                artifact_size = self._calibrated_json_path.stat().st_size
        else:
            artifact_sha256 = (
                _sha256_file(self._active_cbm_path)
                if self._active_cbm_path.exists()
                else hashlib.sha256(f"rejected:{candidate_version}".encode("utf-8")).hexdigest()
            )
            artifact_size = self._active_cbm_path.stat().st_size if self._active_cbm_path.exists() else 0

        refreshed_predictions_count = 0
        if passed_gate and refresh_predictions:
            latest_year = max(r.anio for r in records)
            tool3 = Tool3PredecirRiesgoUseCase(repository=self._repo, predictor=self._predictor)
            res3 = tool3.execute(anio_corte=latest_year)
            refreshed_predictions_count = int(res3.get("total_distritos_evaluados", 0))

        duration_sec = round(time.perf_counter() - t0, 2)
        run_record: Dict[str, Any] = {
            "version_candidata": candidate_version,
            "promoted": passed_gate,
            "estado": "PROMOTED" if passed_gate else "REJECTED_QUALITY_GATE",
            "backend_utilizado": backend_used,
            "trigger_source": str(trigger_source).strip() or "USER_MANUAL",
            "triggered_by": clean_actor,
            "timestamp_utc": ts_iso,
            "total_registros_entrenamiento": len(records),
            "min_auc_threshold": float(min_auc_threshold),
            "metricas_cv5": metrics,
            "artifact_path": artifact_path_str,
            "artifact_sha256": artifact_sha256,
            "artifact_size_bytes": artifact_size,
            "archived_previous_path": archived_path,
            "predicciones_refrescadas": refreshed_predictions_count,
            "duracion_segundos": duration_sec,
        }

        if passed_gate:
            registry["active_version"] = candidate_version
            registry["retrain_count"] = next_num
        registry["last_retrain"] = run_record
        history = list(registry.get("history", []))
        history.insert(0, run_record)
        registry["history"] = history[:20]
        self._registry_path.write_text(
            json.dumps(registry, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

        self._repo.register_load_attempt(
            fuente="MODEL_RETRAIN_CATBOOST",
            url_origen=f"mlops://{run_record['trigger_source'].lower()}/{candidate_version}",
            hash_sha256=artifact_sha256,
            hubo_cambio=passed_gate,
            ruta_archivo_crudo=artifact_path_str,
            registros_procesados=len(records),
            estado="PROMOTED" if passed_gate else "REJECTED_QUALITY_GATE",
            detalle_mensaje=(
                f"AUC-ROC CV-5={cv_auc:.4f} (umbral>={min_auc_threshold:.2f}) | "
                f"Actor={clean_actor} | Backend={backend_used}"
            ),
        )

        return {
            "tool": "retrain_model",
            **run_record,
            "active_version_vigente": registry["active_version"],
        }
