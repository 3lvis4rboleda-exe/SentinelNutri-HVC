# SentinelNutri-HVC: Sistema Inteligente de Alerta Temprana para el Sistema 4 del MSV (Región Huancavelica)

**Curso:** Modelo de Sistema Viable (MSV) — Prof. Ricardo Rodríguez-Ulloa  
**Grupo:** Discípulos de Ulloa  
**Autores:** Elvis Arboleda, Steven Cadillo, Valentino Gastiaburú y Gary Fernandez  
**Institución:** Facultad de Ingeniería Industrial y de Sistemas (FIIS), Universidad Nacional de Ingeniería (UNI)  
**Marcos de Referencia:** Modelo de Sistema Viable (Beer, 1979, 1985; Pérez Ríos, 2025), Ley de la Variedad Requerida (Ashby, 1956), Modelo Axiológico e Índice Sistémico de Desarrollo Humano PRVU/ISDH (Parra Luna, 2017, 2018), Marco AIM-IS (Fontaine et al., 2026), Guía de IA en el Sector Público CEPAL (Clavijo, 2026), CatBoost-SHAP XAI (Navarro-Guillén et al., 2026; Castro-Bedriñana et al., 2021) y Arquitecturas Agénticas para Políticas Públicas (Wang et al., 2026).

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/arquitectura_sentinelnutri_hvc-dark.png">
  <img src="docs/figures/arquitectura_sentinelnutri_hvc.png" alt="Arquitectura de SentinelNutri-HVC: portales públicos, FastAPI, n8n, PostgreSQL, Streamlit y Cloudflare Tunnel en el Equipo 2; Ollama como LLM principal y Gemini como respaldo; Telegram para alertas S5 y aprobación S3">
</picture>

<p align="center"><em>Arquitectura del sistema: Equipo 1 (desarrollo y Colab) y Equipo 2 (servidor local).</em></p>

---

## 1. Propósito Cibernético y Arquitectura del Sistema

**SentinelNutri-HVC** se integra al **Sistema 4 (Inteligencia)** del Gobierno Regional de Huancavelica (**GORE-HVC**, Nivel 1 del MSV) para resolver la patología de *parálisis por análisis* y el desbalance de variedad frente a la **Desnutrición Crónica Infantil (DCI: 20,3 % en 2025 vs. 12,1 % nacional)**.

Combina cuatro estilos arquitectónicos modernos con **costo de licencias igual a cero**:
1. **Microservicios Contenedorizados (`Docker Compose`):** `n8n`, `FastAPI + Playwright`, `PostgreSQL`, `Streamlit`, `Cloudflare Tunnel` y `Ollama` (LLM principal local acelerado por la GPU GTX 1050).
2. **Arquitectura Orientada a Eventos (`EDA`) + Aprobación Humana (`HITL`):** Reacciona a eventos semanales (`Schedule Trigger`), cambios en portales públicos (`SHA-256`), excesos de umbral crítico (`DCI proyectada > 25 %`) y aprobaciones humanas desde el celular vía HTTPS seguro (**Cloudflare Tunnel**).
3. **Arquitectura Agéntica de Supervisor con 6 Herramientas y 4 Reglas Fijas Cibernético-Axiológicas:** Un **Agente Supervisor** en `n8n` (con **Ollama Llama 3.2 en la GTX 1050 como modelo principal** y **Gemini Free Tier como respaldo**) decide el orden de ejecución de **6 herramientas** (`extraer_fuentes`, `consultar_bd`, `predecir_riesgo`, `explicar_riesgo`, `redactar_informe`, `notificar`), mientras que **4 decisiones críticas quedan en reglas fijas deterministas**:
   - **Regla Fija 1 (Predicción):** El riesgo numérico lo calcula **CatBoost** (`/predict`), nunca el LLM.
   - **Regla Fija 2 (Canal Algedónico S1/S4 $\rightarrow$ S5):** Si `DCI proyectada > 25 %`, un nodo `IF` envía **siempre** una señal algedónica al **Consejo Regional (S5)** por Telegram y Gmail SMTP SSL con huella `SHA-256`.
   - **Regla Fija 3 (Aprobación Humana $\rightarrow$ S3):** Ninguna recomendación llega al **Canal de Control (S3 - Gerencia Regional de Desarrollo Social)** sin antes recibir aprobación nominal (`approver_name >= 3` chars) por Telegram (`sendAndWait`, incluyendo rama `Decline -> RECHAZADO`) con huella `SHA-256` persistida en PostgreSQL.
   - **Regla Fija 4 (Equilibrio Axiológico PRVU — Parra Luna, 2017, 2018):** Evalúa determinísticamente el $\text{ISDH}_{\text{HVC}} = Y / X$ sobre 6 dimensiones pertinentes (`S`, `RM`, `Se`, `CO`, `JD`, `CN`) y denominador $X = 1 + (100 - \text{Ejec. PAN})/100$, detectando *espejismos asistenciales*, *alertas tempranas pre-algedónicas* y mapeando el cuello de botella PRVU a su OEI/ODS.
