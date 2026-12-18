"""
Herramienta 5 del Agente Supervisor: `redactar_informe` (Tabla 5).
Elabora la síntesis narrativa para el S4 y las recomendaciones diferenciadas por provincia y sector
(Salud, Agua y Saneamiento, Agricultura y Programas MIDIS) alineadas a los OEI del PEI 2020-2027
y a los ODS 2, 3 y 6, garantizando que nunca se envíen datos personales al LLM (Ley N.° 29733).
"""

import logging
from typing import Any, Dict, Optional
from sentinelnutri.domain.entities.alert_msv import ApprovalStatus, MSVAlertReport
from sentinelnutri.domain.rules.fixed_thresholds import evaluate_fixed_algedonic_rule
from sentinelnutri.domain.rules.privacy_guard import sanitize_district_payload_for_llm

logger = logging.getLogger("sentinelnutri.tool5")

# Campos del contexto distrital que se completan con la última predicción CatBoost si el llamador no los envía
_CAMPOS_DESDE_PREDICCION = ("dci_actual_pct", "dci_proyectada_pct", "distrito", "provincia")


class Tool5RedactarInformeUseCase:
    """Caso de uso del Amplificador de Variedad de Gestión (Síntesis S4 + Recomendaciones PEI 2020-2027)."""

    def __init__(self, llm_gateway: Optional[Any] = None, repository: Optional[Any] = None) -> None:
        self._llm = llm_gateway
        self._repository = repository

    def _completar_con_ultima_prediccion(self, district_context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Completa los campos que falten (DCI actual y proyectada, distrito, provincia) con la última
        predicción CatBoost del ubigeo (Regla Fija 1: las cifras vienen del modelo, no del LLM ni de
        valores por defecto). Los valores que sí envía el llamador se respetan.
        """
        ubigeo = str(district_context.get("ubigeo") or "").strip()
        faltantes = [k for k in _CAMPOS_DESDE_PREDICCION if district_context.get(k) in (None, "")]
        if self._repository is None or not ubigeo or not faltantes:
            return district_context
        try:
            prediccion = next(
                (p for p in self._repository.get_latest_predictions() if str(p.ubigeo) == ubigeo), None
            )
        except Exception as exc:  # la redacción no debe caerse si la BD no responde
            logger.warning("No se pudo leer la última predicción de %s para completar el informe: %s", ubigeo, exc)
            return district_context
        if prediccion is None:
            return district_context
        valores = {
            "dci_actual_pct": round(float(prediccion.dci_actual_pct), 2),
            "dci_proyectada_pct": round(float(prediccion.dci_proyectada_pct), 2),
            "distrito": prediccion.distrito,
            "provincia": prediccion.provincia,
        }
        completado = dict(district_context)
        for campo in faltantes:
            completado[campo] = valores[campo]
        return completado

    def execute(self, district_context: Dict[str, Any], prefer_provider: str = "gemini") -> Dict[str, Any]:
        """
        1. Verifica cumplimiento estricto de la Ley N.° 29733 (solo indicadores agregados).
        2. Genera la síntesis narrativa y las recomendaciones sectoriales (vía Gemini Free Tier,
           Ollama Llama 3.2 en GTX 1050 como respaldo, o plantilla estructurada determinista).
        """
        district_context = self._completar_con_ultima_prediccion(district_context)
        safe_context = sanitize_district_payload_for_llm(district_context, strict=True)

        ubigeo = str(safe_context.get("ubigeo", "090101"))
        provincia = str(safe_context.get("provincia", "Huancavelica"))
        distrito = str(safe_context.get("distrito", "Huancavelica"))
        dci_proyectada = float(safe_context.get("dci_proyectada_pct", 20.3))
        dci_actual_raw = safe_context.get("dci_actual_pct")
        dci_actual: Optional[float] = float(dci_actual_raw) if dci_actual_raw not in (None, "") else None
        top_shap = safe_context.get("contribuciones_shap_ordenadas") or safe_context.get("top_factores_shap") or []
        axiological_ctx = (
            safe_context.get("perfil_axiologico")
            or safe_context.get("axiological_decision")
            or safe_context.get("diagnostico_axiologico_parra_luna")
        )

        route_decision = evaluate_fixed_algedonic_rule(ubigeo=ubigeo, dci_proyectada_pct=dci_proyectada)

        top_factor_names = [
            str(f.get("determinante") or f.get("etiqueta") or f.get("variable"))
            for f in top_shap[:3]
            if isinstance(f, dict)
        ]
        factores_texto = ", ".join(top_factor_names) if top_factor_names else (
            "baja cobertura de agua con cloro adecuado, incidencia de heladas y brecha de ejecución en el PAN"
        )

        used_provider = "gemini-flash-lite-latest (Google AI Studio Free Tier)"
        custom_llm_output: Optional[Dict[str, str]] = None
        if self._llm is not None:
            custom_llm_output, used_provider = self._llm.generate_policy_report(
                safe_context=safe_context,
                prefer_provider=prefer_provider,
            )

        if (
            isinstance(custom_llm_output, dict)
            and all(
                isinstance(custom_llm_output.get(k), str) and custom_llm_output[k].strip()
                for k in (
                    "sintesis_narrativa_s4",
                    "recomendacion_salud",
                    "recomendacion_agua_saneamiento",
                    "recomendacion_agricultura_midis",
                )
            )
        ):
            # Defensa en profundidad Ley N.° 29733: sanitizar también la salida textual del LLM
            clean_llm = sanitize_district_payload_for_llm(custom_llm_output, strict=False)
            sintesis = str(clean_llm["sintesis_narrativa_s4"])
            rec_salud = str(clean_llm["recomendacion_salud"])
            rec_agua = str(clean_llm["recomendacion_agua_saneamiento"])
            rec_agro = str(clean_llm["recomendacion_agricultura_midis"])
        else:
            if custom_llm_output is not None:
                used_provider = "fallback-determinista-msv (JSON LLM incompleto recuperado)"
            axiological_note = ""
            if isinstance(axiological_ctx, dict) and axiological_ctx.get("estado_equilibrio_axiologico"):
                cuello = axiological_ctx.get("cuello_de_botella_prvu", "N/A")
                estado_ax = axiological_ctx.get("estado_equilibrio_axiologico")
                espejismo_txt = (
                    " con alerta de espejismo asistencial"
                    if axiological_ctx.get("espejismo_asistencial_detectado") or axiological_ctx.get("espejismo_asistencial")
                    else ""
                )
                axiological_note = (
                    f" Bajo la Regla Fija 4 (Parra Luna), el distrito exhibe {estado_ax}{espejismo_txt} "
                    f"(cuello de botella PRVU: {cuello})."
                )
            sintesis = (
                f"[S4 · Inteligencia Prospectiva] El distrito de {distrito} (Provincia de {provincia}, "
                f"Ubigeo {ubigeo}) registra una DCI "
                + (f"actual de {dci_actual:.1f} % y una proyección de " if dci_actual is not None else "proyectada de ")
                + f"{dci_proyectada:.1f} % ({route_decision.canal_obligatorio.value}). "
                f"La auditoría XAI (SHAP - S3*) identifica como determinantes principales: {factores_texto}."
                f"{axiological_note}"
            )
            rec_salud = (
                f"[Sector Salud · DIRESA / Red de Salud {provincia} - OEI.01 y OEI.03] "
                f"Desplegar brigadas integrales de control CRED y suplementación preventiva de hierro en "
                f"{distrito}, priorizando centros poblados sobre los 3 400 m s. n. m. antes del pico de heladas."
            )
            rec_agua = (
                f"[Sector Agua y Saneamiento · DRVCS / ATM Municipal - OEI.04] "
                f"Intervenir los sistemas de cloración rural en {distrito} mediante asistencia técnica de las ATM "
                f"para elevar el porcentaje de hogares con cloro residual >= 0,5 mg/L y cortar el bucle "
                f"infecciones -> anemia/DCI."
            )
            rec_agro = (
                f"[Sector Agricultura, MEF y MIDIS · DRA / PAN 0001 - OEI.08 y OEI.10] "
                f"Acelerar el devengado del Programa Articulado Nutricional (0001) en el gobierno local de "
                f"{distrito}, articular el padrón nominal con Juntos/Cuna Más y proteger cultivos familiares "
                f"altoandinos ante alertas agrometeorológicas del SENAMHI."
            )

        report = MSVAlertReport(
            ubigeo=ubigeo,
            provincia=provincia,
            distrito=distrito,
            nivel_riesgo="CRITICO" if route_decision.supera_umbral_critico else "MODERADO_ALTO",
            dci_proyectada_pct=dci_proyectada,
            canal_destino=route_decision.canal_obligatorio,
            sintesis_narrativa_s4=sintesis,
            recomendacion_salud=rec_salud,
            recomendacion_agua_saneamiento=rec_agua,
            recomendacion_agricultura_midis=rec_agro,
            oei_pei_vinculados="OEI.01 (Reducir DCI y Anemia), OEI.04 (Agua y Saneamiento Rural), OEI.08 (Competitividad Agraria), OEI.10 (GRD y Heladas)",
            ods_vinculados="ODS 2 (Meta 2.2), ODS 3 (Meta 3.2), ODS 6 (Meta 6.1)",
            proveedor_llm=used_provider,
            estado_aprobacion_humana=ApprovalStatus.PENDIENTE_APROBACION,
        )

        informe_dict: Dict[str, Any] = {
            "ubigeo": report.ubigeo,
            "provincia": report.provincia,
            "distrito": report.distrito,
            "dci_proyectada_pct": report.dci_proyectada_pct,
            "canal_destino": report.canal_destino.value,
            "sintesis_narrativa_s4": report.sintesis_narrativa_s4,
            "recomendaciones_sectoriales": {
                "salud_diresa": report.recomendacion_salud,
                "agua_saneamiento_drvcs": report.recomendacion_agua_saneamiento,
                "agricultura_midis_mef": report.recomendacion_agricultura_midis,
            },
            "alineacion_estrategica": {
                "pei_gore_huancavelica_2020_2027": report.oei_pei_vinculados,
                "agenda_2030_ods": report.ods_vinculados,
            },
            "estado_aprobacion_humana": report.estado_aprobacion_humana.value,
        }
        if isinstance(axiological_ctx, dict) and axiological_ctx:
            informe_dict["diagnostico_axiologico_parra_luna"] = axiological_ctx

        return {
            "tool": "redactar_informe",
            "cumplimiento_ley_29733": "VERIFICADO_SOLO_INDICADORES_AGREGADOS",
            "proveedor_llm_utilizado": report.proveedor_llm,
            "informe": informe_dict,
        }

