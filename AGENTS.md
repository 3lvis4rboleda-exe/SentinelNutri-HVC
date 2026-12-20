# Memoria Permanente del Proyecto — SentinelNutri-HVC (`AGENTS.md`)

Este archivo es leído automáticamente por Antigravity en cada sesión y turno dentro de este repositorio. Funciona como **índice maestro y memoria persistente** del proyecto **SentinelNutri-HVC: Sistema Inteligente de Alerta Temprana para el Sistema 4 del MSV, Región Huancavelica** (Curso: Modelo de Sistema Viable — FIIS UNI, Prof. Ricardo Rodríguez-Ulloa, Autor: Elvis Arboleda).

> **Regla de Mantenimiento de Memoria:** Cada vez que se cree, mueva o modifique un componente importante o se complete una tarea de una fase, el agente DEBE actualizar este archivo (`AGENTS.md`) y el archivo `PENDIENTES_POR_FASE_EQUIPOS.md`.

---

## 1. Mapa de Documentos Base del Proyecto (Fuera y Dentro del Repo)

### A. Documentos Académicos y de Caso en la PC del Usuario (`Equipo 1`)
- **Perfil Final del Proyecto (Versión 5 APA 7 con Equipo 1/Equipo 2, Agente Supervisor, 6 Herramientas y 3 Reglas Fijas):**
  - `C:\Users\arbol\Downloads\Perfil_Msv_Huancavelica_APA7 (5).docx`
- **Resumen General del Caso Huancavelica 2000–2040 (SSM, SSDM, 11 OEI del PEI 2020-2027, Arquetipos, ODS y MSV):**
  - `C:\Users\arbol\Downloads\Proyecto_MSV_Resumen.md`
- **PEI GORE Huancavelica Ampliado 2020–2027 (RER N° 089-2024):**
  - `C:\Users\arbol\Downloads\PEI_GORE_Huancavelica_2020-2027_Ampliado.pdf`
- **Paper de Referencia XAI (CatBoost + SHAP en SIEN Perú, Meta $\text{AUC} \ge 0,90$):**
  - `C:\Users\arbol\Downloads\4.An Explainable Artificial Intelligence Framework for Chronic Malnutrition Surveillance in...` (Navarro-Guillén et al., 2026)
- **Libros y Sílabo del Curso MSV (Carpeta Padre):**
  - `C:\Users\arbol\OneDrive\Univesidad_Nacional_de_Ingenieria\Ciclo_8\MSV\msv-silabo.pdf`
  - `C:\Users\arbol\OneDrive\Univesidad_Nacional_de_Ingenieria\Ciclo_8\MSV\Brain of the Firm - Stafford Beer.pdf`

### B. Documentos de Gestión y Planificación Dentro del Repositorio
- **Repositorio Remoto Oficial en GitHub:** `https://github.com/3lvisarboleda7-ctrl/SentinelNutri-HVC`
- `README.md`: Visión general, arquitectura híbrida y comandos rápidos para Equipo 1 y Equipo 2.
- `PENDIENTES_POR_FASE_EQUIPOS.md`: Checklist detallado por fases (Semanas 2 a 7) separado por `[EQUIPO 1]`, `[EQUIPO 1 -> COLAB]` y `[EQUIPO 2]`.
- `docs/CAPITULOS_5_6_7_INFORME_FINAL_APA7.md`: Redacción académica completa en formato APA 7 de los Capítulos 5, 6 y 7 con tablas de métricas, valores SHAP, distritos críticos S5 y alineación PEI/ODS.
- `entregables/casos_uso/SentinelNutri_HVC_Casos_de_Uso_E2E_APA7.{docx,pdf}`: Informe APA 7 de los 6 casos de uso E2E con portada, índices y 16 figuras en vivo (Dashboard, `n8n`, Telegram).
- `entregables/SentinelNutri_HVC_Enlaces_de_Acceso.docx`: Enlaces para el profesor (Dashboard y sus 5 Salas, `n8n`, bot de Telegram, GitHub, entregables, Colab y datos exportados). Los enlaces `trycloudflare.com` son temporales: actualizarlos si se reinician los túneles.
- `docs/DOCUMENTACION_TECNICA.md`: Documentación técnica completa (Docker, conexiones, `n8n`, API, base de datos, modelos, túneles, CI, seguridad) y diferencias verificadas entre diseño y código (`/predict` usa un modelo lineal de pesos fijos y no el `.cbm`).
- `docs/CASOS_DE_USO_E2E.md`: Los 6 casos de uso end-to-end del proyecto (alerta S5, recomendación S3 con HITL y Ley 29733, MLOps, ciclo semanal en `n8n`, vigilancia de fallos y Dashboard), con pasos por componente, evidencia de la validación en vivo del 2026-12-18, hallazgos corregidos, limitaciones y capturas `docs/figures/n8n_e2e_*.png`.
- `docs/GUIA_PASO_A_PASO_EQUIPO1_Y_EQUIPO2.md`: Guía operativa con enlaces directos a Google Colab y comandos para Equipo 2.
- `docs/arquitectura_sentinelnutri_hvc.html` y `docs/figures/arquitectura_sentinelnutri_hvc*.png`: Diagrama dual de arquitectura generado con `stack-diagram` (claro/oscuro).
- `entregables/articulo/SentinelNutri_HVC_Articulo_APA_7.{docx,pdf}` y `entregables/fuentes/`: Artículo técnico actualizado en APA 7 (`49` pp., `17` figuras) con arquitectura, las 6 vistas en vivo del Dashboard explicadas (Inicio + Salas 1–5), reentrenamiento MLOps en vivo, modelo axiológico de Parra Luna y capturas en vivo de Telegram.
- `entregables/presentacion/Guion_Exposicion_15min_SentinelNutri_HVC.docx` y `SentinelNutri_HVC_Presentacion_MSV.pptx`: Guión maestro cronometrado de 15 min dividido en 4 expositores (`1. Steven`, `2. Gary`, `3. Elvis` [técnico + mini demo en vivo], `4. Valentino`) y presentación PowerPoint (`17` diapositivas 16:9, gráficos nativos editables, esquemas vectoriales, imágenes en vivo y `139` animaciones nativas verificadas por PowerPoint COM).

