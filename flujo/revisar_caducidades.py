import csv
import re
import unicodedata
import os
import smtplib
import urllib.parse
import urllib.request
from datetime import date, datetime
from email.message import EmailMessage
from pathlib import Path

from bd_medicamentos import RUTA_DB_DEFAULT, obtener_lotes_activos


def _normalizar_encabezado(clave: str | None) -> str:
    texto = (clave or "").strip().lower()
    texto = "".join(
        ch for ch in unicodedata.normalize("NFD", texto)
        if unicodedata.category(ch) != "Mn"
    )
    texto = re.sub(r"[^a-z0-9]+", "_", texto).strip("_")
    alias = {
        "fecha_de_caducidad": "fecha_caducidad",
        "caducidad": "fecha_caducidad",
        "fecha_vencimiento": "fecha_caducidad",
        "cant": "cantidad",
        "unidades": "cantidad",
        "no_lote": "lote",
        "num_lote": "lote",
        "numero_de_lote": "lote",
        "medicamento": "producto",
        "nombre_producto": "producto",
    }
    return alias.get(texto, texto)


def _parsear_fecha(valor: str) -> date:
    txt = (valor or "").strip()
    if not txt:
        raise ValueError("Fecha de caducidad vacía")
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(txt, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Fecha de caducidad inválida ('{txt}'); usa AAAA-MM-DD o DD/MM/AAAA")


def _parsear_cantidad(valor: object) -> int:
    txt = str(valor if valor is not None else "").strip()
    if not txt:
        raise ValueError("Cantidad vacía")
    try:
        cantidad = int(txt)
    except ValueError as err:
        raise ValueError(f"Cantidad inválida ('{txt}'); debe ser un número entero") from err
    if cantidad < 0:
        raise ValueError(f"Cantidad negativa ({cantidad})")
    return cantidad


def _validar_registro(
    producto: str,
    lote: str,
    caducidad_txt: str,
    cantidad_raw: object,
    vistos: set[tuple[str, str]] | None = None,
) -> tuple[date, int]:
    if not producto or not lote:
        raise ValueError("Producto o lote vacío")
    if vistos is not None:
        clave_duplicado = (producto.casefold(), lote.casefold())
        if clave_duplicado in vistos:
            raise ValueError(f"Producto y lote repetidos ({producto} / {lote})")
    fecha_cad = _parsear_fecha(caducidad_txt)
    cantidad = _parsear_cantidad(cantidad_raw)
    if vistos is not None:
        vistos.add((producto.casefold(), lote.casefold()))
    return fecha_cad, cantidad


def _clasificar_lotes(registros_raw: list[dict], fecha_referencia: date, errores_previos: list[str] | None = None) -> dict:
    resultados = {
        "vencidos": [],
        "devolucion_30": [],
        "promocion_60": [],
        "vigentes": [],
        "errores": list(errores_previos or []),
    }

    vistos: set[tuple[str, str]] = set()

    for item in registros_raw:
        producto = (item.get("producto") or "").strip()
        lote = (item.get("lote") or "").strip()
        caducidad_txt = (item.get("fecha_caducidad") or "").strip()
        cantidad_raw = item.get("cantidad", "")
        principio_activo = (item.get("principio_activo") or "").strip()
        presentacion = (item.get("presentacion") or "").strip()
        proveedor = (item.get("proveedor") or "").strip()
        codigo_barras = (item.get("codigo_barras") or "").strip()
        origen = (item.get("origen_registro") or "").strip()
        fila_label = item.get("fila_label") or f"{producto or 'SIN_PRODUCTO'} / {lote or 'SIN_LOTE'}"

        try:
            fecha_cad, cantidad = _validar_registro(producto, lote, caducidad_txt, cantidad_raw, vistos)
        except ValueError as err:
            resultados["errores"].append(f"{fila_label}: {err}")
            continue

        dias_restantes = (fecha_cad - fecha_referencia).days
        registro = {
            "producto": producto,
            "lote": lote,
            "fecha_caducidad": fecha_cad.isoformat(),
            "cantidad": cantidad,
            "dias_restantes": dias_restantes,
            "principio_activo": principio_activo,
            "presentacion": presentacion,
            "proveedor": proveedor,
            "codigo_barras": codigo_barras,
            "origen_registro": origen,
        }

        if dias_restantes < 0:
            resultados["vencidos"].append(registro)
        elif dias_restantes <= 30:
            resultados["devolucion_30"].append(registro)
        elif dias_restantes <= 60:
            resultados["promocion_60"].append(registro)
        else:
            resultados["vigentes"].append(registro)

    return resultados


def _leer_csv_robusto(ruta_csv: Path) -> tuple[list[dict], list[str]]:
    raw_bytes = ruta_csv.read_bytes()
    texto = None
    for enc in ("utf-8-sig", "utf-8", "cp1252", "latin-1"):
        try:
            texto = raw_bytes.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    if texto is None:
        texto = raw_bytes.decode("utf-8", errors="replace")

    lineas_no_vacias = [ln for ln in texto.splitlines() if ln.strip()]
    if not lineas_no_vacias:
        return [], []

    primera = lineas_no_vacias[0]
    delimitador = ";" if primera.count(";") > primera.count(",") else ","

    lector = csv.DictReader(lineas_no_vacias, delimiter=delimitador)
    registros_csv = []
    errores_csv = []

    for num_fila, fila in enumerate(lector, start=2):
        extras = [x for x in (fila.pop(None, None) or []) if str(x).strip()]
        fila_limpia = {}
        for k, v in fila.items():
            clave = _normalizar_encabezado(k)
            if not clave:
                continue
            if isinstance(v, list):
                val = " | ".join(str(x).strip() for x in v if str(x).strip())
            else:
                val = (v or "").strip()
            fila_limpia[clave] = val

        producto = fila_limpia.get("producto", "")
        lote = fila_limpia.get("lote", "")
        caducidad_txt = fila_limpia.get("fecha_caducidad", "")
        cantidad_txt = fila_limpia.get("cantidad", "")
        etiqueta = f"Fila {num_fila} ({producto or 'SIN_PRODUCTO'} / {lote or 'SIN_LOTE'})"

        try:
            if extras:
                raise ValueError(f"Columnas o datos extra en la fila ({', '.join(str(x).strip() for x in extras)})")
            fecha_cad, cantidad = _validar_registro(producto, lote, caducidad_txt, cantidad_txt)
            registros_csv.append(
                {
                    "producto": producto,
                    "lote": lote,
                    "fecha_caducidad": fecha_cad.isoformat(),
                    "cantidad": cantidad,
                    "principio_activo": fila_limpia.get("principio_activo", ""),
                    "presentacion": fila_limpia.get("presentacion", ""),
                    "proveedor": fila_limpia.get("proveedor", ""),
                    "codigo_barras": fila_limpia.get("codigo_barras", ""),
                    "origen_registro": "CSV",
                    "fila_label": etiqueta,
                }
            )
        except ValueError as err:
            errores_csv.append(f"{etiqueta}: {err}")

    return registros_csv, errores_csv


def revisar_lotes(ruta_csv: Path, fecha_referencia: date, ruta_db: Path = RUTA_DB_DEFAULT) -> dict:
    if not ruta_csv or not ruta_csv.exists():
        lotes_bd = obtener_lotes_activos(ruta_db)
        if lotes_bd:
            return _clasificar_lotes(lotes_bd, fecha_referencia)
        return _clasificar_lotes(
            [],
            fecha_referencia,
            [f"No se encontró el archivo de inventario '{ruta_csv}' ni hay lotes activos en '{ruta_db}'."],
        )

    registros_csv, errores_csv = _leer_csv_robusto(ruta_csv)
    return _clasificar_lotes(registros_csv, fecha_referencia, errores_csv)


def _formatear_detalle_extra(item: dict) -> str:
    extras = []
    if item.get("presentacion"):
        extras.append(item["presentacion"])
    if item.get("proveedor"):
        extras.append(f"Prov: {item['proveedor']}")
    if item.get("codigo_barras"):
        extras.append(f"CB: {item['codigo_barras']}")
    return f" ({' | '.join(extras)})" if extras else ""


def construir_reporte(resultados: dict, fecha_referencia: date) -> str:
    n_dev = len(resultados["devolucion_30"])
    n_promo = len(resultados["promocion_60"])
    n_venc = len(resultados["vencidos"])
    n_vig = len(resultados["vigentes"])
    n_err = len(resultados["errores"])

    lineas = [
        "🏥 *FARMA-SYS | Agenda Diaria de Caducidades*",
        f"📅 *Fecha de revisión:* `{fecha_referencia.isoformat()}`",
        "¡Hola equipo! 👋 Aquí está el tablero del día para coordinar surtido, promociones y bajas sin enredos.",
        "",
        "📋 *MENÚ RÁPIDO DE TAREAS DEL DÍA*",
        f"• *1️⃣ Devolver a proveedor (≤ 30 días):* {n_dev} lote(s)",
        f"• *2️⃣ Poner en promoción (31 a 60 días):* {n_promo} lote(s)",
        f"• *3️⃣ Retirar por vencimiento (< 0 días):* {n_venc} lote(s)",
        f"• *✅ Vigentes sin urgencia (> 60 días):* {n_vig} lote(s)",
    ]
    if n_err:
        lineas.append(f"• *⚠️ Revisar datos con error:* {n_err} registro(s)")

    lineas.extend([
        "",
        "━━━━━━━━━━━━━━━━━━━━",
        f"*1️⃣ DEVOLUCIÓN A PROVEEDOR* ({n_dev})",
        "_Acción sugerida: aparta el lote y gestiona cambio o devolución antes de vencer._",
    ])
    if resultados["devolucion_30"]:
        for item in resultados["devolucion_30"]:
            extra = _formatear_detalle_extra(item)
            lineas.append(
                f"  • *{item['producto']}*{extra} — Lote `{item['lote']}`\n"
                f"    Caduca: `{item['fecha_caducidad']}` (quedan *{item['dias_restantes']} días*) | Cant: *{item['cantidad']}*"
            )
    else:
        lineas.append("  _Sin lotes en este rango por hoy._")

    lineas.extend([
        "",
        "━━━━━━━━━━━━━━━━━━━━",
        f"*2️⃣ MARCAR PARA PROMOCIÓN* ({n_promo})",
        "_Acción sugerida: prioriza su salida en mostrador o en ofertas controladas._",
    ])
    if resultados["promocion_60"]:
        for item in resultados["promocion_60"]:
            extra = _formatear_detalle_extra(item)
            lineas.append(
                f"  • *{item['producto']}*{extra} — Lote `{item['lote']}`\n"
                f"    Caduca: `{item['fecha_caducidad']}` (quedan *{item['dias_restantes']} días*) | Cant: *{item['cantidad']}*"
            )
    else:
        lineas.append("  _Sin lotes en este rango por hoy._")

    lineas.extend([
        "",
        "━━━━━━━━━━━━━━━━━━━━",
        f"*3️⃣ LOTES YA VENCIDOS* ({n_venc})",
        "_Acción obligatoria: retira del área de venta y registra la baja conforme a protocolo._",
    ])
    if resultados["vencidos"]:
        for item in resultados["vencidos"]:
            extra = _formatear_detalle_extra(item)
            lineas.append(
                f"  • *{item['producto']}*{extra} — Lote `{item['lote']}`\n"
                f"    Caducó el `{item['fecha_caducidad']}` | Cant: *{item['cantidad']}*"
            )
    else:
        lineas.append("  _¡Ningún lote vencido! Todo en orden por ese lado._")

    if resultados["errores"]:
        lineas.extend([
            "",
            "━━━━━━━━━━━━━━━━━━━━",
            f"*⚠️ REGISTROS CON ERROR OMITIDOS* ({n_err})",
            "_El resto de lotes sí se revisó. Corrige estos datos (fecha en formato AAAA-MM-DD):_",
        ])
        for err in resultados["errores"]:
            lineas.append(f"  • `{err}`")

    lineas.extend([
        "",
        "━━━━━━━━━━━━━━━━━━━━",
        "💡 *Guía rápida para el equipo:*",
        "• *≤ 30 días:* trámite con proveedor o cambio antes del límite.",
        "• *31–60 días:* rotación prioritaria para evitar merma.",
        "• *Ya vencido:* fuera de existencia activa de inmediato.",
        "• *Alta de lotes:* se guardan en la base `farmasys.db` (y a futuro podrás registrar también por foto).",
    ])

    return "\n".join(lineas)


def _fragmentar_mensaje(texto: str, limite: int = 3800) -> list[str]:
    if len(texto) <= limite:
        return [texto]
    partes: list[str] = []
    actual: list[str] = []
    largo_actual = 0

    for linea in texto.splitlines(keepends=True):
        if len(linea) > limite:
            if actual:
                partes.append("".join(actual))
                actual = []
                largo_actual = 0
            for idx in range(0, len(linea), limite):
                partes.append(linea[idx : idx + limite])
            continue

        if largo_actual + len(linea) > limite and actual:
            partes.append("".join(actual))
            actual = [linea]
            largo_actual = len(linea)
        else:
            actual.append(linea)
            largo_actual += len(linea)

    if actual:
        partes.append("".join(actual))
    return partes


def _enviar_parte_telegram(url: str, chat_id: str, parte: str) -> bool:
    payload = {"chat_id": chat_id, "text": parte, "parse_mode": "Markdown"}
    data = urllib.parse.urlencode(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return 200 <= resp.status < 300
    except urllib.error.HTTPError:
        try:
            payload_plano = {"chat_id": chat_id, "text": parte}
            data_plano = urllib.parse.urlencode(payload_plano).encode("utf-8")
            req_plano = urllib.request.Request(url, data=data_plano, method="POST")
            with urllib.request.urlopen(req_plano, timeout=15) as resp:
                return 200 <= resp.status < 300
        except (urllib.error.URLError, TimeoutError, OSError) as err:
            print(f"[AVISO] Error enviando parte a Telegram (texto plano): {err}")
            return False
    except (urllib.error.URLError, TimeoutError, OSError) as err:
        print(f"[AVISO] Error enviando parte a Telegram: {err}")
        return False


def enviar_telegram(reporte: str) -> bool:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    partes = _fragmentar_mensaje(reporte, limite=3800)
    exito_total = True
    for idx, parte in enumerate(partes, start=1):
        encabezado = f"*(Parte {idx}/{len(partes)})*\n" if len(partes) > 1 else ""
        if not _enviar_parte_telegram(url, chat_id, encabezado + parte):
            exito_total = False
    return exito_total


def enviar_correo(reporte: str, fecha_referencia: date) -> bool:
    host = os.getenv("SMTP_HOST", "").strip()
    port_raw = os.getenv("SMTP_PORT", "587").strip()
    user = os.getenv("SMTP_USER", "").strip()
    password = os.getenv("SMTP_PASS", "").strip()
    destinatario = os.getenv("REPORTE_EMAIL_TO", "").strip()

    if not all([host, user, password, destinatario]):
        return False

    msg = EmailMessage()
    msg["Subject"] = f"FarmaSys - Agenda diaria de caducidades ({fecha_referencia.isoformat()})"
    msg["From"] = user
    msg["To"] = destinatario
    msg.set_content(reporte)

    try:
        port = int(port_raw or "587")
    except ValueError:
        print(f"[AVISO] SMTP_PORT inválido ('{port_raw}'), usando 587.")
        port = 587

    try:
        with smtplib.SMTP(host, port, timeout=20) as server:
            server.starttls()
            server.login(user, password)
            server.send_message(msg)
        return True
    except (smtplib.SMTPException, TimeoutError, OSError) as err:
        print(f"[AVISO] Error enviando correo SMTP: {err}")
        return False


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    ruta_csv = Path(os.getenv("RUTA_LOTES", base_dir / "lotes.csv"))
    ruta_db = Path(os.getenv("RUTA_DB", base_dir / "farmasys.db"))
    fecha_env = os.getenv("FECHA_REFERENCIA", "").strip()
    hoy = date.today()
    if fecha_env:
        try:
            hoy = datetime.strptime(fecha_env, "%Y-%m-%d").date()
        except ValueError:
            print(f"[AVISO] FECHA_REFERENCIA inválida ('{fecha_env}'), usando fecha actual {hoy.isoformat()}.")

    resultados = revisar_lotes(ruta_csv, hoy, ruta_db)
    reporte = construir_reporte(resultados, hoy)
    print(reporte)

    enviado_tg = enviar_telegram(reporte)
    enviado_mail = enviar_correo(reporte, hoy)

    if not enviado_tg and not enviado_mail:
        print("\n[INFO] Reporte mostrado en consola (sin secretos de Telegram/SMTP configurados).")
    else:
        print(f"\n[INFO] Notificaciones enviadas -> Telegram: {enviado_tg} | Correo: {enviado_mail}")


if __name__ == "__main__":
    main()
