# Casos de Uso End-to-End (E2E) — SentinelNutri-HVC

Este documento describe los seis casos de uso que recorren el sistema completo: fuentes de datos, base de datos, motor CatBoost + SHAP, LLM, reglas fijas, `n8n`, Telegram y Dashboard. Para cada uno indica qué valida dentro del Modelo de Sistema Viable (MSV), cómo se ejecuta y qué evidencia se obtuvo en el **Equipo 2** (servidor local).

- **Entorno de validación:** Equipo 2 (`DESKTOP-H3C8P9R`), stack Docker `-p sentinelnutri` (PostgreSQL 16, FastAPI `:8000`, Streamlit `:8501`, `n8n` `:5678`), Gemini `gemini-flash-lite-latest`, Ollama `llama3.2` y el bot de Telegram `SentinelNutri_bot`.
- **Fecha de la última validación:** 2026-12-18.
- **Informe APA 7 con todas las capturas:** [`entregables/casos_uso/SentinelNutri_HVC_Casos_de_Uso_E2E_APA7.docx`](../entregables/casos_uso/SentinelNutri_HVC_Casos_de_Uso_E2E_APA7.docx) (y su PDF), con índice, 9 tablas y 16 figuras (Dashboard, `n8n` y Telegram).
- **Script automatizado:** [`scripts/casos_uso_e2e_msv.py`](../scripts/casos_uso_e2e_msv.py), que cubre CU-1, CU-2 y CU-3 contra el stack en vivo.

```powershell
$env:PYTHONIOENCODING="utf-8"; python scripts/casos_uso_e2e_msv.py --json e2e_resultado.json
```

> Las alertas que crea el script llevan el prefijo `[PRUEBA E2E]` en la síntesis y el aprobador `QA E2E`. CU-1 envía un mensaje real de Telegram al chat configurado.

---

## 1. Resumen

| Caso de uso | Sistema MSV | Disparador | Verificación | Resultado (2026-12-18) |
| :--- | :--- | :--- | :--- | :--- |
| **CU-1** Alerta algedónica al S5 | S4 → S5 (canal algedónico) | Ciclo del Agente Supervisor | Automática (script) | ✅ `14/14` en `48 s` |
| **CU-2** Recomendación al S3 con aprobación humana | S4 → S3 (canal de control) + S3* | Ciclo del Agente Supervisor | Automática (script) | ✅ `19/19` en `34 s` |
| **CU-3** Reentrenamiento MLOps con compuerta de calidad | S4 (adaptación) | Usuario o `n8n` mensual | Automática (script) | ✅ `7/7` en `20 s` |
| **CU-4** Ciclo semanal orquestado por `n8n` | S4 completo + S5 + S3 | `n8n` semanal (o *Execute* manual) | En vivo desde el editor de `n8n` | Ver sección 5 |
| **CU-5** Vigilancia de fallos de extracción | S4 → S1/S2 (autodiagnóstico) | Fallo de un flujo productivo | Estructural | ✅ Conectado; no se forzó un fallo |
| **CU-6** Consulta y auditoría en el Dashboard | S3, S3*, S2, S5 | Usuario | En vivo (navegador, móvil y escritorio) | ✅ 6 vistas sin errores |

**Actores:** Consejo Regional (S5), Gerencia Regional de Desarrollo Social — GRDS (S3), Responsable Técnico S4, Agente Supervisor (`n8n`), DIRESA y redes de salud (S1/S2).

---

## 2. CU-1 · Alerta algedónica directa al S5

**Objetivo.** Cuando un distrito supera el umbral crítico, el Consejo Regional recibe la señal sin intermediación ni espera (Beer, 1979).

**Precondiciones.** Serie histórica 2014–2024 cargada (`1 100` registros) y modelo CatBoost activo.

**Flujo principal.**

| Paso | Componente | Acción |
| :--- | :--- | :--- |
| 1 | Herramienta 1 · `POST /tools/extraer_fuentes` (`weekly_watch`) | Revisa las 6 fuentes oficiales y calcula la huella `SHA-256` de cada artefacto. |
| 2 | Herramienta 2 · `GET /tools/consultar_bd` | Lee la serie histórica de los 100 distritos. |
| 3 | Herramienta 3 · `POST /predict` | CatBoost proyecta la DCI de los 100 distritos (**Regla Fija 1**: el número lo calcula el modelo, nunca el LLM). |
| 4 | Regla Fija 2 | Todo distrito con DCI proyectada `> 25 %` queda marcado para el canal S5. |
| 5 | Herramienta 4 · `GET /tools/explicar_riesgo/{ubigeo}` | SHAP explica los factores que elevan el riesgo (S3*). |
| 6 | Herramienta 5 · `POST /tools/redactar_informe` | El LLM (Gemini, con Ollama de respaldo) redacta la síntesis S4 y recomendaciones por sector, alineadas con los OEI del PEI y los ODS 2, 3 y 6. |
| 7 | Herramienta 6 · `POST /tools/notificar` | Registra la alerta con huella `SHA-256`, estado `ALGEDONICO_DIRECTO_S5`, y envía Telegram al S5. |

