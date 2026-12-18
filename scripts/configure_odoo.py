"""Generate the private Odoo configuration from a public template and environment."""

import configparser
import os
from pathlib import Path
import re
import sys


def render_config(template, destination, environment):
    values = {}
    for name in ("DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD", "ADMIN_PASSWD", "AGENT_SECRET"):
        value = environment.get(name, "")
        if not value or value != value.strip() or any(c in value for c in "\r\n\0"):
            raise ValueError(f"{name} debe tener un valor no vacio, sin saltos de linea ni espacios exteriores")
        values[name] = value

    config = configparser.ConfigParser(interpolation=None)
    with Path(template).open(encoding="utf-8") as source:
        config.read_file(source)
    options = config["options"]
    for option, variable in {
        "db_host": "DB_HOST", "db_port": "DB_PORT", "db_name": "DB_NAME",
        "db_user": "DB_USER", "db_password": "DB_PASSWORD", "admin_passwd": "ADMIN_PASSWD",
    }.items():
        options[option] = values[variable]
    options["dbfilter"] = "^" + re.escape(values["DB_NAME"]) + "$"

    # Restrict permissions before writing credentials, including on an existing file.
    destination = Path(destination)
    descriptor = os.open(destination, os.O_WRONLY | os.O_CREAT, 0o600)
    with os.fdopen(descriptor, "w", encoding="utf-8") as output:
        destination.chmod(0o600)
        output.truncate(0)
        config.write(output)


if __name__ == "__main__":
    try:
        render_config("/etc/odoo/odoo.conf.template", "/etc/odoo/odoo.conf", os.environ)
    except (ValueError, OSError, configparser.Error) as error:
        # Never print parser exceptions, which may contain credentials.
        if isinstance(error, ValueError):
            print(f"Configuracion de Odoo: {error}", file=sys.stderr)
        else:
            print("No se pudo generar la configuracion privada de Odoo.", file=sys.stderr)
        sys.exit(1)
