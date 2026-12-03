"""Cómputo de plazos de presentación con festivos nacionales y autonómicos (invierno 2026-2027).

Fuente de los festivos: resolución de la Dirección General de Trabajo (BOE 28/10/2025) y su traslado del
Día de la Constitución (domingo 6/12/2026) al lunes 7/12 en las comunidades que lo han acordado.
Reglas (Ley 39/2015, art. 30): los plazos en días hábiles excluyen sábados, domingos y festivos; el plazo
empieza el día siguiente a la publicación; si el último día es inhábil se pasa al siguiente hábil.
No se contemplan festivos locales (no constan en el XML)."""
from datetime import date, timedelta

NACIONALES = {date(2026, 11, 1): "Todos los Santos", date(2026, 12, 8): "Inmaculada Concepción",
              date(2026, 12, 25): "Navidad", date(2027, 1, 1): "Año Nuevo", date(2027, 1, 6): "Reyes"}
_LUNES_7 = "Día de la Constitución (traslado al lunes)"
AUTONOMICOS = {
    "Andalucía": {date(2026, 12, 7): _LUNES_7}, "Aragón": {date(2026, 12, 7): _LUNES_7},
    "Asturias": {date(2026, 12, 7): _LUNES_7}, "Cantabria": {date(2026, 12, 7): _LUNES_7},
    "Castilla y León": {date(2026, 12, 7): _LUNES_7}, "Extremadura": {date(2026, 12, 7): _LUNES_7},
    "Madrid": {date(2026, 12, 7): _LUNES_7}, "Murcia": {date(2026, 12, 7): _LUNES_7},
    "La Rioja": {date(2026, 12, 7): _LUNES_7}, "Melilla": {date(2026, 12, 7): _LUNES_7},
    "Navarra": {date(2026, 12, 3): "San Francisco Javier"},
    "Cataluña": {date(2026, 12, 26): "San Esteban"}, "Baleares": {date(2026, 12, 26): "San Esteban"},
}
NUTS2CCAA = {"ES11": "Galicia", "ES12": "Asturias", "ES13": "Cantabria", "ES21": "País Vasco", "ES22": "Navarra",
             "ES23": "La Rioja", "ES24": "Aragón", "ES30": "Madrid", "ES41": "Castilla y León",
             "ES42": "Castilla-La Mancha", "ES43": "Extremadura", "ES51": "Cataluña", "ES52": "C. Valenciana",
             "ES53": "Baleares", "ES61": "Andalucía", "ES62": "Murcia", "ES63": "Ceuta", "ES64": "Melilla",
             "ES70": "Canarias"}


def ccaa_de(nuts):
    return NUTS2CCAA.get((nuts or "")[:4])


def festivos(ccaa):
    return {**NACIONALES, **AUTONOMICOS.get(ccaa, {})}


def inhabil(d, ccaa):
    return d.weekday() >= 5 or d in festivos(ccaa)


def fin_plazo(publicacion: date, n: int, tipo: str, ccaa=None):
    """Devuelve (fecha_fin, festivos_aplicados). tipo: 'naturales' | 'habiles'."""
    fest = festivos(ccaa)
    aplicados, d, cuenta = [], publicacion, 0
    while cuenta < n:
        d += timedelta(days=1)
        if tipo == "habiles":
            if inhabil(d, ccaa):
                if d in fest:
                    aplicados.append(f"{d.isoformat()} {fest[d]}")
                continue
        cuenta += 1
    while inhabil(d, ccaa):  # último día inhábil -> siguiente hábil
        if d in fest:
            aplicados.append(f"{d.isoformat()} {fest[d]}")
        d += timedelta(days=1)
    return d, aplicados


if __name__ == "__main__":
    import sys
    pub, n, tipo = date.fromisoformat(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
    print(fin_plazo(pub, n, tipo, sys.argv[4] if len(sys.argv) > 4 else None))
