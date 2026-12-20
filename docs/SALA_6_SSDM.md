# Sala 6 · SSDM Agéntico

Simulación con IA de las dificultades para usar las alertas en Huancavelica. No representa entrevistas reales ni aprobación institucional. No envía alertas ni usa servicios de pago.

## Recorrido académico

El investigador selecciona diez perfiles de un catálogo de roles documentados e inferidos y propone una pregunta común. Cada actor responde hasta tres veces. Los seis resultados individuales son el punto de vista, la Weltanschauung, el sistema relevante, la definición básica, CATWOE (O significa Owners o dueños) y el modelo conceptual. La etapa 07 integra los diez modelos. En 08 cuatro analistas reciben por separado la definición preconfirmada, generan una reconstrucción y se concilian las diferencias. En 09 se vuelve a consultar a todos tras cada revisión. Solo diez votos conformes en la misma ronda habilitan el producto 63. Cuatro rondas sin consenso dejan el candidato pendiente con 62 productos.

Seleccionar una actividad permite consultar fuentes. La tabla de dependencias, las imágenes y el informe se construyen con los mismos grafos guardados. El historial permite reproducir las etapas sin inferencias. La bitácora incluye ejecuciones, entradas y errores. Los datos se conservan en el esquema ssdm de PostgreSQL o en un fichero SQLite adjunto en desarrollo. Las operaciones confirmadas son inmutables. Para sustituir un insumo se inicia otra simulación.

Tras el tercer turno, la respuesta y la síntesis cuentan como un punto de vista aunque queden temas sin evidencia. El estado de la ejecución conserva esos temas en `gaps`, por actor. La interfaz y el PDF los muestran como información insuficiente. La entrevista siguiente empieza con memoria propia. Las ejecuciones antiguas detenidas en `insufficient` ofrecen **Continuar** para recuperar el cursor después del último turno guardado.

## Ensayo local con respuestas controladas

Desde la raíz en PowerShell, con Python 3.11 o 3.12 y Node 22, en un entorno virtual activo.

```powershell
python -m pip install -r requirements-dev.txt
npm --prefix sala6 ci
npm --prefix sala6 run build
$env:PYTHONPATH="src;."
python -m scripts.ssdm_demo
```

