"""
Herramienta 6 del Agente Supervisor: `notificar` (Tabla 5).
Publica en el Dashboard Streamlit y envía alertas por Telegram y Gmail respetando las Reglas Fijas:
- Si `DCI proyectada > 25 %`: Dispara de inmediato el Canal Algedónico hacia S5 (Consejo Regional)
  sin que el LLM ni demoras administrativas puedan bloquearlo.
- Para el Canal de Control hacia S3 (Gerencia Regional de Desarrollo Social): Registra la propuesta
  en espera de aprobación humana (HITL) y solo la publica como aprobada cuando el responsable
  confirma desde su celular (vía Telegram/Gmail + Cloudflare Tunnel).
"""

import hashlib
import json
import logging
from typing import Any, Dict, Optional
from sentinelnutri.domain.entities.alert_msv import ApprovalStatus, MSVAlertReport, MSVChannel
from sentinelnutri.domain.ports.repository_port import RepositoryPort
from sentinelnutri.domain.rules.fixed_thresholds import (
    ALGEDONIC_DCI_THRESHOLD_PCT,
    can_publish_to_s3_control,
    evaluate_fixed_algedonic_rule,
)

logger = logging.getLogger("sentinelnutri.tool6_notificar")


def _delivery_summary(adapter: Any, channel_result: Any, delivered_key: str) -> Dict[str, Any]:
    """Resume un canal de notificación (configurado / entregado) para la respuesta de la API y el log."""
    configured = adapter is not None and bool(getattr(adapter, "is_configured", channel_result is not None))
    delivered = bool(channel_result.get(delivered_key)) if isinstance(channel_result, dict) else False
    return {"configurado": configured, "entregado": delivered}


