# Despliegue de pruebas en Hostinger

## Alcance acordado

- Odoo, todos los módulos personalizados, agente IA, voz y WhatsApp.
- Base `caramia` nueva, sin registros locales ni datos de demostración.
- Modo desarrollador `--dev=xml` activado.
- Acceso público a `https://erp.caramiashoe.com`, sin filtro de IP por ahora.
- Webhook en `https://erp.caramiashoe.com/webhook`.
- Solo Caddy publica puertos web: 80 para redirección/certificados y 443 para HTTPS.
  PostgreSQL, Redis y FastAPI quedan en la red de Docker; Odoo se accede por Caddy.

## 1. Preparar y comprobar el repositorio local

Revisar [CONFIGURACION.md](CONFIGURACION.md). El `.env` real se configura aparte y no
se publica en GitHub. Para el VPS, además de las variables del agente, se necesitan:

```dotenv
APP_DOMAIN=erp.caramiashoe.com
META_APP_SECRET=
WHATSAPP_VERIFY_TOKEN=
WHATSAPP_PHONE_ID=
WHATSAPP_API_TOKEN=
META_API_VERSION=
```

Completar los campos vacíos con los datos reales de Meta. `META_APP_SECRET` es el
secreto de la aplicación de Meta, no un secreto generado por nosotros ni el token
de acceso de WhatsApp. Se utiliza para validar `X-Hub-Signature-256` antes de procesar
los mensajes. En local esa validación se activa cuando se proporciona el secreto;
el archivo Compose del VPS obliga a proporcionarlo.

El filtro existente `ALLOWED_PHONE_NUMBER` de WhatsApp sigue funcionando: retirar
el filtro de IP de acceso web no cambia qué remitente puede usar el agente por WhatsApp.

Validar la configuración y, con Docker funcionando, construir las imágenes:

```bash
docker compose -f docker-compose.yml -f docker-compose.vps.yml config --quiet
docker compose -f docker-compose.yml -f docker-compose.vps.yml build
```

No publicar el servicio antes de configurar el usuario administrador de Odoo.

## 2. Actualizar GitHub y el VPS

Publicar únicamente código, configuración sin secretos y documentación. Copiar el
`.env` privado por SSH/SFTP aparte y protegerlo con `chmod 600 .env` en el VPS.
Rotar las contraseñas antiguas que estuvieron en el repositorio público.

Antes de actualizar el checkout del VPS, resolver sus cambios locales: se eliminó
`AUDITORIA_AGENTE.md`, puede haberse editado `config/odoo.conf` y se creó un override
temporal. Conservar cualquier configuración privada necesaria fuera del checkout.
No descartar cambios con `git reset --hard` ni eliminar volúmenes.

Usar siempre los dos archivos explícitos en el VPS. Así no se carga automáticamente
el viejo `docker-compose.override.yml` que omitía el entrypoint. Se puede definir
este atajo en la sesión Bash, estando dentro de `/opt/caramia`:

```bash
dc() { docker compose -f docker-compose.yml -f docker-compose.vps.yml "$@"; }
```

Si cambió `POSTGRES_PASSWORD`, sincronizar primero la contraseña del rol existente
mediante `\password`, como explica CONFIGURACION.md. Cambiar `.env` no cambia el rol.

## 3. Inicializar la base nueva sin publicar los puertos

Después de sincronizar las credenciales y reconstruir:

```bash
dc build
dc up -d db redis
dc run --rm odoo odoo -c /etc/odoo/odoo.conf -i base,caramia_agent,caramia_costos,caramia_customer,caramia_employee,caramia_facturacion,caramia_login,caramia_nav,caramia_production,caramia_references,caramia_tracking,web_company_color,web_responsive --without-demo=all --stop-after-init --no-http
```

Esperar a que termine sin errores. Este comando es para la instalación inicial;
no ejecutarlo como migración sobre una base existente sin revisar los cambios.
La configuración ya selecciona la base mediante `ODOO_DB_NAME`.

La carpeta local `caramia_wsp` no contiene un manifest instalable, por lo que no se
incluye en esta instalación. El webhook de WhatsApp se ejecuta en FastAPI y utiliza
las acciones de `caramia_agent`; el aviso de la base local antigua se revisa por separado.

Configurar el usuario de acceso antes de arrancar el servicio público:

```bash
dc run --rm odoo odoo shell -c /etc/odoo/odoo.conf --no-http
```

En la consola Python de Odoo, ejecutar:

```python
from getpass import getpass
login = input("Correo o usuario administrador: ").strip()
password = getpass("Contraseña definitiva: ")
confirmation = getpass("Repetir contraseña: ")
assert login and len(password) >= 16 and password == confirmation, "Revisa usuario y contraseña"
env.ref('base.user_admin').write({'login': login, 'password': password})
env.cr.commit()
del password, confirmation
exit()
```

Este usuario es para iniciar sesión. `ODOO_ADMIN_PASSWORD` solo sirve para la gestión
de bases y no reemplaza esta contraseña.

## 4. Publicar y probar

Confirmar que el DNS apunta a `187.4.221.198`, y permitir TCP 80 y 443 en el firewall
del VPS, conservando el acceso SSH. No abrir 5432, 6379, 8090 ni 8095.

```bash
dc up -d
dc ps
dc logs --tail=100 odoo fastapi_ai caddy
```

Configurar en Meta el callback `https://erp.caramiashoe.com/webhook`, el mismo
`WHATSAPP_VERIFY_TOKEN` del `.env`, y la suscripción a los eventos de mensajes.
Confirmar que las credenciales y el número de WhatsApp siguen habilitados en Meta.

Comprobar en orden: HTTPS e inicio de sesión; módulos y creación de registros;
adjuntos e informes PDF; chat IA y confirmación de acciones; voz; verificación del
webhook y un mensaje real de WhatsApp con respuesta. Las pruebas unitarias no
reemplazan estas comprobaciones con los servicios reales.

## Referencias

- [Caddy: proxy inverso](https://caddyserver.com/docs/caddyfile/directives/reverse_proxy)
- [Compose: quitar puertos heredados](https://docs.docker.com/reference/compose-file/merge/)
- [Meta: validación de firmas](https://developers.facebook.com/docs/graph-api/webhooks/getting-started/)
