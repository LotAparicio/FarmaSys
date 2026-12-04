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
    lineas = [
        f"REPORTE DIARIO FARMA-SYS - {fecha_referencia.isoformat()}",
        "=" * 55,
        "",
        f"1. DEVOLUCIÓN A PROVEEDOR (<= 30 días): {len(resultados['devolucion_30'])} lote(s)",
    ]
    for item in resultados["devolucion_30"]:
        lineas.append(
            f"   - {item['producto']} | Lote: {item['lote']} | Caduca: {item['fecha_caducidad']} "
            f"({item['dias_restantes']} días) | Cant: {item['cantidad']}"
        )

    lineas.append("")
    lineas.append(f"2. MARCAR PARA PROMOCIÓN (31 a 60 días): {len(resultados['promocion_60'])} lote(s)")
    for item in resultados["promocion_60"]:
        lineas.append(
            f"   - {item['producto']} | Lote: {item['lote']} | Caduca: {item['fecha_caducidad']} "
            f"({item['dias_restantes']} días) | Cant: {item['cantidad']}"
        )

    lineas.append("")
    lineas.append(f"3. LOTES YA VENCIDOS (< 0 días): {len(resultados['vencidos'])} lote(s)")
    for item in resultados["vencidos"]:
        lineas.append(
            f"   - {item['producto']} | Lote: {item['lote']} | Caducó: {item['fecha_caducidad']} | Cant: {item['cantidad']}"
        )

    if resultados["errores"]:
        lineas.append("")
        lineas.append(f"4. REGISTROS CON ERROR OMITIDOS: {len(resultados['errores'])}")
        for err in resultados["errores"]:
            lineas.append(f"   - {err}")

    return "\n".join(lineas)


def enviar_telegram(reporte: str) -> bool:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    if not token or not chat_id:
        return False

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    data = urllib.parse.urlencode({"chat_id": chat_id, "text": reporte}).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    with urllib.request.urlopen(req, timeout=15) as resp:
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
