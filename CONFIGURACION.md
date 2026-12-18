# Credenciales y configuración

Para el despliegue público de pruebas, seguir el orden de [DESPLIEGUE.md](DESPLIEGUE.md).

Los secretos reales se guardan únicamente en `.env` en cada equipo o servidor.
El repositorio público contiene `.env.example` con campos vacíos, y `config/odoo.conf`
como plantilla sin credenciales. No subas `.env`, capturas de sus valores ni la salida
de `docker compose config` sin `--quiet`: esa salida incluye secretos.

## Preparar un entorno

1. Si no existe `.env`, copia `.env.example` a `.env`. No sobrescribas un `.env` existente.
2. Completa `POSTGRES_PASSWORD`, `ODOO_ADMIN_PASSWORD`, `AGENT_SECRET`, `AI_API_KEY`
   y `AI_MODEL`. Los tres primeros deben ser secretos distintos generados en un gestor
   de contraseñas. Para valores que contengan `$` o `#`, usa comillas simples en `.env`.
3. Conserva las credenciales reales de tu proveedor de IA y, si utilizas WhatsApp,
   completa sus variables, incluido el token de verificación, el número permitido
   y una versión de API habilitada en tu aplicación de Meta.
4. En Linux protege el archivo con `chmod 600 .env`.
5. Valida con `docker compose config --quiet` y construye con `docker compose build`.

## Arranque local con la base existente

Con Docker Desktop iniciado, desde la carpeta del proyecto:

```bash
docker compose up -d --build
```

Abre `http://localhost:8090`. En local no se utiliza `docker-compose.vps.yml` ni
se exige `META_APP_SECRET`. Conserva `ODOO_DB_NAME=caramia` si esa es tu base existente.

Después de cambiar `Dockerfile`, `entrypoint.sh` o la forma de cargar las credenciales,
es necesario reconstruir la imagen y recrear el contenedor. El botón Start de Docker
Desktop o `docker compose start` reutilizan el contenedor anterior y no aplican esos
cambios. Eso puede dejar Odoo usando una configuración antigua contra la base actual.
No inicialices otra base ni borres volúmenes para resolver ese problema.

| Variable | Uso |
| --- | --- |
| `POSTGRES_USER` | Usuario PostgreSQL; Compose lo pasa también a Odoo. |
| `POSTGRES_PASSWORD` | Misma contraseña para PostgreSQL y la conexión desde Odoo. |
| `POSTGRES_DB` | Base inicial del contenedor, por defecto `postgres`. |
| `ODOO_DB_NAME` | Base de la aplicación, por defecto `caramia`. |
| `ODOO_ADMIN_PASSWORD` | Contraseña maestra de gestión de bases, no de inicio de sesión. |
| `AGENT_SECRET` | Mismo secreto para Odoo y FastAPI, definido una sola vez. |
| `AI_API_KEY`, `AI_URL`, `AI_MODEL` | Clave, URL y modelo compatibles de tu proveedor. |
| `STT_API_KEY`, `STT_BASE_URL` | Opcionales: si están vacíos se reutilizan los de IA. |

Las direcciones internas se fijan en Compose: PostgreSQL `db:5432`, Redis `redis:6379`,
Odoo `http://odoo:8069/api/agent/action` y FastAPI `http://fastapi_ai:8000`.
No necesitan dominio público ni secretos adicionales en `odoo.conf`.
Si tu antiguo `.env` contiene `REDIS_HOST` u `ODOO_API_URL`, puedes quitar esas líneas:
Compose ya utiliza las direcciones internas correctas.

El arranque genera `/etc/odoo/odoo.conf` dentro del contenedor con permisos `600`,
a partir de la plantilla y las variables. La plantilla montada es de solo lectura.
FastAPI recibe únicamente sus variables, no la contraseña de PostgreSQL ni la maestra.
La conexión PostgreSQL usa la red interna de Docker sin TLS; esto no configura una
conexión a una base externa. El archivo base conserva `--dev=xml` y los puertos locales.
El archivo adicional `docker-compose.vps.yml` mantiene ese modo, retira los puertos
directos y publica el proxy HTTPS, sin filtro de IP.

## VPS ya iniciado

Cambiar `POSTGRES_PASSWORD`, `POSTGRES_USER` o `POSTGRES_DB` en `.env` NO modifica un
volumen PostgreSQL ya inicializado. No borres volúmenes para aplicar las credenciales.

Para cambiar la contraseña del usuario existente, entra con el contenedor actual:

```bash
docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d postgres'
```

Dentro de psql, si el usuario existente es `odoo`, ejecuta `\password odoo`, introduce
la contraseña definitiva dos veces y sal con `\q`. No escribas la contraseña en un
comando SQL que quede en el historial. Pon ese mismo valor en `POSTGRES_PASSWORD`
del `.env`. Cambiar el nombre del usuario requiere crear/migrar el rol por separado.

El VPS de esta conversación tiene un `docker-compose.override.yml` que omite el
entrypoint. Antes de usar estos cambios, retira únicamente ese override temporal
(por ejemplo renómbralo a `docker-compose.override.yml.previous`). De lo contrario
no se generará la configuración con las credenciales nuevas.

Si editaste `config/odoo.conf` directamente en el VPS, guarda primero una copia
privada fuera del repositorio y resuelve ese cambio local antes de actualizar desde
Git. Después usa `.env` como fuente de credenciales.

## Base nueva de Odoo

Después de aplicar la configuración, iniciar PostgreSQL no instala las tablas de Odoo.
Para la base vacía, inicia `db` y ejecuta la inicialización una sola vez:

```bash
docker compose up -d db
docker compose run --rm odoo odoo -c /etc/odoo/odoo.conf -i base --without-demo=all --stop-after-init --no-http
```

Ese comando utiliza `ODOO_DB_NAME`, crea la base si falta e instala las tablas base.
No publica los puertos de Odoo. No instala todavía los módulos personalizados.
Configura después la contraseña del usuario administrador de Odoo antes de publicar
el servicio: `ODOO_ADMIN_PASSWORD` NO cambia esa contraseña de inicio de sesión.

Las credenciales que ya aparecieron en un repositorio público deben rotarse en el
servicio correspondiente. Quitarlas de la versión actual no las elimina del historial.

## Verificación

```bash
docker compose config --quiet
```

Referencias: [variables de Compose](https://docs.docker.com/compose/how-tos/environment-variables/variable-interpolation/)
y [espera de PostgreSQL mediante healthcheck](https://docs.docker.com/compose/how-tos/startup-order/).
