import csv
import os
import smtplib
import urllib.parse
import urllib.request
from datetime import date, datetime
from email.message import EmailMessage
from pathlib import Path


def revisar_lotes(ruta_csv: Path, fecha_referencia: date) -> dict:
    resultados = {
        "vencidos": [],
        "devolucion_30": [],
        "promocion_60": [],
        "vigentes": [],
        "errores": [],
    }

    with ruta_csv.open(mode="r", encoding="utf-8-sig", newline="") as archivo:
        lector = csv.DictReader(archivo)
        for num_fila, fila in enumerate(lector, start=2):
            fila_limpia = {
                (k or "").strip().lower(): (v or "").strip()
                for k, v in fila.items()
            }
            producto = fila_limpia.get("producto", "")
            lote = fila_limpia.get("lote", "")
            caducidad_txt = fila_limpia.get("fecha_caducidad", "")
            cantidad_txt = fila_limpia.get("cantidad", "")

            try:
                if not producto or not lote:
                    raise ValueError("Producto o lote vacío")
                fecha_cad = datetime.strptime(caducidad_txt, "%Y-%m-%d").date()
                cantidad = int(cantidad_txt)
                if cantidad < 0:
                    raise ValueError("Cantidad negativa")
            except ValueError as err:
                resultados["errores"].append(
                    f"Fila {num_fila} ({producto or 'SIN_PRODUCTO'} / {lote or 'SIN_LOTE'}): {err}"
                )
                continue

            dias_restantes = (fecha_cad - fecha_referencia).days
            registro = {
                "producto": producto,
                "lote": lote,
                "fecha_caducidad": fecha_cad.isoformat(),
                "cantidad": cantidad,
                "dias_restantes": dias_restantes,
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


def construir_reporte(resultados: dict, fecha_referencia: date) -> str:
    n_dev = len(resultados["devolucion_30"])
    n_promo = len(resultados["promocion_60"])
    n_venc = len(resultados["vencidos"])
    n_vig = len(resultados["vigentes"])
    n_err = len(resultados["errores"])

    lineas = [
        "🏥 *FARMA-SYS | Control Diario de Caducidades*",
        f"📅 *Fecha de revisión:* `{fecha_referencia.isoformat()}`",
        "¡Hola! 👋 Aquí tienes el resumen de tu inventario para tomar decisiones rápido sin enredos.",
        "",
        "📋 *MENÚ RÁPIDO DE ACCIONES*",
        f"• *1️⃣ Devolver a proveedor (≤ 30 días):* {n_dev} lote(s)",
        f"• *2️⃣ Poner en promoción (31 a 60 días):* {n_promo} lote(s)",
        f"• *3️⃣ Retirar por vencimiento (< 0 días):* {n_venc} lote(s)",
        f"• *✅ Vigentes sin urgencia (> 60 días):* {n_vig} lote(s)",
    ]
    if n_err:
        lineas.append(f"• *⚠️ Revisar datos en archivo CSV:* {n_err} fila(s)")

    lineas.extend([
        "",
        "━━━━━━━━━━━━━━━━━━━━",
        f"*1️⃣ DEVOLUCIÓN A PROVEEDOR* ({n_dev})",
        "_Tip: Coordina devolución o cambio antes de que se cumpla el plazo._",
    ])
    if resultados["devolucion_30"]:
        for item in resultados["devolucion_30"]:
            lineas.append(
                f"  • *{item['producto']}* — Lote `{item['lote']}`\n"
                f"    Caduca: `{item['fecha_caducidad']}` (quedan *{item['dias_restantes']} días*) | Cant: *{item['cantidad']}*"
            )
    else:
        lineas.append("  _Sin lotes en este rango por hoy._")

    lineas.extend([
        "",
        "━━━━━━━━━━━━━━━━━━━━",
        f"*2️⃣ MARCAR PARA PROMOCIÓN* ({n_promo})",
        "_Tip: Ideal para impulsar salida en mostrador o descuentos controlados._",
    ])
    if resultados["promocion_60"]:
        for item in resultados["promocion_60"]:
            lineas.append(
                f"  • *{item['producto']}* — Lote `{item['lote']}`\n"
                f"    Caduca: `{item['fecha_caducidad']}` (quedan *{item['dias_restantes']} días*) | Cant: *{item['cantidad']}*"
            )
    else:
        lineas.append("  _Sin lotes en este rango por hoy._")

    lineas.extend([
        "",
        "━━━━━━━━━━━━━━━━━━━━",
        f"*3️⃣ LOTES YA VENCIDOS* ({n_venc})",
        "_Importante: Separa estos lotes de venta y sigue el protocolo de baja/merma._",
    ])
    if resultados["vencidos"]:
        for item in resultados["vencidos"]:
            lineas.append(
                f"  • *{item['producto']}* — Lote `{item['lote']}`\n"
                f"    Caducó el `{item['fecha_caducidad']}` | Cant: *{item['cantidad']}*"
            )
    else:
        lineas.append("  _¡Ningún lote vencido! Todo en orden por ese lado._")

    if resultados["errores"]:
        lineas.extend([
            "",
            "━━━━━━━━━━━━━━━━━━━━",
            f"*⚠️ FILAS CON ERROR OMITIDAS* ({n_err})",
            "_No te preocupes, el resto sí se revisó. Solo corrige estas fechas/datos en `lotes.csv` (usa formato AAAA-MM-DD):_",
        ])
        for err in resultados["errores"]:
            lineas.append(f"  • `{err}`")

    lineas.extend([
        "",
        "━━━━━━━━━━━━━━━━━━━━",
        "💡 *Guía rápida para quien usa esto por primera vez:*",
        "• *Caduca en ≤ 30 días:* avisa a compras/proveedor para trámite de devolución.",
        "• *Caduca en 31–60 días:* da prioridad de rotación para evitar que se quede.",
        "• *Ya vencido:* sácalo de existencia activa para no dispensarlo.",
        "• *¿Dudas con el sistema?* Revisa el archivo `README.md` del proyecto.",
    ])

    return "\n".join(lineas)


def enviar_telegram(reporte: str) -> bool:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {"chat_id": chat_id, "text": reporte, "parse_mode": "Markdown"}
    data = urllib.parse.urlencode(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return 200 <= resp.status < 300
    except urllib.error.HTTPError:
        payload_plano = {"chat_id": chat_id, "text": reporte}
        data_plano = urllib.parse.urlencode(payload_plano).encode("utf-8")
        req_plano = urllib.request.Request(url, data=data_plano, method="POST")
        with urllib.request.urlopen(req_plano, timeout=15) as resp:
            return 200 <= resp.status < 300


def enviar_correo(reporte: str, fecha_referencia: date) -> bool:
    host = os.getenv("SMTP_HOST", "").strip()
    port_raw = os.getenv("SMTP_PORT", "587").strip()
    user = os.getenv("SMTP_USER", "").strip()
    password = os.getenv("SMTP_PASS", "").strip()
    destinatario = os.getenv("REPORTE_EMAIL_TO", "").strip()

    if not all([host, user, password, destinatario]):
        return False

    msg = EmailMessage()
    msg["Subject"] = f"FarmaSys - Reporte diario de caducidades ({fecha_referencia.isoformat()})"
    msg["From"] = user
    msg["To"] = destinatario
    msg.set_content(reporte)

    port = int(port_raw or "587")
    with smtplib.SMTP(host, port, timeout=20) as server:
        server.starttls()
        server.login(user, password)
        server.send_message(msg)
    return True


def main() -> None:
    base_dir = Path(__file__).resolve().parent
    ruta_csv = Path(os.getenv("RUTA_LOTES", base_dir / "lotes.csv"))
    fecha_env = os.getenv("FECHA_REFERENCIA", "").strip()
    hoy = datetime.strptime(fecha_env, "%Y-%m-%d").date() if fecha_env else date.today()

    resultados = revisar_lotes(ruta_csv, hoy)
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
