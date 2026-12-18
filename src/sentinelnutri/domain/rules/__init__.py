"""Reglas Fijas Cibernéticas, Regla Axiológica Parra Luna, Privacidad Ley N.° 29733 y Ética de Extracción."""

from .fixed_thresholds import (
    ALGEDONIC_DCI_THRESHOLD_PCT,
    HITL_RESOLVABLE_STATUSES,
    AlgedonicRouteDecision,
    HumanDecisionAlreadyRecordedError,
    classify_risk_level,
    can_publish_to_s3_control,
    evaluate_fixed_algedonic_rule,
    is_human_decision_resolvable,
)
from .parra_luna_axiological import (
    AXIOLOGICAL_SIGMA_CRITICAL_THRESHOLD,
    ISDH_GEOM_CRITICAL_THRESHOLD,
    AxiologicalEquilibriumDecision,
    DistrictAxiologicalScore,
    compute_parra_luna_scores,
    evaluate_axiological_governance_rule,
    summarize_parra_luna_panel,
)
from .privacy_guard import PrivacyViolationError, sanitize_district_payload_for_llm
from .scraping_ethics import (
    DEFAULT_ACADEMIC_USER_AGENT,
    compute_sha256_hash,
    has_file_changed,
    is_url_allowed_by_robots,
    validate_academic_user_agent,
)

__all__ = [
    "ALGEDONIC_DCI_THRESHOLD_PCT",
    "AlgedonicRouteDecision",
    "HITL_RESOLVABLE_STATUSES",
    "HumanDecisionAlreadyRecordedError",
    "is_human_decision_resolvable",
    "classify_risk_level",
    "evaluate_fixed_algedonic_rule",
    "can_publish_to_s3_control",
    "AXIOLOGICAL_SIGMA_CRITICAL_THRESHOLD",
    "ISDH_GEOM_CRITICAL_THRESHOLD",
    "AxiologicalEquilibriumDecision",
    "DistrictAxiologicalScore",
    "compute_parra_luna_scores",
    "evaluate_axiological_governance_rule",
    "summarize_parra_luna_panel",
    "PrivacyViolationError",
    "sanitize_district_payload_for_llm",
    "DEFAULT_ACADEMIC_USER_AGENT",
    "compute_sha256_hash",
    "has_file_changed",
    "is_url_allowed_by_robots",
    "validate_academic_user_agent",
]

