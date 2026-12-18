"""
Tres casos de uso end-to-end (E2E) en vivo — SentinelNutri-HVC.

Se ejecutan contra el stack desplegado (FastAPI `:8000`, PostgreSQL, Gemini, Telegram, Streamlit `:8501`)
siguiendo la misma cadena de herramientas que invoca el Agente Supervisor de `n8n`:

- CU-1 · Alerta algedónica S5: el distrito con mayor DCI proyectada (> 25 %) recorre las 6 herramientas y
  dispara el canal algedónico directo al S5 (Regla Fija 2) con mensaje real de Telegram.
- CU-2 · Recomendación S3 con compuerta humana: un distrito bajo el umbral queda PENDIENTE (Regla Fija 3),
  el guardarraíl Ley N.º 29733 bloquea datos nominales, y la aprobación/rechazo humano se registra con SHA-256.
- CU-3 · MLOps bajo demanda: un reentrenamiento con compuerta inalcanzable (AUC >= 0,9999) debe rechazarse
  sin tocar el modelo en producción, y el motor sigue sirviendo las 100 predicciones.

Las alertas de prueba se marcan con el prefijo `[PRUEBA E2E]` en la síntesis y `QA E2E` en el aprobador.
Uso:  python scripts/casos_uso_e2e_msv.py [--api http://127.0.0.1:8000] [--dashboard http://127.0.0.1:8501]
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
import urllib.error
import urllib.request
from typing import Any, Dict, List, Tuple

MARCA_PRUEBA = "[PRUEBA E2E]"
UMBRAL_S5 = 25.0
RE_SHA256 = re.compile(r"^[0-9a-f]{64}$")
RE_DNI = re.compile(r"(?<!\d)\d{8}(?!\d)")


def http_json(url: str, method: str = "GET", payload: Any = None, timeout: float = 120.0) -> Tuple[int, Any]:
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {"Content-Type": "application/json"} if payload is not None else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", errors="replace")
            status = resp.status
    except urllib.error.HTTPError as exc:
        raw = exc.read().decode("utf-8", errors="replace")
        status = exc.code
    try:
        return status, json.loads(raw)
    except json.JSONDecodeError:
        return status, raw


class CasoDeUso:
    def __init__(self, codigo: str, titulo: str) -> None:
        self.codigo = codigo
        self.titulo = titulo
        self.pasos: List[Tuple[str, bool, str]] = []
        self.hallazgos: List[str] = []
        self.t0 = time.perf_counter()

    def check(self, descripcion: str, condicion: bool, detalle: str = "") -> bool:
        self.pasos.append((descripcion, bool(condicion), detalle))
        marca = "PASS" if condicion else "FAIL"
        print(f"  [{marca}] {descripcion}" + (f" -> {detalle}" if detalle else ""))
        return bool(condicion)

    def hallazgo(self, texto: str) -> None:
        self.hallazgos.append(texto)
        print(f"  [HALLAZGO] {texto}")

    @property
    def ok(self) -> bool:
        return all(p[1] for p in self.pasos)

    @property
    def duracion(self) -> float:
        return round(time.perf_counter() - self.t0, 2)


def _informe_desde_contexto(api: str, contexto: Dict[str, Any], cu: CasoDeUso) -> Dict[str, Any]:
    code, res = http_json(f"{api}/tools/redactar_informe", "POST",
                          {"district_context": contexto, "prefer_provider": "gemini"}, timeout=180)
    cu.check("Herramienta 5 redacta el informe S4 con LLM", code == 200 and isinstance(res, dict),
             f"HTTP {code}")
    informe = (res or {}).get("informe", {}) if isinstance(res, dict) else {}
    proveedor = (res or {}).get("proveedor_llm_utilizado", "?") if isinstance(res, dict) else "?"
    if informe:
        informe["proveedor_llm_utilizado"] = proveedor
    cu.check("El LLM responde (Gemini o respaldo Ollama), nunca el texto de contingencia",
             isinstance(proveedor, str) and ("gemini" in proveedor.lower() or "ollama" in proveedor.lower()
                                             or "llama" in proveedor.lower()), f"proveedor={proveedor}")
    sintesis = str(informe.get("sintesis_narrativa_s4", ""))
    recs = informe.get("recomendaciones_sectoriales", {}) or {}
    cu.check("El informe trae síntesis y recomendaciones de los 3 sectores",
             len(sintesis) > 40 and all(recs.get(k) for k in
                                        ("salud_diresa", "agua_saneamiento_drvcs", "agricultura_midis_mef")),
             f"proveedor={proveedor}, síntesis={len(sintesis)} caracteres")
    texto_salida = json.dumps(informe, ensure_ascii=False)
    cu.check("La salida del LLM no contiene números con forma de DNI (Ley 29733)",
             not RE_DNI.search(texto_salida.replace(str(contexto.get("ubigeo", "")), "")))
    alin = informe.get("alineacion_estrategica", {}) or {}
    cu.check("El informe se alinea con OEI del PEI y ODS",
             "OEI" in json.dumps(alin, ensure_ascii=False) and "ODS" in json.dumps(alin, ensure_ascii=False))
    return informe


def caso_1_alerta_algedonica_s5(api: str) -> CasoDeUso:
    cu = CasoDeUso("CU-1", "Alerta algedónica directa al S5 (Consejo Regional)")
    print(f"\n=== {cu.codigo} · {cu.titulo} ===")

    code, res = http_json(f"{api}/tools/extraer_fuentes", "POST",
                          {"mode": "weekly_watch", "start_year": 2014, "end_year": 2024})
    fuentes = (res or {}).get("detalle_fuentes", []) if isinstance(res, dict) else []
    hashes_ok = bool(fuentes) and all(re.match(r"^[0-9a-f]{16}", str(f.get("hash_sha256", ""))) for f in fuentes)
    fallos = (res or {}).get("fallos_extraccion_detectados", []) if isinstance(res, dict) else []
    cu.check("Herramienta 1 vigila las 6 fuentes con huella SHA-256 y sin fallos", code == 200 and len(fuentes) == 6
             and hashes_ok and not fallos, f"HTTP {code}, fuentes={len(fuentes)}, fallos={fallos}")

    code, res = http_json(f"{api}/tools/consultar_bd")
    n_reg = int((res or {}).get("total_registros_serie", 0)) if isinstance(res, dict) else 0
    cu.check("Herramienta 2 lee la serie histórica 2014-2024", code == 200 and n_reg >= 1000,
             f"{n_reg} registros")

    code, res = http_json(f"{api}/predict", "POST", {"anio_corte": 2024})
    preds = (res or {}).get("predicciones_distritales", []) if isinstance(res, dict) else []
    criticos = (res or {}).get("distritos_criticos_s5", []) if isinstance(res, dict) else []
    cu.check("Herramienta 3 (CatBoost) predice los 100 distritos", code == 200 and len(preds) == 100,
             f"{len(preds)} distritos, {len(criticos)} sobre el umbral S5")
    regla2_ok = all((p["dci_proyectada_pct"] > UMBRAL_S5) == bool(p.get("supera_umbral_algedonico_25pct")) for p in preds)
    cu.check("Regla Fija 2: todo distrito > 25 % está marcado como S5 y ninguno por debajo", regla2_ok and bool(criticos))
    if not criticos:
        return cu
    top = max(criticos, key=lambda r: r["dci_proyectada_pct"])
    print(f"  Distrito elegido: {top['distrito']} ({top['provincia']}, {top['ubigeo']}) "
          f"DCI proyectada {top['dci_proyectada_pct']:.2f} %")

    code, ctx = http_json(f"{api}/tools/explicar_riesgo/{top['ubigeo']}")
    shap = (ctx or {}).get("contribuciones_shap_ordenadas", []) if isinstance(ctx, dict) else []
    cu.check("Herramienta 4 explica el riesgo con contribuciones SHAP (S3*)", code == 200 and len(shap) >= 3,
             f"{len(shap)} variables")

    informe = _informe_desde_contexto(api, ctx if isinstance(ctx, dict) else dict(top), cu)
    if not informe:
        return cu
    informe["sintesis_narrativa_s4"] = f"{MARCA_PRUEBA} " + str(informe.get("sintesis_narrativa_s4", ""))

    code, res = http_json(f"{api}/tools/notificar", "POST", {"report_payload": informe})
    ok = code == 200 and isinstance(res, dict)
    cu.check("Herramienta 6 registra la alerta", ok, f"HTTP {code}, id_alerta={res.get('id_alerta') if ok else '?'}")
    if ok:
        cu.check("Canal S5_ALGEDONICO con estado ALGEDONICO_DIRECTO_S5 (sin esperar aprobación)",
                 res.get("canal_destino") == "S5_ALGEDONICO"
                 and res.get("estado_aprobacion_humana") == "ALGEDONICO_DIRECTO_S5"
                 and res.get("regla_fija_algedonica_activada_s5") is True)
        cu.check("La alerta lleva huella de auditoría SHA-256",
                 bool(RE_SHA256.match(str(res.get("huella_auditoria_sha256", "")))))
        tg = (res.get("notificaciones_s5") or {}).get("telegram", {})
        cu.check("Telegram confirma la entrega de la señal algedónica al S5",
                 tg.get("configurado") is True and tg.get("entregado") is True, f"telegram={tg or 'sin dato'}")
        cu.id_alerta = res.get("id_alerta")  # type: ignore[attr-defined]
        cu.distrito = top["distrito"]  # type: ignore[attr-defined]
    return cu


def caso_2_recomendacion_s3_hitl(api: str) -> CasoDeUso:
    cu = CasoDeUso("CU-2", "Recomendación al S3 con aprobación humana (Regla Fija 3) y Ley 29733")
    print(f"\n=== {cu.codigo} · {cu.titulo} ===")

    code, res = http_json(f"{api}/predict", "POST", {"anio_corte": 2024})
    preds = (res or {}).get("predicciones_distritales", []) if isinstance(res, dict) else []
    bajo = [p for p in preds if p["dci_proyectada_pct"] <= UMBRAL_S5]
    cu.check("Hay distritos bajo el umbral para el canal de control S3", code == 200 and len(bajo) >= 2,
             f"{len(bajo)} distritos")
    if len(bajo) < 2:
        return cu
    bajo.sort(key=lambda p: p["dci_proyectada_pct"], reverse=True)
    elegido, segundo = bajo[0], bajo[1]
    print(f"  Distrito elegido: {elegido['distrito']} ({elegido['ubigeo']}) DCI proyectada "
          f"{elegido['dci_proyectada_pct']:.2f} %; para el rechazo: {segundo['distrito']} ({segundo['ubigeo']})")

    code, ctx = http_json(f"{api}/tools/explicar_riesgo/{elegido['ubigeo']}")
    cu.check("Herramienta 4 entrega el contexto SHAP del distrito", code == 200 and isinstance(ctx, dict))

    contexto_con_pii = dict(ctx) if isinstance(ctx, dict) else {}
    contexto_con_pii.update({"dni": "45781236", "nombres": "Paciente de prueba"})
    code, res = http_json(f"{api}/tools/redactar_informe", "POST",
                          {"district_context": contexto_con_pii, "prefer_provider": "gemini"})
    cu.check("Ley 29733: datos nominales (dni, nombres) se bloquean antes del LLM con HTTP 422", code == 422,
             f"HTTP {code}")

    code, res = http_json(f"{api}/tools/notificar", "POST", {"report_payload": {"ubigeo": "999999"}})
    cu.check("Un ubigeo fuera de Huancavelica se rechaza", code in (400, 404, 422), f"HTTP {code}")

    informe = _informe_desde_contexto(api, ctx if isinstance(ctx, dict) else dict(elegido), cu)
    if not informe:
        return cu
    ids: List[int] = []
    for distrito_ctx in (informe, {**segundo, "sintesis_narrativa_s4": "Recomendación de control S3."}):
        payload = dict(distrito_ctx)
        payload["sintesis_narrativa_s4"] = f"{MARCA_PRUEBA} " + str(payload.get("sintesis_narrativa_s4", ""))
        code, res = http_json(f"{api}/tools/notificar", "POST", {"report_payload": payload})
        if code == 200 and isinstance(res, dict):
            ids.append(int(res["id_alerta"]))
            cu.check(f"Alerta {res['id_alerta']} ({res['distrito']}): canal S3_CONTROL, PENDIENTE y sin publicar",
                     res.get("canal_destino") == "S3_CONTROL"
                     and res.get("estado_aprobacion_humana") == "PENDIENTE_APROBACION"
                     and res.get("publicado_en_canal_control_s3") is False)
        else:
            cu.check("Herramienta 6 registra la recomendación S3", False, f"HTTP {code}")
    if len(ids) < 2:
        return cu
    aprobar_id, rechazar_id = ids

    code, res = http_json(f"{api}/hitl/aprobar/{aprobar_id}", "POST", {"approved": True, "approver_name": "ab"})
    cu.check("Regla Fija 3: un aprobador sin identificar (< 3 caracteres) se rechaza", code == 422, f"HTTP {code}")

    code, res = http_json(f"{api}/hitl/aprobar/{aprobar_id}", "POST",
                          {"approved": True, "approver_name": "QA E2E · Responsable GRDS-S3"})
    cu.check("Aprobación humana: APROBADO_S3 y publicado en el canal de control",
             code == 200 and res.get("estado_aprobacion_humana") == "APROBADO_S3"
             and res.get("publicado_en_canal_control_s3") is True
             and bool(RE_SHA256.match(str(res.get("huella_resolucion_sha256", "")))),
             f"HTTP {code}")

    code, res = http_json(f"{api}/hitl/aprobar/{rechazar_id}", "POST",
                          {"approved": False, "approver_name": "QA E2E · Responsable GRDS-S3"})
    cu.check("Rechazo humano (rama Decline): RECHAZADO y no publicado",
             code == 200 and res.get("estado_aprobacion_humana") == "RECHAZADO"
             and res.get("publicado_en_canal_control_s3") is False, f"HTTP {code}")

    code, res = http_json(f"{api}/hitl/aprobar/987654321", "POST",
                          {"approved": True, "approver_name": "QA E2E · Responsable GRDS-S3"})
    cu.check("Aprobar una alerta inexistente devuelve 404", code == 404, f"HTTP {code}")

    code, audit = http_json(f"{api}/governance/audit")
    aud = (audit or {}).get("auditoria_alertas_msv", {}) if isinstance(audit, dict) else {}
    cu.check("La auditoría de gobernanza registra las resoluciones con huella SHA-256",
             code == 200 and aud.get("resoluciones_con_huella_sha256_persistida", 0) >= 2,
             f"alertas={aud.get('total_alertas_registradas')}, por estado={aud.get('por_estado_hitl')}")

    # Regla Fija 3: una decisión humana registrada es definitiva
    code, res = http_json(f"{api}/hitl/aprobar/{rechazar_id}", "POST",
                          {"approved": True, "approver_name": "QA E2E · Segundo intento"})
    cu.check("Una alerta ya RECHAZADA no puede reaprobarse (409 Conflict)", code == 409, f"HTTP {code}")
    if code == 200 and res.get("estado_aprobacion_humana") == "APROBADO_S3":
        cu.hallazgo(f"La alerta {rechazar_id} ya RECHAZADA se pudo volver a aprobar; se restaura a RECHAZADO.")
        http_json(f"{api}/hitl/aprobar/{rechazar_id}", "POST",
                  {"approved": False, "approver_name": "QA E2E · Responsable GRDS-S3"})
    code, res = http_json(f"{api}/hitl/aprobar/{aprobar_id}", "POST",
                          {"approved": False, "approver_name": "QA E2E · Segundo intento"})
    cu.check("Una alerta ya APROBADA no puede rechazarse después (409 Conflict)", code == 409, f"HTTP {code}")
    cu.ids_alertas = ids  # type: ignore[attr-defined]
    return cu


def caso_3_mlops(api: str) -> CasoDeUso:
    cu = CasoDeUso("CU-3", "Reentrenamiento MLOps bajo demanda con compuerta de calidad")
    print(f"\n=== {cu.codigo} · {cu.titulo} ===")

    code, antes = http_json(f"{api}/model/status")
    cu.check("Estado del modelo en producción disponible", code == 200 and isinstance(antes, dict), f"HTTP {code}")
    version_antes = (antes or {}).get("active_version") if isinstance(antes, dict) else None
    sha_antes = (antes or {}).get("cbm_sha256") if isinstance(antes, dict) else None
    print(f"  Modelo activo: {version_antes} · SHA-256 {str(sha_antes)[:12]}…")

    code, res = http_json(f"{api}/model/retrain", "POST", {
        "triggered_by": "QA E2E · Responsable Técnico S4",
        "trigger_source": "USER_MANUAL",
        "min_auc_threshold": 0.9999,
        "refresh_predictions": False,
    }, timeout=600)
    ok = code == 200 and isinstance(res, dict)
    auc = (res.get("metricas_cv5") or {}).get("auc_roc") if ok else None
    cu.check("Reentrena CatBoost con validación CV-5 longitudinal", ok and auc is not None,
             f"HTTP {code}, AUC-ROC CV-5={auc}, {res.get('duracion_segundos') if ok else '?'} s")
    if ok:
        cu.check("Compuerta de calidad: con umbral 0,9999 el candidato se rechaza (REJECTED_QUALITY_GATE)",
                 res.get("promoted") is False and res.get("estado") == "REJECTED_QUALITY_GATE")
        cu.check("El rechazo queda auditado con la huella SHA-256 del modelo vigente",
                 bool(RE_SHA256.match(str(res.get("artifact_sha256", "")))))
        cu.check("El AUC del candidato cumple igualmente la meta del proyecto (>= 0,90)",
                 auc is not None and float(auc) >= 0.90)

    code, despues = http_json(f"{api}/model/status")
    version_desp = (despues or {}).get("active_version") if isinstance(despues, dict) else None
    sha_desp = (despues or {}).get("cbm_sha256") if isinstance(despues, dict) else None
    cu.check("El modelo en producción no cambió (misma versión y SHA-256)",
             code == 200 and version_desp == version_antes and sha_desp == sha_antes,
             f"{version_desp}")

    code, res = http_json(f"{api}/predict", "POST", {"anio_corte": 2024})
    preds = (res or {}).get("predicciones_distritales", []) if isinstance(res, dict) else []
    cu.check("El motor sigue sirviendo las 100 predicciones", code == 200 and len(preds) == 100)
    return cu


def verificar_dashboard(dashboard: str, cu: CasoDeUso) -> None:
    code, body = http_json(f"{dashboard}/_stcore/health", timeout=15)
    cu.check("El Dashboard Streamlit (canal de control) está en línea", code == 200, f"HTTP {code} {body}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--api", default="http://127.0.0.1:8000")
    parser.add_argument("--dashboard", default="http://127.0.0.1:8501")
    parser.add_argument("--json", default="", help="Ruta opcional para guardar el informe en JSON")
    args = parser.parse_args()

    code, health = http_json(f"{args.api}/health", timeout=15)
    print(f"API {args.api}/health -> HTTP {code} {health}")
    if code != 200:
        print("La API no responde; se cancela la validación.")
        return 2

    casos: List[CasoDeUso] = []
    for fn in (caso_1_alerta_algedonica_s5, caso_2_recomendacion_s3_hitl, caso_3_mlops):
        try:
            casos.append(fn(args.api))
        except Exception as exc:  # noqa: BLE001 - se reporta como fallo del caso
            cu = CasoDeUso(fn.__name__, "Error inesperado")
            cu.check("El caso se ejecuta sin excepciones", False, repr(exc))
            casos.append(cu)
    verificar_dashboard(args.dashboard, casos[1])

    print("\n=== RESUMEN ===")
    for cu in casos:
        n_ok = sum(1 for p in cu.pasos if p[1])
        print(f"{'PASS' if cu.ok else 'FAIL'}  {cu.codigo} · {cu.titulo}: {n_ok}/{len(cu.pasos)} verificaciones "
              f"en {cu.duracion} s" + (f" · {len(cu.hallazgos)} hallazgo(s)" if cu.hallazgos else ""))
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump([{
                "codigo": c.codigo, "titulo": c.titulo, "ok": c.ok, "duracion_s": c.duracion,
                "pasos": [{"descripcion": d, "ok": o, "detalle": t} for d, o, t in c.pasos],
                "hallazgos": c.hallazgos,
                "ids_alertas": getattr(c, "ids_alertas", None) or ([getattr(c, "id_alerta")] if hasattr(c, "id_alerta") else []),
            } for c in casos], fh, ensure_ascii=False, indent=2)
    return 0 if all(c.ok for c in casos) else 1


if __name__ == "__main__":
    sys.exit(main())
