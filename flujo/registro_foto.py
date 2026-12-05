from datetime import datetime
from pathlib import Path
import re

from bd_medicamentos import RUTA_DB_DEFAULT, guardar_medicamento


def normalizar_fecha_caducidad(valor: str) -> str | None:
    """Intenta convertir formatos comunes (AAAA-MM-DD, DD/MM/AAAA, MM/AAAA) a AAAA-MM-DD."""
    txt = (valor or "").strip()
    if not txt:
        return None

    formatos = ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%Y/%m/%d")
    for fmt in formatos:
        try:
            return datetime.strptime(txt, fmt).date().isoformat()
        except ValueError:
            continue

    # Formato mes/año tipo 12/2027 o 12-2027 -> último día del mes o día 01 según regla; aquí usamos día 01 si es mes/año
    m = re.fullmatch(r"(\d{1,2})[/-](\d{4})", txt)
    if m:
        mes = int(m.group(1))
        anio = int(m.group(2))
        if 1 <= mes <= 12:
            return f"{anio:04d}-{mes:02d}-01"

    return None


def preparar_borrador_desde_datos(datos_extraidos: dict) -> dict:
    """Valida y arma un borrador legible para confirmar antes de guardar en SQLite."""
    producto = (datos_extraidos.get("producto") or "").strip()
    lote = (datos_extraidos.get("lote") or "").strip()
    fecha_raw = (datos_extraidos.get("fecha_caducidad") or "").strip()
    fecha_iso = normalizar_fecha_caducidad(fecha_raw)

    cantidad_raw = datos_extraidos.get("cantidad", 1)
    try:
        cantidad = int(cantidad_raw)
        cantidad_valida = cantidad >= 0
    except (TypeError, ValueError):
        cantidad = 0
        cantidad_valida = False

    observaciones = []
    if not producto:
        observaciones.append("Falta detectar el nombre del producto.")
    if not lote:
        observaciones.append("Falta detectar el número de lote.")
    if not fecha_iso:
        observaciones.append(f"Fecha de caducidad no clara ('{fecha_raw}'). Usa AAAA-MM-DD.")
    if not cantidad_valida:
        observaciones.append("Cantidad inválida.")

    return {
        "borrador": {
            "producto": producto,
            "principio_activo": (datos_extraidos.get("principio_activo") or "").strip(),
            "presentacion": (datos_extraidos.get("presentacion") or "").strip(),
            "codigo_barras": (datos_extraidos.get("codigo_barras") or "").strip(),
            "proveedor": (datos_extraidos.get("proveedor") or "").strip(),
            "lote": lote,
            "fecha_caducidad": fecha_iso or fecha_raw,
            "cantidad": cantidad,
            "origen_registro": "FOTO",
        },
        "listo_para_guardar": len(observaciones) == 0,
        "observaciones": observaciones,
    }


def confirmar_y_guardar_foto(borrador: dict, ruta_db: Path = RUTA_DB_DEFAULT) -> int:
    """Guarda el borrador confirmado en farmasys.db con origen FOTO."""
    estado_borrador = preparar_borrador_desde_datos(borrador)
    if not estado_borrador["listo_para_guardar"]:
        raise ValueError("Borrador incompleto: " + " | ".join(estado_borrador["observaciones"]))

    b = estado_borrador["borrador"]
    return guardar_medicamento(
        producto=b["producto"],
        principio_activo=b["principio_activo"],
        presentacion=b["presentacion"],
        codigo_barras=b["codigo_barras"],
        proveedor=b["proveedor"],
        lote=b["lote"],
        fecha_caducidad=b["fecha_caducidad"],
        cantidad=b["cantidad"],
        origen_registro="FOTO",
        ruta_db=ruta_db,
    )


if __name__ == "__main__":
    # Ejemplo de prueba con datos simulados de una foto de caja
    ejemplo_ocr = {
        "producto": "Naproxeno 250mg",
        "principio_activo": "Naproxeno sódico",
        "presentacion": "Caja con 30 tabletas",
        "codigo_barras": "7501234567890",
        "proveedor": "Distribuidora Norte",
        "lote": "LOTE-F9",
        "fecha_caducidad": "15/02/2027",
        "cantidad": 18,
    }
    prep = preparar_borrador_desde_datos(ejemplo_ocr)
    print("Borrador preparado:", prep)
    if prep["listo_para_guardar"]:
        med_id = confirmar_y_guardar_foto(prep["borrador"])
        print("Guardado en BD con ID:", med_id)
