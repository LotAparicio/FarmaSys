import base64
import json
import mimetypes
import os
import re
import time
import urllib.parse
import urllib.request
import uuid
from datetime import date
from pathlib import Path

from bd_medicamentos import RUTA_DB_DEFAULT
from registro_foto import confirmar_y_guardar_foto, preparar_borrador_desde_datos
from revisar_caducidades import construir_reporte, revisar_lotes

BORRADORES_PENDIENTES: dict[str, dict] = {}
MODO_ESPERANDO_FOTO: set[tuple[str, str]] = set()
OPENER_DIRECTO = urllib.request.build_opener(urllib.request.ProxyHandler({}))


def _api_request(token: str, metodo: str, params: dict | None = None) -> dict:
    url = f"https://api.telegram.org/bot{token}/{metodo}"
    if params is not None:
        data = urllib.parse.urlencode(params).encode("utf-8")
        req = urllib.request.Request(url, data=data, method="POST")
    else:
        req = urllib.request.Request(url, method="GET")
    with OPENER_DIRECTO.open(req, timeout=35) as resp:
        return json.loads(resp.read().decode("utf-8"))


def enviar_texto(token: str, chat_id: str | int, texto: str, botones: list[list[dict]] | None = None) -> None:
    payload = {
        "chat_id": str(chat_id),
        "text": texto,
        "parse_mode": "Markdown",
    }
    if botones is not None:
        payload["reply_markup"] = json.dumps({"inline_keyboard": botones})
    try:
        _api_request(token, "sendMessage", payload)
    except urllib.error.HTTPError:
        payload_plano = {"chat_id": str(chat_id), "text": texto}
        if botones is not None:
            payload_plano["reply_markup"] = json.dumps({"inline_keyboard": botones})
        _api_request(token, "sendMessage", payload_plano)


def responder_callback(token: str, callback_query_id: str, texto: str) -> None:
    _api_request(
        token,
        "answerCallbackQuery",
        {"callback_query_id": callback_query_id, "text": texto, "show_alert": False},
    )


def mostrar_menu_principal(token: str, chat_id: str | int) -> None:
    texto = (
        "🏥 *FarmaSys — Menú Principal*\n"
        "Selecciona lo que deseas hacer hoy:"
    )
    botones = [
        [{"text": "📷 Registrar por foto", "callback_data": "menu:foto"}],
        [{"text": "📋 Ver agenda del día", "callback_data": "menu:agenda"}],
        [{"text": "❓ Ayuda rápida", "callback_data": "menu:ayuda"}],
    ]
    enviar_texto(token, chat_id, texto, botones)


def descargar_foto(token: str, file_id: str, destino: Path) -> Path:
    info = _api_request(token, "getFile", {"file_id": file_id})
    file_path = info["result"]["file_path"]
    url_descarga = f"https://api.telegram.org/file/bot{token}/{file_path}"
    destino.parent.mkdir(parents=True, exist_ok=True)
    with OPENER_DIRECTO.open(url_descarga, timeout=30) as resp:
        destino.write_bytes(resp.read())
    return destino


def _plantilla_vacia() -> dict:
    return {
        "producto": "",
        "principio_activo": "",
        "presentacion": "",
        "codigo_barras": "",
        "proveedor": "",
        "lote": "",
        "fecha_caducidad": "",
        "cantidad": 1,
    }


def _extraer_json_texto(texto: str) -> dict:
    limpio = re.sub(r"^```(?:json)?\s*|\s*```$", "", (texto or "").strip(), flags=re.IGNORECASE | re.MULTILINE).strip()
    inicio = limpio.find("{")
    fin = limpio.rfind("}")
    if inicio != -1 and fin != -1 and fin >= inicio:
        limpio = limpio[inicio : fin + 1]
    data = json.loads(limpio)
    if not isinstance(data, dict):
        raise ValueError("La respuesta no es un objeto JSON.")
    base = _plantilla_vacia()
    for clave in base:
        if clave in data and data[clave] is not None:
            base[clave] = data[clave]
    return base