Abrir [Sala 6](http://127.0.0.1:8066/sala6/). El demostrador se limita a loopback y prepara dos ejecuciones sintéticas con y sin consenso. Nunca publicar este servidor de pruebas. Para el acceso desde Streamlit, en otra consola con el mismo entorno, definir SSDM_PUBLIC_URL con la dirección anterior y ejecutar `python -m streamlit run src/sentinelnutri/interfaces/dashboard/app.py`.

## Construcción de la API de pruebas en Equipo 2

Usar `main` actualizado con el PR #1. La imagen contiene React y sirve /sala6/ en el mismo origen de FastAPI. La configuración queda desactivada si falta SSDM_USERS. El proyecto de pruebas conserva sus volúmenes y la imagen de producción.

1. En la configuración privada de Equipo 3 definir EQ3_API_IMAGE con el nombre de la imagen de pruebas indicado abajo. Definir SSDM_USERS como un objeto JSON de usuario a contraseña única, con credenciales ASCII. Usar HTTPS o loopback para HTTP Basic. SSDM_WORKER_KEY debe ser un valor aleatorio independiente de al menos 24 caracteres, igual al valor de la credencial Header Auth de n8n «SSDM · Canal privado» para X-SSDM-Key. Si se desconoce, rotar en ambos lados. La clave de administración de n8n nunca se entrega al contenedor.
2. Limitar SSDM_WORKER_CIDRS a la subred interna de Docker correspondiente. Mantener /internal/ssdm fuera de proxies públicos. SSDM_DASHBOARD_URL y SSDM_PUBLIC_URL son las direcciones de retorno y de acceso desde Streamlit.
3. Construir únicamente la API de prueba.

```powershell
docker build -t sentinelnutri-eq3-ssdm:pr -f src/sentinelnutri/interfaces/api/Dockerfile .
$env:EQ3_API_IMAGE="sentinelnutri-eq3-ssdm:pr"
docker compose -f deploy/docker-compose.equipo3.yml --env-file config/.env.equipo3 up -d --no-deps api_engine
```

Comprobar `/api/ssdm/v1/health` con autenticación en el puerto local 8001. El campo `supervisor` indica si la API recibió una solicitud de reserva en los últimos 90 segundos. Para comprobar el resultado de una simulación existente, abrir su historial en la Sala 6. V4 es idempotente y se aplica al inicializar el módulo. En PostgreSQL se necesita permiso para crear el esquema al instalarlo.

## n8n y recuperación

Los once flujos SSDM-00 a SSDM-10 están publicados y activos en el n8n del Equipo 3. No volver a importarlos allí. Los JSON de equipo3 usan referencias simbólicas. En otra instancia, el importador `python scripts/ssdm_workflows.py --import-url URL --credential-id ID` crea copias inactivas de 10 a 00 y sustituye las referencias por los identificadores devueltos. Lee N8N_API_KEY del archivo local excluido de Git. Sin argumentos regenera los JSON sanitizados. Para importación manual, enlazar 02 y 08 con 10, y en 00 reemplazar el mapa de agentes 01 a 08, el evaluador 09 y la credencial privada. No modificar los flujos MSV.

Para publicar en otra instancia, activar SSDM-10, SSDM-09 y luego SSDM-01 a SSDM-08 en orden ascendente. Verificar que los diez subflujos estén activos antes de activar SSDM-00. El supervisor consulta la cola cada 15 segundos. Ollama recibe llama3.2 con keep_alive de 15 minutos y 360 segundos de espera por petición. La reserva única vence a los 900 segundos. Hay dos autocorrecciones antes de revisión. Reintentar tras restablecer el servicio. El avance se conserva al cerrar el navegador. Se da prioridad durante 90 segundos al tráfico MSV observado por la misma API.

Para actualizar un entorno anterior, desplegar primero la nueva API y sincronizar el borrador SSDM-00 con `10_ssdm_00.json`, conservando su credencial y los identificadores reales de subflujos. Los nodos **Leer producto** y **Leer evaluación** capturan JSON inválido. Ambos caminos llegan a **Confirmar**. Un 422 por contenido incorrecto se registra en el diario y libera la reserva. El siguiente ciclo reintenta la misma unidad. Una interrupción de transporte pausa la operación hasta reintentar. Si la configuración inicial de SSDM es inválida, la API registra la clase de error, omite la Sala 6 y mantiene las rutas MSV. Tras corregir las variables, reiniciar la API.

Para revertir, detener el supervisor, conservar los datos y restaurar la imagen anterior y las variables originales del servicio api_engine. Retirar el enlace del tablero. No borrar volúmenes ni el esquema.

## Qué se pide a llama3.2

La API asigna `num_predict: 800` a cada turno de la entrevista (01) y a cada análisis CATWOE (05). Para cada voto de la etapa 09 usa `num_predict: 600` en todas las rondas. El nodo **Preparar evaluación** de SSDM-00 asigna `num_predict: 600` al evaluador. El borrador de desarrollo del Equipo 3 ya está sincronizado con `10_ssdm_00.json`. Si se reproduce el supervisor mediante un script, usar los mismos límites.

En la entrevista, si el modelo señala un tema pendiente y omite la pregunta, la API formula una pregunta para ese tema. La respuesta sigue a cargo del actor. Al cerrar el tercer turno, los temas pendientes quedan en `gaps`. Conviene revisarlos antes de interpretar los productos siguientes.

El agente elige el verbo y el objeto de O3 una vez. La API conserva esa actividad al componer O4 y el nodo central de O6. El campo W de CATWOE reúne la referencia a O2 y la justificación del agente. Revisar la calidad de los textos además de su validez estructural.

Para reducir errores de copia en los grafos, el agente entrega un borrador breve. En O6 cada proceso elige una actividad posterior a la que alimenta, N3 se fundamenta en O2, N8 refuerza un proceso anterior y N9 identifica qué mide y qué omite. El agente elige los destinos y justifica los vínculos. En los modelos integrados genera entre tres y ocho procesos que alimentan al siguiente o a la central. En O7 asigna un aporte de cada actor a una actividad integrada. Las comparaciones y las revisiones exigen una decisión por referencia.

La API expande el borrador a nodos, aristas, entradas y salidas. Tanto los borradores expandidos como los grafos completos pasan los mismos controles de estructura, fuentes, dependencias y evaluación. Las etiquetas de origen identifican el material disponible para contrastar cada afirmación. La revisión académica del contenido sigue siendo necesaria.

En O9, cada actor recibe el grafo y su propia entrevista. Desde la segunda ronda recibe también su voto previo y la respuesta a su objeción, si la hubo. «No valida» y «Valida con cambios» exigen observación y propuesta.

La API comprueba por separado cada aceptación total o parcial. Exige modificar la actividad indicada en el voto, una arista que entre o salga de ella, o sus entradas o salidas. Si STK-02 objeta P1, cambiar solo P5 deja la objeción pendiente y la API devuelve el actor y el elemento que requieren corrección. Reordenar el grafo o cambiar solo las fuentes o justificaciones resulta insuficiente.

En la conciliación el agente entrega solo las decisiones y la nueva versión de cada actividad objetada. La API la aplica y conserva el resto del candidato. Si se rechazan todas las observaciones sobre una actividad, queda como estaba. El primer intento usa temperatura 0,15 y los reintentos 0,6.

El filtro de erratas compara palabras sin distinguir mayúsculas, tildes o puntuación. Considera posibles erratas las palabras alfabéticas de al menos cuatro letras con similitud de 0,8 o más según `SequenceMatcher`. Es una aproximación. Queda por comprobar si el cambio resuelve el problema señalado.

La comparación empareja actividades por tipo y texto antes de revisar sus conexiones, entradas y salidas. Si se elimina P2 y la antigua P6 pasa a ser P5 con la misma actividad y las mismas conexiones, la objeción sobre P6 sigue pendiente. En caso de etiquetas repetidas se da preferencia al mismo identificador para desempatar.

## Verificación

- `pytest -q` usa Node para ejecutar los analizadores JavaScript del JSON exportado y comprueba la entrega de errores de producto y evaluación a FastAPI. E01–E09, E11, E15 y las transiciones de E16 se cubren con datos controlados. E10 simula vencimiento de reserva, reinicio y error de inferencia. Se comprueban PNG, SVG, PDF y XLSX.
- `node sala6/check.mjs` con el demostrador activo usa Edge, Playwright y axe. Comprueba Inicio y 00–09 y el ancho a 320, 650 y 1300 píxeles. E12 queda parcial hasta probar NVDA, foco, ampliación y teclado manualmente.
- E13 incluye regresión de reglas, herramientas y estructura de los tres flujos. No se ejecutaron alertas reales ni los seis casos en producción.
- Una prueba temporal de n8n con un actor ficticio obtuvo JSON de llama3.2. La ejecución completa con los once flujos, PostgreSQL, Docker, interrupciones reales y mediciones de CPU, RAM y VRAM de E14 queda pendiente en Equipo 2. La prioridad entre dos instalaciones distintas no se coordina automáticamente.
- En el ensayo del PR #1 se usaron FastAPI y SQLite locales, el JavaScript del supervisor y llama3.2 del Equipo 2 por un flujo temporal de n8n. Se alcanzó O9 con 63 productos en dos rondas. Nueve entrevistas conservaron vacíos y nueve grafos individuales contenían etiquetas repetidas. La conciliación aceptó una objeción sin modificar el grafo. El control añadido después rechazó esa misma respuesta al reproducirla en local. Repetir con la versión final antes de presentar el resultado.
