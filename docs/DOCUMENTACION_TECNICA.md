# SentinelNutri-HVC — Documentación técnica

**Grupo:** Discípulos de Ulloa — Elvis Arboleda, Steven Cadillo, Valentino Gastiaburú y Gary Fernandez
**Institución:** FIIS, Universidad Nacional de Ingeniería
**Repositorio:** <https://github.com/3lvisarboleda7-ctrl/SentinelNutri-HVC>
**Corte de la información:** 19 de diciembre de 2026, tomada del código (`122944a`) y del stack en ejecución en el Equipo 2.

## Contenido

1. [Qué es y qué hace](#1-qué-es-y-qué-hace)
2. [Arquitectura general](#2-arquitectura-general)
3. [Infraestructura física](#3-infraestructura-física)
4. [Docker](#4-docker)
5. [Mapa de conexiones](#5-mapa-de-conexiones)
6. [n8n: flujos, nodos y conexiones](#6-n8n-flujos-nodos-y-conexiones)
7. [API FastAPI](#7-api-fastapi)
8. [Código fuente: capas y herramientas](#8-código-fuente-capas-y-herramientas)
9. [Reglas fijas](#9-reglas-fijas)
10. [Base de datos](#10-base-de-datos)
11. [Datos y extracción](#11-datos-y-extracción)
12. [Motor predictivo y MLOps](#12-motor-predictivo-y-mlops)
13. [Modelos de lenguaje](#13-modelos-de-lenguaje)
14. [Telegram y Gmail](#14-telegram-y-gmail)
15. [Dashboard Streamlit](#15-dashboard-streamlit)
16. [Cloudflare Tunnel](#16-cloudflare-tunnel)
17. [Repositorio GitHub y CI](#17-repositorio-github-y-ci)
18. [Configuración y variables de entorno](#18-configuración-y-variables-de-entorno)
19. [Operación: comandos](#19-operación-comandos)
20. [Pruebas](#20-pruebas)
21. [Seguridad y privacidad](#21-seguridad-y-privacidad)
22. [Limitaciones y diferencias entre diseño y código](#22-limitaciones-y-diferencias-entre-diseño-y-código)
23. [Tecnologías y versiones](#23-tecnologías-y-versiones)
24. [Plan de migración a Oracle Cloud](#24-plan-de-migración-a-oracle-cloud)

---

## 1. Qué es y qué hace

SentinelNutri-HVC es un MVP de alerta temprana de desnutrición crónica infantil (DCI) para los 100 distritos de Huancavelica. Corresponde al Sistema 4 (Inteligencia) del Modelo de Sistema Viable (MSV) aplicado al Gobierno Regional.

En cada ciclo semanal:

1. Registra la revisión de seis fuentes públicas.
2. Calcula la DCI proyectada de cada distrito.
3. Explica qué variables empujan el riesgo.
4. Redacta una síntesis y recomendaciones por sector.
5. Si la DCI proyectada supera el 25 %, avisa de inmediato al Consejo Regional (S5) por Telegram.
6. Pide a una persona que apruebe o rechace la recomendación antes de publicarla a la Gerencia Regional de Desarrollo Social (S3).

> **Antes de citar resultados:** los indicadores distritales se generan con fórmulas calibradas en el código, no se descargan de los portales, y la inferencia en línea todavía no usa el modelo CatBoost entrenado. La [sección 22](#22-limitaciones-y-diferencias-entre-diseño-y-código) lo detalla.

### Correspondencia con el MSV

| Sistema | Función en el proyecto | Dónde se implementa |
| :--- | :--- | :--- |
| S1 | 100 distritos | Tabla `cat_ubigeo_hvc` |
| S2 | Coordinación por red de salud y provincia | Sala 3, vista `vw_coordinacion_s2_redes` |
| S3 | Control: recibe solo recomendaciones aprobadas | Regla Fija 3, `POST /hitl/aprobar/{id}` |
| S3* | Auditoría: explicación por variable y huellas SHA-256 | Sala 2, `GET /tools/explicar_riesgo/{ubigeo}` |
| S4 | Inteligencia: agente supervisor y proyección | Flujo 01 de n8n, `POST /predict` |
| S5 | Política: recibe la señal algedónica | Regla Fija 2, Telegram |

---

## 2. Arquitectura general

```mermaid
flowchart LR
    subgraph E2["Equipo 2 · Docker (red msv_net)"]
        N8N["n8n :5678<br/>3 flujos, 25 nodos"]
        API["FastAPI :8000<br/>6 herramientas"]
        PG[("PostgreSQL 16 :5432")]
        DASH["Streamlit :8501<br/>Inicio + 5 Salas"]
        CF["cloudflared<br/>3 contenedores"]
    end
    subgraph HOST["Equipo 2 · Windows 10"]
        OLL["Ollama :11434<br/>llama3.2 en GTX 1050"]
        HDD[("HDD D:<br/>crudos, modelos, respaldos")]
    end
    GEM["Gemini API"]
    TG["Telegram Bot API"]
    USR["Autoridad S3 / S5"]

    N8N -->|"HTTP api_engine:8000"| API
    N8N -->|SQL| PG
    API -->|psycopg2| PG
    DASH -->|psycopg2| PG
    DASH -->|"/model/status, /model/retrain"| API
    N8N -->|host.docker.internal| OLL
    N8N --> GEM
    API --> GEM
    API -->|host.docker.internal| OLL
    API --- HDD
    N8N --> TG
    API --> TG
    TG --> USR
    USR -->|"aprobar / rechazar (HTTPS)"| CF
    CF --> N8N
    CF --> DASH
```

El diseño combina cuatro decisiones:

- **Microservicios en contenedores.** Cada servicio tiene su imagen, su healthcheck y su reinicio automático (`unless-stopped`).
- **Arquitectura hexagonal en Python.** El dominio no depende de la base de datos, la web ni el LLM; se conecta a ellos por puertos (`domain/ports/`).
- **Agente con herramientas.** Un LLM decide qué herramienta llamar; los cálculos y las decisiones críticas quedan en código determinista.
- **Humano en el circuito (HITL).** El flujo se detiene hasta que una persona responde.

---

## 3. Infraestructura física

| | Equipo 1 (desarrollo) | Equipo 2 (servidor) |
| :--- | :--- | :--- |
| Hostname | `ELVIS` | `DESKTOP-H3C8P9R` |
| Sistema | Windows 11 Pro | Windows 10 Home |
| CPU / RAM | Intel i7-1355U / 16 GB | Intel i7-7700HQ / 16 GB |
| GPU | Integrada | NVIDIA GTX 1050, 4 GB (driver 582.78) |
| Discos | SSD 477 GB | SSD 447 GB (`C:`) + HDD 1 TB (`D:`) |
| Base de datos | SQLite | PostgreSQL 16 |
| Función | Código, pruebas, notebooks en Colab | Todo el stack en vivo |

El **Equipo 3** (Acer Aspire A315-59, i7-1255U, 16 GB, Windows 11) desarrolla flujos n8n de un módulo complementario desde el navegador, en un n8n separado (`:5679`) que corre en el Docker del Equipo 2. Ver `workflows_n8n/equipo3/README.md`.

`src/sentinelnutri/config/node_detector.py` reconoce en qué equipo corre. Usa, en este orden: variables de entorno, archivo `.node_override` y huella de hardware.

### Reparto de discos en el Equipo 2

| Ruta en Windows | Contenido | Montada en |
| :--- | :--- | :--- |
| `C:/SentinelNutri/ssd/postgres_data` | Datos de PostgreSQL | `postgres:/var/lib/postgresql/data` |
| `C:/SentinelNutri/ssd/n8n_data` | Configuración y clave de cifrado de n8n | `n8n:/home/node/.n8n` |
| `D:/SentinelNutri/hdd/raw` | Artefactos crudos por fuente | `api_engine:/data/raw` |
| `D:/SentinelNutri/hdd/models` | `.cbm`, `model_registry.json`, `archive/` | `api_engine:/data/models` |
| `D:/SentinelNutri/hdd/backups` | Volcados SQL | `postgres:/backups` |
| `D:/SentinelNutri/hdd/diresa_convenio_ley29733` | Carpeta prevista para el convenio DIRESA (vacía) | `api_engine` y `n8n` (solo lectura) |
| `D:/SentinelNutri/hdd/ollama_models` | Pesos de Ollama | Uso directo de Windows |

---

## 4. Docker

Archivo: `deploy/docker-compose.equipo2.yml`. Proyecto aislado: `-p sentinelnutri`. Docker Engine 29.9.2 y Compose 5.6.1.

### 4.1 Contenedores

| Contenedor | Imagen | Puerto | Depende de | Healthcheck |
| :--- | :--- | :--- | :--- | :--- |
| `sentinelnutri_postgres` | `postgres:16-alpine` | 5432 | — | `pg_isready` |
| `sentinelnutri_api_engine` | Propia, `python:3.11-slim` | 8000 | `postgres` sano | `curl /health` |
| `sentinelnutri_n8n_supervisor` | `n8nio/n8n:latest` (v2.47.3) | 5678 | `postgres` sano, `api_engine` iniciado | `wget /healthz` |
| `sentinelnutri_streamlit_msv` | Propia, `python:3.11-slim` | 8501 | `api_engine` iniciado | `/_stcore/health` |
| `sentinelnutri_cloudflare_tunnel` | `cloudflare/cloudflared:latest` | — | `n8n` | — |
| `sentinelnutri_quick_tunnel` | `cloudflare/cloudflared:latest` | — | Creado fuera de Compose | — |
| `sentinelnutri_dashboard_tunnel` | `cloudflare/cloudflared:latest` | — | Creado fuera de Compose | — |

### 4.2 Red

Todos comparten la red bridge `sentinelnutri_msv_net` (`msv_net` en el Compose). Dentro de ella se llaman por **nombre de servicio**: `postgres:5432`, `api_engine:8000`, `n8n:5678`, `dashboard:8501`.

Ollama corre en Windows, fuera de Docker. Los contenedores lo alcanzan con `host.docker.internal:11434`, habilitado por `extra_hosts: host-gateway`.

### 4.3 Imágenes propias

**API** (`src/sentinelnutri/interfaces/api/Dockerfile`): instala `curl`, `libpq-dev` y `libatomic1`, luego `requirements.txt`, luego Chromium para Playwright y al final copia `src/`. Ese orden aprovecha la caché: cambiar código no reinstala dependencias. Arranca con `uvicorn sentinelnutri.interfaces.api.main:app`.

**Dashboard** (`src/sentinelnutri/interfaces/dashboard/Dockerfile`): instala `requirements.txt`, copia `src/` y `.streamlit/`, y corre con el usuario sin privilegios `sentinel` (UID 1000).

`.dockerignore` deja fuera `.git`, `.venv`, `data/`, `docs/`, `tests/` y los `.env` reales.

### 4.4 Inicialización de la base

`database/migrations` se monta en `/docker-entrypoint-initdb.d`. PostgreSQL ejecuta V1, V2 y V3 **solo cuando el volumen de datos está vacío**. Además, la API asegura al arrancar las columnas de V3 y el catálogo de distritos.

---

## 5. Mapa de conexiones

| Origen | Destino | Dirección | Autenticación | Para qué |
| :--- | :--- | :--- | :--- | :--- |
| n8n | API | `http://api_engine:8000` | Ninguna¹ | Herramientas, predicción, HITL, MLOps |
| n8n | PostgreSQL | `postgres:5432` | Usuario y clave | Guardar flujos, credenciales cifradas y ejecuciones |
| n8n | Ollama | `host.docker.internal:11434` | Credencial `ollamaApi` (solo URL) | LLM principal del agente |
| n8n | Gemini | `generativelanguage.googleapis.com` | Credencial `googlePalmApi` | LLM de respaldo del agente |
| n8n | Telegram | `api.telegram.org` | Credencial `telegramApi` | Alertas, aprobación y avisos |
| API | PostgreSQL | `postgres:5432` vía `psycopg2` | Usuario y clave | Series, predicciones, alertas, cargas |
| API | Gemini | HTTPS `v1beta/models/{modelo}:generateContent` | `GEMINI_API_KEY` | Redactar el informe |
| API | Ollama | `host.docker.internal:11434/api/generate` | Ninguna | Respaldo de redacción |
| API | Telegram | HTTPS `sendMessage` | `TELEGRAM_BOT_TOKEN` | Señal S5 |
| Dashboard | PostgreSQL | `postgres:5432` | Usuario y clave | Leer todas las Salas |
| Dashboard | API | `http://api_engine:8000` | Ninguna¹ | `/model/status` y `/model/retrain` |
| Celular | n8n | HTTPS `*.trycloudflare.com` | URL única de espera | Aprobar o rechazar |
| Equipo 1 | Equipo 2 | `192.168.1.6` (DHCP) | — | Acceso por red local |

¹ La API admite una clave `X-API-Key` (variable `SENTINEL_API_KEY`), pero hoy no está activada.

n8n y la aplicación **comparten la misma base de datos** (`sentinelnutri_hvc`). Por eso, junto a las cinco tablas del proyecto aparecen las tablas internas de n8n, como `workflow_entity` y `execution_entity`.

---

## 6. n8n: flujos, nodos y conexiones

Los tres flujos están en `workflows_n8n/`, publicados y activos.

| Flujo | ID en vivo | Nodos | Disparador |
| :--- | :--- | ---: | :--- |
| 01 Ciclo del Agente Supervisor | `ofxz76BJS918zdeq` | 17 | Semanal |
| 02 Vigilancia de fallos | `27ZPF1SbAx1tCSxv` | 2 | Error de otro flujo |
| 03 Reentrenamiento CatBoost | `opYRBODxHhpn9R7J` | 6 | Mensual |

Los flujos 01 y 03 tienen `settings.errorWorkflow = 27ZPF1SbAx1tCSxv`: si fallan, se ejecuta el 02. La zona horaria es `America/Lima`.

### 6.1 Flujo 01: ciclo supervisor

```mermaid
flowchart TD
    T["Schedule Trigger<br/>semanal"] --> A["Agente Supervisor<br/>AI Agent v3.1"]
    O["Ollama llama3.2<br/>principal"] -.->|modelo 0| A
    G["Gemini flash-lite<br/>respaldo"] -.->|modelo 1| A
    H["6 herramientas<br/>toolCode"] -.->|ai_tool| A
    A --> N["Normalizar salida S4"]
    N --> R2{"Regla Fija 2<br/>DCI proyectada > 25 %"}
    R2 -->|sí| S5["Telegram: señal S5"]
    R2 -->|sí| R3["Regla Fija 3<br/>Telegram sendAndWait"]
    R2 -->|no| R3
    R3 --> Q{"¿Aprobado?"}
    Q -->|sí| OK["POST /hitl/aprobar/{id}<br/>approved = true"]
    Q -->|no| NO["POST /hitl/aprobar/{id}<br/>approved = false"]
```

**Configuración del agente**

| Parámetro | Valor |
| :--- | :--- |
| `needsFallback` | `true`: usa el modelo 1 si falla el 0 |
| `forceToolCallOnFirstIteration` | `true`: obliga a empezar con una herramienta |
| `maxIterations` | 12 |
| Salida pedida | JSON con `ubigeo`, `distrito`, `provincia`, `dci_proyectada_pct`, `id_alerta`, `canal_destino`, `sintesis_narrativa_s4` |

El mensaje de sistema exige una sola herramienta por turno y el orden `extraer_fuentes` → `predecir_riesgo` → `explicar_riesgo` → `redactar_informe` → `notificar`.

**Herramientas del agente** (nodos `toolCode`, JavaScript con `this.helpers.httpRequest`)

| Herramienta | Llamada a la API | Detalle |
| :--- | :--- | :--- |
| 1 `extraer_fuentes` | `POST /tools/extraer_fuentes` | Modo `weekly_watch`, 2014–2024 |
| 2 `consultar_bd` | `GET /tools/consultar_bd` | Recorta cada lista a 5 elementos para no llenar el contexto |
| 3 `predecir_riesgo` | `POST /predict` | Devuelve los críticos y los 5 distritos de mayor riesgo |
| 4 `explicar_riesgo` | `GET /tools/explicar_riesgo/{ubigeo}` | Exige ubigeo `09xxxx` |
| 5 `redactar_informe` | `POST /tools/redactar_informe` | Pide `prefer_provider: gemini` |
| 6 `notificar` | `POST /tools/notificar` | Registra la alerta y devuelve `id_alerta` |

Las herramientas 4, 5 y 6 validan el ubigeo con `/^09\d{4}$/`. Si el LLM inventa un código, reciben un mensaje de error que le indica qué hacer primero.

**Normalizar Salida S4.** Protege el flujo de las respuestas incompletas del LLM:

1. Extrae el JSON de la respuesta.
2. Si falta el ubigeo, el distrito, la DCI numérica o el `id_alerta`, repite el ciclo sin LLM supervisor: `/predict`, `/tools/explicar_riesgo`, `/tools/redactar_informe` y `/tools/notificar`.
3. Agrega el resultado de la Regla Fija 4 desde `/evaluation/parra_luna/{ubigeo}`.

**Aprobación humana.** El nodo de Telegram usa `sendAndWait` con doble botón (`approvalType: double`). La ejecución queda en espera y guardada en la base. Al pulsar el botón, el celular abre una URL pública del túnel, n8n reanuda la ejecución y lee `$json.data.approved`. El nodo no usa `onError: continue`, de modo que un fallo nunca equivale a una aprobación.

### 6.2 Flujo 02: vigilancia de fallos

`Error Trigger` → `Telegram`. Envía al chat técnico el nombre del flujo, el último nodo ejecutado y el mensaje de error.

### 6.3 Flujo 03: reentrenamiento

```mermaid
flowchart LR
    A["Schedule Trigger<br/>mensual"] --> B["POST /tools/extraer_fuentes"]
    B --> C["POST /model/retrain<br/>AUC mínimo 0.90"]
    C --> D{"promoted = true"}
    D -->|sí| E["Telegram: modelo promovido"]
    D -->|no| F["Telegram: promoción rechazada"]
```

### 6.4 Variables de n8n relevantes

| Variable | Valor | Motivo |
| :--- | :--- | :--- |
| `DB_TYPE` | `postgresdb` | Persistir en PostgreSQL y no en SQLite |
| `WEBHOOK_URL` | `N8N_PUBLIC_WEBHOOK_URL` | URL pública que reciben los botones de Telegram |
| `N8N_SECURE_COOKIE` | `false` | Permitir iniciar sesión por HTTP en la red local |
| `N8N_BLOCK_ENV_ACCESS_IN_NODE` | `false` | Permitir `$env.TELEGRAM_CHAT_ID_*` en los nodos |

### 6.5 Importar un flujo desde el repositorio

Desde Git Bash:

```bash
export MSYS_NO_PATHCONV=1
docker exec -e N8N_RUNNERS_BROKER_PORT=5699 sentinelnutri_n8n_supervisor \
  n8n import:workflow --input=/workflows_import/01_ciclo_supervisor_sentinelnutri.json
docker exec -e N8N_RUNNERS_BROKER_PORT=5699 sentinelnutri_n8n_supervisor \
  n8n publish:workflow --id=ofxz76BJS918zdeq
```

Importar **desactiva** el flujo, por lo que hay que publicarlo otra vez. El JSON del repositorio no incluye los `settings`: después se debe volver a fijar `errorWorkflow` y revisar que las credenciales de Ollama, Gemini y Telegram sigan vinculadas. Conviene exportar antes el flujo en vivo.

---

## 7. API FastAPI

Código: `src/sentinelnutri/interfaces/api/main.py`. Documentación interactiva: `http://localhost:8000/docs`.

| Método y ruta | Función | Admite `X-API-Key` |
| :--- | :--- | :---: |
| `GET /health` | Estado y número de distritos | |
| `POST /tools/extraer_fuentes` | Herramienta 1 | Sí |
| `GET /tools/consultar_bd` | Herramienta 2; filtros `ubigeo`, `anio_inicio`, `anio_fin` | |
| `POST /predict` | Herramienta 3; `ubigeo` opcional, `anio_corte` | |
| `POST /tools/predecir_riesgo` | Alias de `/predict` | |
| `GET /tools/explicar_riesgo/{ubigeo}` | Herramienta 4 | |
| `POST /tools/redactar_informe` | Herramienta 5 | |
| `POST /tools/notificar` | Herramienta 6 | Sí |
| `POST /hitl/aprobar/{alert_id}` | Registra la decisión humana | Sí |
| `GET /evaluation/metrics` | Métricas, curva ROC e importancia de variables | |
| `GET /evaluation/parra_luna` | Resumen axiológico regional | |
| `GET /evaluation/parra_luna/{ubigeo}` | Perfil y Regla Fija 4 de un distrito | |
| `GET /governance/audit` | Auditoría consolidada | |
| `GET /model/status` | Versión activa, SHA-256 e historial | |
| `POST /model/retrain` | Reentrenamiento con compuerta de calidad | Sí |

### Códigos de error

| Código | Cuándo |
| :--- | :--- |
| 400 | Ubigeo con formato inválido |
| 401 | Clave ausente o incorrecta, si la protección está activa |
| 404 | Distrito o alerta inexistente |
| 409 | La alerta ya tiene una decisión humana |
| 422 | Dato personal detectado, valor fuera de rango o aprobador sin identificar |

### Ejemplo real

```bash
curl -X POST http://localhost:8000/predict \
  -H "Content-Type: application/json" -d '{"ubigeo":"090411"}'
```

Respuesta resumida: Santa Ana (Castrovirreyna), DCI actual 28,14 %, proyectada 29,29 %, probabilidad de riesgo crítico 0,9747, nivel `CRITICO`, canal `S5_ALGEDONICO`. Cada llamada a `/predict` guarda una fila por distrito evaluado en `predicciones_dci`.

---

## 8. Código fuente: capas y herramientas

```text
src/sentinelnutri/
├── domain/           Entidades, puertos y reglas. Sin dependencias externas.
│   ├── entities/     district.py, prediction.py, alert_msv.py
│   ├── ports/        repository_port.py, scraper_port.py, predictor_port.py
│   └── rules/        fixed_thresholds.py, privacy_guard.py,
│                     scraping_ethics.py, parra_luna_axiological.py
├── application/      Casos de uso: 6 herramientas, reentrenamiento, exportación
├── infrastructure/   Adaptadores
│   ├── persistence/  database.py, postgres_repo.py, models_orm.py
│   ├── scrapers/     Orquestador y módulos por portal
│   ├── etl/          Armonización por ubigeo y variables
│   ├── ml_xai/       Predictor, cargador .cbm, formato de explicación
│   └── notifications/ llm_gateway.py, telegram_gmail_clients.py
├── interfaces/       api/ (FastAPI) y dashboard/ (Streamlit)
├── config/           node_detector.py
└── cli.py            whoami, verify-env, bootstrap, export-artifacts,
                      audit-governance, retrain-model
```

`create_app()` construye el repositorio, el predictor, el gateway LLM y los clientes de notificación, y los inyecta en cada caso de uso. Las pruebas usan la misma función con otra base de datos.

**Herramienta 5, `redactar_informe`:** completa los datos que falten con la última predicción, aplica el filtro de privacidad, pide el texto al LLM, limpia la respuesta y la combina con una plantilla por sector (Salud, Agua y Saneamiento, Agricultura/MIDIS). Vincula el resultado con los OEI.01, 04, 08 y 10 del PEI y los ODS 2, 3 y 6.

**Herramienta 6, `notificar`:** vuelve a evaluar la Regla Fija 2, envía la señal S5, calcula la huella SHA-256, guarda la alerta y responde si el mensaje se entregó de verdad (`notificaciones_s5`).

---

## 9. Reglas fijas

Son decisiones en código que el LLM no puede modificar.

| Regla | Condición | Efecto |
| :--- | :--- | :--- |
| 1. Predicción | Siempre | El número sale de `/predict`, nunca del LLM |
| 2. Canal algedónico | DCI proyectada **>** 25,0 % | Señal directa a S5. Con 25,0 % exacto no se activa |
| 3. Aprobación humana | Siempre, antes de S3 | Se publica solo con estado `APROBADO_S3` |
| 4. Equilibrio axiológico | Perfil de Parra Luna | Clasifica el distrito y señala su punto débil |

**Niveles de riesgo:** `CRITICO` > 25 %; `ALTO` de 20 % a 25 %; `MODERADO` de 12,1 % a menos de 20 %; `BAJO` < 12,1 %.

### Estados de una alerta

```mermaid
stateDiagram-v2
    [*] --> ALGEDONICO_DIRECTO_S5: DCI > 25 %
    [*] --> PENDIENTE_APROBACION: DCI ≤ 25 %
    ALGEDONICO_DIRECTO_S5 --> APROBADO_S3: aprueba
    ALGEDONICO_DIRECTO_S5 --> RECHAZADO: rechaza
    PENDIENTE_APROBACION --> APROBADO_S3: aprueba
    PENDIENTE_APROBACION --> RECHAZADO: rechaza
    APROBADO_S3 --> [*]
    RECHAZADO --> [*]
```

La decisión es definitiva. El `UPDATE` incluye el estado esperado en su `WHERE`; si otra persona ya decidió, no cambia ninguna fila y la API responde 409.

### Regla Fija 4

Normaliza los indicadores con Min-Max sobre 2014–2024 y los promedia en seis dimensiones: Salud (S), Riqueza Material (RM), Seguridad Social (Se), Conocimiento (CO), Justicia Distributiva (JD) y Adaptación Natural (CN).

$$Y_{geom} = \exp\left(\frac{1}{6}\sum_{i=1}^{6}\ln y_i\right) \qquad X = 1 + \frac{100 - \text{Ejecución PAN}}{100} \qquad ISDH = \frac{Y_{geom}}{X}$$

| Estado | Condición |
| :--- | :--- |
| Desequilibrio crítico | ISDH < 0,45, o σ ≥ 0,22, o espejismo con ISDH < 0,50 |
| Desequilibrio moderado | ISDH < 0,52, o σ ≥ 0,18, o espejismo, o ejecución PAN < 75 % |
| Equilibrado | Ninguna de las anteriores |

*Espejismo asistencial:* Se ≥ 0,85 junto con JD < 0,40 o CN < 0,35. *Alerta pre-algedónica:* desequilibrio crítico con DCI ≤ 25 %.

**Resultado para 2024:** 39 distritos equilibrados, 53 con desequilibrio moderado y 8 críticos, de los cuales 6 tienen alerta pre-algedónica. El punto débil más frecuente es JD, agua y saneamiento, en 79 distritos.

---

## 10. Base de datos

PostgreSQL 16.15 en el Equipo 2. SQLite en el Equipo 1. `database.py` adapta las consultas: escribe el SQL con `?` y lo traduce a `%s` para `psycopg2`.

```mermaid
erDiagram
    cat_ubigeo_hvc ||--o{ serie_historica_distrital : ubigeo
    cat_ubigeo_hvc ||--o{ predicciones_dci : ubigeo
    cat_ubigeo_hvc ||--o{ alertas_y_recomendaciones_msv : ubigeo
    predicciones_dci |o--o{ alertas_y_recomendaciones_msv : id_prediccion
    registro_cargas
```

| Tabla | Filas | Contenido |
| :--- | ---: | :--- |
| `cat_ubigeo_hvc` | 100 | Distrito, provincia, red de salud, altitud, coordenadas, ruralidad |
| `serie_historica_distrital` | 1 100 | 100 distritos × 11 años; única por `(ubigeo, anio, semestre)` |
| `predicciones_dci` | 5 305 | Proyección, probabilidad, nivel, contribuciones en JSON |
| `alertas_y_recomendaciones_msv` | 39 | Síntesis, recomendaciones, canal, estado, aprobador y huellas |
| `registro_cargas` | 172 | Fuente, URL, SHA-256, si hubo cambio y resultado |

De las 39 alertas, 22 siguen sin decisión humana (`ALGEDONICO_DIRECTO_S5`), 14 fueron aprobadas y 3 rechazadas. Varias son de prueba.

**Migraciones:** `V1` crea el esquema, `V2` carga los distritos y `V3` agrega las huellas SHA-256.

**Vistas** (`database/queries/msv_views.sql`): `vw_homeostato_s3_s4`, `vw_coordinacion_s2_redes`, `vw_canal_algedonico_s5` y `vw_auditoria_alertas_hitl_sha256`.

---

## 11. Datos y extracción

### Fuentes catalogadas

| Fuente | Datos | Técnica prevista | Frecuencia |
| :--- | :--- | :--- | :--- |
| SIEN-HIS (INS) | DCI, anemia, bajo peso | HTTP + `pdfplumber` | Semestral y anual |
| ENDES (INEI) | Agua, saneamiento, CRED, educación materna | Microdatos `.sav` con `pyreadstat` | Anual |
| INEI Pobreza | Pobreza monetaria, ruralidad | Tablas por ubigeo | Plurianual |
| MEF Consulta Amigable | Ejecución del PAN 0001 | Playwright | Mensual |
| MIDIS | Juntos, Cuna Más, Qali Warma | Playwright (GeoMIDIS) | Mensual |
| SENAMHI | Heladas, temperatura, lluvia | HTTP + HTML | Diaria y mensual |

### Qué ocurre hoy

1. `execute_extraction` arma un JSON con los **metadatos** de cada fuente; no descarga el contenido del portal.
2. Calcula su SHA-256 y lo compara con el último de `registro_cargas`.
3. Si no cambió, registra `SIN_CAMBIOS`. Si cambió, llama a `build_integrated_records`.
4. `build_integrated_records` **genera** las 1 100 filas con fórmulas basadas en altitud, ruralidad, año y una onda senoidal, calibradas con la tendencia regional publicada.

`check_robots_txt` devuelve `True` sin consultar la red. Existen módulos y analizadores por portal, con pruebas propias, pero el ciclo automático no los usa.

### Exportaciones (`data/exports/`)

`panel_distrital_hvc_2014_2024.csv` (1 100 filas), `metrics_report.json`, `matriz_gobernanza_oei_ods_hvc.csv`, `indicadores_parra_luna_hvc_2024.csv` y `resumen_parra_luna_hvc.json`.

---

## 12. Motor predictivo y MLOps

Hay **dos motores distintos**, y solo el primero alimenta las alertas.

| | Inferencia en línea | Modelo entrenado |
| :--- | :--- | :--- |
| Código | `catboost_shap_predictor.py` | `retrain_model_service.py` |
| Técnica | Modelo lineal aditivo con pesos fijos | `CatBoostClassifier` |
| Quién lo usa | `/predict`, dashboard, alertas | `/model/retrain` y `/model/status` |
| Artefacto | Ninguno: pesos en el código | `catboost_dci_hvc.cbm` (97 KB) |
| Versión registrada | `catboost_shap_v1_hvc` en todas las filas | `catboost_shap_v2_20261205_071626` |

### 12.1 Inferencia en línea

$$\hat{y} = 22{,}4 + \sum_{j=1}^{10} w_j\,(x_j - \bar{x}_j) \quad \text{acotada a } [6, 48]
\qquad p = \frac{1}{1 + e^{-0{,}85(\hat{y} - 25)}}$$

| Variable | Referencia | Peso |
| :--- | ---: | ---: |
| DCI previa | 21,8 | 0,55 |
| Agua con cloro adecuado | 13,8 | −0,18 |
| Días de heladas | 82,0 | 0,045 |
| Pobreza monetaria | 38,0 | 0,11 |
| Ejecución del PAN | 76,0 | −0,09 |
| Controles CRED | 68,0 | −0,07 |
| Anemia infantil | 54,5 | 0,05 |
| Educación materna | 58,0 | −0,06 |
| Juntos | 72,0 | −0,03 |
| Cuna Más | 48,0 | −0,04 |

Cada contribución es $w_j(x_j - \bar{x}_j)$. En un modelo lineal, con variables tratadas como independientes y la media como referencia, coincide con el valor de Shapley. No se usa la librería `shap` ni `TreeExplainer`.

### 12.2 Entrenamiento de CatBoost

- **Problema:** con las 10 variables del año *t*, predecir si el distrito superará 25 % de DCI en *t + 1*. Son 1 000 muestras.
- **Validación:** `StratifiedKFold` de 5 particiones, semilla 42.
- **Parámetros:** 120 iteraciones en validación y 150 en el modelo final, profundidad 5, tasa de aprendizaje 0,06, pérdida `Logloss`.
- **Compuerta:** si el AUC es menor que el umbral (0,90 por defecto), el modelo activo no se toca.
- **Promoción:** archiva el anterior, reemplaza el archivo de forma atómica (`os.replace`), calcula el SHA-256, actualiza `model_registry.json` y registra la carga.
- **Disparadores:** n8n mensual, Sala 4, API o CLI.

### 12.3 Métricas

| Métrica | Motor en línea | CatBoost (validación cruzada) |
| :--- | ---: | ---: |
| AUC-ROC | 0,9993 | **0,9903** |
| F1 | 0,8881 | 0,9122 |
| Precisión | 0,7987 | 0,9075 |
| Recall | 1,0000 | 0,9170 |
| Exactitud | 0,9155 | 0,9490 |
| Observaciones | 1 100 | 1 000 |

Cómo leerlas:

- El **0,9993 no proviene de una validación cruzada.** Evalúa la fórmula sobre las mismas 1 100 filas y compara con una etiqueta derivada de la DCI del mismo año, que también es la variable de mayor peso. No mide capacidad de pronóstico.
- El **0,9903** sí separa entrenamiento y validación y predice el año siguiente. Es la cifra correcta para describir a CatBoost. Como la división es aleatoria por filas, un mismo distrito puede aparecer en ambos lados.
- **Ambas se calculan sobre datos generados por fórmulas.** Demuestran que el procedimiento funciona, no el rendimiento esperable con datos reales.

---

## 13. Modelos de lenguaje

Hay dos lugares donde se usa un LLM, con distinto orden de preferencia.

| Uso | Primero | Segundo | Tercero |
| :--- | :--- | :--- | :--- |
| Agente Supervisor (n8n) | Ollama `llama3.2` | Gemini `flash-lite-latest` | Ciclo sin LLM supervisor, en «Normalizar Salida S4» |
| Redacción del informe (API) | Gemini `flash-lite-latest` | Ollama `llama3.2` | Plantilla determinista |

El agente elige herramientas; la API redacta el texto. El orden de la redacción se cambia con `prefer_provider: "ollama"`.

**Ollama:** v0.40.16, modelo `llama3.2` de 3,2 mil millones de parámetros, cuantización Q4_K_M, 2 GB. Corre en Windows con el backend Vulkan (`OLLAMA_VULKAN=1`, `CUDA_VISIBLE_DEVICES=-1`), porque CUDA falló con el driver instalado al configurarlo. Arranca con la sesión de Windows mediante `SentinelNutri_Ollama_GPU.vbs`.

**Tiempos límite:** 15 s para Gemini y 30 s para Ollama. `keep_alive` mantiene el modelo cargado 15 minutos.

**Validación:** el LLM debe devolver JSON con cuatro claves no vacías. Si no cumple, se pasa al siguiente proveedor.

---

## 14. Telegram y Gmail

Bot: [@SentinelNutri_bot](https://t.me/SentinelNutri_bot). **Solo envía**; no lee mensajes ni acepta comandos. Los botones de aprobación son enlaces a n8n.

| Mensaje | Emisor | Destino configurado |
| :--- | :--- | :--- |
| Señal algedónica S5 | API y nodo de n8n | `TELEGRAM_CHAT_ID_S5_CONSEJO` |
| Solicitud de aprobación S3 | n8n | `TELEGRAM_CHAT_ID_S3_APROBACION` |
| Fallos y reentrenamiento | n8n | `TELEGRAM_CHAT_ID_ADMIN_TECH` |

Los tres destinos apuntan hoy al mismo chat privado. Quien abra el bot por su cuenta no recibe alertas.

**Formato.** La API usa Markdown y escapa los caracteres especiales; si Telegram lo rechaza, reintenta en texto plano. Los nodos `sendMessage` de n8n usan HTML con los valores escapados.

**Gmail.** El cliente SMTP SSL (`smtp.gmail.com:465`) está programado, pero no operativo: faltan las credenciales y el Compose no pasa las variables `GMAIL_*` al contenedor `api_engine`.

---

## 15. Dashboard Streamlit

| Vista | Archivo | Contenido |
| :--- | :--- | :--- |
| Inicio | `00_Inicio.py` | Indicadores clave, distritos S5 y accesos |
| Sala 1 · S4–S3 | `01_S4_S3_Homeostato.py` | Mapa y brecha actual/proyectada |
| Sala 2 · S3* | `02_S3_Star_Auditoria_SHAP.py` | Contribución de cada variable |
| Sala 3 · S2 | `03_S2_Coordinacion_Redes.py` | Comparación por red y provincia |
| Sala 4 · S5 | `04_S5_Canal_Algedonico_ODS.py` | Alertas, ODS, curva ROC, reentrenamiento y cargas |
| Sala 5 · Parra Luna | `05_S4_Modelo_Axiologico_Parra_Luna.py` | Perfil axiológico e ISDH |

- Lee PostgreSQL directamente; usa la API solo para el estado y el reentrenamiento del modelo.
- Guarda métricas en memoria durante 5 minutos. «Actualizar datos ahora» borra esa caché.
- Los gráficos usan Plotly; los estilos comunes están en `ui.py` y el tema en `.streamlit/config.toml`.

---

## 16. Cloudflare Tunnel

Los túneles salen desde el Equipo 2 hacia Cloudflare, así que no hace falta abrir puertos en el router.

| Contenedor | Tipo | Publica | Estado |
| :--- | :--- | :--- | :--- |
| `sentinelnutri_quick_tunnel` | Temporal | `http://n8n:5678` | Activo; recibe las aprobaciones |
| `sentinelnutri_dashboard_tunnel` | Temporal | `http://dashboard:8501` | Activo |
| `sentinelnutri_cloudflare_tunnel` | Con nombre | — | Conectado, sin dominio asignado |

**No reiniciar los túneles temporales sin necesidad:** su URL `*.trycloudflare.com` cambia. Si cambia la de n8n, hay que actualizar `N8N_PUBLIC_WEBHOOK_URL` y recrear n8n; `03_setup_cloudflare_tunnel.ps1 -QuickTunnel` lo hace. También hay que corregir el documento `entregables/SentinelNutri_HVC_Enlaces_de_Acceso.docx`.

La API y PostgreSQL no se publican en internet, pero sí escuchan en la red local.

---

## 17. Repositorio GitHub y CI

Repositorio público, rama principal `main`.

```text
├── .github/workflows/   CI
├── config/              Plantillas .env, logs y registro de equipos
├── data/                Exportaciones y copia inicial del modelo
├── database/            Migraciones y vistas
├── deploy/              Compose y scripts de PowerShell
├── docs/                Informes, guías y figuras
├── entregables/         Artículo, casos de uso, enlaces, guion y presentación
├── notebooks_colab/     Exploración, entrenamiento y evaluación
├── scripts/             Casos E2E, ensayo del flujo y exportadores
├── src/sentinelnutri/   Código
├── tests/               Pruebas
└── workflows_n8n/       Flujos y prompts
```

**Integración continua** (`.github/workflows/ci_tests.yml`): en cada `push` a `main` o `develop`, y en cada *pull request* a `main`, instala Python 3.11 y `requirements-dev.txt` en Ubuntu y ejecuta `pytest -v`. Tarda cerca de un minuto; la última ejecución terminó bien. No construye imágenes ni despliega: la actualización del Equipo 2 es manual.

**Fuera de Git:** `.env` reales, `.node_override`, datos crudos, bases locales y respaldos. `.gitattributes` fija finales de línea LF.

`AGENTS.md` es la memoria técnica del proyecto y `PENDIENTES_POR_FASE_EQUIPOS.md`, la lista de tareas.

---

## 18. Configuración y variables de entorno

Plantillas: `config/.env.equipo1.example`, `config/.env.equipo2.example` y `config/.env.equipo3.example`. Copiar sin el sufijo `.example` y completar.

| Variable | Uso | Secreta |
| :--- | :--- | :---: |
| `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` | Base de datos | Sí |
| `DATABASE_URL` | Conexión completa | Sí |
| `GEMINI_API_KEY` | Google AI Studio | Sí |
| `OLLAMA_BASE_URL`, `OLLAMA_MODEL` | LLM local | |
| `TELEGRAM_BOT_TOKEN` | Bot | Sí |
| `TELEGRAM_CHAT_ID_*` | Destinos S5, S3 y técnico | Sí |
| `CLOUDFLARE_TUNNEL_TOKEN` | Túnel con nombre | Sí |
| `N8N_PUBLIC_WEBHOOK_URL` | URL pública de n8n | |
| `SENTINEL_API_KEY` | Protección opcional de la API | Sí |
| `SSD_*`, `HDD_*` | Rutas de los volúmenes | |

El Compose solo entrega a cada contenedor las variables que declara. Hoy no declara `GMAIL_*`, `GEMINI_MODEL`, `LLM_*_TIMEOUT_SEC` ni `SENTINEL_API_KEY`: escribirlas en el `.env` no tiene efecto hasta agregarlas a `environment`. `ALGEDONIC_DCI_THRESHOLD` sí llega, pero la regla usa la constante 25,0 del código.

Las credenciales de n8n no se leen del `.env`: se crean en su interfaz y se guardan cifradas.

---

## 19. Operación: comandos

Ejecutar en PowerShell desde la raíz del repositorio.

```powershell
# Preparar el Equipo 2 (una sola vez)
.\deploy\scripts_equipo2\01_setup_ssd_hdd_dirs.ps1
.\deploy\scripts_equipo2\02_install_ollama_gpu.ps1

# Levantar o actualizar el stack (recrea los servicios que hayan cambiado)
docker compose -p sentinelnutri -f deploy/docker-compose.equipo2.yml --env-file config/.env.equipo2 up -d --build

# Reconstruir solo la API o el dashboard
docker compose -p sentinelnutri -f deploy/docker-compose.equipo2.yml --env-file config/.env.equipo2 up -d --build --no-deps api_engine

# Estado y registros
docker ps --filter "name=sentinelnutri"
docker logs --tail 100 sentinelnutri_api_engine

# Respaldo con SHA-256 y rotación
.\deploy\scripts_equipo2\04_backup_postgres_to_hdd.ps1

# Línea de comandos
$env:PYTHONPATH="src;."
python -m sentinelnutri.cli whoami
python -m sentinelnutri.cli bootstrap
python -m sentinelnutri.cli audit-governance
python -m sentinelnutri.cli retrain-model
python -m sentinelnutri.cli export-artifacts
```

El script de respaldo admite `-RegisterWeeklyTask` para programarlo los domingos a las 02:00. Esa tarea no está registrada en el Equipo 2, y el último respaldo es del 23 de noviembre de 2026.

### Problemas frecuentes

| Síntoma | Causa probable | Solución |
| :--- | :--- | :--- |
| El botón de Telegram no abre | Cambió la URL del túnel | Ejecutar `03_setup_cloudflare_tunnel.ps1 -QuickTunnel` |
| Un flujo importado no se ejecuta | La importación lo desactivó | Publicarlo otra vez |
| Ollama responde con lentitud | Carga inicial desde el HDD | Esperar; el respaldo cubre el tiempo límite |
| La API no ve un cambio de código | La imagen no se reconstruyó | `up -d --build --no-deps api_engine` |
| La respuesta HITL es 409 | La alerta ya tenía decisión | Es el comportamiento previsto |

---

## 20. Pruebas

| Grupo | Pruebas | Qué cubre |
| :--- | ---: | :--- |
| Adversariales | 8 | Privacidad, límites, persistencia, API, LLM, flujos n8n, dashboard y exportaciones |
| Reglas fijas | 4 | Umbral, canales, niveles y aprobación |
| Parra Luna y MLOps | 3 | ISDH, Regla Fija 4 y reentrenamiento |
| Extracción ética | 3 | Huella, `robots.txt` y User-Agent |
| Portales y ubigeo | 3 | Analizadores, 100 distritos y detección de equipo |
| Privacidad | 2 | Ley N.º 29733 |
| Motor predictivo | 1 | Aditividad y umbral |
| Integración | 1 | Ciclo completo por la API |
| **Total** | **25** | |

```powershell
$env:PYTHONPATH="src;."; python tests/run_all_tests.py
```

`scripts/casos_uso_e2e_msv.py` prueba tres casos contra el stack en vivo: alerta S5, aprobación S3 y reentrenamiento. Envía mensajes reales y crea alertas marcadas `[PRUEBA E2E]`. Los seis casos documentados están en [CASOS_DE_USO_E2E.md](CASOS_DE_USO_E2E.md).

---

## 21. Seguridad y privacidad

### Controles implementados

- **Ley N.º 29733.** `privacy_guard.py` revisa el contenido de forma recursiva antes de enviarlo al LLM. Rechaza claves como DNI, nombres, historia clínica o teléfono, y números de DNI dentro de textos.
- **Trazabilidad.** Cada alerta y cada decisión guardan una huella SHA-256 de su contenido.
- **Decisiones inmutables.** Una aprobación o un rechazo no se puede sobrescribir por la API.
- **Secretos fuera de Git.** Los registros de error no muestran el token del bot.

La huella SHA-256 permite detectar cambios, pero no es una firma digital: no prueba quién la generó.

### Riesgos abiertos

| Riesgo | Acción recomendada |
| :--- | :--- |
| PostgreSQL usa la clave de ejemplo publicada en el repositorio y escucha en la red local | Cambiarla y limitar el puerto a `127.0.0.1` |
| La API no exige clave a ningún cliente de la red local | Activar `SENTINEL_API_KEY` y enviarla desde n8n y el dashboard |
| El dashboard es público y sin inicio de sesión; cualquiera con el enlace puede reentrenar el modelo | Protegerlo con Cloudflare Access o quitar esa acción de la versión pública |
| `n8n:latest` y `cloudflared:latest` pueden cambiar de versión al actualizar | Fijar versiones |
| No hay respaldos automáticos | Registrar la tarea semanal |

---

## 22. Limitaciones y diferencias entre diseño y código

| Tema | Diseño | Situación actual |
| :--- | :--- | :--- |
| Datos | Extracción desde seis portales | Filas generadas con fórmulas calibradas |
| `robots.txt` | Consulta antes de extraer | La función existe y tiene prueba, pero no consulta la red |
| Predicción | CatBoost | `/predict` usa un modelo lineal de pesos fijos; `CatBoostModelLoader` no se invoca |
| Explicación | SHAP con `TreeExplainer` | Contribuciones lineales calculadas en el código |
| Reentrenamiento | Mejora las predicciones | Cambia el `.cbm`, pero no los resultados de `/predict` |
| AUC 0,9993 | Validación cruzada | Evaluación sobre los mismos datos (ver 12.3) |
| Señal S5 | Un aviso | Dos mensajes: uno de la API y otro de n8n |
| Recomendaciones guardadas | Texto por sector | Por la ruta del agente, la herramienta 6 envía solo la síntesis; los campos sectoriales quedan vacíos |
| `proveedor_llm` en alertas | Modelo realmente usado | Por esa misma ruta se guarda el valor por defecto de Gemini |
| Gmail | Segundo canal | Programado, sin configurar |
| Disponibilidad | Permanente | Depende de que el Equipo 2 esté encendido |

### Prioridades sugeridas

1. Conectar `CatBoostModelLoader` con `/predict` y calcular las explicaciones con `shap`. CatBoost clasifica el riesgo, no estima un porcentaje: hay que entrenar también un regresor o redefinir la Regla Fija 2 sobre la probabilidad.
2. Reemplazar las filas generadas por datos descargados, empezando por SIEN-HIS y MEF.
3. Validar por distrito y por año (`GroupKFold` o división temporal).
4. Corregir los campos que la herramienta 6 no recibe y el aviso S5 duplicado.
5. Cerrar los riesgos de la sección 21.

---

## 23. Tecnologías y versiones

Versiones medidas en los contenedores. `requirements.txt` solo fija mínimos, por lo que una reconstrucción puede instalar otras.

| Capa | Tecnología | Versión |
| :--- | :--- | :--- |
| Lenguaje | Python (contenedores / entorno local) | 3.11.18 / 3.12.15 |
| API | FastAPI, Uvicorn, Pydantic | 0.168.3, 0.58.0, 2.14.4 |
| Datos | pandas, NumPy | 3.1.2, 2.4.6 |
| Modelos | CatBoost, scikit-learn | 1.2.10, 1.9.1 |
| Instalada sin uso en línea | shap | 0.51.0 |
| Base de datos | PostgreSQL, psycopg2 | 16.15, 2.9.13 |
| Dashboard | Streamlit, Plotly | 1.68.0, 7.2.0 |
| Automatización web | Playwright | 1.66.0 |
| Orquestación | n8n | 2.47.3 |
| LLM local | Ollama, `llama3.2` | 0.40.16, 3.2B Q4_K_M |
| LLM en la nube | Gemini | `gemini-flash-lite-latest` |
| Contenedores | Docker Engine, Compose | 29.9.2, 5.6.1 |
| Túneles | cloudflared | 2026.11.0 |
| CI | GitHub Actions | `checkout@v7`, `setup-python@v7` |

---

## 24. Plan de migración a Oracle Cloud

Objetivo: que los enlaces funcionen aunque el Equipo 2 esté apagado.

- **Servidor previsto:** Oracle Cloud Always Free, `VM.Standard.A1.Flex` (ARM), 1 OCPU, 6 GB de RAM, 100 GB de disco, Ubuntu 24.04, región São Paulo.
- **Estado:** aún sin capacidad disponible. Un script externo al repositorio reintenta la reserva y avisa por Telegram. No migra nada por sí solo.
- **Enlaces fijos:** dominio propio en Cloudflare asociado al túnel con nombre, o subdominios de DuckDNS.

Puntos por resolver antes de migrar:

1. Construir las imágenes para ARM64 y comprobar todas las dependencias.
2. Sin GPU y con 6 GB, `llama3.2` competiría por la memoria con el resto del stack: probablemente Gemini deba pasar a principal.
3. Reemplazar las rutas `C:/` y `D:/` del `.env` por rutas de Linux.
4. Restaurar un respaldo reciente y conservar la clave de cifrado de n8n; sin ella, sus credenciales no se pueden leer.
5. Cerrar los riesgos de la sección 21 antes de exponer el servidor.
