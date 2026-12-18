"""Present Odoo results even when the AI provider is unavailable."""

import json


def formatear_resultado_odoo(resultado):
    text = str(resultado)
    prefix = "Datos crudos de Odoo:"
    if not text.startswith(prefix):
        # Preserve errors, confirmation requests and action results as returned by Odoo.
        return text
    try:
        records = json.loads(text[len(prefix):].strip())
    except (ValueError, TypeError):
        return text[len(prefix):].strip()
    if not isinstance(records, list) or not all(isinstance(row, dict) for row in records):
        return text[len(prefix):].strip()
    if not records:
        return "No se encontraron registros."
    lines = []
    for row in records:
        fields = []
        for key, value in row.items():
            if value is None or value is False or value == "":
                value = "Sin registrar"
            fields.append(f"{key.replace('_', ' ').capitalize()}: {value}")
        lines.append("• " + "; ".join(fields))
    return "Estos son los datos consultados en Odoo:\n" + "\n".join(lines)
