# Equipo 3: desarrollo n8n del módulo complementario

Esta carpeta guarda los flujos n8n del módulo complementario a SentinelNutri-HVC. El Equipo 3 los desarrolla desde el navegador, sin instalar Docker: su n8n corre en el Equipo 2, separado del n8n en vivo.

| | n8n del Equipo 3 (desarrollo) | n8n en vivo |
| :--- | :--- | :--- |
| Dirección | Enlace `https://….trycloudflare.com` que muestra el script | `http://<IP_LAN_EQUIPO_2>:5678` |
| Base de datos de la API | SQLite de pruebas | PostgreSQL |
| Telegram | Bot y chat de prueba | Canales reales S5, S3 y técnico |

## Puesta en marcha

**En el Equipo 2**, con el stack de Sentinel ya construido:

```powershell
powershell -ExecutionPolicy Bypass -File deploy\scripts_equipo2\05_iniciar_n8n_equipo3.ps1
```

La primera vez, el script pide crear la cuenta en `http://localhost:5679`. Al repetirlo, abre un túnel HTTPS y muestra el enlace. Sin cuenta creada no publica nada. Después, el entorno arranca solo junto con Docker.

**En el Equipo 3**, desde cualquier red: abrir el enlace e iniciar sesión con esa cuenta.

El enlace es público y solo lo protege la contraseña. No publicarlo en Git ni compartirlo fuera del equipo. Cambia si se reinicia el túnel.

## Conectar el módulo con Sentinel

Dentro de n8n, los nodos llaman a la API con `http://api_engine:8000`, no con `localhost`. El nombre es el mismo en los dos n8n, así que el flujo funciona en el n8n en vivo sin cambiar direcciones.

## Guardar un flujo en Git

Los flujos viven en la base de n8n hasta que se descargan:

1. En el editor de n8n, abrir el menú `⋯` y elegir **Download**.
2. Guardar el JSON en `workflows_n8n/equipo3/` con un nombre como `10_nombre_del_flujo.json`. La numeración empieza en `10_` porque `01` a `03` son los flujos de Sentinel.
3. Subirlo con `git add`, `git commit` y `git push`.

El JSON no incluye las claves de las credenciales, pero sí lo que se escriba a mano dentro de un nodo. El repositorio es público, así que las claves van siempre en *Credentials*.

Para usar un flujo de Sentinel como referencia, crear un flujo vacío, abrir el menú `⋯`, elegir **Import from File** y seleccionar un JSON de `workflows_n8n/`. Conviene no activarlo.

No usar `n8n import:workflow` ni `n8n export:workflow` en este entorno: con n8n en marcha fallan con `SQLITE_BUSY: database is locked`.

## Pasar un flujo al n8n en vivo

1. El Equipo 3 descarga el flujo y lo sube a Git.
2. El Equipo 2 hace `git pull` y lo importa en su n8n con **Import from File**.
3. Allí se vinculan las credenciales, se prueba y se publica.

## Reglas

- **No usar el bot ni los chats reales.** El chat de prueba va en `TELEGRAM_CHAT_ID_PRUEBAS`, en `config\.env.equipo3` del Equipo 2.
- **Las aprobaciones por Telegram necesitan el túnel activo:** los botones apuntan a su enlace.
- **Las reglas fijas también rigen para el módulo:** nada se publica en S3 sin aprobación humana y ningún dato personal llega al LLM (Ley N.º 29733).

## Problemas frecuentes

| Síntoma | Solución |
| :--- | :--- |
| El enlace no abre | Comprobar que el Equipo 2 esté encendido y repetir el script: muestra el enlace vigente y actualiza los webhooks |
| Cerrar el acceso por internet | En el Equipo 2: `docker rm -f sentinelnutri_eq3_tunnel` |
| Detener el entorno sin perder datos | En el Equipo 2: `docker compose -p sentinelnutri-eq3 stop` |
