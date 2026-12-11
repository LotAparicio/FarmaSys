import csv
import re
import sys
import unicodedata
import os
import smtplib
import urllib.error
import urllib.parse
import urllib.request
from datetime import date, datetime
from email.message import EmailMessage
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

ZONA_HORARIA = "America/Mexico_City"
SIN_PROVEEDOR = "Sin proveedor asignado"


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


def revisar_lotes(ruta_csv: Path, fecha_referencia: date) -> dict:
    """Única fuente de datos: el inventario CSV del repositorio (flujo/lotes.csv)."""
    if not ruta_csv or not ruta_csv.exists():
        resultados = _clasificar_lotes(
            [],
            fecha_referencia,
            [f"No se encontró el archivo de inventario '{ruta_csv}'."],
        )
        resultados["inventario_encontrado"] = False
        return resultados

    registros_csv, errores_csv = _leer_csv_robusto(ruta_csv)
    inventario_con_datos = bool(registros_csv or errores_csv)
    if not inventario_con_datos:
        errores_csv = [f"El archivo de inventario '{ruta_csv.name}' está vacío: no tiene lotes que revisar."]
    resultados = _clasificar_lotes(registros_csv, fecha_referencia, errores_csv)
    resultados["inventario_encontrado"] = inventario_con_datos
    return resultados


def agrupar_devoluciones_por_proveedor(resultados: dict) -> dict[str, list[dict]]:
    """Junta los lotes de devolución (0 a 30 días) por proveedor."""
    grupos: dict[str, list[dict]] = {}
    for item in resultados["devolucion_30"]:
        proveedor = item.get("proveedor") or SIN_PROVEEDOR
        grupos.setdefault(proveedor, []).append(item)
    return grupos


def construir_reporte_proveedor(proveedor: str, lotes: list[dict], fecha_referencia: date) -> str:
    """Mensaje para UN proveedor: solo incluye sus propios lotes a devolver."""
    total_piezas = sum(item["cantidad"] for item in lotes)
    lineas = [
        "📦 *FARMA-SYS | Aviso de devolución a proveedor*",
        f"*Para:* {proveedor} (contacto de prueba)",
        f"📅 *Fecha de revisión:* `{fecha_referencia.isoformat()}`",
        "",
        f"La farmacia tiene *{len(lotes)} lote(s)* ({total_piezas} piezas) de su surtido que caducan en 30 días o menos "
        "y solicita su devolución o cambio:",
        "",
    ]
    for item in lotes:
        lineas.append(
            f"  • *{item['producto']}* — Lote `{item['lote']}`\n"
            f"    Caduca: `{item['fecha_caducidad']}` (quedan *{item['dias_restantes']} días*) | Cant: *{item['cantidad']}*"
        )
    lineas.extend([
        "",
        "_Mensaje automático de FarmaSys. Por favor confirme la recolección con el encargado de la farmacia._",
    ])
    return "\n".join(lineas)


def _formatear_detalle_extra(item: dict) -> str:
    extras = []
    if item.get("presentacion"):
        extras.append(item["presentacion"])
    if item.get("proveedor"):
        extras.append(f"Prov: {item['proveedor']}")
    if item.get("codigo_barras"):
        extras.append(f"CB: {item['codigo_barras']}")
    return f" ({' | '.join(extras)})" if extras else ""


def construir_reporte(resultados: dict, fecha_referencia: date, avisos_proveedor: dict | None = None) -> str:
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
        "_Acción sugerida: aparta el lote; cada proveedor recibe su propio aviso de devolución._",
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

    if avisos_proveedor:
        lineas.extend([
            "",
            "━━━━━━━━━━━━━━━━━━━━",
            "*📨 AVISOS DE DEVOLUCIÓN A PROVEEDORES*",
        ])
        for proveedor, estado in avisos_proveedor.items():
            if proveedor == SIN_PROVEEDOR:
                lineas.append(
                    f"  • ⚠️ *{estado['lotes']} lote(s) sin proveedor en el inventario:* no se pudo avisar; "
                    "agrega la columna `proveedor` en `flujo/lotes.csv`."
                )
            elif estado["enviado"]:
                lineas.append(f"  • ✅ *{proveedor}:* aviso enviado ({estado['lotes']} lote(s))")
            else:
                lineas.append(f"  • ❌ *{proveedor}:* el aviso NO se pudo enviar ({estado['lotes']} lote(s))")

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
        "• *≤ 30 días:* cada proveedor recibe su aviso automático (ver sección 📨); aparta el lote para su recolección.",
        "• *31–60 días:* rotación prioritaria para evitar merma.",
        "• *Ya vencido:* fuera de existencia activa de inmediato.",
        "• *Alta de lotes:* agrega la fila en `flujo/lotes.csv` (con su proveedor) y súbela con un commit; aparece en el reporte siguiente.",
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


