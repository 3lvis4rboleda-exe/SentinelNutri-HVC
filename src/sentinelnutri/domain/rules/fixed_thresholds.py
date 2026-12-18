"""
Reglas Fijas del Módulo Agéntico (Figura 1 del Perfil de Proyecto - Recuadros Punteados).

Cuatro decisiones deterministas quedan estrictamente fuera del alcance del modelo de lenguaje (LLM):
1. La predicción numérica: la calcula CatBoost (/predict) y nunca el LLM.
2. El disparo del canal algedónico: regla fija determinista (DCI proyectada > 25% -> S5 siempre).
3. La decisión final hacia S3: requiere aprobación explícita de un responsable humano (HITL).
4. El equilibrio axiológico PRVU (Parra Luna, 2017, 2018): evaluado de forma determinista en
   `parra_luna_axiological.evaluate_axiological_governance_rule` (detección de desequilibrio crítico,
   espejismo asistencial y alertas pre-algedónicas).
"""

from dataclasses import dataclass
import math
from sentinelnutri.domain.entities.alert_msv import ApprovalStatus, MSVChannel
from sentinelnutri.domain.entities.prediction import RiskLevel

ALGEDONIC_DCI_THRESHOLD_PCT: float = 25.0


@dataclass(frozen=True)
class AlgedonicRouteDecision:
    """Decisión inmutable emitida por la Regla Fija de Umbral de Riesgo (Nodo IF)."""

    ubigeo: str
    dci_proyectada_pct: float
    threshold_pct: float
    supera_umbral_critico: bool
    canal_obligatorio: MSVChannel
    requiere_alerta_inmediata_s5: bool
    requiere_aprobacion_humana_previa_s3: bool


def _validate_percentage(value: float, field_name: str) -> float:
    """Valida defensivamente que un porcentaje sea numérico finito y esté en el rango [0.0, 100.0]."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"El campo '{field_name}' debe ser numérico, se recibió: {type(value).__name__}.")
    val = float(value)
    if not math.isfinite(val):
        raise ValueError(f"El campo '{field_name}' no puede ser NaN ni infinito ({value}).")
    if val < 0.0 or val > 100.0:
        raise ValueError(f"El campo '{field_name}' ({val}%) está fuera del rango válido [0.0%, 100.0%].")
    return val


def classify_risk_level(dci_proyectada_pct: float, threshold_pct: float = ALGEDONIC_DCI_THRESHOLD_PCT) -> RiskLevel:
    """Clasifica de forma determinista el nivel de riesgo de DCI proyectada por distrito."""
    val = _validate_percentage(dci_proyectada_pct, "dci_proyectada_pct")
    thresh = _validate_percentage(threshold_pct, "threshold_pct")
    if val > thresh:
        return RiskLevel.CRITICO
    if val >= 20.0:
        return RiskLevel.ALTO
    if val >= 12.1:  # Promedio nacional de referencia (12,1 %)
        return RiskLevel.MODERADO
    return RiskLevel.BAJO


def evaluate_fixed_algedonic_rule(
    ubigeo: str,
    dci_proyectada_pct: float,
    threshold_pct: float = ALGEDONIC_DCI_THRESHOLD_PCT,
) -> AlgedonicRouteDecision:
    """
    REGLA FIJA 2 (Canal Algedónico Automatizado S1/S4 -> S5):
    Si la DCI proyectada supera el umbral crítico (25 %), la señal se eleva directamente
    al S5 (Consejo Regional) por Telegram y Gmail sin que el LLM pueda omitirla.
    """
    clean_ubigeo = str(ubigeo).strip() if ubigeo is not None else ""
    if len(clean_ubigeo) != 6 or not clean_ubigeo.isdigit():
        raise ValueError(f"Ubigeo inválido '{ubigeo}': debe ser una cadena numérica de 6 dígitos.")

    val = _validate_percentage(dci_proyectada_pct, "dci_proyectada_pct")
    thresh = _validate_percentage(threshold_pct, "threshold_pct")

    is_critical = val > thresh
    if is_critical:
        return AlgedonicRouteDecision(
            ubigeo=clean_ubigeo,
            dci_proyectada_pct=val,
            threshold_pct=thresh,
            supera_umbral_critico=True,
            canal_obligatorio=MSVChannel.S5_ALGEDONICO,
            requiere_alerta_inmediata_s5=True,
            requiere_aprobacion_humana_previa_s3=True,
        )
    return AlgedonicRouteDecision(
        ubigeo=clean_ubigeo,
        dci_proyectada_pct=val,
        threshold_pct=thresh,
        supera_umbral_critico=False,
        canal_obligatorio=MSVChannel.S3_CONTROL,
        requiere_alerta_inmediata_s5=False,
        requiere_aprobacion_humana_previa_s3=True,
    )


def can_publish_to_s3_control(approval_status: ApprovalStatus) -> bool:
    """
    REGLA FIJA 3 (Aprobación Humana HITL -> Canal de Control S3):
    Las recomendaciones solo llegan al S3 (Gerencia Regional de Desarrollo Social)
    después de ser aprobadas por un responsable humano en Telegram o Gmail (Clavijo, 2026).
    """
    return approval_status == ApprovalStatus.APROBADO_S3


# REGLA FIJA 3 (inmutabilidad): solo se resuelven alertas sin decisión humana previa.
# `ALGEDONICO_DIRECTO_S5` también es resoluble porque la señal al S5 ya salió y su recomendación
# sectorial sigue esperando la aprobación humana del S3.
HITL_RESOLVABLE_STATUSES: frozenset = frozenset(
    {ApprovalStatus.PENDIENTE_APROBACION, ApprovalStatus.ALGEDONICO_DIRECTO_S5}
)


class HumanDecisionAlreadyRecordedError(ValueError):
    """La alerta ya tiene una decisión humana registrada (APROBADO_S3 o RECHAZADO) y no puede cambiarse."""

    def __init__(self, alert_id: int, current_status: str, decided_by: str | None = None) -> None:
        self.alert_id = alert_id
        self.current_status = current_status
        self.decided_by = decided_by
        quien = f" por {decided_by}" if decided_by else ""
        super().__init__(
            f"Regla Fija 3 (HITL): la alerta {alert_id} ya tiene una decisión humana registrada "
            f"({current_status}{quien}); una decisión humana es definitiva y no puede modificarse."
        )


def is_human_decision_resolvable(approval_status: ApprovalStatus) -> bool:
    """True si la alerta aún espera la decisión humana del S3 (no fue aprobada ni rechazada antes)."""
    return approval_status in HITL_RESOLVABLE_STATUSES