**Resultado esperado.** Alerta en `alertas_y_recomendaciones_msv` con canal `S5_ALGEDONICO`. La respuesta incluye `notificaciones_s5.telegram.entregado = true`. El mensaje llega al chat del S5.

**Evidencia.** Santa Ana (Castrovirreyna, `090411`), DCI proyectada `29,29 %`. Informe redactado por `gemini-flash-lite-latest` (802 caracteres). Telegram `configurado: true, entregado: true`. Huella `SHA-256` persistida.

---

## 3. CU-2 · Recomendación al S3 con aprobación humana (Regla Fija 3) y Ley N.º 29733

**Objetivo.** Ninguna recomendación llega al canal de control S3 (GRDS) sin la decisión explícita de un responsable humano. Además, ningún dato nominal llega al LLM.

**Flujo principal.**

| Paso | Componente | Acción |
| :--- | :--- | :--- |
| 1 | `POST /predict` | Se elige el distrito con mayor DCI por debajo del umbral (Nuevo Occoro, `24,96 %`). |
| 2 | Guardarraíl Ley N.º 29733 | Un contexto con `dni` y `nombres` se rechaza con **HTTP 422** antes de llamar al LLM. |
| 3 | Herramientas 4 → 5 → 6 | Informe SHAP + LLM. La recomendación queda `PENDIENTE_APROBACION` en el canal `S3_CONTROL` y **no se publica**. |
| 4 | `POST /hitl/aprobar/{id}` (aprobador de menos de 3 caracteres) | Se rechaza con **HTTP 422**: el aprobador debe quedar identificado. |
| 5 | `POST /hitl/aprobar/{id}` con `approved=true` | Pasa a `APROBADO_S3`, se publica en el canal de control y queda la huella de resolución `SHA-256`. |
| 6 | `POST /hitl/aprobar/{id}` con `approved=false` (otra alerta) | Pasa a `RECHAZADO` (rama *Decline*) y no se publica. |
| 7 | Nuevo intento sobre una alerta ya resuelta | **HTTP 409**: una decisión humana registrada es definitiva. |
| 8 | `GET /governance/audit` | Consolida alertas, resoluciones con `SHA-256` y estados HITL. |

**Evidencia.** `19/19` verificaciones: 422 por datos nominales, 422 por aprobador sin identificar, 404 por alerta inexistente, 400 por ubigeo fuera de Huancavelica, y 409 al intentar revertir una aprobación o un rechazo.

---

## 4. CU-3 · Reentrenamiento MLOps con compuerta de calidad

**Objetivo.** El S4 se adapta con datos nuevos sin degradar el modelo en producción. Solo se promueve un candidato con `AUC-ROC ≥ 0,90` en validación cruzada longitudinal `X(t) → y(t+1)`.

**Disparadores.** Botón de la Sala 4 del Dashboard, `POST /model/retrain`, `cli retrain-model`, o el flujo `n8n` 03 (mensual).

**Flujo verificado (sin tocar producción).**

1. `GET /model/status` devuelve la versión activa `catboost_shap_v2_20261205_071626` y su `SHA-256`.
2. `POST /model/retrain` con un umbral inalcanzable (`0,9999`) reentrena CatBoost CV-5 (`AUC-ROC = 0,9903`).
3. La compuerta lo rechaza (`REJECTED_QUALITY_GATE`) y deja el rechazo auditado.
4. El modelo activo conserva la misma versión y el mismo `SHA-256`, y sigue sirviendo las 100 predicciones.

![Flujo 03 de reentrenamiento MLOps](figures/n8n_e2e_lienzo_reentrenamiento.png)

**Camino de promoción.** Con el umbral normal (`0,90`) el candidato se promueve de forma atómica. El modelo anterior se archiva en `models/archive/` y la versión se registra en `model_registry.json`. Este camino lo cubre la suite `tests/run_all_tests.py` (prueba MLOps) en una copia aislada.

---

## 5. CU-4 · Ciclo semanal del Agente Supervisor orquestado por `n8n`