4. **Clean / Hexagonal Architecture + MLOps Longitudinal + Cookiecutter Data Science:** Separación estricta entre `domain`, `application`, `infrastructure` e `interfaces` (`15` rutas OpenAPI en FastAPI `:8000` incluyendo `/model/status` y `/model/retrain`, `3` flujos / `25` nodos publicados y activos en `n8n`, Dashboard Streamlit `:8501` con página de Inicio + `5` Salas interactivas responsive (Plotly, curva ROC real, refresco TTL `5 min` y panel MLOps en Sala 4), validado con `25/25` pruebas automatizadas y `3` casos de uso E2E en vivo).

---

## 2. Infraestructura Dual de Costo Cero (Equipo 1 + Google Colab + Equipo 2)

| Rol | Equipo | Especificaciones | Qué aloja / ejecuta |
| :--- | :--- | :--- | :--- |
| **Estación de Desarrollo** | **Equipo 1** | Intel Core i7-1355U; 16 GB RAM; SSD 477 GB; Windows 11 Pro | Desarrollo en VS Code, pruebas automatizadas (`pytest`), ejecución de notebooks en **Google Colab** (entrenamiento pesado `CatBoost + SHAP`) y acceso por red local (LAN) a `n8n` y al `Dashboard Streamlit`. |
| **Servidor Local** | **Equipo 2** | Intel Core i7-7700HQ; 16 GB RAM; **GPU NVIDIA GTX 1050 (4 GB)**; **SSD 447 GB** + **HDD 1 TB**; Windows 10 | **En SSD (`C:\SentinelNutri`):** Docker, `n8n`, `PostgreSQL`, `FastAPI + Playwright`, `Streamlit`, `Cloudflare Tunnel` y `Ollama` (acelerado por GPU GTX 1050).<br/>**En HDD (`D:\SentinelNutri`):** Archivos crudos descargados (`/raw`), respaldos de BD (`/backups`), modelos entrenados (`/models`) y pesos de Ollama. |

---

## 3. Estructura del Proyecto

```text
SentinelNutri-HVC/
├── config/                  # Plantillas .env para Equipo 1 y Equipo 2 + configuración de logs
├── deploy/                  # Docker Compose (Equipo 2 y Dev) + Scripts PowerShell (SSD/HDD, Ollama GTX 1050, Cloudflare Tunnel)
├── database/                # Migraciones SQL (Esquema MSV, Catálogo de las 7 provincias de Huancavelica y Vistas S2/S3/S3*/S5)
├── src/sentinelnutri/       # Código fuente bajo Clean / Hexagonal Architecture
│   ├── domain/              # Entidades MSV, Reglas Fijas (umbral 25%, Ley 29733 privacidad, ética robots.txt) y Puertos
│   ├── application/         # Las 6 Herramientas del Agente Supervisor (Casos de Uso)
│   ├── infrastructure/      # Adaptadores: PostgreSQL/SQLite, Scrapers (SIEN, ENDES, INEI, MEF, MIDIS, SENAMHI), CatBoost, SHAP
│   └── interfaces/          # Microservicio REST FastAPI (:8000) y Dashboard Cibernético Streamlit (:8501)
├── workflows_n8n/           # 3 flujos JSON de n8n (Ciclo Supervisor, Vigilancia de fallos, Reentrenamiento MLOps) + prompts
├── notebooks_colab/         # Notebooks para Google Colab (Backfill 2014-2024, Entrenamiento CatBoost+SHAP y Evaluación XAI)
├── scripts/                 # Casos de uso E2E en vivo, ensayo del flujo, perfil Parra Luna y exportación del informe PDF
├── data/exports/            # Panel 2014-2024 (1 100 filas), métricas, matriz OEI/ODS y perfil axiológico PRVU
├── docs/                    # Capítulos 5-7, casos de uso E2E, guía paso a paso, arquitectura y figuras (300 DPI + capturas en vivo)
├── entregables/             # Artículo APA 7, informe de casos de uso E2E, enlaces de acceso, guion y presentación
└── tests/                   # Suite de 25 pruebas unitarias, MLOps, Red-Team y de integración
```

---

## 4. Guía Rápida de Uso

### A. En el Equipo 1 (Estación de Desarrollo - Windows 11)
```powershell
# 1. Instalar dependencias de desarrollo y pruebas
pip install -r requirements-dev.txt

# 2. Inicializar base de datos local de desarrollo, ejecutar backfill y entrenar modelo base local
python -m sentinelnutri.cli bootstrap --env dev

# 3. Ejecutar la suite completa de 25 pruebas (Reglas Fijas 1-4, MLOps Reentrenamiento, Parra Luna, Ley 29733, Red-Team QA e Integración E2E)
$env:PYTHONPATH="src;."; python tests/run_all_tests.py

# 4. Auditar gobernanza, reentrenar CatBoost CV-5 bajo demanda o regenerar gráficos 300 DPI y CSVs
$env:PYTHONPATH="src;."; python -m sentinelnutri.cli audit-governance
$env:PYTHONPATH="src;."; python -m sentinelnutri.cli retrain-model --actor "Responsable S4" --min-auc 0.90
$env:PYTHONPATH="src;."; python -m sentinelnutri.cli export-artifacts

# 5. Levantar API FastAPI (:8000) o Dashboard Streamlit de 5 Salas (:8501) en modo desarrollo
uvicorn sentinelnutri.interfaces.api.main:app --reload --port 8000 --app-dir src
streamlit run src/sentinelnutri/interfaces/dashboard/app.py
```