def enviar_telegram(reporte: str, chat_id: str | None = None) -> bool:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if chat_id is None:
        chat_id = os.getenv("TELEGRAM_CHAT_ID", "")
    chat_id = chat_id.strip()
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


def enviar_correo(reporte: str, asunto: str, destinatario: str) -> bool:
    host = os.getenv("SMTP_HOST", "").strip()
    port_raw = os.getenv("SMTP_PORT", "587").strip()
    user = os.getenv("SMTP_USER", "").strip()
    password = os.getenv("SMTP_PASS", "").strip()
    destinatario = (destinatario or "").strip()

    if not all([host, user, password, destinatario]):
        return False

    msg = EmailMessage()
    msg["Subject"] = asunto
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


def _fecha_de_hoy() -> date:
    """Fecha local de la farmacia (México), no la del servidor de GitHub (UTC)."""
    try:
        return datetime.now(ZoneInfo(ZONA_HORARIA)).date()
    except ZoneInfoNotFoundError:
        return date.today()


def avisar_proveedores(grupos: dict[str, list[dict]], fecha_referencia: date) -> dict:
    """Envía a cada proveedor solo sus lotes. Devuelve el estado real de cada envío."""
    # Contactos de PRUEBA (ficticios): se leen de GitHub Secrets, nunca del código ni del CSV.
    # Si no existe un chat propio para proveedores, se usa el chat de prueba del encargado.
    chat_proveedor = os.getenv("TELEGRAM_CHAT_PROVEEDOR", "").strip() or os.getenv("TELEGRAM_CHAT_ID", "").strip()
    correo_proveedor = os.getenv("CORREO_PROVEEDOR_PRUEBA", "").strip()

    estados: dict[str, dict] = {}
    for proveedor, lotes in grupos.items():
        if proveedor == SIN_PROVEEDOR:
            estados[proveedor] = {"lotes": len(lotes), "enviado": False}
            continue
        aviso = construir_reporte_proveedor(proveedor, lotes, fecha_referencia)
        print("\n" + aviso)
        enviado_tg = enviar_telegram(aviso, chat_proveedor)
        asunto = f"FarmaSys - Devolución de lotes para {proveedor} ({fecha_referencia.isoformat()})"
        enviado_mail = enviar_correo(aviso, asunto, correo_proveedor)
        estados[proveedor] = {"lotes": len(lotes), "enviado": enviado_tg or enviado_mail}
        print(f"[INFO] Aviso a proveedor '{proveedor}' -> Telegram: {enviado_tg} | Correo: {enviado_mail}")
    return estados


def main() -> int:
    base_dir = Path(__file__).resolve().parent
    ruta_csv = Path(os.getenv("RUTA_LOTES", "").strip() or base_dir / "lotes.csv")
    fecha_env = os.getenv("FECHA_REFERENCIA", "").strip()
    hoy = _fecha_de_hoy()
    if fecha_env:
        try:
            hoy = datetime.strptime(fecha_env, "%Y-%m-%d").date()
        except ValueError:
            print(f"[AVISO] FECHA_REFERENCIA inválida ('{fecha_env}'), usando fecha actual {hoy.isoformat()}.")

    resultados = revisar_lotes(ruta_csv, hoy)

    # 1) Un aviso por proveedor con sus lotes de devolución (0 a 30 días).
    grupos = agrupar_devoluciones_por_proveedor(resultados)
    avisos_proveedor = avisar_proveedores(grupos, hoy)

    # 2) Reporte consolidado al encargado, con el estado de cada aviso a proveedor.
    reporte = construir_reporte(resultados, hoy, avisos_proveedor)
    print("\n" + reporte)
    enviado_tg = enviar_telegram(reporte)
    asunto = f"FarmaSys - Agenda diaria de caducidades ({hoy.isoformat()})"
    enviado_mail = enviar_correo(reporte, asunto, os.getenv("REPORTE_EMAIL_TO", ""))
    print(f"\n[INFO] Reporte al encargado -> Telegram: {enviado_tg} | Correo: {enviado_mail}")

    # 3) Estado final (H3): si un aviso no se entregó, la ejecución termina en ERROR (rojo en Actions).
    problemas = []
    if not resultados.get("inventario_encontrado", True):
        problemas.append(f"no se encontró el inventario '{ruta_csv}' o está vacío")
    if not (enviado_tg or enviado_mail):
        problemas.append("el reporte al encargado no se entregó por ningún canal")
    fallidos = [p for p, e in avisos_proveedor.items() if p != SIN_PROVEEDOR and not e["enviado"]]
    if fallidos:
        problemas.append(f"no se entregó el aviso a: {', '.join(fallidos)}")

    if problemas:
        for problema in problemas:
            print(f"[ERROR] {problema}")
        return 1
    print("[OK] Todos los avisos se entregaron.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