**Objetivo.** Validar la orquestación real: el agente de IA de `n8n` usa las 6 herramientas, aplica las reglas fijas y pide la aprobación humana por Telegram.

**Flujo `n8n` 01 (17 nodos).** *Schedule Trigger* semanal → **Agente Supervisor** (Chat Model principal: Ollama `llama3.2` local en la GTX 1050; Fallback Model: Gemini; 6 herramientas `toolCode`) → *Normalizar Salida S4* (completa la cadena y agrega la Regla Fija 4 de Parra Luna) → **IF Regla Fija 2**:

- **`> 25 %`:** despacho inmediato al S5 por Telegram **y** solicitud de aprobación al S3.
- **`≤ 25 %`:** solo la solicitud de aprobación al S3.

Después, la **Regla Fija 3** (`sendAndWait` en Telegram) pasa por la compuerta *¿Aprobado por Humano S3?*:

- **Aprobar** → `POST /hitl/aprobar/{id}` con `approved=true`.
- **Rechazar** → `POST /hitl/aprobar/{id}` con `approved=false`.

**Ejecución en vivo (2026-12-18, ejecución `29`, *Execute workflow* desde el editor).**

- La cadena llamó a la API en orden: `extraer_fuentes → predict → explicar_riesgo/090411 → redactar_informe → notificar → evaluation/parra_luna/090411`.
- Se registró la alerta `37` (Santa Ana, `29,29 %`, `S5_ALGEDONICO`) y se despachó el Telegram al S5.
- La ejecución quedó en `waiting` en el nodo de la Regla Fija 3, a la espera del botón de aprobación en Telegram.
- Al pulsar **Aprobar** en Telegram, el botón regresó a `n8n` por el túnel de Cloudflare. `n8n` llamó a `POST /hitl/aprobar/37` (HTTP `200`). La alerta quedó `APROBADO_S3` con aprobador, huella de resolución `SHA-256` y fecha, y la ejecución terminó en `success`.
- El agente usó **Ollama** como modelo principal (decisión de diseño: LLM local, sin dependencia de internet ni de cuotas). Con `llama3.2` (3B), el agente invocó la Herramienta 1 y el nodo *Normalizar Salida S4* completó de forma determinista el resto de la cadena (predicción, SHAP, informe, notificación y Parra Luna). El resultado es el mismo y las reglas fijas no dependen del LLM.
- La prueba Red-Team 6 audita que Ollama siga en el puerto principal (0) y Gemini en el de respaldo (1).
- **Prueba del respaldo (ejecución `30`):** con Gemini conectado temporalmente como principal, el agente invocó por sí mismo las Herramientas 1, 3, 4, 5 y 6 (7 llamadas al modelo, `68 s`) y llegó igual a la Regla Fija 3. Luego se restauró Ollama como principal.

![Ejecución del Ciclo Supervisor en el editor de n8n](figures/n8n_e2e_ejecucion_ciclo_supervisor.png)

![Secuencia en Telegram durante la ejecución 30](figures/telegram_e2e_secuencia_s5_hitl.png)