### B. En el Equipo 2 (Servidor Local - Windows 10 con SSD + HDD 1 TB + GTX 1050)
```powershell
# 1. Crear directorios en SSD (C:\SentinelNutri) y HDD de 1 TB (D:\SentinelNutri)
.\deploy\scripts_equipo2\01_setup_ssd_hdd_dirs.ps1

# 2. Instalar Ollama con soporte GPU NVIDIA GTX 1050 (4 GB) y almacenar modelos en HDD D:\
.\deploy\scripts_equipo2\02_install_ollama_gpu.ps1

# 3. Levantar los contenedores aislados del proyecto (-p sentinelnutri) en el Equipo 2
docker compose -p sentinelnutri -f deploy/docker-compose.equipo2.yml --env-file config/.env.equipo2 up -d --build

# 4. Verificar Cloudflare Tunnel (Túnel Nombrado sentinelnutri-hvc-equipo2 o Quick Tunnel) y respaldo PostgreSQL -> HDD
.\deploy\scripts_equipo2\03_setup_cloudflare_tunnel.ps1
.\deploy\scripts_equipo2\04_backup_postgres_to_hdd.ps1

# 5. Ejecutar los 3 casos de uso end-to-end contra el stack en vivo (crea alertas marcadas [PRUEBA E2E])
$env:PYTHONIOENCODING="utf-8"; python scripts/casos_uso_e2e_msv.py --json e2e_resultado.json
```

---

## 5. Acceso en Vivo, Documentación y Entregables

- **Enlaces de acceso para el profesor:** [`entregables/SentinelNutri_HVC_Enlaces_de_Acceso.docx`](entregables/SentinelNutri_HVC_Enlaces_de_Acceso.docx) reúne el Dashboard (Inicio + 5 Salas), `n8n`, el bot de Telegram [`@SentinelNutri_bot`](https://t.me/SentinelNutri_bot), el repositorio, los entregables, los notebooks de Colab y los datos exportados. Los enlaces públicos del Dashboard y de `n8n` usan *Quick Tunnels* de Cloudflare (`trycloudflare.com`): son temporales y requieren que el Equipo 2 esté encendido.
- **Casos de uso E2E:** [`docs/CASOS_DE_USO_E2E.md`](docs/CASOS_DE_USO_E2E.md) y el informe APA 7 [`entregables/casos_uso/`](entregables/casos_uso/) documentan los 6 casos (alerta algedónica S5, recomendación S3 con HITL y Ley 29733, MLOps, ciclo semanal en `n8n`, vigilancia de fallos y Dashboard), con capturas en vivo del Dashboard, `n8n` y Telegram, incluidas una aprobación y un rechazo humano reales.
- **Artículo y sustentación:** [`entregables/articulo/`](entregables/articulo/) (artículo APA 7, `49` pp.) y [`entregables/presentacion/`](entregables/presentacion/) (guion de 15 min y presentación de `17` diapositivas).
- **Arquitectura:** [`docs/arquitectura_sentinelnutri_hvc.html`](docs/arquitectura_sentinelnutri_hvc.html) y [`docs/figures/`](docs/figures/).

---

## 6. Estado Actual y Limitaciones (MVP)

- **Fuentes de datos calibradas en código:** la vigilancia semanal calcula huellas `SHA-256` y registra cargas, pero los indicadores de los 100 distritos (2014–2024) se generan calibrados en código; todavía no se descargan en vivo desde los portales del Estado (SIEN-HIS, ENDES, INEI, MEF, MIDIS, SENAMHI).
- **Bot de Telegram solo de envío:** notifica alertas S5 y solicita la aprobación HITL S3 (botones *Approve/Decline*), pero no recibe comandos. Hoy envía a un chat privado; abrir las alertas S5 en un canal público queda para después de la sustentación.
- **Disponibilidad:** todo el stack corre en el Equipo 2; si se apaga, los enlaces públicos dejan de responder. Plan: migrar a una VM **Oracle Cloud Always Free** (reserva automática de capacidad en curso, São Paulo) y asociar un **dominio propio en Cloudflare** al túnel nombrado `sentinelnutri-hvc-equipo2` para tener enlaces fijos.
- **Gmail SMTP:** implementado en el código, pendiente de configurar credenciales en el Equipo 2.


## Sala 6 SSDM y CATWOE

[Guía de uso, pruebas y despliegue](docs/SALA_6_SSDM.md) · React en sala6/, FastAPI en src/sentinelnutri/ssdm/, migración V4 y once flujos de desarrollo en workflows_n8n/equipo3/.