def extraer_datos_de_foto(ruta_imagen: Path) -> dict:
    """Extrae datos de un medicamento desde una foto usando Gemini si hay GEMINI_API_KEY."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    modelo = os.getenv("GEMINI_VISION_MODEL", "gemini-2.5-flash").strip()
    if not api_key or not ruta_imagen.exists():
        return _plantilla_vacia()

    mime_type = mimetypes.guess_type(ruta_imagen.name)[0] or "image/jpeg"
    b64_img = base64.b64encode(ruta_imagen.read_bytes()).decode("ascii")

    prompt = (
        "Analiza esta imagen de empaque, etiqueta o nota de medicamento de farmacia. "
        "Devuelve EXCLUSIVAMENTE un JSON válido (sin markdown ni texto extra) con estas claves exactas: "
        '{"producto": "", "principio_activo": "", "presentacion": "", "codigo_barras": "", '
        '"proveedor": "", "lote": "", "fecha_caducidad": "", "cantidad": 1}. '
        "Si un dato no es visible o es dudoso, déjalo como cadena vacía \"\" (o 1 en cantidad)."
    )

    endpoint = f"https://generativelanguage.googleapis.com/v1beta/models/{modelo}:generateContent?key={urllib.parse.quote(api_key)}"
    cuerpo = {
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": mime_type, "data": b64_img}},
                ]
            }
        ],
        "generationConfig": {"temperature": 0.1},
    }

    req = urllib.request.Request(
        endpoint,
        data=json.dumps(cuerpo).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with OPENER_DIRECTO.open(req, timeout=40) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        candidatos = payload.get("candidates") or []
        partes = ((candidatos[0].get("content") or {}).get("parts") or []) if candidatos else []
        texto_respuesta = "".join(p.get("text", "") for p in partes if isinstance(p, dict))
        return _extraer_json_texto(texto_respuesta)
    except Exception as err:
        print(f"[AVISO] No se pudieron extraer datos de la foto: {err}")
        return _plantilla_vacia()


def _formatear_mensaje_borrador(estado: dict) -> str:
    b = estado["borrador"]
    lineas = [
        "📷 *Borrador de medicamento por foto*",
        f"• *Producto:* `{b['producto'] or 'No detectado'}`",
        f"• *Lote:* `{b['lote'] or 'No detectado'}`",
        f"• *Caducidad:* `{b['fecha_caducidad'] or 'No detectada'}`",
        f"• *Cantidad:* *{b['cantidad']}*",
    ]
    if b.get("principio_activo"):
        lineas.append(f"• *Principio activo:* {b['principio_activo']}")
    if b.get("presentacion"):
        lineas.append(f"• *Presentación:* {b['presentacion']}")
    if b.get("proveedor"):
        lineas.append(f"• *Proveedor:* {b['proveedor']}")
    if b.get("codigo_barras"):
        lineas.append(f"• *Código de barras:* `{b['codigo_barras']}`")

    if estado["observaciones"]:
        lineas.append("")
        lineas.append("⚠️ *Revisar antes de guardar:*")
        for obs in estado["observaciones"]:
            lineas.append(f"  - {obs}")
    else:
        lineas.append("\n✅ *Datos listos para confirmar.*")

    return "\n".join(lineas)


def procesar_actualizacion(token: str, update: dict, ruta_db: Path = RUTA_DB_DEFAULT) -> None:
    base_dir = Path(__file__).resolve().parent
    ruta_csv = Path(os.getenv("RUTA_LOTES", base_dir / "lotes.csv"))

    if "message" in update:
        msg = update["message"]
        chat_id = str(msg["chat"]["id"])
        user_id = str((msg.get("from") or {}).get("id", chat_id))
        clave_sesion = (chat_id, user_id)
        texto = (msg.get("text") or "").strip().lower()

        if texto in ("/start", "/menu", "menu", "menú"):
            MODO_ESPERANDO_FOTO.discard(clave_sesion)
            mostrar_menu_principal(token, chat_id)
            return

        if "photo" in msg and msg["photo"]:
            if clave_sesion not in MODO_ESPERANDO_FOTO:
                enviar_texto(
                    token,
                    chat_id,
                    "ℹ️ El modo de registro por foto no está activo. Abre el menú y elige *📷 Registrar por foto*.",
                    [[{"text": "📋 Abrir menú", "callback_data": "menu:abrir"}]],
                )
                return

            MODO_ESPERANDO_FOTO.discard(clave_sesion)
            foto_mayor = msg["photo"][-1]
            temp_path = base_dir / "tmp_fotos" / f"{foto_mayor['file_unique_id']}.jpg"
            descargar_foto(token, foto_mayor["file_id"], temp_path)

            datos = extraer_datos_de_foto(temp_path)
            estado = preparar_borrador_desde_datos(datos)
            borrador_id = uuid.uuid4().hex[:8]
            BORRADORES_PENDIENTES[borrador_id] = estado["borrador"]

            botones = [
                [
                    {"text": "✅ Confirmar guardar", "callback_data": f"foto_ok:{borrador_id}"},
                    {"text": "❌ Cancelar", "callback_data": f"foto_no:{borrador_id}"},
                ],
                [{"text": "📋 Volver al menú", "callback_data": "menu:abrir"}],
            ]
            enviar_texto(token, chat_id, _formatear_mensaje_borrador(estado), botones)

    elif "callback_query" in update:
        cq = update["callback_query"]
        cq_id = cq["id"]
        data = cq.get("data", "")
        chat_id = str(cq["message"]["chat"]["id"])
        user_id = str((cq.get("from") or {}).get("id", chat_id))
        clave_sesion = (chat_id, user_id)

        if ":" not in data:
            return
        categoria, valor = data.split(":", 1)

        if categoria == "menu":
            if valor in ("abrir", "volver"):
                MODO_ESPERANDO_FOTO.discard(clave_sesion)
                responder_callback(token, cq_id, "Menú principal")
                mostrar_menu_principal(token, chat_id)
            elif valor == "foto":
                MODO_ESPERANDO_FOTO.add(clave_sesion)
                responder_callback(token, cq_id, "Modo foto activado")
                enviar_texto(
                    token,
                    chat_id,
                    "📷 *Modo foto activado.*\nEnvía ahora la foto del medicamento o etiqueta.",
                    [[{"text": "❌ Cancelar y volver al menú", "callback_data": "menu:abrir"}]],
                )
            elif valor == "agenda":
                responder_callback(token, cq_id, "Generando agenda...")
                hoy = date.today()
                resultados = revisar_lotes(ruta_csv, hoy, ruta_db)
                reporte = construir_reporte(resultados, hoy)
                enviar_texto(
                    token,
                    chat_id,
                    reporte,
                    [[{"text": "📋 Volver al menú", "callback_data": "menu:abrir"}]],
                )
            elif valor == "ayuda":
                responder_callback(token, cq_id, "Guía rápida")
                enviar_texto(
                    token,
                    chat_id,
                    (
                        "❓ *Cómo usar FarmaSys*\n"
                        "• Usa `/menu` para ver opciones.\n"
                        "• Toca *📷 Registrar por foto* solo cuando vayas a mandar una foto.\n"
                        "• Toca *📋 Ver agenda del día* para revisar caducidades al momento."
                    ),
                    [[{"text": "📋 Volver al menú", "callback_data": "menu:abrir"}]],
                )
            return

        borrador_id = valor
        borrador = BORRADORES_PENDIENTES.pop(borrador_id, None)

        if not borrador:
            responder_callback(token, cq_id, "Este borrador ya expiró o ya fue atendido.")
            return

        if categoria == "foto_no":
            responder_callback(token, cq_id, "Borrador descartado.")
            enviar_texto(
                token,
                chat_id,
                "🗑️ Registro por foto cancelado.",
                [[{"text": "📋 Volver al menú", "callback_data": "menu:abrir"}]],
            )
        elif categoria == "foto_ok":
            try:
                med_id = confirmar_y_guardar_foto(borrador, ruta_db=ruta_db)
                responder_callback(token, cq_id, "¡Guardado en FarmaSys!")
                enviar_texto(
                    token,
                    chat_id,
                    f"✅ *Guardado en BD* (ID `#{med_id}`): *{borrador['producto']}* — Lote `{borrador['lote']}`.",
                    [[{"text": "📋 Volver al menú", "callback_data": "menu:abrir"}]],
                )
            except ValueError as err:
                BORRADORES_PENDIENTES[borrador_id] = borrador
                responder_callback(token, cq_id, "Faltan datos obligatorios.")
                enviar_texto(
                    token,
                    chat_id,
                    f"⚠️ No se pudo guardar: {err}",
                    [[{"text": "📋 Volver al menú", "callback_data": "menu:abrir"}]],
                )


def escuchar_telegram() -> None:
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError("Falta TELEGRAM_BOT_TOKEN en el entorno.")

    offset = 0
    print("Bot escuchando menú, fotos y botones en Telegram...")
    while True:
        try:
            res = _api_request(token, "getUpdates", {"offset": offset, "timeout": 25})
            for upd in res.get("result", []):
                offset = int(upd["update_id"]) + 1
                procesar_actualizacion(token, upd)
        except Exception as err:
            print(f"[AVISO] Error en polling: {err}")
            time.sleep(3)


if __name__ == "__main__":
    escuchar_telegram()