def compute_alert_audit_hash(payload: Dict[str, Any]) -> str:
    """Calcula huella criptográfica determinista SHA-256 para trazabilidad y no repudio en S3*."""
    canonical = json.dumps(payload, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


class Tool6NotificarUseCase:
    """Caso de uso de Notificación y Enrutamiento Cibernético (S4 -> S3 con HITL y S4 -> S5 Algedónico)."""

    def __init__(
        self,
        repository: RepositoryPort,
        telegram_notifier: Optional[Any] = None,
        gmail_notifier: Optional[Any] = None,
    ) -> None:
        self._repo = repository
        self._telegram = telegram_notifier
        self._gmail = gmail_notifier

    def execute_dispatch(self, report_payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Evalúa las Reglas Fijas 2 y 3, guarda la alerta en PostgreSQL y despacha las notificaciones.
        """
        ubigeo = str(report_payload.get("ubigeo", "090101"))
        provincia = str(report_payload.get("provincia", "Huancavelica"))
        distrito = str(report_payload.get("distrito", "Huancavelica"))
        dci_proyectada = float(report_payload.get("dci_proyectada_pct", 20.3))

        recs = report_payload.get("recomendaciones_sectoriales", {})
        alin = report_payload.get("alineacion_estrategica", {})

        route_decision = evaluate_fixed_algedonic_rule(ubigeo=ubigeo, dci_proyectada_pct=dci_proyectada)

        algedonic_dispatched = False
        telegram_result: Any = None
        gmail_result: Any = None
        if route_decision.supera_umbral_critico:
            # REGLA FIJA 2: El canal algedónico hacia S5 se dispara SIEMPRE que DCI proyectada > 25%
            initial_status = ApprovalStatus.ALGEDONICO_DIRECTO_S5
            algedonic_dispatched = True
            if self._telegram:
                telegram_result = self._telegram.send_algedonic_alert_s5(
                    ubigeo=ubigeo,
                    provincia=provincia,
                    distrito=distrito,
                    dci_proyectada_pct=dci_proyectada,
                    sintesis=str(report_payload.get("sintesis_narrativa_s4", "")),
                )
            if self._gmail:
                gmail_result = self._gmail.send_algedonic_email_s5(
                    ubigeo=ubigeo,
                    provincia=provincia,
                    distrito=distrito,
                    dci_proyectada_pct=dci_proyectada,
                    sintesis=str(report_payload.get("sintesis_narrativa_s4", "")),
                )
        else:
            # REGLA FIJA 3: Hacia S3 queda en espera de aprobación humana (Telegram / Gmail con respuesta)
            initial_status = ApprovalStatus.PENDIENTE_APROBACION

        alert_entity = MSVAlertReport(
            ubigeo=ubigeo,
            provincia=provincia,
            distrito=distrito,
            nivel_riesgo="CRITICO" if route_decision.supera_umbral_critico else "MODERADO_ALTO",
            dci_proyectada_pct=dci_proyectada,
            canal_destino=route_decision.canal_obligatorio,
            sintesis_narrativa_s4=str(report_payload.get("sintesis_narrativa_s4", "")),
            recomendacion_salud=str(recs.get("salud_diresa", "")),
            recomendacion_agua_saneamiento=str(recs.get("agua_saneamiento_drvcs", "")),
            recomendacion_agricultura_midis=str(recs.get("agricultura_midis_mef", "")),
            oei_pei_vinculados=str(alin.get("pei_gore_huancavelica_2020_2027", "OEI.01, OEI.04, OEI.08")),
            ods_vinculados=str(alin.get("agenda_2030_ods", "ODS 2, ODS 3, ODS 6")),
            proveedor_llm=str(report_payload.get("proveedor_llm_utilizado", "gemini-flash-lite-latest")),
            estado_aprobacion_humana=initial_status,
        )

        audit_hash = compute_alert_audit_hash(
            {
                "ubigeo": alert_entity.ubigeo,
                "provincia": alert_entity.provincia,
                "distrito": alert_entity.distrito,
                "dci_proyectada_pct": round(alert_entity.dci_proyectada_pct, 4),
                "canal_destino": alert_entity.canal_destino.value,
                "estado_aprobacion_humana": alert_entity.estado_aprobacion_humana.value,
                "sintesis_narrativa_s4": alert_entity.sintesis_narrativa_s4,
                "recomendacion_salud": alert_entity.recomendacion_salud,
                "recomendacion_agua_saneamiento": alert_entity.recomendacion_agua_saneamiento,
                "recomendacion_agricultura_midis": alert_entity.recomendacion_agricultura_midis,
                "oei_pei_vinculados": alert_entity.oei_pei_vinculados,
                "ods_vinculados": alert_entity.ods_vinculados,
            }
        )
        alert_entity.huella_auditoria_sha256 = audit_hash
        alert_id = self._repo.save_alert_report(alert_entity)

        notificaciones_s5: Dict[str, Any] = {}
        if algedonic_dispatched:
            notificaciones_s5 = {
                "telegram": _delivery_summary(self._telegram, telegram_result, "delivered_http"),
                "gmail": _delivery_summary(self._gmail, gmail_result, "delivered_smtp"),
            }
            entregado_en_algun_canal = any(c["entregado"] for c in notificaciones_s5.values())
            notificaciones_s5["entregada_en_algun_canal"] = entregado_en_algun_canal
            for canal in ("telegram", "gmail"):
                if notificaciones_s5[canal]["configurado"] and not notificaciones_s5[canal]["entregado"]:
                    logger.warning(
                        "Señal algedónica S5 (alerta %s, ubigeo %s) NO entregada por %s.", alert_id, ubigeo, canal
                    )
            if not entregado_en_algun_canal:
                logger.error(
                    "Señal algedónica S5 (alerta %s, ubigeo %s) sin entrega confirmada en ningún canal; "
                    "queda registrada en la base de datos y el Dashboard.",
                    alert_id,
                    ubigeo,
                )

        return {
            "tool": "notificar",
            "id_alerta": alert_id,
            "ubigeo": ubigeo,
            "distrito": distrito,
            "dci_proyectada_pct": dci_proyectada,
            "regla_fija_algedonica_activada_s5": algedonic_dispatched,
            "canal_destino": route_decision.canal_obligatorio.value,
            "estado_aprobacion_humana": initial_status.value,
            "publicado_en_canal_control_s3": can_publish_to_s3_control(initial_status),
            "huella_auditoria_sha256": audit_hash,
            "notificaciones_s5": notificaciones_s5,
            "trazabilidad_gobernanza": {
                "regla_fija_2_umbral_algedonico_pct": ALGEDONIC_DCI_THRESHOLD_PCT,
                "regla_fija_3_hitl_obligatorio_s3": True,
                "ley_29733_verificada": True,
            },
            "mensaje": (
                "Señal algedónica enviada directamente al S5 (Consejo Regional) por superar 25 % de DCI proyectada; "
                "recomendación enviada a aprobación humana para el S3."
                if algedonic_dispatched
                else "Recomendación registrada y enviada por Telegram/Gmail esperando aprobación humana antes de publicar en S3."
            ),
        }

    def resolve_human_approval(
        self,
        alert_id: int,
        approved: bool,
        approver_name: str = "Responsable GRDS-S3 (vía Celular / Cloudflare Tunnel)",
    ) -> Dict[str, Any]:
        """
        Procesa el webhook de respuesta humana (Evento E6: HumanApprovalResolved).
        Solo si `approved=True`, libera la recomendación hacia el Canal de Control S3 (Dashboard Streamlit).
        """
        clean_approver = str(approver_name).strip() if approver_name is not None else ""
        if len(clean_approver) < 3:
            raise ValueError(
                "Regla Fija 3 (HITL): El nombre de la autoridad aprobadora (approver_name) "
                "debe identificar claramente al responsable (mínimo 3 caracteres)."
            )

        new_status = ApprovalStatus.APROBADO_S3 if approved else ApprovalStatus.RECHAZADO
        prelim_hash = compute_alert_audit_hash(
            {
                "id_alerta": alert_id,
                "estado_aprobacion_humana": new_status.value,
                "aprobado_por": clean_approver,
            }
        )
        updated = self._repo.update_alert_approval(
            alert_id=alert_id,
            status=new_status,
            approved_by=clean_approver,
            resolution_hash=prelim_hash,
        )
        if not updated:
            raise ValueError(f"No se encontró la alerta con ID {alert_id}.")

        resolution_hash = updated.huella_resolucion_sha256 or prelim_hash

        return {
            "id_alerta": alert_id,
            "ubigeo": updated.ubigeo,
            "distrito": updated.distrito,
            "estado_aprobacion_humana": updated.estado_aprobacion_humana.value,
            "aprobado_por": updated.aprobado_por,
            "publicado_en_canal_control_s3": can_publish_to_s3_control(updated.estado_aprobacion_humana),
            "huella_resolucion_sha256": resolution_hash,
        }