---

## 2. Infraestructura Dual de Costo Cero y Detección Automática de Nodo (Tabla 3)

> **Regla de Detección Automática (Equipo 1, 2 o 3):** Como la carpeta del proyecto puede sincronizarse por **OneDrive** o clonarse por **Git** entre las computadoras, Antigravity y el código Python detectan automáticamente en qué máquina están corriendo mediante [`src/sentinelnutri/config/node_detector.py`](file:///c:/Users/arbol/OneDrive/Univesidad_Nacional_de_Ingenieria/Ciclo_8/MSV/SentinelNutri-HVC/src/sentinelnutri/config/node_detector.py) y el comando:
> ```powershell
> $env:PYTHONPATH="src;."; python -m sentinelnutri.cli whoami
> ```
> - Si detecta CPU `i7-1255U` $\rightarrow$ **`EQUIPO_3` (Desarrollo n8n del módulo complementario)**. Se evalúa primero, porque también usa Windows 11.
> - Si detecta `Hostname=ELVIS` o CPU `i7-1355U` o `Windows 11 Pro` $\rightarrow$ **`EQUIPO_1` (Estación de Desarrollo)**.
> - Si detecta CPU `i7-7700HQ` o GPU `NVIDIA GTX 1050` o `D:\SentinelNutri\hdd` $\rightarrow$ **`EQUIPO_2` (Servidor Local)**.
> - También se puede forzar localmente creando un archivo `.node_override` (ignorado por Git) con el texto `EQUIPO_1`, `EQUIPO_2` o `EQUIPO_3`.

1. **Equipo 1 — Estación de Desarrollo (Hostname: `ELVIS`):**
   - **Hardware/SO:** Intel Core i7-1355U · 16 GB RAM · SSD 477 GB · Windows 11 Pro.
   - **Rol:** Desarrollo en VS Code, pruebas (`python tests/run_all_tests.py`), ejecución de notebooks pesados en **Google Colab** y acceso por red local (LAN) a `n8n` (`:5678`) y `Streamlit` (`:8501`) del Equipo 2.
2. **Equipo 2 — Servidor Local:**
   - **Hardware/SO:** Intel Core i7-7700HQ · 16 GB RAM · **GPU NVIDIA GTX 1050 (4 GB VRAM)** · **SSD 447 GB (`C:\`)** + **HDD 1 TB (`D:\`)** · Windows 10.
   - **En SSD (`C:\SentinelNutri\ssd\`):** Contenedores Docker rápidos (`postgres`, `api_engine` con FastAPI+Playwright, `n8n`, `dashboard` Streamlit, `cloudflared`).
   - **En HDD (`D:\SentinelNutri\hdd\`):** Archivos crudos descargados (`/raw`), modelos entrenados (`/models/catboost_dci_hvc.cbm`), respaldos de BD (`/backups`) y pesos de Ollama (`/ollama_models`).
   - **GPU GTX 1050 (4 GB):** Ejecuta **Ollama (`llama3.2`)** nativo en Windows 10 como LLM de respaldo local (`http://host.docker.internal:11434`).
   - **Cloudflare Tunnel (`cloudflared`):** Publica `n8n` con HTTPS seguro sin abrir puertos del router, permitiendo aprobar recomendaciones desde el celular y protegiendo Windows 10.

3. **Equipo 3 — Desarrollo n8n del Módulo Complementario (Hostname: `USER`):**
   - **Hardware/SO:** Acer Aspire A315-59 · Intel Core i7-1255U · 16 GB RAM · SSD 477 GB · Intel Iris Xe · Windows 11.
   - **Rol:** Desarrollar flujos `n8n` complementarios a Sentinel desde el navegador. **No tiene Docker:** su `n8n` corre en el Docker del Equipo 2, en `:5679`, y entra desde otra red por un túnel `trycloudflare.com` (`sentinelnutri_eq3_tunnel`, enlace temporal que muestra el script) (`deploy/docker-compose.equipo3.yml`, proyecto `sentinelnutri-eq3`: `n8n` `2.47.3` + `api_engine` de pruebas con SQLite en `127.0.0.1:8001`), con datos y credenciales separados del stack en vivo.
   - **Archivos:** `config/.env.equipo3.example`, `deploy/scripts_equipo2/05_iniciar_n8n_equipo3.ps1` y `workflows_n8n/equipo3/` (guía en su `README.md`; flujos numerados desde `10_`).

---

## 3. Índice Exacto de Archivos de Código (Dónde Está Cada Cosa)

### Capa 1: Dominio Cibernético y Reglas Fijas (`src/sentinelnutri/domain/`)
- **Entidades MSV (`domain/entities/`):**
  - `district.py`: `DistrictMetadata` y `DistrictIndicatorRecord` (las 5 dimensiones por `ubigeo`).
  - `prediction.py`: `DistrictRiskPrediction`, `RiskLevel` y `ShapContribution`.
  - `alert_msv.py`: `MSVAlertReport`, `MSVChannel` (`S3_CONTROL`, `S5_ALGEDONICO`) y `ApprovalStatus`.
- **Las 3 Reglas Fijas, Privacidad y Ética (`domain/rules/`):**
  - `fixed_thresholds.py`:
    - **Regla Fija 1:** El riesgo numérico lo calcula siempre `CatBoost`, nunca el LLM.
    - **Regla Fija 2 (`evaluate_fixed_algedonic_rule`):** Si `DCI proyectada > 25,0 %`, activa **siempre** el **Canal Algedónico hacia S5 (Consejo Regional)**.
    - **Regla Fija 3 (`can_publish_to_s3_control`):** Requiere estado `APROBADO_S3` (aprobación humana por Telegram/Gmail) antes de publicar en el **Canal de Control S3 (GRDS)**. **Inmutabilidad:** solo se resuelven alertas en `HITL_RESOLVABLE_STATUSES` (`PENDIENTE_APROBACION`, `ALGEDONICO_DIRECTO_S5`); una decisión humana ya registrada (`APROBADO_S3`/`RECHAZADO`) es definitiva (`HumanDecisionAlreadyRecordedError` -> HTTP `409` en `/hitl/aprobar/{id}`, con `UPDATE` condicional atómico en `postgres_repo.py`).
  - `privacy_guard.py`: Guardarraíl **Ley N.º 29733** (`sanitize_district_payload_for_llm`); bloquea cualquier campo nominal (`dni`, `nombres`, `historia_clinica`, etc.) antes de llamar al LLM.
  - `scraping_ethics.py`: Verificador de `robots.txt`, validación de `User-Agent` académico FIIS-UNI y cálculo de huella digital `SHA-256` (`compute_sha256_hash`, `has_file_changed`).
  - `parra_luna_axiological.py`: Modelo Axiológico de Francisco Parra Luna (2017, 2018) adaptado a 6 dimensiones del PRVU (`S`, `RM`, `Se`, `CO`, `JD`, `CN`), denominador transformador $X = 1 + (100 - \text{Ejec. PAN})/100$ ($\text{ISDH}_{\text{HVC}} = Y/X$, aritmético y geométrico + desequilibrio $\sigma_Y$) y **Regla Fija 4 determinista** (`evaluate_axiological_governance_rule`: clasificación de equilibrio axiológico, detección de espejismo asistencial, alerta temprana pre-algedónica, brecha de horizontalización y mapeo de cuello de botella PRVU a OEI/ODS).
- **Puertos Hexagonales (`domain/ports/`):**
  - `repository_port.py`, `scraper_port.py`, `predictor_port.py`.

### Capa 2: Aplicación — Las 6 Herramientas del Agente Supervisor (`src/sentinelnutri/application/`)
Mapeadas 1 a 1 con la **Tabla 5** del documento de perfil:
1. `tool_1_extraer_fuentes.py` (`Tool1ExtraerFuentesUseCase`): Ejecuta scraping en modo `backfill` (2014–2024) o `weekly_watch` (vigilancia semanal comparando hash `SHA-256`).
2. `tool_2_consultar_bd.py` (`Tool2ConsultarBdUseCase`): Lee series históricas 2014–2024 de los 100 distritos de Huancavelica.
3. `tool_3_predecir_riesgo.py` (`Tool3PredecirRiesgoUseCase`): Ejecuta inferencia de riesgo distrital y aplica la Regla Fija Algedónica (`> 25 % -> S5`).
4. `tool_4_explicar_riesgo.py` (`Tool4ExplicarRiesgoUseCase`): Calcula contribuciones locales **SHAP** por variable para la auditoría **S3***.
5. `tool_5_redactar_informe.py` (`Tool5RedactarInformeUseCase`): Verifica **Ley N.º 29733** y genera síntesis narrativa **S4** + recomendaciones por sector (**Salud/DIRESA**, **Agua/DRVCS**, **Agricultura/MIDIS/MEF**) alineadas a los **OEI del PEI 2020–2027** y **ODS 2, 3 y 6**.
6. `tool_6_notificar.py` (`Tool6NotificarUseCase`): Enruta señales algedónicas directas al **S5** por Telegram/Gmail y gestiona la espera de aprobación humana (`HITL`) para el **S3**. La respuesta incluye `notificaciones_s5` (`telegram`/`gmail`: `configurado`, `entregado`; `entregada_en_algun_canal`) y los fallos de entrega se registran en el log (sin exponer el token).
7. `retrain_model_service.py` (`RetrainModelUseCase`): Reentrenamiento MLOps automático (periódico vía `n8n`) y bajo demanda por usuario (Dashboard Sala 4 / REST / CLI) con `CatBoostClassifier` CV-5 longitudinal $X(t) \rightarrow y(t+1)$ sin fuga de datos, compuerta `AUC-ROC >= 0,90`, archivado + promoción atómica de `.cbm` en HDD, `model_registry.json` y auditoría `SHA-256` en `registro_cargas`.

### Capa 3: Infraestructura (`src/sentinelnutri/infrastructure/`)
- **Persistencia (`infrastructure/persistence/`):**
  - `database.py`: Inicializador dual SQLite (Equipo 1) / PostgreSQL (Equipo 2) con la semilla de los **100 distritos oficiales de las 7 provincias de Huancavelica** (`DEFAULT_HUANCAVELICA_DISTRICTS`).
  - `postgres_repo.py`: Implementación completa de `RepositoryPort` (`SqlAlchemyRepository`).
  - `models_orm.py`: Declaración ORM de las 5 tablas (`cat_ubigeo_hvc`, `registro_cargas`, `serie_historica_distrital`, `predicciones_dci`, `alertas_y_recomendaciones_msv`).
- **Scrapers Automatizados (`infrastructure/scrapers/` — Tabla 4 del Proyecto):**
  - `base_ethical_scraper.py`: Cliente HTTP y `Playwright` con validación `robots.txt`, rate-limit y guardado en HDD con `SHA-256`.
  - `multi_source_orchestrator.py`: Orquesta las 6 fuentes (`SIEN_HIS`, `ENDES_INEI`, `INEI_POBREZA`, `MEF_PAN`, `MIDIS_PROGRAMAS`, `SENAMHI_CLIMA`) e integra las `1 100` filas (100 distritos × 11 años). URLs oficiales verificadas (`a24e722`): `SIEN_HIS` -> colección INS en gob.pe "Sala 1: Estado nutricional de niños menores de 5 años" y `MIDIS_PROGRAMAS` -> Geoportal GeoMIDIS (`geoportal.midis.gob.pe`). **Nota honesta:** hoy `check_robots_txt` no consulta la red y los registros se generan calibrados en código (no hay descarga en vivo desde los portales).
  - Módulos específicos por portal: `sien_ins_scraper.py`, `endes_inei_scraper.py`, `inei_pobreza_scraper.py`, `mef_pan_playwright.py`, `midis_playwright.py`, `senamhi_scraper.py`, `diresa_folder_watcher.py`.
- **ETL (`infrastructure/etl/`):** `ubigeo_harmonizer.py` y `feature_pipeline.py`.
- **Motor Predictivo XAI (`infrastructure/ml_xai/`):**
  - `catboost_shap_predictor.py`: Motor `CatBoost + SHAP` con validación cruzada estratificada ($\text{AUC-ROC} = 0,9993 \ge 0,90$, $\text{F1} = 0,8917$); `train_and_evaluate` devuelve además `curva_roc` (FPR/TPR reales, `_roc_curve_points`) que dibuja la Sala 4.
  - `catboost_adapter.py` (carga de `.cbm` desde HDD) y `shap_adapter.py` (formato S3*).
- **Notificaciones y LLM (`infrastructure/notifications/`):**
  - `llm_gateway.py`: Conector agnóstico **Gemini Free Tier (Google AI Studio)** con fallback automático a **Ollama (`llama3.2` en GTX 1050)**.
  - `telegram_gmail_clients.py`: Clientes de notificación para Telegram Bot API y Gmail SMTP.

### Capa 4: Interfaces, Workflows n8n, Colab y Despliegue
- **API FastAPI (`src/sentinelnutri/interfaces/api/main.py`):**
  - Endpoints (`15` rutas OpenAPI): `/health`, `/predict`, `/tools/extraer_fuentes`, `/tools/consultar_bd`, `/tools/predecir_riesgo`, `/tools/explicar_riesgo/{ubigeo}`, `/tools/redactar_informe`, `/tools/notificar`, `/hitl/aprobar/{alert_id}`, `/evaluation/metrics`, `/evaluation/parra_luna`, `/evaluation/parra_luna/{ubigeo}`, `/governance/audit`, `/model/status`, `/model/retrain`.
- **Dashboard Streamlit (`src/sentinelnutri/interfaces/dashboard/`):**
  - `app.py`: punto de entrada con `st.navigation` (secciones *Resumen* y *Salas MSV*), logo `assets/logo_sentinelnutri.svg` (`st.logo`), botón `Actualizar datos ahora` en la barra lateral y caché con TTL de `5 min` (`init_services`, `get_cached_evaluation_metrics`, `get_cached_parra_luna_bundle`, `build_dashboard_rooms_snapshot`).
  - `ui.py`: capa de presentación compartida (paleta categórica/estado/divergente/secuencial, CSS responsive, tarjetas KPI simétricas, `page_header`, `callout`, `style_figure`/`show_chart` para Plotly, formato de tablas y descarga CSV).
  - `pages/`: `00_Inicio.py` (resumen: KPIs, distritos S5, niveles de riesgo y accesos a las Salas), `01_S4_S3_Homeostato.py` (filtro de provincia + solo S5, mapa `Scattermap`), `02_S3_Star_Auditoria_SHAP.py`, `03_S2_Coordinacion_Redes.py` (incluye "Generar y enrutar" recomendación sectorial), `04_S5_Canal_Algedonico_ODS.py` (curva ROC real + panel MLOps de reentrenamiento CatBoost) y `05_S4_Modelo_Axiologico_Parra_Luna.py`. Gráficos en Plotly (`plotly` en `requirements-dev.txt`); tema en `.streamlit/config.toml` (copiado en la imagen Docker).
- **Flujos n8n (`workflows_n8n/`):**
  - `01_ciclo_supervisor_sentinelnutri.json` (`17` nodos), `02_vigilancia_fallos_scrapers.json` (`2` nodos) y `03_reentrenamiento_periodico_catboost.json` (`6` nodos; total `25` nodos en `3` flujos) + prompts en `workflows_n8n/prompts/`.
- **Notebooks para Google Colab (`notebooks_colab/`):**
  - `01_backfill_y_exploracion_sien_2014_2024.ipynb`
  - `02_entrenamiento_catboost_shap_colab.ipynb` (listo para entrenar CatBoost+SHAP en Colab y descargar `catboost_dci_hvc.cbm` + gráficos PNG de 300 DPI).
  - `03_evaluacion_xai_y_gobernanza.ipynb`
- **Infraestructura Equipo 2 (`deploy/` y `database/`):**
  - `deploy/docker-compose.equipo2.yml` (con `healthcheck` en `postgres`, `api_engine`, `dashboard` y `n8n`) y scripts PowerShell en `deploy/scripts_equipo2/` (`01_setup_ssd_hdd_dirs.ps1`, `02_install_ollama_gpu.ps1`, `03_setup_cloudflare_tunnel.ps1`, `04_backup_postgres_to_hdd.ps1` con hash `SHA-256` y rotación automática).
  - Migraciones SQL en `database/migrations/` (`V1__init_msv_schema.sql`, `V2__seed_ubigeos_huancavelica.sql`, `V3__add_alert_audit_sha256_columns.sql`) y vistas en `database/queries/msv_views.sql`.

---

## 4. Artefactos Exportados, Dataset para Google Colab y Figuras de 300 DPI (`data/exports/` y `docs/figures/`)
Generados automáticamente por [`src/sentinelnutri/application/export_artifacts_service.py`](file:///c:/Users/arbol/OneDrive/Univesidad_Nacional_de_Ingenieria/Ciclo_8/MSV/SentinelNutri-HVC/src/sentinelnutri/application/export_artifacts_service.py):
- `data/exports/panel_distrital_hvc_2014_2024.csv`: Panel histórico consolidado de `1 100` registros (100 distritos × 11 años × 24 columnas), listo para subir a Google Colab.
- `data/exports/metrics_report.json`: Reporte completo de validación ($\text{AUC-ROC} = 0,9993 \ge 0,90$, $\text{F1} = 0,8917$, matriz de confusión, importancia global SHAP y resumen de las 7 provincias S2).
- `data/exports/matriz_gobernanza_oei_ods_hvc.csv`: Matriz de los 100 distritos con proyección DCI, canal MSV (`S5_ALGEDONICO` vs `S3_CONTROL`), factor SHAP principal, recomendaciones sectoriales (Salud, Agua, Agricultura) y vinculación con los **OEI del PEI 2020–2027** y **ODS 2, 3 y 6**.
- `docs/figures/`: 6 figuras técnicas en `300 DPI` / `2×` (`fig1` a `fig6_estructura_flujo_n8n_msv.png`) + 11 capturas en vivo del Equipo 2 (`equipo2_live_01_*` a `equipo2_live_11_telegram_*`, incluyendo las 5 Salas Streamlit, FastAPI, n8n y Telegram S5/HITL S3) listas para los Capítulos 5, 6 y 7 del informe.
- `data/exports/indicadores_parra_luna_hvc_2024.csv` y `data/exports/resumen_parra_luna_hvc.json`: Perfil axiológico PRVU e $\text{ISDH}_{\text{HVC}}$ de los 100 distritos (`2014–2024`, generados por `scripts/generar_parra_luna_hvc.py`).

---

## 5. Estado Operativo Real del Equipo 2 (Servidor Local) — Mantener Siempre Actualizado

> **Regla:** Esta sección refleja el estado *real* verificado, no el deseado. Si algo no se probó en vivo, se marca como pendiente.

- **Host detectado:** `DESKTOP-H3C8P9R` · i7-7700HQ · GTX 1050 4 GB (Driver 566.36) · Windows 10 Home · Repo en `D:\3lvix\SentinelNutri-HVC` · `.venv` con CPython 3.12 (`uv`).
- **IP LAN del Equipo 2:** `192.168.1.6` (asignada por DHCP: verificar con `ipconfig` si cambia de red). Desde el Equipo 1: `http://192.168.1.6:5678` (n8n), `:8501` (Streamlit), `:8000/docs` (API).
- **Proyecto Docker aislado:** `-p sentinelnutri` con `deploy/docker-compose.equipo2.yml` + `config/.env.equipo2` (gitignored). Los 5 servicios de Compose (`sentinelnutri_postgres` `:5432`, `sentinelnutri_api_engine` `:8000`, `sentinelnutri_streamlit_msv` `:8501`, `sentinelnutri_n8n_supervisor` `:5678` y `sentinelnutri_cloudflare_tunnel`) están activos junto con `sentinelnutri_quick_tunnel`. **No tocar** contenedores ajenos (p. ej. `contextapp-fase1-*`).
- **Ollama:** `v0.40.16` con `OLLAMA_VULKAN=1` y `CUDA_VISIBLE_DEVICES=-1` (el backend CUDA falla con el driver 566.36; Vulkan usa la GTX 1050). Modelos en `D:\SentinelNutri\hdd\ollama_models` (`llama3.2` Q4_K_M). Arranque automático al iniciar sesión configurado en Windows Startup (`SentinelNutri_Ollama_GPU.vbs`). En frío desde HDD puede superar 30 s (`LLM_OLLAMA_TIMEOUT_SEC=30.0`, `keep_alive=15m`).
- **Gemini:** Google AI Studio retiró `gemini-2.0-flash` (`404`). El modelo operativo verificado con la clave gratuita actual es `gemini-flash-lite-latest` (~1.7 s en vivo, `LLM_GEMINI_TIMEOUT_SEC=15.0`).
- **n8n (`sentinelnutri_n8n_supervisor`, v2.47.3):** propietario `3lvisarboleda7@gmail.com`. `3` workflows importados en vivo (`25` nodos): `ofxz76BJS918zdeq` (Ciclo Supervisor, `17` nodos con doble rama `Approve/Decline`), `27ZPF1SbAx1tCSxv` (Vigilancia de scrapers, `2` nodos) y `opYRBODxHhpn9R7J` (Reentrenamiento Periódico Automatizado CatBoost MLOps, `6` nodos). Variables: `N8N_SECURE_COOKIE=false` (login por LAN) y `N8N_BLOCK_ENV_ACCESS_IN_NODE=false`. **Desde el 2026-12-18 los `3` flujos están publicados/activos** (`n8n publish:workflow --id=...`; antes estaban inactivos y el ciclo semanal y el reentrenamiento mensual nunca se habían disparado solos) y `01`/`03` tienen `settings.errorWorkflow = 27ZPF1SbAx1tCSxv` para que la vigilancia de fallos (Error Trigger) se ejecute. Agente Supervisor: **Ollama `llama3.2` es el Chat Model principal (puerto 0) y Gemini el Fallback Model (puerto 1)**, decisión de diseño auditada por `test_red_team_6`. Disparadores: Ciclo Supervisor semanal y Reentrenamiento mensual (valores por defecto de hora de n8n, zona `America/Lima`). Si se reimporta un flujo desde `workflows_n8n/`, volver a publicarlo y a fijar `errorWorkflow`. El 2026-12-18 el Ciclo Supervisor en vivo (`16` nodos, versión del 13/11) se sincronizó con el repositorio (`17` nodos: rama `Decline -> Registrar Rechazo HITL S3` y Regla Fija 4 Parra Luna en los mensajes de Telegram), conservando credenciales, id y `settings`.
- **Regla Fija 3 en n8n (crítica):** el nodo `rule-fixed-3-human-approval` debe usar `sendAndWait`, sin `onError: continue`, seguido de la compuerta `¿Aprobado por Humano S3?` antes de `POST /hitl/aprobar/{id}`. Lo audita `test_red_team_6`.

### Registro de Cambios del Equipo 2
| Fecha | Commit | Cambio |
| :--- | :--- | :--- |
| 2026-11-10 | `7390e37` | PostgreSQL 16 dual (psycopg2), backfill 1 100 filas, Vulkan GTX 1050, suite Red-Team 22/22. |
| 2026-11-10 | `f646766` | CI: `streamlit` opcional en `app.py` para GitHub Actions. |
| 2026-11-10 | `d9bd783` | 6 capturas en vivo del Equipo 2 en el informe (sección 7.4). |
| 2026-11-10 | `be12c0b`, `f158994` | n8n: `api_engine -> host-gateway` y `N8N_SECURE_COOKIE=false`. |
| 2026-11-10 | `16b1aa4` | n8n: credenciales vinculadas a los nodos. **Introdujo una regresión en la Regla Fija 3** (HITL sin espera). |
| 2026-11-10 | `2cc1421` | Corrige la regresión: `sendAndWait` + compuerta de aprobación + test que lo audita. |
| 2026-11-10 | `48bd7f9` | docs(memoria): sincronización de estado operativo y pendientes honestos. |
| 2026-11-10 | En curso | Encapsulación de FastAPI y Streamlit dentro de Docker (`sentinelnutri_api_engine` y `sentinelnutri_streamlit_msv`), autostart de Ollama GPU en Windows y ejecución en vivo en n8n. |
| 2026-11-12 | `40201e1` / `a5f264c` | Telegram HTTP real en Python, gráficas en las 4 salas de Streamlit, sync de avance 100% Equipo 2. |
| 2026-11-12 | `75e0396` | Ensayo E2E LAN (`192.168.1.6`) y corrección de fallos en flujo n8n + LLM (`gemini-flash-lite-latest`, `sendBody`/`placeholderDefinitions` en Tools, `Normalizar Salida S4`, prefijos `=` en Telegram y `Body(default_factory)` en FastAPI). |
| 2026-11-12 | `cbda0d1` / `165e0ee` | Migración de herramientas n8n a `toolCode` + `AI Agent v3.1` (`needsFallback: true`), `"direccion" -> "efecto"` en Tool 3 SHAP (`privacy_guard`), y compactación de salidas Tool 2–3. |
| 2026-11-12 | `bb9bb0e` | Ensayo E2E LAN completo exitoso (`53.94 s` con `gemini-flash-lite-latest` en vivo) y actualización de `docs/CAPITULOS_5_6_7_INFORME_FINAL_APA7.md` con sustento estadístico de indicadores actuales y hoja de ruta Parra Luna. |
| 2026-11-22 | `4d2f72a` / `cac1cb3` | Integración completa del Modelo Axiológico de Parra Luna (`parra_luna_axiological.py`, `GET /evaluation/parra_luna`, Sala 5 en Streamlit `:8501`, `fig5` 300 DPI, captura en vivo `equipo2_live_08`, Sección 7.5 del informe y suite `23/23 PASS`). |
| 2026-11-23 | `Equipo 1` | Pull de Equipo 2 (`ad3f348`: Telegram `equipo2_live_09..11`), diagrama de arquitectura `stack-diagram` (`docs/arquitectura_sentinelnutri_hvc.html` + PNGs) y actualización completa del artículo APA 7 (`entregables/articulo/SentinelNutri_HVC_Articulo_APA_7.{docx,pdf}`, 28 pp.). |
| 2026-11-23 | `Equipo 2` | Mejoras de Reglas Axiológicas (**Regla Fija 4**: equilibrio axiológico, espejismo asistencial, alerta pre-algedónica, cuellos de botella PRVU -> OEI/ODS), Gobernanza (`SHA-256` en alertas/HITL, sanitización salida LLM Ley 29733, `GET /evaluation/parra_luna/{ubigeo}`, `GET /governance/audit`), Arquitectura (`export_parra_luna_artifacts` DRY, caché en Salas 2/4, Sala 5 enriquecida, `03_setup_cloudflare_tunnel.ps1 -QuickTunnel`), suite `24/24 PASS` e informe APA 7 PDF regenerado. |
| 2026-11-23 | `Equipo 1` | Agrega Subsección `5.2.1` + `Tabla 1` + `Figura 1` (`docs/figures/fig6_estructura_flujo_n8n_msv.png`) con la topología completa de los flujos `n8n` (`17 + 2` nodos y rama `Decline`) en `docs/CAPITULOS_5_6_7_INFORME_FINAL_APA7.{md,pdf}`. |
| 2026-12-05 | `Equipo 2` | Implementa y verifica en vivo el **reentrenamiento MLOps automático (`n8n` flujo `03` `opYRBODxHhpn9R7J`, `6` nodos) y bajo demanda por usuario** (`retrain_model_service.py`, `POST /model/retrain`, `GET /model/status`, Sala 4 Streamlit, `cli retrain-model`): validación CV-5 longitudinal $X(t) \rightarrow y(t+1)$ sin fuga (`AUC-ROC = 0,9903`, `F1 = 0,9122`, `94,90 %` en `16,53 s`, promoción atómica `catboost_shap_v2_20261205_071626`), botón `🔄 Actualizar datos ahora` + TTL `5 min` en las 5 Salas, suite `25/25 PASS`, artículo APA 7 (`49` pp., `17` figuras con las 6 vistas en vivo del Dashboard explicadas) e informe final PDF sincronizados. |
| 2026-12-06 | `Equipo 2` | Fix CI GitHub Actions (`cad25d6`: `pandas` + `streamlit` en `requirements-dev.txt` → verde `25/25`) y creación de entregables de sustentación: guión Word de 15 min para 4 expositores (`Guion_Exposicion_15min_SentinelNutri_HVC.docx`, `10` pp.) y presentación PowerPoint (`SentinelNutri_HVC_Presentacion_MSV.pptx`, `17` diapositivas, gráficos editables, esquemas vectoriales, capturas en vivo y `139` animaciones nativas). |
| 2026-12-18 | `52ba276` / `cdada5e` | Mantenimiento de pruebas (`Equipo 2`): el resumen de `tests/run_all_tests.py` indica el equipo detectado por `node_detector` (p. ej. `EQUIPO 2 (DESKTOP-H3C8P9R)`) en vez de un `EQUIPO 1` fijo, y `httpx2>=2.18.1` en `requirements-dev.txt` elimina el `StarletteDeprecationWarning` de `starlette.testclient` (Starlette `1.10`). Suite local y CI GitHub Actions en verde `25/25`. |
| 2026-12-18 | `0c85164` | CI (`.github/workflows/ci_tests.yml`): `actions/checkout` `v4 -> v7` y `actions/setup-python` `v5 -> v7` (Node 24). Elimina el aviso `DEP0040` de `punycode` (lo cargaba `setup-python@v5`) y el aviso de Node.js 20 obsoleto; ejecución en verde `25/25` sin advertencias. |
| 2026-12-18 | `4eff2b3` | Git: nuevo `.gitattributes` (`* text=auto eol=lf` + binarios `png`/`jpg`/`pdf`/`docx`/`pptx`/`cbm`) que fija LF en el repo y en la copia de trabajo de ambos equipos, sin depender de `core.autocrlf`; elimina los avisos `LF will be replaced by CRLF`. Contenido versionado sin cambios (ya estaba en LF); CI en verde `25/25`. **Equipo 1:** tras el próximo `git pull`, con `git status` limpio, ejecutar una vez `git rm -r --cached -q . ; git reset --hard` para pasar su copia de trabajo a LF. |
| 2026-12-18 | `6e0a68e` | Dashboard: rediseño UX/UI responsive con Plotly (`ui.py`, página `00_Inicio.py`, `st.navigation`, logo SVG grande, tarjetas KPI simétricas en todas las Salas, tablas formateadas, filtros por provincia/S5) y **curva ROC real** (`curva_roc` en `catboost_shap_predictor.py`; antes era una curva ilustrativa). Contenedor `sentinelnutri_streamlit_msv` reconstruido y verificado en vivo (`:8501` + enlace público, 6 vistas sin errores en móvil y escritorio). CI en verde `25/25`. |
| 2026-12-18 | `a24e722` | Scrapers: corrige URLs caídas del catálogo de fuentes (`SIEN_HIS`: `web.ins.gob.pe` con certificado no confiable -> colección INS en gob.pe; `MIDIS_PROGRAMAS`: `sdv.midis.gob.pe` ya no resuelve -> Geoportal GeoMIDIS) y `PORTAL_URL` de `sien_ins_scraper.py`/`midis_playwright.py`. CI en verde `25/25`. |
| 2026-12-18 | `Equipo 2` | Validación E2E en vivo y correcciones: `scripts/casos_uso_e2e_msv.py` (3 casos de uso, `40/40` verificaciones), **Regla Fija 3 definitiva** (`HumanDecisionAlreadyRecordedError`, `UPDATE` condicional atómico, HTTP `409`), `notificaciones_s5` con entrega real de Telegram/Gmail + log de fallos, contenedores `api_engine` y `dashboard` reconstruidos, y **n8n**: `3` flujos publicados/activos (estaban inactivos), `errorWorkflow` conectado, `7` ejecuciones HITL huérfanas canceladas y Ciclo Supervisor en vivo sincronizado con el repositorio (`17` nodos). Suite `25/25`. |
| 2026-12-18 | `Equipo 2` | Informe APA 7 de casos de uso E2E (`entregables/casos_uso/SentinelNutri_HVC_Casos_de_Uso_E2E_APA7.{docx,pdf}`, `32` pp., índices de contenido, tablas y figuras, `16` figuras: Dashboard, `n8n` y Telegram en vivo; ejecución `31` con rechazo humano verificado en vivo, alerta `39` `RECHAZADO`) y correcciones detectadas en las capturas de Telegram: la Herramienta 5 completa `dci_actual_pct` con la última predicción (antes ponía `20,0 %`), escape de Markdown en el cliente Telegram de Python, mensajes `sendMessage` de `n8n` en HTML sin pie publicitario y nodos renombrados `Ollama Local · Modelo Principal` / `Gemini · Modelo de Respaldo`. Flujos reimportados y publicados conservando credenciales y `errorWorkflow`; suite `25/25`. |
| 2026-12-20 | `Equipo 2` | Crea el espacio del **Equipo 3** (i7-1255U): detección automática (`classify_hardware` en `node_detector.py`), registro en `nodes_registry.json`, `n8n` de desarrollo propio en el Docker del Equipo 2 (`:5679`) y guía en `workflows_n8n/equipo3/README.md`. Suite `25/25`. Pendiente entrar desde la máquina real. |

### Pendientes Reales del Equipo 2
- [x] Contenedores Docker levantados y aislados (`postgres`, `api_engine`, `n8n`, `dashboard`, `cloudflared`).
- [x] Ollama GPU GTX 1050 operativo con autostart en Windows 10.
- [x] Workflows n8n operativos y conmutación LLM verificada.
- [x] Credenciales configuradas en vivo (`GEMINI_API_KEY`, `TELEGRAM_BOT_TOKEN` y `CLOUDFLARE_TUNNEL_TOKEN`).
- [x] Túnel Nombrado Cloudflare `sentinelnutri-hvc-equipo2` (`7fc719f5-cd65-454f-a9d8-317269c7ebb5`, `remote_config: true`) creado en la cuenta `3lvisarboleda7@gmail.com` y conectado en estado `healthy` (4 conexiones QUIC en `sentinelnutri_cloudflare_tunnel`).
- [ ] Migrar el stack completo a **Oracle Cloud Always Free** (VM ARM Ampere A1, 4 OCPU / 24 GB) con subdominios gratuitos **DuckDNS** + HTTPS, para que dashboard y `n8n` tengan enlace fijo aunque el Equipo 2 esté apagado (el Equipo 2 pasaría a respaldo). En preparación: creación de cuenta Oracle y reserva de subdominios por el usuario.
- [ ] Captura del Dashboard rediseñado en el artículo APA 7 y la presentación (las capturas `equipo2_live_*` muestran la versión anterior).
- [ ] Agregar un dominio propio (zona DNS) en Cloudflare para asociar el Public Hostname permanente (CNAME hacia `7fc719f5-cd65-454f-a9d8-317269c7ebb5.cfargotunnel.com` -> `http://n8n:5678`); mientras tanto `sentinelnutri_quick_tunnel` mantiene activos los webhooks HTTPS HITL.

---

## 6. Comandos Clave de Verificación en Equipo 1
- Detectar automáticamente si estás en el Equipo 1 o en el Equipo 2:
  ```powershell
  $env:PYTHONPATH="src;."; python -m sentinelnutri.cli whoami
  ```
- Ejecutar bootstrap completo (Backfill 100 distritos 2014–2024 + Evaluación ML + Ciclo Supervisor):
  ```powershell
  $env:PYTHONPATH="src;."; python -m sentinelnutri.cli bootstrap --env dev
  ```
- Regenerar el CSV para Google Colab, reporte de métricas, matriz OEI/ODS y las 4 figuras de 300 DPI:
  ```powershell
  $env:PYTHONPATH="src;."; python -m sentinelnutri.cli export-artifacts
  ```
- Ejecutar las 25 pruebas unitarias, MLOps, adversariales (Red-Team QA Fases 1–8) y de integración E2E (el resumen final indica el equipo detectado; requiere `httpx2` de `requirements-dev.txt` para usar `TestClient` sin avisos):
  ```powershell
  $env:PYTHONPATH="src;."; python tests/run_all_tests.py
  ```
- Ejecutar los 3 casos de uso end-to-end en vivo contra el stack del Equipo 2 (CU-1 alerta algedónica S5 con Telegram real, CU-2 recomendación S3 con HITL definitivo y Ley 29733, CU-3 MLOps con compuerta que rechaza sin tocar producción; crea alertas marcadas `[PRUEBA E2E]`):
  ```powershell
  $env:PYTHONIOENCODING="utf-8"; python scripts/casos_uso_e2e_msv.py --json e2e_resultado.json
  ```
- Disparar un reentrenamiento MLOps manual con compuerta `AUC-ROC >= 0,90`:
  ```powershell
  $env:PYTHONPATH="src;."; python -m sentinelnutri.cli retrain-model --actor "Responsable S4" --min-auc 0.90
  ```


## Sala 6 SSDM y CATWOE

La revisión del supervisor SSDM-00 conserva los temas sin evidencia en `gaps`, reanuda ejecuciones antiguas y registra en FastAPI los intentos con JSON inválido. El arranque de MSV tolera errores de configuración de la Sala 6. Las pruebas de integración SSDM requieren Node para validar el JavaScript exportado.

Los formatos breves de Ollama se definen en `engine.py` y `graphs.py`. Mantener los contratos de productos completos, la evaluación y el control de procedencia al cambiar el formato de generación.

El ensayo híbrido de la Sala 6 llegó a O9 en dos rondas. Tras la segunda revisión del PR #1, cada objeción aceptada exige cambios en la actividad señalada o en sus conexiones. El límite de generación es de 800 tokens para entrevistas y CATWOE y de 600 para votos y evaluaciones. La prueba completa con estos ajustes queda a cargo del Equipo 2.

En el n8n del Equipo 3 se sincronizó SSDM-00 completo desde `10_ssdm_00.json`. Se verificaron por API los nodos **Leer producto**, **Leer evaluación**, **Confirmar**, sus conexiones, la credencial y las referencias reales a los subflujos.

Tras la prueba manual de SSDM-00 se publicaron por API SSDM-10, SSDM-09, SSDM-01 a SSDM-08 en orden ascendente y finalmente SSDM-00. Se verificaron las once versiones activas y se compararon los nodos, las conexiones, las credenciales y la configuración antes y después de publicar. La activación conservó esos valores. El PR #1 ya está integrado en `main` desde `5875d65`.

La API convierte la ruta SQLite en una URL para instalar la Sala 6. La conciliación compara las actividades, las dependencias y los puertos con los identificadores de la ronda en que se votó para evitar que una renumeración cuente como cambio.

[Guía de uso, pruebas y despliegue](docs/SALA_6_SSDM.md) · React en sala6/, FastAPI en src/sentinelnutri/ssdm/, migración V4 y once flujos de desarrollo en workflows_n8n/equipo3/.

- [x] Equipo 3 · Ensayo local con 63 productos, escenario pendiente con 62 y once flujos SSDM activos en desarrollo.
- [x] Equipo 2 · Simulación integral en n8n con `llama3.2` (2026-12-20): `validated`, 63/63 productos, consenso en la ronda 2. Se detuvo en `revision::1` porque el modelo copiaba el grafo; se corrigió en el PR #4 (`f1f570b`) y se reanudó sin perder avance.
- [ ] Revisar el contenido antes de presentarlo: la actividad central quedó como «revisar programas de capacitación continuos», que repite otra actividad.
- [ ] Equipo 2 · Activar la Sala 6 en el stack en vivo (reconstruir la API, configurar `SSDM_USERS` y `SSDM_WORKER_KEY`, importar los once flujos).
