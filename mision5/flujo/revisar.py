"""Lee el inventario de lotes de la farmacia (RF1)."""

import csv
from datetime import datetime, timedelta, timezone

INVENTARIO = "datos/inventario.csv"
HORA_CENTRO_MEXICO = timezone(timedelta(hours=-6))


def leer_inventario(ruta):
    """Devuelve una lista con un diccionario por cada fila del CSV."""
    with open(ruta, newline="", encoding="utf-8-sig") as archivo:
        return list(csv.DictReader(archivo))


def main():
    hoy = datetime.now(HORA_CENTRO_MEXICO).date()
    lotes = leer_inventario(INVENTARIO)
    print(f"Fecha de revisión: {hoy:%d/%m/%Y}")
    print(f"Lotes leídos: {len(lotes)}")


if __name__ == "__main__":
    main()