*Ejecución `30` vista en el celular del responsable: (a) señal algedónica al S5, (b) mensaje S5 de `n8n` y solicitud de aprobación con *Decline*/*Approve*, (c) confirmación de `n8n` al pulsar *Approve*. Son capturas anteriores a la corrección del formato y de la DCI actual (sección 8).*

- **Ejecución `31` (después de las correcciones):** alerta `39` con «DCI actual de 28,14 %» tomada de la última predicción, y mensaje S5 de `n8n` aceptado por Telegram en HTML sin errores. El responsable pulsó **Decline**: `n8n` siguió la rama de rechazo, la alerta `39` quedó `RECHAZADO` (sin publicarse en el canal S3, con huella `SHA-256`) y la ejecución terminó en `success`. Ambas ramas de la Regla Fija 3 quedan verificadas en vivo.

![Mensajes corregidos y rechazo humano (ejecución 31)](figures/telegram_e2e_secuencia_corregida_rechazo.png)

*Ejecución `29` en el editor de `n8n`: en verde, el recorrido Disparador → Agente (Ollama + Herramienta 1) → Normalizar → IF Regla Fija 2 → Canal S5 y Regla Fija 3 (esperando la aprobación en Telegram).*

---

## 6. CU-5 · Vigilancia de fallos de extracción (flujo `n8n` 02)

**Objetivo.** Si un flujo productivo falla (por ejemplo, porque un portal cambia de diseño), el responsable técnico recibe un autodiagnóstico por Telegram.

**Configuración verificada.** Los flujos 01 y 03 tienen `settings.errorWorkflow = 27ZPF1SbAx1tCSxv`. El flujo 02 (*Error Trigger* → Telegram) está publicado.

![Flujo 02 de vigilancia de fallos](figures/n8n_e2e_lienzo_vigilancia_fallos.png)

**Pendiente.** No se forzó un fallo en producción para no alterar el sistema. El flujo se dispara con ejecuciones productivas (programadas), no con las manuales.

---

## 7. CU-6 · Consulta y auditoría en el Dashboard

**Objetivo.** El S3 y el S5 consultan el estado del sistema y auditan las decisiones desde el móvil o el escritorio.

| Vista | Qué permite verificar |
| :--- | :--- |
| Inicio | KPIs, distritos en alerta S5, niveles de riesgo |
| Sala 1 · Homeostato S3–S4 | DCI actual vs. proyectada por provincia y mapa de riesgo |
| Sala 2 · Auditoría S3* | Contribuciones SHAP locales y globales por distrito |
| Sala 3 · Coordinación S2 | Tendencias por provincia y recomendación sectorial |
| Sala 4 · Canal S5 y gobernanza | Curva ROC real, alertas HITL con su estado, reentrenamiento MLOps |
| Sala 5 · Modelo axiológico | ISDH de Parra Luna y Regla Fija 4 |

![Registro de gobernanza HITL en la Sala 4](figures/dashboard_e2e_04b_sala4_hitl.png)

**Evidencia.** Las 6 vistas cargan sin excepciones a 390, 768, 1024 y 1500 px, y el enlace público responde `200`.

---

## 8. Hallazgos de la validación y correcciones (2026-12-18)

| Hallazgo | Corrección | Verificación |
| :--- | :--- | :--- |
| Los 3 flujos de `n8n` estaban inactivos; el ciclo semanal y el reentrenamiento mensual nunca se habían disparado | Publicados con `n8n publish:workflow` | `list:workflow --active=true` |
| El flujo de fallos (02) no estaba conectado como `errorWorkflow` | `settings.errorWorkflow` en los flujos 01 y 03 | Exportación del flujo en vivo |
| El Ciclo Supervisor en vivo era la versión del 13/11 (16 nodos, sin la rama *Decline*) | Sincronizado con el repositorio (17 nodos) | Comparación nodo a nodo: idénticos |
| Una decisión humana ya registrada podía cambiarse | `UPDATE` condicional atómico + HTTP 409 | CU-2 pasos 7 y 8 |
| Un fallo de Telegram pasaba inadvertido | `notificaciones_s5` en la respuesta + log | CU-1 |
| Lienzo del flujo 01 con nodos superpuestos | Reubicación de nodos | Captura del editor |
| La señal S5 decía «DCI actual de 20,0 %» (real: 28,14 %) | La Herramienta 5 completa los campos faltantes con la última predicción CatBoost y no inventa cifras | Red-Team 7 + ejecución `31` (alerta `39`) |
| Markdown roto en Telegram: asteriscos literales, corchetes perdidos y cursivas espurias | Escape de valores dinámicos en Python; mensajes de `n8n` en HTML con escape y sin pie de `n8n` | Red-Team 6 y 7 + Telegram aceptó el HTML |
| El nodo Ollama se llamaba «Respaldo» siendo el principal | Renombrados a «Ollama Local · Modelo Principal» y «Gemini · Modelo de Respaldo» | Red-Team 6 + captura del lienzo |

## 9. Limitaciones conocidas

- **Enlaces públicos temporales.** Los enlaces de Cloudflare *quick tunnel* cambian si se reinician sus contenedores; los botones HITL de ejecuciones antiguas dejan de funcionar. Para un enlace fijo hace falta un dominio propio o un servidor en la nube.
- **Plan de despliegue.** Se prevé trasladar el sistema completo a **Oracle Cloud Always Free** (VM ARM Ampere A1) para que siga disponible aunque el Equipo 2 esté apagado; el Equipo 2 pasaría a respaldo. El primer intento (2026-12-18) no obtuvo capacidad en São Paulo, por lo que queda para después de la sustentación. Luego se comprará un **dominio propio en Cloudflare** para publicar el Dashboard y `n8n` en direcciones fijas con HTTPS.
- **Gmail.** No está configurado en el contenedor de la API (`notificaciones_s5.gmail.configurado = false`).
- **Botón de la Sala 3.** "Generar y enrutar" registra la alerta pero no envía Telegram, porque el Dashboard usa la Herramienta 6 sin notificadores.
- **Fuentes de datos.** La extracción semanal calcula huellas y registra cargas, pero los indicadores se generan calibrados en código. Aún no se descargan en vivo desde los portales.
